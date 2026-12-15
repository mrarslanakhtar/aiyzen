#!/usr/bin/env python3
"""hub_feeder.py - background DB feeder for the per-project brain.

The AIYZEN loop keeps writing state; this daemon watches the state files and
rebuilds the vault Brain DB (Kuzu + DuckDB + SQLite) when they change, debounced.
Handoffs only call `--ensure` (fast) or `--once`; they never block on a full build.

    python3 hub_feeder.py --target acme --ensure     # start if not running (fast)
    python3 hub_feeder.py --target acme --once       # build now if dirty, then exit
    python3 hub_feeder.py --target acme --stop       # stop the daemon
    python3 hub_feeder.py --auto                       # ensure/once for every campaign

Watch set: leads.jsonl, lead_categories.jsonl, lead_directions.jsonl,
findings.jsonl, thinking.jsonl, asset_graph.json, recon/gaps.tsv, vault Findings/.
"""
import argparse
import fcntl
import hashlib
import os
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))


def paths(campaign):
    st = os.path.join(campaign, "state")
    return {
        "state": st,
        "watched": [os.path.join(st, f) for f in (
            "leads.jsonl", "lead_categories.jsonl", "lead_directions.jsonl",
            "findings.jsonl", "thinking.jsonl", "asset_graph.json")],
        "gaps": os.path.join(campaign, "recon", "gaps.tsv"),
        "pid": os.path.join(st, "hub_feeder.pid"),
        "log": os.path.join(st, "hub_feeder.log"),
    }


def find_vault(campaign, target):
    real = os.path.realpath(campaign)
    proj = os.path.dirname(real)
    for v in (os.path.join(proj, "03_vaults", target + "_obsidian_vault"),
              os.path.join(real, target + "_obsidian_vault")):
        if os.path.isdir(v):
            return v
    return os.path.join(real, "vault")


def signature(campaign, target):
    p = paths(campaign)
    h = hashlib.sha1()
    files = list(p["watched"]) + [p["gaps"]]
    fdir = os.path.join(find_vault(campaign, target), "Targets", target, "Findings")
    if os.path.isdir(fdir):
        files += [os.path.join(fdir, x) for x in sorted(os.listdir(fdir)) if x.endswith(".md")]
    for f in files:
        try:
            s = os.stat(f)
            h.update(f"{f}:{s.st_size}:{int(s.st_mtime)}".encode())
        except OSError:
            pass
    return h.hexdigest()


def log(campaign, msg):
    p = paths(campaign)
    os.makedirs(p["state"], exist_ok=True)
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
    if pid and os.path.isdir(f"/proc/{pid}"):
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
        except OSError:
            return None
        # cmdline is NUL-separated args "--target <name> --base <base>"; it
        # never contains the campaign path, so the old check failed and
        # --ensure spawned a doomed daemon on every idle cycle
        parts = [x for x in cmd.split("\x00") if x]
        tgt = os.path.basename(os.path.normpath(campaign))
        if any("hub_feeder.py" in x for x in parts) and "--daemon" in parts:
            if "--target" in parts:
                i = parts.index("--target")
                if i + 1 < len(parts) and parts[i + 1] == tgt:
                    return pid
    return None


def build_once(campaign, target, base):
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(S, "hub_store.py"), "--target", target, "--base", base],
                       capture_output=True, text=True)
    out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip().splitlines()
    tail = out[-1] if out else ""
    log(campaign, f"build rc={r.returncode} {round(time.time()-t0,1)}s :: {tail}")
    if tail:
        print(tail)
    return r.returncode


def ensure(campaign, target, base, interval, debounce):
    pid = running(campaign)
    if pid:
        print(f"hub_feeder[{target}]: already running pid={pid}")
        return 0
    os.makedirs(paths(campaign)["state"], exist_ok=True)
    logf = open(paths(campaign)["log"], "a")
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    child = subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--target", target, "--base", base,
         "--daemon", "--interval", str(interval), "--debounce", str(debounce)],
        stdout=logf, stderr=logf, stdin=subprocess.DEVNULL, env=env,
        start_new_session=True, close_fds=True)
    print(f"hub_feeder[{target}]: started pid={child.pid}")
    return 0


def stop(campaign, target):
    pid = running(campaign)
    if not pid:
        print(f"hub_feeder[{target}]: not running")
        return 0
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"hub_feeder[{target}]: stopped pid={pid}")
    except ProcessLookupError:
        print(f"hub_feeder[{target}]: already gone")
    return 0


def daemon_loop(campaign, target, base, interval, debounce):
    st = paths(campaign)["state"]
    pidf = paths(campaign)["pid"]
    lock = open(pidf, "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("already running"); return 0
    lock.seek(0); lock.truncate(); lock.write(str(os.getpid())); lock.flush()
    log(campaign, f"daemon start pid={os.getpid()} interval={interval} debounce={debounce}")
    last = signature(campaign, target)
    last_build = 0.0
    if os.path.isfile(os.path.join(campaign, "state", "leads.jsonl")):
        build_once(campaign, target, base)  # initial build
        last_build = time.time()
    dirty_at = None
    try:
        while True:
            time.sleep(interval)
            sig = signature(campaign, target)
            if sig != last:
                last = sig
                dirty_at = time.time()
            if dirty_at and time.time() - dirty_at >= debounce:
                # require a stable signature (no mid-write churn)
                if signature(campaign, target) == last:
                    # big campaigns (kraken ~195k leads) take ~5s CPU per
                    # rebuild; active sessions rewrite watched files every
                    # few seconds, so cap background rebuilds at 1/min
                    try:
                        big = os.path.getsize(os.path.join(st, "leads.jsonl")) > 10 * 1024 * 1024
                    except OSError:
                        big = False
                    if big and time.time() - last_build < 60:
                        continue
                    build_once(campaign, target, base)
                    last_build = time.time()
                    dirty_at = None
                else:
                    dirty_at = time.time()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        log(campaign, "daemon stop")
        try:
            fcntl.flock(lock, fcntl.LOCK_UN)
        except Exception:
            pass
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
    ap.add_argument("--interval", type=int, default=5)
    ap.add_argument("--debounce", type=int, default=8)
    a = ap.parse_args()
    if a.auto:
        base = os.path.expanduser(a.base)
        rc = 0
        if os.path.isdir(base):
            for name in sorted(os.listdir(base)):
                d = os.path.join(base, name)
                if os.path.isdir(d) and os.path.isfile(os.path.join(d, "state", "leads.jsonl")):
                    if a.stop:
                        rc |= stop(d, name)
                    elif a.once:
                        rc |= build_once(d, name, base)
                    else:
                        rc |= ensure(d, name, base, a.interval, a.debounce)
        return rc
    if not a.target:
        ap.error("--target required unless --auto")
    campaign = os.path.join(os.path.expanduser(a.base), a.target)
    if not os.path.isdir(campaign):
        print(f"no campaign: {campaign}"); return 2
    if a.stop:
        return stop(campaign, a.target)
    if a.daemon:
        return daemon_loop(campaign, a.target, a.base, a.interval, a.debounce)
    if a.once:
        if not os.path.isfile(os.path.join(campaign, "state", "leads.jsonl")):
            print("no leads.jsonl"); return 2
        return build_once(campaign, a.target, a.base)
    return ensure(campaign, a.target, a.base, a.interval, a.debounce)


if __name__ == "__main__":
    sys.exit(main())
