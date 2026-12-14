#!/usr/bin/env python3
"""A standing background advisor for OpenCode campaigns.

The daemon watches a small set of campaign files, asks a long-context model for the
next moves only when those files change, and writes the answer to a feed that an
OpenCode plugin injects into the next prompt.

Design rules this file follows:
  * one daemon per campaign, enforced by a pidfile plus flock
  * model calls are state-gated, so an idle campaign costs nothing
  * a cycle that answers UNCHANGED never overwrites the last real advice
  * the model is called from the campaign directory, so relative paths work
  * an optional pre-sync command runs first, to keep global gates fresh

Usage:
    advisor_daemon.py --target demo --base ~/recon --ensure
    advisor_daemon.py --target demo --once
    advisor_daemon.py --auto --config ~/.config/opencode/advisor-targets.json
    advisor_daemon.py --target demo --stop

Config (JSON, optional if --target/--base given):
    {
      "model": "opencode-go/subq-savant-1.4-free",
      "interval": 300,
      "timeout": 420,
      "pre_sync": "python3 /path/to/skill_sync.py --auto",
      "targets": [{"target": "demo", "base": "/home/me/recon", "model": null, "interval": null}]
    }
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import fcntl
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
DEFAULT_MODEL = os.environ.get("ADVISOR_MODEL", "opencode-go/subq-savant-1.4-free")
DEFAULT_INTERVAL = int(os.environ.get("ADVISOR_INTERVAL", "300"))
DEFAULT_TIMEOUT = int(os.environ.get("ADVISOR_TIMEOUT", "420"))
DEFAULT_CONFIG = os.environ.get(
    "ADVISOR_CONFIG", os.path.join(HOME, ".config", "opencode", "advisor-targets.json"))
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
AREAS = [
    ("handoff", "skills/*/SKILL.md", "HANDOFF blocks: next owner real, disk-first, no dead routes, no duplicated preamble"),
    ("loop", "scripts/category_loop.py scripts/plan_next.py scripts/escalation_log.py scripts/escalation_autostart.py scripts/report_gate.py", "loop gates, ledger rules, terminal states, escalation ordering"),
    ("feeding", "scripts/hub_store.py scripts/obsidian_sync.py scripts/hub_leads.py scripts/hub_filter.py scripts/skill_sync.py scripts/project_guard.py", "feeding correctness, isolation, filter loss, stale/prune, exit codes"),
    ("deploy", "deploy/ scripts/install_automations.py scripts/verify_install.py scripts/ready.py install.sh bootstrap.sh", "installer idempotency, readiness truth, portability, cron"),
    ("plugins", "plugins/*.ts apps/advisor-live/daemon.py apps/advisor-live/plugin/advisor-feed.ts", "hooks, locks, failure handling, injection scope, dedupe"),
    ("skills", "skills/escalation-on-landing/SKILL.md skills/total-kill/SKILL.md skills/verification-gate/SKILL.md skills/report-director/SKILL.md", "doctrine enforcement, premise ladder, gate vocabulary, evidence minimum"),
]
OPENCODE = (os.environ.get("ADVISOR_OPENCODE")
            or shutil.which("opencode")
            or os.path.join(HOME, ".opencode/bin/opencode"))
WATCH_NAMES = ("state/brain_brief.json", "state/findings.jsonl", "state/thinking.jsonl")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_config(path):
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as fh:
            return json.load(fh)
    except OSError:
        return {}
    except json.JSONDecodeError as exc:
        sys.exit(f"config is not valid JSON: {path}: {exc}")


def campaign_dir(target, base):
    if os.path.isabs(target):
        return target
    return os.path.join(os.path.expanduser(base or os.getcwd()), target)


def paths(campaign, watch_extra=None):
    st = os.path.join(campaign, "state")
    watch = [os.path.join(campaign, w) for w in WATCH_NAMES]
    for w in watch_extra or []:
        watch.append(os.path.join(campaign, w))
    return {
        "state": st,
        "pid": os.path.join(st, "advisor.pid"),
        "log": os.path.join(st, "advisor.log"),
        "feed": os.path.join(st, "advisor_feed.jsonl"),
        "latest": os.path.join(st, "advisor_feed.latest"),
        "brief": os.path.join(st, "brain_brief.json"),
        "watch": watch,
        "mem": os.path.join(campaign, "00_memory", "ADVISOR_LIVE.md"),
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
        fh.write(f"{now()} {msg}\n")


def running(campaign):
    pidf = paths(campaign)["pid"]
    try:
        pid = int(open(pidf, encoding="utf-8").read().strip() or 0)
    except (OSError, ValueError):
        return None
    return pid if pid and os.path.isdir(f"/proc/{pid}") else None


def signature(campaign, watch_extra=None):
    h = hashlib.sha1()
    for f in paths(campaign, watch_extra)["watch"]:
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
        brief = json.load(open(os.path.join(st, "brain_brief.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        pass
    counts = {}
    for name in ("leads", "findings"):
        try:
            counts[name] = sum(1 for line in open(os.path.join(st, f"{name}.jsonl"), encoding="utf-8")
                               if line.strip())
        except OSError:
            counts[name] = 0
    return {"target": target, "campaign": campaign, "counts": counts, "brief": brief}


def advise(campaign, target, model, timeout, pre_sync):
    ctx = context(campaign, target)
    prev = ""
    try:
        prev = open(paths(campaign)["latest"], encoding="utf-8").read().strip()[:900]
    except OSError:
        pass
    prompt = (
        "You are a standing security advisor embedded in a bug-bounty campaign. "
        "You are reading the live brain state of this campaign. Be terse and operational.\n\n"
        f"{json.dumps(ctx, indent=2)[:6000]}\n\n"
        + (f"PREVIOUS ADVICE (do not repeat what still holds):\n{prev}\n\n" if prev else "")
        + "If nothing material changed, reply exactly: UNCHANGED. Otherwise answer with exactly three sections, max 200 words total:\n"
        "1. NEXT 3 ACTIONS (ordered, concrete)\n"
        "2. WHAT IS MISSING / WEAK (coverage or reasoning gaps)\n"
        "3. BIGGEST RISK RIGHT NOW (one line)\n"
        "No preamble. Do not restate the data."
    )
    if pre_sync:
        try:
            subprocess.run(pre_sync, shell=True, capture_output=True, timeout=180)
        except Exception:
            pass
    try:
        r = subprocess.run([OPENCODE, "run", "-m", model, "--format", "json", "--archived", prompt],
                           capture_output=True, text=True, timeout=timeout, cwd=campaign)
    except FileNotFoundError:
        return "(opencode not found)", 127
    except subprocess.TimeoutExpired:
        return "(advisor timed out)", 124
    except FileNotFoundError:
        return f"(opencode not found at {OPENCODE})", 127

    txt = ""
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("type") == "text" and isinstance(obj.get("content"), str):
            txt += obj["content"]
    if not txt.strip():
        txt = (r.stdout or "")[-4000:] or (r.stderr or "")[-2000:] or "(no advisor output)"
    return txt.strip(), r.returncode


def record(campaign, target, model, advice):
    p = paths(campaign)
    os.makedirs(p["state"], exist_ok=True)
    with open(p["feed"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": now(), "target": target, "model": model, "advice": advice}) + "\n")
    # Keep the last substantive advice. An UNCHANGED cycle must not wipe it,
    # because the plugin injects this file into the next prompt.
    if advice.strip() != "UNCHANGED":
        with open(p["latest"], "w", encoding="utf-8") as fh:
            fh.write(advice + "\n")
    os.makedirs(os.path.dirname(p["mem"]), exist_ok=True)
    if not os.path.exists(p["mem"]):
        with open(p["mem"], "w", encoding="utf-8") as fh:
            fh.write("# Live advisor\n\nBackground advisor feed. Newest block first.\n\n")
    with open(p["mem"], "a", encoding="utf-8") as fh:
        fh.write(f"\n## {now()}\n\n{advice}\n")


def _defect_state(campaign):
    return os.path.join(paths(campaign)["state"], "defect_scan.json")


def defect_scan(campaign, target, model, timeout):
    stt = _defect_state(campaign)
    try:
        cfg = json.load(open(stt, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        cfg = {"idx": 0, "seen": []}
    idx = int(cfg.get("idx", 0)) % len(AREAS)
    area, globs, focus = AREAS[idx]
    prompt = (
        "You are the AIYZEN DEFECT SCANNER. Read-only. Hunt real defects, not style.\n"
        f"Area: {area}. Focus: {focus}.\nFiles: {globs} (under the repo root).\n"
        "Return at most 3 defects, each as one line: `severity|file:line|defect|fix`. "
        "Only defects you can point at in the file. If none, reply NONE.")
    r = subprocess.run([OPENCODE, "run", "-m", model, "--format", "json", "--archived", "--agent", "build", "--auto", prompt],
                       capture_output=True, text=True, timeout=min(timeout, 240), cwd=REPO)
    text = _parse(r.stdout)
    if r.returncode != 0 or not text.strip():
        return None
    lines, new = [], 0
    seen = set(cfg.get("seen", []))
    for ln in text.splitlines():
        ln = ln.strip()
        if "|" not in ln or ln.upper().startswith("NONE"):
            continue
        h = hashlib.sha1(ln.encode()).hexdigest()[:12]
        if h in seen:
            continue
        seen.add(h); new += 1; lines.append(ln)
    cfg["idx"] = idx + 1
    cfg["seen"] = list(seen)[-400:]
    os.makedirs(os.path.dirname(stt), exist_ok=True)
    json.dump(cfg, open(stt, "w"), indent=2)
    if not lines:
        return "UNCHANGED"
    body = f"DEFECT SCAN [{area}]\n" + "\n".join(f"- {l}" for l in lines)
    mem = paths(campaign)["defects"]
    with open(mem, "a", encoding="utf-8") as fh:
        fh.write(f"\n## {now()} [{area}]\n" + "\n".join(f"- {l}" for l in lines) + "\n")
    record(campaign, target, f"[DEFECT SCAN {area}] {body.replace(chr(10), ' ')}")
    log(campaign, f"defect scan {area}: {new} new")
    return body


def _parse(stdout):
    out = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        part = obj.get("part") if isinstance(obj.get("part"), dict) else {}
        if obj.get("type") == "text" and part.get("text"):
            out += part["text"]
    return out


def once(campaign, target, model, timeout, pre_sync, watch_extra=None, last_sig=None):
    sig = signature(campaign, watch_extra)
    if last_sig is not None and sig == last_sig:
        return sig, "UNCHANGED", 0, 0.0
    started = time.time()
    text, rc = advise(campaign, target, model, timeout, pre_sync)
    if rc == 0 and text.strip() and not text.startswith("("):
        record(campaign, target, model, text)
    return sig, text, rc, time.time() - started


def daemon(campaign, target, model, interval, timeout, pre_sync, watch_extra=None, defect_every=1800):
    os.makedirs(paths(campaign)["state"], exist_ok=True)
    lock = open(paths(campaign)["pid"], "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    lock.seek(0); lock.truncate(); lock.write(str(os.getpid())); lock.flush()
    log(campaign, f"advisor start pid={os.getpid()} model={model} interval={interval}")
    last = None
    idle = 0
    next_defect = time.time() + defect_every
    while True:
        try:
            last, text, rc, took = once(campaign, target, model, timeout, pre_sync, watch_extra, last)
            log(campaign, f"advice rc={rc} {took:.1f}s chars={len(text)}")
            if text == "UNCHANGED":
                idle += 1
            else:
                idle = 0
            if time.time() >= next_defect:
                try:
                    defect_scan(campaign, target, model, timeout)
                except Exception as exc:
                    log(campaign, f"defect scan error: {exc}")
                next_defect = time.time() + defect_every
        except Exception as exc:  # never die on one bad cycle
            log(campaign, f"cycle error: {exc}")
        time.sleep(interval)


def start(campaign, target, model, interval, timeout, pre_sync, watch_extra=None, defect_every=1800):
    if running(campaign):
        print(f"advisor[{target}]: already running pid={running(campaign)}")
        return
    if not os.path.isdir(os.path.join(campaign, "state")):
        print(f"advisor[{target}]: no campaign state at {campaign} (typo?)")
        return
    p = paths(campaign)
    os.makedirs(p["state"], exist_ok=True)
    args = [sys.executable, os.path.abspath(__file__), "--target", campaign,
            "--daemon", "--model", model, "--interval", str(interval), "--timeout", str(timeout)]
    args += ["--defect-every", str(defect_every)]
    if pre_sync:
        args += ["--pre-sync", pre_sync]
    for w in watch_extra or []:
        args += ["--watch", w]
    logf = open(p["log"], "a", encoding="utf-8")
    child = subprocess.Popen(args, stdout=logf, stderr=logf, stdin=subprocess.DEVNULL,
                             start_new_session=True)
    print(f"advisor[{target}]: started pid={child.pid} model={model}")


def stop(campaign, target):
    pid = running(campaign)
    if not pid:
        print(f"advisor[{target}]: not running")
        return
    try:
        os.kill(pid, signal.SIGTERM)
        for _ in range(20):
            if not os.path.isdir(f"/proc/{pid}"):
                break
            time.sleep(0.2)
        else:
            os.kill(pid, signal.SIGKILL)
        print(f"advisor[{target}]: stopped pid={pid}")
    except OSError as exc:
        print(f"advisor[{target}]: stop failed: {exc}")


def targets_from(a, cfg):
    if a.auto:
        rows = cfg.get("targets") or []
        if not rows:
            sys.exit(f"no targets in {a.config}")
        return rows
    return [{"target": a.target, "base": a.base}]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target")
    ap.add_argument("--base", default=os.getcwd())
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--model", default=None)
    ap.add_argument("--interval", type=int, default=None)
    ap.add_argument("--timeout", type=int, default=None)
    ap.add_argument("--pre-sync", default=None)
    ap.add_argument("--watch", action="append", default=[])
    ap.add_argument("--ensure", action="store_true")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--daemon", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--defect-every", type=int, default=1800)
    ap.add_argument("--defect-once", action="store_true")
    a = ap.parse_args()

    cfg = load_config(a.config)
    rows = targets_from(a, cfg)
    for row in rows:
        target = row.get("target")
        base = row.get("base") or a.base
        if not target:
            continue
        model = row.get("model") or a.model or cfg.get("model") or DEFAULT_MODEL
        interval = int(row.get("interval") or a.interval or cfg.get("interval") or DEFAULT_INTERVAL)
        timeout = int(row.get("timeout") or a.timeout or cfg.get("timeout") or DEFAULT_TIMEOUT)
        pre_sync = row.get("pre_sync", a.pre_sync if a.pre_sync is not None else cfg.get("pre_sync"))
        watch = list(row.get("watch") or []) + list(a.watch)
        camp = campaign_dir(target, base)

        if a.stop:
            stop(camp, target)
        elif a.defect_once:
            print(defect_scan(camp, target, model, timeout) or "NONE")
        elif a.once:
            sig, text, rc, took = once(camp, target, model, timeout, pre_sync, watch)
            print(text)
            log(camp, f"once rc={rc} {took:.1f}s chars={len(text)}")
        elif a.daemon:
            daemon(camp, target, model, interval, timeout, pre_sync, watch,
                   defect_every=int(row.get("defect_every") or a.defect_every))
        elif a.ensure:
            start(camp, target, model, interval, timeout, pre_sync, watch,
                  defect_every=int(row.get("defect_every") or a.defect_every))
        else:
            ap.print_help()


if __name__ == "__main__":
    main()
