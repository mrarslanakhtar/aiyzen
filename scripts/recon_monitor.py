#!/usr/bin/env python3
"""recon_monitor.py - install the periodic operator-intimation monitor for a campaign.

Creates (or updates) exactly ONE OpenCode session automation per campaign that, every
N minutes, asks the campaign session to run the read-only progress script, print the
MONITOR TICK block verbatim and add one interpretation line, with monitor+intervene
rules and the fixed presentation guide.

    python3 recon_monitor.py --campaign ~/kraken --session ses_...     # install/update (30m)
    python3 recon_monitor.py --campaign ~/kraken --every 15m
    python3 recon_monitor.py --campaign ~/kraken --status
    python3 recon_monitor.py --campaign ~/kraken --off
    python3 recon_monitor.py --campaign ~/kraken --dry-run

The OpenCode DB schema is touched only through the adapter below (SCHEMA); a contract
check fails loudly if the columns change. The progress script, the prompt and the
presentation format are schema-independent.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time

HOME = os.path.expanduser("~")
DB_DEFAULT = os.environ.get("OPENCODE_DB") or os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
AIYZEN_HOME = os.environ.get("AIYZEN_HOME") or os.path.dirname(SCRIPTS)
PROGRESS = os.path.join(AIYZEN_HOME, "scripts", "matrix_progress.py")
TZ_DEFAULT = "Asia/Karachi"

# ---- schema contract: the only place that knows OpenCode's DB layout ----
AUTOMATION_COLS = ("id", "project_id", "session_id", "directory", "name", "trigger", "tz",
                   "action", "status", "next_due_at", "time_created", "time_updated")
SESSION_COLS = ("id", "project_id", "directory", "time_updated")


class SchemaDrift(RuntimeError):
    pass


def connect(db):
    con = sqlite3.connect(f"file:{db}?mode=rw", uri=True, timeout=15)
    con.execute("PRAGMA busy_timeout=15000")
    return con


def check_schema(con):
    for table, required in (("automation", AUTOMATION_COLS), ("session_v2", SESSION_COLS)):
        have = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
        if not have:
            raise SchemaDrift(f"table {table} missing in the OpenCode DB")
        missing = [c for c in required if c not in have]
        if missing:
            raise SchemaDrift(f"{table} is missing {missing}: OpenCode changed its schema; "
                              f"update recon_monitor.py's adapter")


def resolve_session(con, directory, session=""):
    if session:
        row = con.execute("SELECT id, project_id, directory FROM session_v2 WHERE id=?", (session,)).fetchone()
        if not row:
            raise SystemExit(f"session not found: {session}")
        return row
    row = con.execute("SELECT id, project_id, directory FROM session_v2 "
                      "WHERE directory=? ORDER BY time_updated DESC LIMIT 1",
                      (os.path.abspath(directory),)).fetchone()
    if not row:
        raise SystemExit(f"no session for {directory}: open one, or pass --session")
    return row


def automation_id(name, session_id):
    return "aut_mon_" + hashlib.sha1(f"{name}|{session_id}".encode()).hexdigest()[:20]


def find(con, name, session_id):
    return con.execute("SELECT id, status, trigger, next_due_at, run_count, last_outcome "
                       "FROM automation WHERE name=? AND session_id=?",
                       (name, session_id)).fetchone()


def upsert(con, name, session_id, project_id, directory, trigger, tz, prompt, status="active"):
    action = json.dumps({"type": "prompt", "prompt": prompt, "to": {"session": session_id}})
    trig = json.dumps(trigger)
    now = int(time.time() * 1000)
    row = find(con, name, session_id)
    if row:
        con.execute("UPDATE automation SET trigger=?, tz=?, action=?, status=?, next_due_at=?, "
                    "time_updated=? WHERE id=?",
                    (trig, tz, action, status, now + every_ms(trigger), now, row[0]))
        return row[0], "updated"
    aid = automation_id(name, session_id)
    con.execute("INSERT INTO automation (id, project_id, session_id, directory, name, trigger, tz, "
                "action, status, next_due_at, time_created, time_updated) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (aid, project_id, session_id, directory, name, trig, tz, action, status,
                 now + every_ms(trigger), now, now))
    return aid, "created"


def set_status(con, name, session_id, status):
    row = find(con, name, session_id)
    if not row:
        return None
    con.execute("UPDATE automation SET status=?, time_updated=? WHERE id=?",
                (status, int(time.time() * 1000), row[0]))
    return row[0]


# ---- trigger helpers ----
def every_minutes(text):
    t = str(text or "").strip().lower()
    if not t:
        return 30
    if t.endswith("m"):
        t = t[:-1] + " minutes"
    if t.endswith("h"):
        t = t[:-1] + " hours"
    num = "".join(ch for ch in t.split()[0] if ch.isdigit()) or "30"
    n = int(num)
    return n * 60 if "hour" in t else n


def every_ms(trigger):
    mins = every_minutes(str((trigger or {}).get("every", "30 minutes")).replace(" minutes", "m"))
    return mins * 60 * 1000


# ---- prompt: presentation guide is part of the product ----
PROMPT = """MATRIX PROGRESS REMINDER ({every} min).
Run exactly: python3 {progress} --campaign {campaign}
Present its output as RENDERED Markdown, never inside a code fence: keep the "MONITOR TICK" heading, section 1 as plain bold text, and the comparison table as a real Markdown table (header row, |---:| alignment row, one row per metric) so the operator's UI renders it. No edits, no extra sections.
Then one line of interpretation vs the previous reminder: MATRIX done delta, STATE CHANGED fields, VAULT delta.
MONITOR + INTERVENE: compare with {checkpoint} in {state}. If the VERDICT is STALLED, or kuzu=0M, or the runner is absent while pending cells remain, or MATRIX done has not increased since the last two reminders while the runner claims alive: investigate immediately (check {state}/recon_matrix.pid, the runner processes, hub_feeder log tail, matrix lock mtimes), fix what is safely fixable (relaunch the bounded run aiyzen recon run --campaign {campaign} --minutes 1440, remove a stale lock only if no process holds it, restart hub_feeder), and report what you did. Otherwise just report.
KEEP-ALIVE: if the runner is absent and pending cells remain, relaunch immediately: aiyzen recon run --campaign {campaign} --minutes 1440 (skip when PAUSE_TESTING or PAUSE_MATRIX exists), then report the relaunch pid.
Do not edit escalation_ladder or findings in this reminder; it is a monitor.
PRESENTATION GUIDE (fixed, do not restyle):
MONITOR TICK (HH:MM):
1. MATRIX: <done+failed>/<total> terminal (<done> done, <failed> failed-with-reason), <running> running, <workers> workers (<cap>). Lanes <working>/<total> primary working, <fresh> fresh probes. Sirf <pending> cells baqi.
2. COMPARISON TABLE (checkpoint <sha16>, <cp time> -> now <HH:MM>):
   | Metric | Before | Now | Delta |
   | ... | ... | ... | ... |
Removed: <n> (nothing lost | vault files decreased - investigate)
<verdict: stall / attention / complete>"""


def state_dir(campaign):
    cands = [os.path.join(campaign, s) for s in ("state", "01_recon/state", "07_state")]
    cands = [d for d in cands if os.path.isdir(d)]
    for marker in ("recon_matrix.json", "model_pool.json"):
        have = [d for d in cands if os.path.isfile(os.path.join(d, marker))]
        if have:
            return max(have, key=lambda d: os.path.getmtime(os.path.join(d, marker)))
    return os.path.join(campaign, "state")


def build_prompt(campaign, every, checkpoint):
    return PROMPT.format(every=every_minutes(every), progress=PROGRESS, campaign=campaign,
                         checkpoint=checkpoint, state=state_dir(campaign))


def monitor_name(target, every):
    return f"{target}-matrix-progress-{every_minutes(every)}m"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=os.environ.get("AIYZEN_CAMPAIGN") or os.getcwd())
    ap.add_argument("--session", default="", help="session id (default: latest session for the campaign dir)")
    ap.add_argument("--every", default="30m", help="cadence, e.g. 30m, 15m, 2h")
    ap.add_argument("--tz", default=TZ_DEFAULT)
    ap.add_argument("--off", action="store_true", help="pause the monitor")
    ap.add_argument("--on", action="store_true", help="resume the monitor")
    ap.add_argument("--status", action="store_true", help="print the monitor row")
    ap.add_argument("--dry-run", action="store_true", help="print what would change, write nothing")
    ap.add_argument("--db", default=DB_DEFAULT)
    a = ap.parse_args()
    C = os.path.abspath(os.path.expanduser(a.campaign))
    T = os.path.basename(C)
    name = monitor_name(T, a.every)
    checkpoint = f"CHECKPOINT*.json (newest in {state_dir(C)})"
    if not os.path.isfile(a.db):
        raise SystemExit(f"OpenCode DB not found: {a.db}")
    con = connect(a.db)
    try:
        check_schema(con)
        sid, pid, directory = resolve_session(con, C, a.session)
        if a.status:
            row = find(con, name, sid)
            print(f"{name}  session={sid}  " + (f"status={row[1]} next_due_at={row[3]} runs={row[4]}" if row else "not installed"))
            return 0
        if a.off or a.on:
            rid = set_status(con, name, sid, "paused" if a.off else "active")
            if not a.dry_run:
                con.commit()
            print(f"{name}: {'paused' if a.off else 'active'} ({rid or 'not installed'})" +
                  (" [dry-run]" if a.dry_run else ""))
            return 0
        prompt = build_prompt(C, a.every, checkpoint)
        trigger = {"type": "every", "every": f"{every_minutes(a.every)} minutes"}
        if a.dry_run:
            print(f"[dry-run] {name} on {sid} ({directory}) every {trigger['every']}:")
            print(prompt)
            return 0
        rid, verb = upsert(con, name, sid, pid, directory, trigger, a.tz, prompt)
        con.commit()
        print(f"{verb}: {name} ({rid}) on session {sid} every {trigger['every']} tz={a.tz}")
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())
