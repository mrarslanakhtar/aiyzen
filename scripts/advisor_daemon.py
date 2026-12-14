#!/usr/bin/env python3
"""advisor_daemon.py - persistent background ADVISOR (subq, 4M) that live-feeds the main agent.

Reads the brain (brain_brief.json + counts + findings + gaps) on a change/interval,
asks the advisor model for the next moves, and appends them to:
  - <campaign>/00_memory/ADVISOR_LIVE.md   (human-readable, timestamped)
  - <campaign>/state/advisor_feed.jsonl    (one row per advice)
  - <campaign>/state/advisor_feed.latest   (last advice, for the main agent to read first)

    python3 advisor_daemon.py --target kraken --ensure
    python3 advisor_daemon.py --target kraken --once
    python3 advisor_daemon.py --target kraken --stop
"""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
MODEL = os.environ.get("AIYZEN_ADVISOR_MODEL", "opencode-go/subq-savant-1.4-free")
# cron runs with a minimal PATH; resolve the CLI once instead of guessing.
OPENCODE = (
    os.environ.get("AIYZEN_OPENCODE")
    or shutil.which("opencode")
    or os.path.join(HOME, ".opencode/bin/opencode")
)


def paths(campaign):
    real = os.path.realpath(campaign)
    project = os.path.dirname(real) if os.path.basename(real).startswith(("01_recon", "recon")) else real
    st = os.path.join(campaign, "state")
    return {
        "state": st,
        "pid": os.path.join(st, "advisor.pid"),
        "log": os.path.join(st, "advisor.log"),
        "feed": os.path.join(st, "advisor_feed.jsonl"),
        "latest": os.path.join(st, "advisor_feed.latest"),
        "brief": os.path.join(st, "brain_brief.json"),
        "watch": [os.path.join(st, f) for f in ("brain_brief.json", "findings.jsonl", "thinking.jsonl")],
        "mem": os.path.join(project, "00_memory", "ADVISOR_LIVE.md"),
        "mem_legacy": os.path.join(campaign, "00_memory", "ADVISOR_LIVE.md"),
    }


def log(campaign, msg):
    p = paths(campaign)
    os.makedirs(p["state"], exist_ok=True)
    try:
        if os.path.getsize(p["log"]) > 1024 * 1024:
            os.replace(p["log"], p["log"] + ".1")
    except OSError:
        pass
    with open(p["log"], "a", encoding="utf-8") as fh:
        fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")


def running(campaign):
    pidf = paths(campaign)["pid"]
    if not os.path.isfile(pidf):
        return None
    try:
        pid = int(open(pidf).read().strip() or 0)
    except Exception:
        return None
    return pid if pid and os.path.isdir(f"/proc/{pid}") else None


def signature(campaign):
    h = hashlib.sha1()
    for f in paths(campaign)["watch"]:
        try:
            s = os.stat(f)
            h.update(f"{f}:{s.st_size}:{int(s.st_mtime)}".encode())
        except OSError:
            pass
    return h.hexdigest()


def context(campaign, target):
    st = paths(campaign)["state"]
    brief = {}
    try:
        brief = json.load(open(os.path.join(st, "brain_brief.json")))
    except Exception:
        pass
    counts = {}
    for tb in ("leads", "findings"):
        try:
            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hub_store.py"),
                                "--target", target, "--sql", f"SELECT count(*) FROM {tb}"],
                               capture_output=True, text=True, timeout=60)
            counts[tb] = (r.stdout or "").strip().splitlines()[-1] if r.stdout.strip() else "?"
        except Exception:
            counts[tb] = "?"
    opened = []
    led = {}
    try:
        for ln in open(os.path.join(st, "escalations.jsonl"), encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
                led[r.get("id")] = r.get("end_state") or "open"
            except Exception:
                pass
    except OSError:
        pass
    try:
        for ln in open(os.path.join(st, "findings.jsonl"), encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            fid = r.get("fid") or r.get("id")
            if led.get(fid, "open") not in ("proven_p1", "closed_negative", "hard_gate"):
                opened.append({"id": fid, "severity": r.get("severity"), "attempts": r.get("attempts", 0)})
    except OSError:
        pass
    return {"counts": counts, "brief": brief, "open_findings": opened}


def advise(campaign, target, timeout=420):
    ctx = context(campaign, target)
    prev = ""
    try:
        prev = open(paths(campaign)["latest"], encoding="utf-8").read().strip()[:900]
    except OSError:
        pass
    prompt = (
        "You advise AIYZEN. Doctrine: escalation never stops below Critical/P1 (total-kill standard); "
        "Medium/Low findings are unfinished, not reportable; only Critical/High are reported. "
        "Below is the live brain state for this bug-bounty campaign. Be terse and operational.\n\n"
        f"{json.dumps(ctx, indent=2)[:6000]}\n\n"
        + (f"PREVIOUS ADVICE (do not repeat what still holds):\n{prev}\n\n" if prev else "")
        + (f"OPEN findings (UNCHANGED is forbidden while these exist): {json.dumps(ctx.get('open_findings'))}\n\n" if ctx.get("open_findings") else "")
        + "If nothing material changed and no finding is open, reply exactly: UNCHANGED. Otherwise answer with exactly three sections, max 200 words total:\n"
        "1. NEXT 3 ACTIONS (ordered, concrete; escalate any finding below P1 first)\n"
        "2. WHAT IS MISSING / WEAK (coverage or reasoning gaps)\n"
        "3. BIGGEST RISK RIGHT NOW (one line)\n"
        "No preamble, no restating the data."
    )
    # Keep the global vault gate fresh before the model call. Every advisor write
    # touches campaign state, so a sibling campaign can otherwise block this run.
    try:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "skill_sync.py"), "--auto"], capture_output=True, timeout=180)
    except Exception:
        pass
    r = subprocess.run([OPENCODE, "run", "-m", MODEL, "--format", "json", "--archived", prompt],
                       capture_output=True, text=True, timeout=timeout, cwd=campaign)
    txt = ""
    try:
        for line in (r.stdout or "").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if isinstance(obj, dict):
                part = obj.get("part") if isinstance(obj.get("part"), dict) else {}
                if obj.get("type") == "text" and part.get("text"):
                    txt += part["text"]
                elif obj.get("type") in ("text", "message", "assistant") and obj.get("text"):
                    txt += obj["text"]
                elif "content" in obj and isinstance(obj["content"], str):
                    txt += obj["content"]
    except Exception:
        pass
    if not txt.strip():
        txt = (r.stdout or "")[-4000:] or (r.stderr or "")[-2000:] or "(no advisor output)"
    return txt.strip(), r.returncode


def record(campaign, target, advice_text):
    p = paths(campaign)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    os.makedirs(p["state"], exist_ok=True)
    with open(p["feed"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": ts, "target": target, "model": MODEL, "advice": advice_text}) + "\n")
    # Keep the last substantive advice in `latest`; an UNCHANGED cycle must not
    # wipe it, because the plugin injects this file into the next prompt.
    if advice_text.strip() != "UNCHANGED":
        open(p["latest"], "w", encoding="utf-8").write(advice_text + "\n")
    os.makedirs(os.path.dirname(p["mem"]), exist_ok=True)
    if not os.path.exists(p["mem"]):
        open(p["mem"], "w", encoding="utf-8").write("# Live advisor (subq)\n\nBackground advisor feed. Read the newest block first.\n\n")
    with open(p["mem"], "a", encoding="utf-8") as fh:
        fh.write(f"## {ts}\n\n{advice_text}\n\n")


def once(campaign, target):
    t0 = time.time()
    txt, rc = advise(campaign, target)
    malformed = (
        not txt.strip()
        or txt.lstrip().startswith("DESCRIPTION")
        or txt.lstrip().startswith("USAGE")
        or '"type":"step_start"' in txt
    )
    if malformed or rc != 0:
        log(campaign, f"advice rejected rc={rc} {round(time.time()-t0,1)}s chars={len(txt)}")
        return
    record(campaign, target, txt)
    log(campaign, f"advice rc={rc} {round(time.time()-t0,1)}s chars={len(txt)}")
    print(txt)


def loop(campaign, target, interval):
    p = paths(campaign)
    os.makedirs(p["state"], exist_ok=True)
    lock = open(p["pid"], "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0
    lock.seek(0); lock.truncate(); lock.write(str(os.getpid())); lock.flush()
    log(campaign, f"advisor start pid={os.getpid()} model={MODEL} interval={interval}")
    last = ""
    try:
        while True:
            sig = signature(campaign)
            if sig != last:
                once(campaign, target)
                last = sig
            time.sleep(interval)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        log(campaign, "advisor stop")
    return 0


def ensure(campaign, target, interval):
    pid = running(campaign)
    if pid:
        print(f"advisor[{target}]: already running pid={pid}")
        return 0
    logf = open(paths(campaign)["log"], "a")
    child = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--target", target,
                              "--base", os.path.dirname(campaign), "--daemon", "--interval", str(interval)],
                             stdout=logf, stderr=logf, stdin=subprocess.DEVNULL, start_new_session=True)
    print(f"advisor[{target}]: started pid={child.pid} model={MODEL}")
    return 0


def stop(campaign):
    pid = running(campaign)
    if not pid:
        print("advisor: not running"); return 0
    os.kill(pid, signal.SIGTERM)
    print(f"advisor: stopped pid={pid}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target")
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--ensure", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--daemon", action="store_true")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--interval", type=int, default=120)
    a = ap.parse_args()
    if a.auto:
        base = os.path.expanduser(a.base)
        rc = 0
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            d = os.path.join(base, name)
            if os.path.isdir(d) and os.path.isfile(os.path.join(d, "state", "brain_brief.json")):
                rc |= ensure(d, name, a.interval)
        return rc
    if not a.target:
        ap.error("--target required unless --auto")
    campaign = os.path.join(os.path.expanduser(a.base), a.target)
    if not os.path.isdir(campaign):
        print(f"no campaign: {campaign}"); return 2
    if a.stop:
        return stop(campaign)
    if a.once:
        return once(campaign, a.target)
    if a.daemon:
        return loop(campaign, a.target, a.interval)
    return ensure(campaign, a.target, a.interval)


if __name__ == "__main__":
    sys.exit(main())
