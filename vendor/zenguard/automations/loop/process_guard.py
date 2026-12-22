#!/usr/bin/env python3
"""process_guard.py - reap dangling tool processes before they overload the PC.

Born from real incidents in this campaign: a certutil that hung on the NSS
database lock, an ollama runner that loaded a 14B model, duplicate hub feeder
daemons for the same campaign, and model probe runs that outlived their
timeout. Each rule is narrow and named; nothing the operator actually uses
(shell, opencode service, Brave, Burp) is ever matched.

Usage
  python3 process_guard.py            # dry run, print what would be killed
  python3 process_guard.py --apply    # act (used by cron every 5 minutes)
  python3 process_guard.py --status   # one line per rule with the current count
"""
import argparse
import os
import signal
import sys
import time

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign as _campaign  # noqa: E402
CAMP = _campaign()
LOG = os.path.join(CAMP, "00_memory", "loop", "process-guard.log")
LOCK = "/tmp/aiyzen-process-guard.lock"
MAX_AGE = {"certutil": 120, "opencode_run": 7200,  # seconds
           "ffuf": 14400, "feroxbuster": 14400, "gobuster": 14400, "nuclei": 21600, "dalfox": 7200}
KEEP_ONE = ("hub_feeder", "browse_serve", "caido", "burp")


def read_proc(pid):
    try:
        cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace").split("\x00")
        exe = os.path.realpath(f"/proc/{pid}/exe")
        # comm (field 2) is parenthesised and may contain spaces or ')',
        # e.g. "npm exec @playw...", so split only after the LAST ')'
        rest = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
        start = int(rest[19])  # field 22 starttime: rest[N-3]
        uid = os.stat(f"/proc/{pid}").st_uid
        ppid = int(rest[1])  # field 4 ppid
        return {"pid": pid, "cmd": [c for c in cmd if c], "exe": exe, "start": start,
                "uid": uid, "ppid": ppid}
    except (OSError, IndexError):
        return None


def uptime_seconds():
    try:
        return float(open("/proc/uptime").read().split()[0])
    except OSError:
        return 0.0


def age_seconds(p):
    try:
        hz = os.sysconf("SC_CLK_TCK")
        return max(0.0, uptime_seconds() - p["start"] / hz)
    except (OSError, ValueError):
        return 0.0


def _parent_is_opencode(ppid, depth=4):
    while ppid and ppid != 1 and depth:
        try:
            cmd = open(f"/proc/{ppid}/cmdline", "rb").read().decode("utf-8", "replace")
        except OSError:
            return False
        if "opencode" in cmd:
            return True
        try:
            ppid = int(open(f"/proc/{ppid}/stat").read().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            return False
        depth -= 1
    return False


def _ancestor_caido_help(ppid, depth=6):
    """Walk up: is this process a child of a `caido --help/--version` run?"""
    while ppid and ppid != 1 and depth:
        try:
            cmd = open(f"/proc/{ppid}/cmdline", "rb").read().decode("utf-8", "replace").split("\x00")
        except OSError:
            return False
        if cmd and os.path.basename(cmd[0]) == "caido" and ("--help" in cmd or "--version" in cmd):
            return True
        try:
            ppid = int(open(f"/proc/{ppid}/stat").read().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            return False
        depth -= 1
    return False


def all_procs():
    out = []
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            p = read_proc(int(pid))
            if p:
                out.append(p)
    return out


def self_chain():
    pids, pid = set(), os.getpid()
    while pid and pid not in pids:
        pids.add(pid)
        try:
            pid = int(open(f"/proc/{pid}/stat").read().split(")")[-1].split()[1])
        except (OSError, IndexError):
            break
    return pids


def classify(procs):
    mine = self_chain()
    my_uid = os.getuid()
    actions = []
    groups = {k: [] for k in KEEP_ONE}
    for p in procs:
        if p["pid"] in mine or p["pid"] == 1 or p["uid"] != my_uid:
            continue
        joined = " ".join(p["cmd"])
        base = os.path.basename(p["exe"])
        argv0 = os.path.basename(p["cmd"][0]) if p["cmd"] else base
        rest = p["cmd"][1:]
        # 1. certutil stuck on a locked NSS database
        if base == "certutil" and age_seconds(p) > MAX_AGE["certutil"]:
            actions.append(("certutil-stuck", p, f"age {int(age_seconds(p))}s > {MAX_AGE['certutil']}s"))
            continue
        # 1b. the Caido desktop Electron app left running headless by a
        # `caido --version` (it never exits without a display and forks a
        # whole Chromium tree: zygote, gpu, renderer)
        # the Electron app rewrites its whole argv into ONE string
        # ("/usr/lib/caido/caido --help"), so match on the joined text
        if (argv0.split()[0] == "caido" or joined.startswith("/usr/lib/caido/caido")) and age_seconds(p) > 120 and (
                "--version" in joined or "--help" in joined or
                ("--type=" in joined and _ancestor_caido_help(p["ppid"]))):
            actions.append(("caido-electron-stuck", p, f"age {int(age_seconds(p))}s, headless Electron leftover"))
            continue
        # 2. ollama runner leftover (the model was removed by the operator)
        if "ollama" in joined and ("runner" in joined or "llama" in joined.lower()) and "serve" not in joined:
            actions.append(("ollama-runner", p, "model runner leftover; ollama models were removed"))
            continue
        # 2b. a scanner that outlived its budget is stuck, not working
        if base in MAX_AGE and base != "certutil" and age_seconds(p) > MAX_AGE[base]:
            actions.append((f"{base}-stuck", p, f"age {int(age_seconds(p))}s > {MAX_AGE[base]}s"))
            continue
        # 3. duplicate singletons
        if argv0.startswith("python") and any(x.endswith("hub_feeder.py") for x in rest) and "--daemon" in rest:
            # only the long-lived daemon; a transient --ensure must not look like a duplicate
            groups["hub_feeder"].append(p)
        elif argv0 == "browse" and rest and rest[0] == "serve":
            groups["browse_serve"].append(p)
        elif "mcp" in argv0 or (rest and "mcp" in rest[0]):
            # MCP servers are re-spawned per session and never reaped otherwise
            groups.setdefault("mcp:" + joined, []).append(p)
        elif argv0 == "java" and any("burpsuite.jar" in x for x in rest):
            groups.setdefault("burp", []).append(p)
        elif argv0 == "caido-cli":
            listen = ""
            for i, x in enumerate(rest):
                if x in ("--listen", "-l") and i + 1 < len(rest):
                    listen = rest[i + 1]
                elif x.startswith("--listen="):
                    listen = x.split("=", 1)[1]
            groups.setdefault("caido", []).append(p)
        # 4. a model run that outlived its budget
        elif argv0 == "opencode" and "run" in rest[:3] and age_seconds(p) > MAX_AGE["opencode_run"] \
                and not any(x in joined for x in ("advisor", "matrix ")):
            actions.append(("opencode-run-stuck", p, f"age {int(age_seconds(p))}s > {MAX_AGE['opencode_run']}s"))
        # 4b. a matrix worker whose runner is gone: it was started in its own
        # session, so it survives the runner and keeps sending requests forever
        elif argv0 == "opencode" and "run" in rest[:3] and "matrix " in joined \
                and p["ppid"] == 1 and age_seconds(p) > 600:
            actions.append(("orphan-matrix-worker", p, f"orphaned matrix worker, age {int(age_seconds(p))}s"))
    camp_base = os.path.dirname(os.path.abspath(CAMP))
    caido_port = os.environ.get("CAIDO_PORT", "8081")
    try:
        _hub_pid = int(open(os.path.join(CAMP, "state", "hub_feeder.pid")).read().strip())
    except (OSError, ValueError):
        _hub_pid = 0
    for name, group in groups.items():
        if name == "hub_feeder" and len(group) > 1:
            for x in group:
                if x["pid"] != _hub_pid:
                    actions.append(("duplicate-hub_feeder", x, f"keep the pidfile daemon {_hub_pid}"))
            continue
        if name.startswith("mcp:"):
            # a child of a live opencode service belongs to a live session
            live_parent = any(_parent_is_opencode(x["ppid"]) for x in group)
            if live_parent or len(group) <= 2:
                continue
            group.sort(key=lambda x: x["start"], reverse=True)
            for x in group[2:]:
                actions.append(("duplicate-mcp", x, "keep the 2 newest of identical argv"))
            continue
        if name == "caido":
            # keep the process that listens on the canonical port, never the newest
            canonical = sorted([x for x in group if f":{caido_port}" in " ".join(x["cmd"])],
                               key=lambda x: x["start"])
            keep = canonical[0] if canonical else max(group, key=lambda x: x["start"], default=None)
            if keep is None:
                continue
            for x in group:
                if x["pid"] != keep["pid"]:
                    actions.append((f"duplicate-{name}", x, f"keep pid {keep['pid']} on {caido_port}"))
            continue
        if len(group) > 1:
            def rank(p):
                joined = " ".join(p["cmd"])
                correct = f"--base {camp_base}" in joined
                return (1 if correct else 0, p["start"])
            group.sort(key=rank, reverse=True)  # correct base first, then newest
            for p in group[1:]:
                actions.append((f"duplicate-{name}", p, f"{len(group)} running, keeping newest pid {group[0]['pid']}"))
    return actions


def log(line):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(time.strftime("%Y-%m-%dT%H:%M:%S ") + line + "\n")
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="actually kill (default is a dry run)")
    ap.add_argument("--status", action="store_true", help="print one line per rule and exit")
    a = ap.parse_args()

    procs = all_procs()
    actions = classify(procs)

    if a.status:
        print(f"processes={len(procs)} planned_kills={len(actions)}")
        for rule, p, why in actions:
            print(f"  {rule:22s} pid={p['pid']:<7d} {why}")
        return 0

    if a.apply:
        try:
            lock = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(lock, str(os.getpid()).encode())
        except FileExistsError:
            try:
                holder = int(open(LOCK).read().strip() or 0)
                os.kill(holder, 0)
                print("another guard run holds the lock")
                return 0
            except (OSError, ValueError):
                os.unlink(LOCK)  # stale lock from a killed run
                lock = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(lock, str(os.getpid()).encode())
    try:
        for rule, p, why in actions:
            line = f"{rule:22s} pid={p['pid']:<7d} {why} :: {' '.join(p['cmd'])[:160]}"
            if not a.apply:
                print("DRY", line)
                continue
            try:
                if rule == "orphan-matrix-worker":
                    os.killpg(p["pid"], signal.SIGTERM)  # the worker leads its own session
                else:
                    os.kill(p["pid"], signal.SIGTERM)
                time.sleep(1)
                if os.path.exists(f"/proc/{p['pid']}"):
                    if rule == "orphan-matrix-worker":
                        os.killpg(p["pid"], signal.SIGKILL)
                    else:
                        os.kill(p["pid"], signal.SIGKILL)
                log("KILLED " + line)
                print("KILLED", line)
            except ProcessLookupError:
                log("GONE   " + line)
            except PermissionError as exc:
                log(f"DENIED {line} :: {exc}")
        if not actions:
            log("nothing to reap")
            print("process guard: nothing to reap")
    finally:
        if a.apply:
            try:
                os.unlink(LOCK)
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
