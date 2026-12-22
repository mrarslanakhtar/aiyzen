#!/usr/bin/env python3
"""feed_daemon.py - auto-feed the hub after subagent landings, deduplicated.

Why: while the main agent is busy with 5 landing subagents, results can stay
only in chat. This daemon watches the recon output on disk, and when it has
settled (debounce) and enough time passed since the last feed (min interval),
it runs skill_sync -> aiyzen-hub feed -> lead_categorizer -> hub_store.

Guarantees
  - dedup: state/feed_state.json keeps a sha256 per watched file; unchanged
    files never trigger a feed, and a successful feed records the exact
    signature it consumed, so the same data is never fed twice.
  - no overclocking: one instance (pidfile + flock), a debounce window, and a
    minimum interval between feeds; a feed in progress absorbs new changes into
    the next cycle instead of stacking.
  - no loss: every landing writes to disk first (disk-first contract), and the
    next cycle picks up whatever changed while the last feed was running.

Usage
  python3 feed_daemon.py --daemon     # start in background (pidfile)
  python3 feed_daemon.py --once       # one cycle, feed if dirty, exit
  python3 feed_daemon.py --stop       # stop the daemon
  python3 feed_daemon.py --status     # state + last feed summary
"""
import argparse
import fcntl
import hashlib
import json
import os
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign, target as _target  # noqa: E402
CAMP = campaign()
TARGET = _target(CAMP)
BASE = os.environ.get("AIYZEN_BASE", "$HOME/work")
AIYZEN = os.path.join(HOME, ".aiyzen")
STATE = os.path.join(CAMP, "00_memory", "loop", "feed_state.json")  # outside state/: loop_monitor must not see it
PIDFILE = os.path.join(CAMP, "state", "feed_daemon.pid")
LOCK = os.path.join(CAMP, "state", "feed_daemon.lock")
LOG = os.path.join(CAMP, "00_memory", "loop", "feed-daemon.log")

WATCH_DIRS = ["state/tests", "state/specs", "state/historical", "state/subq", "state/apps",
              "urls", "recon", "osint", "identity", "findings", "audit",
              "10_reports", "06_outputs", "mine", "deob", "disclosure", "evidence"]
WATCH_FILES = ["state/findings.jsonl", "state/estate.json", "state/escalations.jsonl",
               "state/chains.jsonl", "state/lead_status.jsonl"]
WATCH_EXT = (".md", ".json", ".jsonl", ".tsv", ".txt")
IGNORE = ("/raw/", ".tmp", ".lock", ".pid", "/matrix/runner.log",
          "/subq/snapshot", "/subq/surveys")
DEBOUNCE = int(os.environ.get("FEED_DEBOUNCE", "45"))
MAX_WAIT = int(os.environ.get("FEED_MAX_WAIT", "600"))  # continuous writes must not starve the feed
MIN_INTERVAL = int(os.environ.get("FEED_MIN_INTERVAL", "180"))
POLL = int(os.environ.get("FEED_POLL", "10"))


def log(line):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(time.strftime("%Y-%m-%dT%H:%M:%S ") + line + "\n")
    except OSError:
        pass


def load_state():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {"files": {}, "last_feed": 0, "last_feed_sig": None, "feeds": 0}


def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(st, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, STATE)


def sha(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def watched_files():
    out = []
    for rel in WATCH_DIRS:
        root = os.path.join(CAMP, rel)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))]
            for fn in filenames:
                fp = os.path.join(dirpath, fn)
                if not fn.endswith(WATCH_EXT) or any(x in fp for x in IGNORE) or os.path.islink(fp):
                    continue
                out.append(fp)
    for rel in WATCH_FILES:
        fp = os.path.join(CAMP, rel)
        if os.path.isfile(fp) and not os.path.islink(fp):
            out.append(fp)
    return out


def scan(st):
    """Return (dirty, signature, changed)."""
    h = hashlib.sha256()
    changed = []
    files = st.setdefault("files", {})
    seen = set()
    for fp in sorted(watched_files()):
        rel = os.path.relpath(fp, CAMP)
        seen.add(rel)
        try:
            mt = int(os.path.getmtime(fp))
            sz = os.path.getsize(fp)
        except OSError:
            continue
        key = f"{mt}:{sz}"
        old = files.get(rel)
        if not old or old.get("key") != key:
            digest = sha(fp)
            files[rel] = {"key": key, "sha256": digest}
            changed.append(rel)
        h.update(f"{rel}:{files[rel].get('sha256')}\n".encode())
    for rel in list(files):
        if rel not in seen:
            del files[rel]
            changed.append(rel + " (gone)")
    return bool(changed), h.hexdigest(), changed


def feed(st):
    steps = [
        ("skill_sync", ["python3", os.path.join(AIYZEN, "scripts", "skill_sync.py"), "--target", TARGET]),
        ("hub_feed", [os.path.join(HOME, ".local/bin/aiyzen-hub"), "feed", TARGET]),
        ("lead_categorizer", ["python3", os.path.join(AIYZEN, "scripts", "lead_categorizer.py"), "--target", TARGET, "--base", BASE]),
        ("hub_store", ["python3", os.path.join(AIYZEN, "scripts", "hub_store.py"), "--target", TARGET, "--base", BASE]),
    ]
    results = {}
    for name, cmd in steps:
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=CAMP, capture_output=True, text=True, timeout=1200)
            rc = r.returncode
            if name == "hub_feed" and "skip concurrent feed" in ((r.stdout or "") + (r.stderr or "")):
                rc = 75  # EX_TEMPFAIL: the lock was held, retry later
            results[name] = {"rc": rc, "s": round(time.time() - t0, 1),
                             "tail": " ".join(((r.stdout or "") + " " + (r.stderr or "")).split())[-200:]}
        except (OSError, subprocess.TimeoutExpired) as exc:
            results[name] = {"rc": -1, "s": round(time.time() - t0, 1), "tail": str(exc)[:200]}
        log(f"{name} rc={results[name]['rc']} {results[name]['s']}s {results[name]['tail'][:400]}")
    st["feeds"] = st.get("feeds", 0) + 1
    st["last_feed"] = time.time()
    st["last_results"] = results
    return results


def run_feed(st, sig, changed):
    """Feed one settled signature. The caller already scanned, so scanning again
    here would see zero changes and silently skip the feed."""
    log(f"feed start: {len(changed)} changed file(s), sig {sig[:12]}")
    results = feed(st)
    ok = all(v.get("rc") == 0 for v in results.values())
    if ok:
        st["last_feed_sig"] = sig
        st.pop("pending_sig", None)
        st["last_receipt"] = {"sig": sig, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "results": {k: v["rc"] for k, v in results.items()}}
    else:
        # keep the pending signature so the next cycle retries the failed batch
        st["pending_sig"] = sig
    save_state(st)
    log("feed done: " + json.dumps({k: v["rc"] for k, v in results.items()}) + (" RETRY_NEXT" if not ok else ""))
    return ok


def cycle(st, force=False):
    dirty, sig, changed = scan(st)
    if not changed and not force:
        save_state(st)
        return False
    if not force and st.get("last_feed_sig") == sig:
        save_state(st)
        return False
    wait = MIN_INTERVAL - (time.time() - st.get("last_feed", 0))
    if not force and wait > 0:
        save_state(st)
        return False
    return run_feed(st, sig, changed)


def daemon_loop():
    lock = open(LOCK, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another feed daemon holds the lock", file=sys.stderr)
        return 1
    with open(PIDFILE, "w") as fh:
        fh.write(str(os.getpid()))
    stop = {"flag": False}

    def bye(*_):
        stop["flag"] = True

    signal.signal(signal.SIGTERM, bye)
    signal.signal(signal.SIGINT, bye)
    st = load_state()
    last_change = time.time()
    src = os.path.abspath(__file__)
    code_mtime = os.path.getmtime(src)
    log(f"daemon start pid={os.getpid()} debounce={DEBOUNCE}s min_interval={MIN_INTERVAL}s")
    known = None
    try:
        while not stop["flag"]:
            _ff = os.path.join(CAMP, "state", "FINAL_FEED")
            if os.path.exists(_ff):
                if time.time() - os.path.getmtime(_ff) > 7200:
                    log("stale FINAL_FEED (2h): removed, daemon continues")
                    try:
                        os.unlink(_ff)
                    except OSError:
                        pass
                else:
                    log("FINAL_FEED marker present: daemon yields to the finalize feed")
                    break
            if os.path.getmtime(src) != code_mtime:
                log("daemon code changed on disk, re-exec")
                save_state(st)
                os.execv(sys.executable, [sys.executable, src, "--daemon-inner"])
            dirty, sig, changed = scan(st)
            if changed:
                last_change = time.time()
                st["pending_sig"] = sig
                save_state(st)
            elif st.get("pending_sig") and st["pending_sig"] != st.get("last_feed_sig"):
                # a restart between detection and feed must not lose the landing
                dirty, sig = True, st["pending_sig"]
            settled = (time.time() - last_change) >= DEBOUNCE
            overdue = (time.time() - st.get("last_feed", 0)) >= MAX_WAIT
            if dirty and known != sig and (settled or overdue):
                if (time.time() - st.get("last_feed", 0)) >= MIN_INTERVAL:
                    if run_feed(st, sig, changed):
                        known = sig
                    else:
                        known = None  # force a retry even when nothing new changed
            time.sleep(POLL)
    finally:
        try:
            os.unlink(PIDFILE)
        except OSError:
            pass
        log("daemon stop")
    return 0


def running():
    """The pid is only ours if it is alive AND is the feed daemon (a stale
    pidfile after a restart rebooted into an unrelated process of the same pid)."""
    try:
        pid = int(open(PIDFILE).read())
        os.kill(pid, 0)
        cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
        if "feed_daemon.py" not in cmd:
            os.unlink(PIDFILE)
            return None
        return pid
    except (OSError, ValueError):
        return None


def main():
    if "--daemon-inner" in sys.argv:
        return daemon_loop()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--daemon", action="store_true")
    g.add_argument("--once", action="store_true")
    g.add_argument("--stop", action="store_true")
    g.add_argument("--status", action="store_true")
    a = ap.parse_args()
    if a.stop:
        pid = running()
        if pid:
            os.kill(pid, signal.SIGTERM)
            for _ in range(120):
                try:
                    os.kill(pid, 0)
                except OSError:
                    break
                time.sleep(1)
            try:
                os.kill(pid, 0)
                print(f"feed daemon pid={pid} still running (a feed step can take up to 1200 s); pidfile kept")
                return 0
            except OSError:
                pass
            try:
                os.unlink(PIDFILE)
            except OSError:
                pass
            print(f"stopped feed daemon pid={pid}")
        else:
            print("feed daemon not running")
        return 0
    if a.status:
        st = load_state()
        print(json.dumps({"running_pid": running(), "feeds": st.get("feeds", 0),
                          "last_feed": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(st.get("last_feed", 0))) if st.get("last_feed") else None,
                          "watched_files": len(st.get("files", {})),
                          "last_results": st.get("last_results")}, indent=2))
        return 0
    if a.once:
        st = load_state()
        did = cycle(st, force=True)
        print("fed" if did else "nothing to feed")
        return 0
    if a.daemon:
        if running():
            print(f"feed daemon already running pid={running()}")
            return 0
        fh = open(LOG, "a")
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--daemon-inner"],
                             stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True, cwd=CAMP)
        print(f"feed daemon started pid={p.pid} log={LOG}")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
