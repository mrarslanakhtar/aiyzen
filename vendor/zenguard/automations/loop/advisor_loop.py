#!/usr/bin/env python3
"""advisor_loop.py - the subagent assessment loop, automated.

The reminder automation nudges the session; this script is the durable twin that
works without a session:

  tick:
    1. singleton lock (never two loops)
    2. read the newest advisor reports under state/tests/round3/full-audit-*
    3. GREEN test: both lanes have a fresh report.json with no NOT READY / RED /
       FAIL marker -> write state/AUTOMATION_GREEN.json and stop
    4. otherwise launch BOTH advisors in parallel as headless OpenCode runs
       (SubQ Savant + DeepSeek), same full-audit brief, each writes its own dir
    5. never overlap with an advisor that is still running

  status: print the current verdicts and whether the loop would launch.

Cron keeps it alive every 30 minutes. This is recon-scoped: the advisors audit
the automation, they never touch the target.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
CAMP = os.environ.get("AIYZEN_CAMPAIGN", "/path/to/campaign")
ROUND3 = os.path.join(CAMP, "state", "tests", "round3")
LOCK = os.path.join(CAMP, "state", "advisor_loop.lock")
LOG = os.path.join(CAMP, "00_memory", "loop", "advisor_loop.log")
GREEN = os.path.join(CAMP, "state", "AUTOMATION_GREEN.json")
LAUNCH_STAMP = os.path.join(CAMP, "state", "advisor_loop.last")
MIN_GAP = 3600  # seconds between launches (cron is 30 min)
LANE_POOLS = {
    "deepseek": ["opencode-go/deepseek-v4.1-flash",
                 "opencode/deepseek-v4.1-flash-free",
                 "sandbase/deepseek/deepseek-v4.1-flash:free"],
}
ROTATION = os.path.join(CAMP, "state", "advisor_loop.rotation.json")


def _lane_ok(m, statuses, now=None):
    """The one live-lane rule: working, not cooling down, fresh probe."""
    import time as _t
    v = statuses.get(m) or {}
    if v.get("status") != "working" or float(v.get("cooldown_until") or 0) > (_t.time() if now is None else now):
        return False
    try:
        age = _t.time() - _t.mktime(_t.strptime(v.get("last_probe", ""), "%Y-%m-%dT%H:%M:%S%z"))
    except (ValueError, TypeError):
        return False
    return age <= 3600


def lane_models(notify=True):
    """Current model per lane, rotated when the previous one failed."""
    try:
        rot = json.load(open(ROTATION))
    except (OSError, ValueError):
        rot = {}
    try:
        statuses = (json.load(open(os.path.join(CAMP, "state", "model_pool.json"))).get("models") or {})
    except (OSError, ValueError):
        statuses = {}
    out = []
    for lane, pool in LANE_POOLS.items():
        chosen = rot.get(lane)
        if chosen and not _lane_ok(chosen, statuses):
            chosen = None  # a persisted rotation is a hint, never a promise
        if not chosen:
            chosen = next((m for m in pool if _lane_ok(m, statuses)), None)
        if chosen is None and notify:
            try:
                sys.path.insert(0, os.path.join(os.environ.get("AIYZEN_HOME", os.path.expanduser("~/.aiyzen")), "scripts"))
                from alerts import alert as _alert
                _alert(CAMP, "ADVISOR_NO_LIVE_LANE", f"{lane}: no live lane (working, no cooldown, fresh probe)")
            except Exception:
                pass
        out.append((lane, chosen))
    return out


def _bump_failure(lane):
    """Count consecutive launches without a fresh report; rotate at 2."""
    try:
        rot = json.load(open(ROTATION))
    except (OSError, ValueError):
        rot = {}
    meta = rot.setdefault("_fails", {})
    meta[lane] = int(meta.get(lane, 0)) + 1
    json.dump(rot, open(ROTATION, "w"), indent=2)
    return meta[lane]


def _clear_failure(lane):
    try:
        rot = json.load(open(ROTATION))
        (rot.get("_fails") or {}).pop(lane, None)
        json.dump(rot, open(ROTATION, "w"), indent=2)
    except (OSError, ValueError):
        pass


def _rotate(lane, failed_model, reason):
    try:
        rot = json.load(open(ROTATION))
    except (OSError, ValueError):
        rot = {}
    pool = LANE_POOLS.get(lane) or ["subq/subq-savant-1.4"]
    try:
        statuses = (json.load(open(os.path.join(CAMP, "state", "model_pool.json"))).get("models") or {})
    except (OSError, ValueError):
        statuses = {}
    cur = rot.get(lane) or failed_model
    start = pool.index(cur) if cur in pool else -1
    nxt = next((pool[(start + k) % len(pool)] for k in range(1, len(pool) + 1)
                if _lane_ok(pool[(start + k) % len(pool)], statuses)), None)
    if nxt is None:
        return cur
    rot[lane] = nxt
    os.makedirs(os.path.dirname(ROTATION), exist_ok=True)
    json.dump(rot, open(ROTATION, "w"), indent=2)
    try:
        sys.path.insert(0, os.path.join(os.environ.get("AIYZEN_HOME", os.path.expanduser("~/.aiyzen")), "scripts"))
        from alerts import alert
        alert(CAMP, "ADVISOR_LANE_FAILED", f"{lane}: {failed_model} -> {nxt} ({reason})")
    except Exception:
        pass
    return nxt


LANES = [("deepseek", "opencode-go/deepseek-v4.1-flash")]  # operator: ONE advisor lane, DeepSeek

BRIEF = """You are an advisor doing a FULL automation audit of zenguard for the campaign at {camp}.
READ-ONLY: no edits, no recon, no network. You may read files and run read-only commands.
NO BLIND TRUST: verify from code and live state; last round's defects are only a subset.
READ 00_memory/DECISIONS.md FIRST: settled operator decisions (D1-D15) are not defects.
Re-open one only with new evidence, using the form "re-opens D<n>: <proof>".

Audit the WHOLE automation: 01_working/loop/* (recon_matrix, supervisor, feed_daemon, process_guard,
model_rotation, estate_map, source_fetch, recon_graph, run_skill, auto, recon_governor, finalize,
handover_artex), the zenguard kit copies, the engine scripts the campaign uses (~/.aiyzen/scripts),
the recon skills, the host/harness helpers, state and the crontab.

Give PASS/PARTIAL/FAIL per component with file:line, then answer:
A human-less + record keeper, B brain sync, C leaks, D missing,
E operator rules (free-only allowlist, no scope hard caps, no data possession, discovery first).

Write your report.md and report.json into {out}. Finish report.md with
"ADVISOR VERDICT: HUMAN-LESS READY" only if nothing is RED, else
"ADVISOR VERDICT: NOT READY (reasons)". report.json must contain
{{"verdict": "READY" or "NOT READY", "components": [{{"name","status","reason"}}], "defects": []}}.
"""


def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(time.strftime("%Y-%m-%dT%H:%M:%S ") + line + "\n")


def opencode_bin():
    for c in (os.path.join(HOME, ".opencode/bin/opencode"), shutil.which("opencode")):
        if c and os.path.exists(c):
            return c
    return "opencode"


def latest_reports():
    """Newest report.json per lane from full-audit-* / auto-advisor-* folders."""
    out = {}
    if not os.path.isdir(ROUND3):
        return out
    dirs = [os.path.join(ROUND3, d) for d in os.listdir(ROUND3)
            if d.startswith(("full-audit-", "auto-advisor-"))]
    # newest REPORT first, not newest directory: an old audit dir can be touched later
    def newest_report(d):
        cands = [os.path.join(d, "report.json"), os.path.join(d, "report.md")] + \
                [os.path.join(d, lane, f) for lane, _ in LANES for f in ("report.json", "report.md")]
        ts = [os.path.getmtime(x) for x in cands if os.path.isfile(x)]
        return max(ts) if ts else 0
    dirs.sort(key=newest_report, reverse=True)
    for d in dirs:
        # reports are either flat (full-audit-*/report.json) or per lane
        # (auto-advisor-<ts>/<lane>/report.json)
        cands = [os.path.join(d, "report.json"), os.path.join(d, "report.md")] + \
                [os.path.join(d, lane, f) for lane, _ in LANES for f in ("report.json", "report.md")]
        for rp in cands:
            if not os.path.isfile(rp):
                continue
            lane = "subq" if "subq" in rp else ("deepseek" if "deepseek" in rp else "?")
            if lane == "?":
                continue
            cand = {"dir": os.path.dirname(rp), "mtime": os.path.getmtime(rp)}
            if lane not in out or cand["mtime"] > out[lane]["mtime"]:
                out[lane] = cand
    return out


def verdict_of(rep):
    text, verdict = "", None
    try:
        d = json.load(open(os.path.join(rep["dir"], "report.json")))
        text = json.dumps(d).upper()
        if isinstance(d, dict):
            verdict = str(d.get("verdict") or "").upper()
    except (OSError, ValueError):
        try:
            text = open(os.path.join(rep["dir"], "report.md"), errors="replace").read().upper()
        except OSError:
            return "UNREADABLE", []
    fresh = time.time() - rep["mtime"] < 6 * 3600
    if not fresh:
        return "STALE", []
    try:
        obj2 = json.loads(open(os.path.join(rep["dir"], "report.json")).read())
    except (OSError, ValueError):
        obj2 = None
    def _red(o):
        if isinstance(o, dict):
            return o.get("red") is True or any(_red(v) for v in o.values())
        if isinstance(o, list):
            return any(_red(v) for v in o)
        return False
    red_true = _red(obj2)
    if re.search(r"NOT[ _-]READY|\"RED\"\s*:\s*TRUE|\"FAIL\"", text, re.I) or red_true:
        return "NOT READY", []
    # strict: JSON verdict READY, the markdown must agree, and no component may be FAIL/RED
    md_ready = False
    try:
        md = open(os.path.join(rep["dir"], "report.md"), errors="replace").read().upper()
        md_ready = bool(re.search(r"ADVISOR[ -]?[A-Z]? VERDICT:\s*HUMAN-LESS READY\s*$", md.strip()))
    except OSError:
        md_ready = False  # a JSON alone is not agreement
    if verdict == "READY" and md_ready:
        return "READY", []
    return "UNKNOWN", []


def running_advisors():
    """Per lane: how many headless advisor runs of that lane are alive.
    The title carries the lane ("advisor loop <lane> ..."), so one lane can be
    topped up without waiting for the other to finish."""
    alive = {}
    for pid in (p for p in os.listdir("/proc") if p.isdigit()):
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
        except OSError:
            continue
        argv = [x for x in cmd.split("\x00") if x]
        if not (argv and argv[0].endswith("opencode") and "run" in argv and "advisor" in cmd):
            continue
        for lane, _ in LANES:
            if f"advisor loop {lane}" in cmd:
                alive[lane] = alive.get(lane, 0) + 1
                break
    return alive


def tick(apply, status_only=False):
    lock = open(LOCK, "a")
    try:
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another advisor loop holds the lock")
        return 0
    reports = latest_reports()
    shown = lane_models(notify=not status_only)
    verdicts = {lane: verdict_of(reports[lane])[0] if lane in reports else "NO REPORT" for lane, _ in shown}
    lines = ["== advisor loop =="]
    for lane, model in shown:
        rep = reports.get(lane)
        lines.append(f"  {lane:9s} {(model or '(no live lane)'):38s} {verdicts[lane]}" + (f"  ({os.path.relpath(rep['dir'], CAMP)})" if rep else ""))
    # approved protocol: the deterministic gate decides green; the advisor is advisory
    if status_only:
        try:
            import time as _t
            _g = json.load(open(os.path.join(CAMP, "state", "GREEN_GATE.json")))
            age = _t.time() - _t.mktime(_t.strptime(_g["ts"], "%Y-%m-%dT%H:%M:%S"))
            gate_rc = 0 if _g.get("green") else 1
            cached = f"cached {int(age)}s ago"
            if age > 3600:
                cached, gate_rc = "cached, older than 1 h: unknown", 1
        except (OSError, ValueError, KeyError):
            gate_rc, cached = 1, "unknown (no gate run yet)"
    else:
        cached = "live"
        try:
            gate_rc = subprocess.run([sys.executable, os.path.join(CAMP, "01_working", "loop", "green_gate.py")],
                                     cwd=CAMP, capture_output=True, timeout=1800).returncode
        except (OSError, subprocess.TimeoutExpired):
            gate_rc = 1
    green = gate_rc == 0
    lines.append(f"  green gate: {'GREEN' if green else 'RED'} [{cached}] ({'advisor verdicts are advisory' if green else 'see green_gate.py'})")
    if green:
        lines.append("  GREEN: the deterministic gate passes (advisor verdicts advisory)")
        if apply:
            json.dump({"green": True, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                       "verdicts": verdicts, "reports": {k: v["dir"] for k, v in reports.items()}},
                      open(GREEN, "w"), indent=2)
            log("GREEN reached: " + json.dumps(verdicts))
            # the operator rule: resume recon only when the automation is green
            # AND the agent has agreed after its own verification.
            pm = os.path.join(CAMP, "state", "PAUSE_MATRIX")
            approved_path = os.path.join(CAMP, "state", "RESUME_APPROVED")
            approved = os.path.isfile(approved_path)
            stalled = (os.path.isfile(os.path.join(CAMP, "state", "STALLED.json"))
                       or os.path.isfile(os.path.join(CAMP, "state", "PAUSE_TESTING")))
            if stalled:
                lines.append("  green, but STALLED.json exists: not resuming (operator review)")
                log("green but STALLED present: no resume")
                approved = False
                pm = ""  # never archive the pause or start the matrix while STALLED
            if approved and os.path.isfile(pm) and os.path.getmtime(pm) > os.path.getmtime(approved_path):
                # the hold is newer than the approval: it is an operator pause, not a green resume
                lines.append("  green, but PAUSE_MATRIX is newer than RESUME_APPROVED: operator hold kept")
                log("pause newer than approval: not resuming")
                approved = False
            if approved:
                # one approval, one resume: consume it FIRST so a crash or a
                # missing pause file can never leave it for a later round
                os.makedirs(os.path.join(CAMP, "09_archives"), exist_ok=True)
                approval_archive = os.path.join(CAMP, "09_archives", f"RESUME_APPROVED-{int(time.time())}")
                os.replace(approved_path, approval_archive)
                lines.append("  agreement consumed (state/RESUME_APPROVED archived)")
            if os.path.isfile(pm) and not approved:
                lines.append("  green: waiting for agent agreement (state/RESUME_APPROVED)")
                log("GREEN reached, waiting for RESUME_APPROVED")
            elif os.path.isfile(pm):
                os.makedirs(os.path.join(CAMP, "09_archives"), exist_ok=True)
                pause_archive = os.path.join(CAMP, "09_archives", f"PAUSE_MATRIX-green-{int(time.time())}")
                os.replace(pm, pause_archive)
                lines.append("  green: PAUSE_MATRIX archived, resuming the matrix")
                log("PAUSE_MATRIX archived on GREEN")
                if os.environ.get("ADVISOR_LOOP_NO_RESUME") != "1":
                    try:
                        r = subprocess.run([sys.executable, os.path.join(CAMP, "01_working", "loop", "recon_matrix.py"), "run"],
                                           cwd=CAMP, capture_output=True, timeout=120)
                        err = r.returncode
                    except (OSError, subprocess.TimeoutExpired) as exc:
                        err = str(exc)
                    if err:
                        # a crashed resume must consume neither the approval nor the pause
                        if os.path.isfile(approval_archive):
                            os.replace(approval_archive, os.path.join(CAMP, "state", "RESUME_APPROVED"))
                        if os.path.isfile(pause_archive):
                            os.replace(pause_archive, os.path.join(CAMP, "state", "PAUSE_MATRIX"))
                        lines.append(f"  resume failed ({err}); approval and pause restored")
                        log(f"resume failed: {err}; approval and pause restored")

    else:
        lines.append("  NOT GREEN: keeping the loop alive")
        if apply and not status_only:
            try:
                os.unlink(GREEN)  # a red gate must never leave a stale green flag
            except OSError:
                pass
        busy = running_advisors()
        last = 0
        try:
            last = float(open(LAUNCH_STAMP).read().strip() or 0)
        except (OSError, ValueError):
            pass
        wait = MIN_GAP - (time.time() - last)
        # a lane with no fresh report and an old launch is treated as failed
        for lane, model in LANES:
            rep = reports.get(lane)
            fresh = rep and (time.time() - rep["mtime"]) < 3 * 3600
            if fresh:
                if apply and not status_only:
                    _clear_failure(lane)
            elif last and (time.time() - last) > 3600 and apply and not status_only and _bump_failure(lane) >= 2:
                _rotate(lane, model, "2 launches without a fresh report")  # persisted, read by lane_models()
        missing = [lane for lane, _ in LANES if not busy.get(lane)]
        if not missing:
            lines.append(f"  advisor lane(s) alive: {sorted(busy)} - no launch")
        elif wait > 0:
            lines.append(f"  backoff: next launch in {int(wait)}s")
        elif apply:
            stamp = os.path.join(CAMP, "state", "tests", "round3", f"auto-advisor-{time.strftime('%Y%m%d-%H%M')}")
            launches = [(l, m) for l, m in shown if l in missing and m]
            if not launches:
                lines.append("  no live lane to launch: backoff only")
                log("no live lane to launch")
                print("\n".join(lines))
                return 0
            os.makedirs(stamp, exist_ok=True)
            for lane, model in launches:
                out = os.path.join(stamp, lane)
                os.makedirs(out, exist_ok=True)
                prompt = BRIEF.format(out=out, camp=CAMP)
                pf = os.path.join(out, "brief.txt")
                open(pf, "w").write(prompt)
                with open(os.path.join(out, "run.log"), "a") as rl:
                    subprocess.Popen(["timeout", "3600", opencode_bin(), "run", "--standalone", "--agent", "audit-advisor", "--model", model,
                                      "--auto", "--title", f"advisor loop {lane} {os.path.basename(stamp)}",
                                      "--file", pf, "Follow the brief. Write report.md and report.json into "
                                      + out],
                                     cwd=CAMP, stdout=rl, stderr=subprocess.STDOUT,
                                     start_new_session=True,
                                     env=dict(os.environ, AIYZEN_NO_FALLBACK="1"))
                lines.append(f"  launched {lane} -> {os.path.relpath(out, CAMP)}")
            open(LAUNCH_STAMP, "w").write(str(time.time()))
            log(f"launched {len(launches)} advisor(s) in " + stamp)
    try:
        if not status_only:
            with open(os.path.join(CAMP, "state", "advisor_feed.latest"), "w") as fh:
                json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "green": green,
                           "verdicts": verdicts, "lines": lines}, fh, indent=2)
    except OSError:
        pass
    print("\n".join(lines))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tick", action="store_true", help="run one loop tick (used by cron)")
    ap.add_argument("--apply", action="store_true", help="actually launch when not green")
    ap.add_argument("--status", action="store_true", help="print only")
    a = ap.parse_args()
    if a.status or not a.tick:
        return tick(False, status_only=a.status or not a.tick)
    return tick(a.apply)


if __name__ == "__main__":
    sys.exit(main())
