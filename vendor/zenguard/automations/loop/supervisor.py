#!/usr/bin/env python3
"""supervisor.py - the monitor/corrector tick for the recon matrix.

Runs every few minutes (cron, project-scoped) and never trusts a subagent:

  - ensures the detached runner is alive while work is pending
  - retries a failed cell (bounded, lane-aware): transient reasons (limit,
    timeout, 5xx, provider block) always, any other reason while a lane (own or
    fallback) can actually run it - at most twice per cell. A cell whose lane is
    gone is parked as "lane unavailable" and reopens by itself when a lane returns.
  - terminalises cells of a model that has not been live for N ticks, so
    coverage cannot hang on a dead lane forever (reason is recorded)
  - resets cells stuck in "running" whose runner is gone
  - logs one line per tick with the counts and any action taken

State: state/supervisor.json (per-model dead ticks, per-cell retries)
Log:   00_memory/loop/supervisor.log
"""
import argparse
import fcntl
import shutil
import tarfile
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign, target as _target, base as _base  # noqa: E402
CAMP = campaign()
TARGET = _target(CAMP)
LOOP = os.path.join(CAMP, "01_working", "loop")
MATRIX = os.path.join(CAMP, "state", "recon_matrix.json")
PIDFILE = os.path.join(CAMP, "state", "recon_matrix.pid")
STATE = os.path.join(CAMP, "state", "supervisor.json")
LOG = os.path.join(CAMP, "00_memory", "loop", "supervisor.log")
DEAD_TICKS = 3
MAX_RETRY = 2
TRANSIENT = ("timeout", "rate", "limit", "502", "503", "504", "provider blocked",
             "maintenance", "connection", "econnreset", "overloaded", "go is active",
             "usage limit", "quota")
HARD_STOP = ("forbidden", "not authorized", "unauthorized", "401", "403", "scope violation",
             "prohibited", "destructive testing")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(f"{now()} {line}\n")


def load(path, default):
    try:
        return json.load(open(path))
    except FileNotFoundError:
        return default
    except ValueError:
        raise SystemExit(f"{path} is corrupt; refusing to overwrite it")


def save(path, data):
    """Only the matrix file is shared with the runner; use its lock and tempfile."""
    if os.path.abspath(path) == os.path.abspath(MATRIX):
        sys.path.insert(0, LOOP)
        import recon_matrix as RM
        with RM.locked():
            RM._save(data)
        return
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def runner_alive():
    try:
        pid = int(open(PIDFILE).read())
        os.kill(pid, 0)
        cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
        return "recon_matrix.py" in cmd
    except (OSError, ValueError):
        return False


def live_models():
    """Lanes the rotation may dispatch right now (allowlist + fresh probe + no cooldown)."""
    sys.path.insert(0, LOOP)
    import model_rotation as R
    return set(R.working(R.load()))


def recently_probed(model):
    """True when the last probe is fresh enough to trust a 'not working' verdict.
    A stale probe is unknown, not dead, so the governor's hourly re-probe decides."""
    sys.path.insert(0, LOOP)
    import model_rotation as R
    m = R.load()["models"].get(model) or {}
    try:
        age = time.time() - time.mktime(time.strptime(m.get("last_probe", ""), "%Y-%m-%dT%H:%M:%S%z"))
    except (ValueError, TypeError):
        return False
    return age < 3600


def _probe_once(sup):
    """Launch one probe; the CHILD holds the lock (flock wraps it), so two
    probes never overlap and the parent never deadlocks the child."""
    lock_path = os.path.join(CAMP, "00_memory", "loop", "probe.lock")
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    subprocess.Popen(["flock", "-n", lock_path, sys.executable,
                      os.path.join(LOOP, "model_rotation.py"), "probe",
                      "--workers", "2", "--timeout", "150"],
                     cwd=CAMP, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    return True


def disk_heal(apply):
    """Below 5 GB: archive raw evidence and pause. Above 6 GB: unpause. The
    pause is only written when the disk is really low, so the 5-6 GB band can
    never strand the run."""
    free_gb = shutil.disk_usage(CAMP).free // (1024 ** 3)
    pm = os.path.join(CAMP, "state", "PAUSE_MATRIX")
    if free_gb >= 5:
        _txt = open(pm, errors="replace").read() if os.path.isfile(pm) else ""
        if os.path.isfile(pm) and ("disk below" in _txt or "only" in _txt and "free" in _txt):
            if apply:
                os.unlink(pm)
            return f"disk {free_gb}G free: disk PAUSE_MATRIX cleared"
        return ""
    arch = os.path.join(CAMP, "09_archives", "matrix-raw")
    os.makedirs(arch, exist_ok=True)
    d = load(MATRIX, {})
    saved, n = 0, 0
    for sk in d.get("skills", []):
        rows = list(d.get("matrix", {}).get(sk, {}).values())
        if not rows or any(r.get("status") == "running" for r in rows):
            continue
        for rawdir in __import__("glob").glob(os.path.join(CAMP, "state", "tests", "matrix", "*", sk, "raw")):
            if not os.path.isdir(rawdir) or not os.listdir(rawdir):
                continue
            rel = os.path.relpath(rawdir, CAMP).replace(os.sep, "_")
            tar = os.path.join(arch, rel + f"-{int(time.time())}.tar.gz")
            if apply:
                try:
                    with tarfile.open(tar, "w:gz") as tf:
                        tf.add(rawdir, arcname=os.path.basename(os.path.dirname(rawdir)) + "/raw")
                    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(rawdir) for f in fs)
                    shutil.rmtree(rawdir)
                    saved += size
                    n += 1
                except (OSError, tarfile.TarError):
                    continue
    free_after = shutil.disk_usage(CAMP).free // (1024 ** 3)
    if apply and free_after < 5 and not os.path.isfile(pm):
        with open(pm, "w") as fh:
            fh.write(f"paused {time.strftime('%Y-%m-%dT%H:%M:%S')}: disk below 5 GB. "
                     "Raw evidence archived; removed automatically above 6 GB free.\n")
    return f"disk {free_gb}G free: archived {n} raw dir(s) ({saved // (1024*1024)} MB), {free_after}G after"


def tick(apply):
    if apply:
        _lk = open(os.path.join(CAMP, "state", "supervisor.lock"), "w")
        try:
            fcntl.flock(_lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("another supervisor tick is running; skipping")
            return 0
    sys.path.insert(0, LOOP)
    import recon_matrix as RM
    _lock = RM.locked() if apply else None
    if _lock:
        _lock.__enter__()
    try:
        return _tick_locked(apply)
    finally:
        if _lock:
            _lock.__exit__(None, None, None)


actions_pre = []


def _tick_locked(apply):
    sys.path.insert(0, LOOP)
    import recon_matrix as RM  # shared artifact predicate and lock owner
    if os.path.exists(os.path.join(CAMP, "state", "STALLED.json")):
        print("STALLED verdict present: no automatic action until the operator reviews it")
        return 0
    if any(os.path.exists(os.path.join(CAMP, "state", f)) for f in ("PAUSE_TESTING", "PAUSE_MATRIX")):
        if os.path.exists(os.path.join(CAMP, "state", "PAUSE_MATRIX")):
            disk_heal(apply)  # the disk pause is the one case the supervisor still works on
        print("paused: PAUSE_TESTING/PAUSE_MATRIX present; supervisor idle")
        return 0
    disk_line = disk_heal(apply)
    if disk_line:
        actions_pre.append(disk_line)
    d = load(MATRIX, {})
    sup = load(STATE, {"dead": {}, "retries": {}, "ticks": 0})
    sup["ticks"] = sup.get("ticks", 0) + 1
    skills, models = d.get("skills", []), d.get("models", [])
    live = live_models()
    actions = actions_pre

    # 1. dead-lane accounting and terminalisation
    for m in models:
        if m in live:
            sup["dead"][m] = 0
            sup.get("first_dead", {}).pop(m, None)
            continue
        _pm = load(os.path.join(CAMP, "state", "model_pool.json"), {"models": {}})["models"].get(m, {})
        if float(_pm.get("cooldown_until") or 0) > time.time() or _pm.get("status") == "limited":
            sup["dead"][m] = 0  # cooling down or rate-limited: not dead
            continue
        if not recently_probed(m):
            # stale probe: unknown, not dead. Never terminalise on staleness -
            # that burned 125 cells on 2026-12-18. Ask for a fresh probe instead.
            sup["dead"][m] = 0
            if time.time() - sup.get("last_probe_ask", 0) > 1800:
                sup["last_probe_ask"] = time.time()
                actions.append("pool stale: probing once")
                if apply:
                    _probe_once(sup)
            continue
        sup["dead"][m] = sup["dead"].get(m, 0) + 1
        first = sup.setdefault("first_dead", {}).setdefault(m, time.time())
        _fb = [x for x in (d.get("fallback") or []) if x in live]
        if _fb:
            # a live fallback lane will run this model's cells: never terminalise them
            sup["dead"][m] = 0
            continue
        if sup["dead"][m] >= DEAD_TICKS and (time.time() - first) >= 21600:  # 6 h: quota windows are long
            n = 0
            for s in skills:
                row = d.get("matrix", {}).get(s, {}).get(m, {})
                if row.get("status") == "pending":
                    row["status"] = "failed"
                    row["reason"] = f"lane unavailable: {m} not live for {sup['dead'][m]} supervisor ticks"
                    row["ended"] = now()
                    n += 1
            if n:
                actions.append(f"terminalised {n} cell(s) of dead lane {m}")

    # 1a. a "done" cell whose artifact is missing or older than its start is false done
    import datetime as _dt
    for s2 in skills:
        for m2 in models:
            row = d.get("matrix", {}).get(s2, {}).get(m2, {})
            if row.get("status") != "done":
                continue
            try:
                started = _dt.datetime.fromisoformat(str(row.get("started") or "")).timestamp()
            except ValueError:
                started = 0
            outdir = os.path.join(CAMP, "state", "tests", "matrix",
                                  __import__("re").sub(r"[^A-Za-z0-9._-]+", "_", m2), s2)
            if not RM.fresh_artifact(outdir, row.get("started")):
                row.update({"status": "pending", "superseded": row.get("ended"),
                            "reason": "stale artifact: no report newer than the cell start"})
                actions.append(f"reset stale done {s2} @ {m2}")

    # 1b. reopen cells that were closed only because their lane was unavailable
    for s2 in skills:
        for m2 in models:
            row = d.get("matrix", {}).get(s2, {}).get(m2, {})
            if (row.get("status") == "failed" and str(row.get("reason", "")).startswith("lane unavailable")
                    and RM._run_model(m2, live, d.get("fallback") or []) is not None):
                row["status"] = "pending"
                row["reason"] = "reopened: a lane can run it again"
                actions.append(f"reopen {s2} @ {m2}")

    # 2. retry failures (bounded, lane-aware): transient reasons always; any other
    # reason only while a lane (own or fallback) can actually run it. Auth/scope
    # stops are never retried, and a cell with no lane is parked for 1b to reopen.
    for s in skills:
        for m in models:
            row = d.get("matrix", {}).get(s, {}).get(m, {})
            if row.get("status") != "failed":
                continue
            key = f"{s}|{m}"
            reason = str(row.get("reason") or "")
            low = reason.lower()
            if any(t in low for t in HARD_STOP):
                continue
            run_model = RM._run_model(m, live, d.get("fallback") or [])
            if run_model is None:
                if not reason.startswith("lane unavailable"):
                    row["reason"] = f"lane unavailable: {reason[:140]}"
                    actions.append(f"park {key} (no live lane)")
                continue
            if sup["retries"].get(key, 0) >= MAX_RETRY:
                continue
            sup["retries"][key] = sup["retries"].get(key, 0) + 1
            row["status"] = "pending"
            row["reason"] = f"supervisor retry {sup['retries'][key]}/{MAX_RETRY} on {run_model}: {reason[:120]}"
            actions.append(f"retry {key} ({sup['retries'][key]}/{MAX_RETRY})")

    # 3. stuck running rows with no runner
    if not runner_alive():
        n = 0
        for s in skills:
            for m in models:
                row = d.get("matrix", {}).get(s, {}).get(m, {})
                if row.get("status") == "running" and row.get("owner") in ("tui", "run_skill"):
                    import datetime as _dt
                    try:
                        age = (_dt.datetime.now(_dt.timezone.utc) - _dt.datetime.fromisoformat(str(row.get("started") or ""))).total_seconds()
                    except ValueError:
                        age = 10 ** 9
                    if age > 7200:
                        row.update({"status": "pending", "superseded": row.get("ended"),
                                    "reason": f"{row.get('owner')} row older than 2h; no verifiable live child"})
                        actions.append(f"reset aged {row.get('owner')} row {s2} @ {m2}")
                    continue
                if row.get("status") == "running":
                    row["status"] = "pending"
                    row["reason"] = "runner gone; supervisor reset"
                    n += 1
        if n:
            actions.append(f"reset {n} stuck running cell(s)")

    # 4. keep the runner alive
    pending = sum(1 for s in skills for m in models if d.get("matrix", {}).get(s, {}).get(m, {}).get("status") == "pending")
    mode = (open(os.path.join(CAMP, "state", "recon_matrix.mode")).read().strip()
            if os.path.isfile(os.path.join(CAMP, "state", "recon_matrix.mode")) else "tui")
    if pending and not runner_alive() and (mode == "detached" or os.environ.get("SUPERVISOR_FORCE_RUNNER") == "1"):
        actions.append("runner was down: starting it")
        if apply:
            subprocess.run([sys.executable, os.path.join(LOOP, "recon_matrix.py"), "run"],
                           cwd=CAMP, capture_output=True, timeout=120)

    if apply:
        _before = json.dumps(load(MATRIX, {}), sort_keys=True)
        if json.dumps(d, sort_keys=True) != _before:
            save(MATRIX, d)
        save(STATE, sup)
    done = sum(1 for s in skills for m in models if d.get("matrix", {}).get(s, {}).get(m, {}).get("status") == "done")
    failed = sum(1 for s in skills for m in models if d.get("matrix", {}).get(s, {}).get(m, {}).get("status") == "failed")
    total = len(skills) * len(models)
    line = (f"tick {sup['ticks']}: {done + failed}/{total} terminal (done {done}, failed {failed}), "
            f"live lanes {len(live & set(models))}/{len(models)}, runner {'up' if runner_alive() else 'down'}"
            + ("; " + "; ".join(actions) if actions else "; no action"))
    if apply:
        log(line)
    print(line)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()
    return tick(a.apply)


if __name__ == "__main__":
    sys.exit(main())
