"""recon_monitor.py: one idempotent monitor automation per campaign, fixed format."""
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "recon_monitor.py"


def make_db(tmp_path):
    db = tmp_path / "opencode.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE automation (id TEXT PRIMARY KEY, project_id TEXT NOT NULL, "
                "session_id TEXT, directory TEXT NOT NULL, name TEXT NOT NULL, trigger TEXT NOT NULL, "
                "tz TEXT NOT NULL, action TEXT NOT NULL, status TEXT DEFAULT 'active', "
                "next_due_at INTEGER, expires_at INTEGER, run_count INTEGER NOT NULL DEFAULT 0, "
                "failures INTEGER NOT NULL DEFAULT 0, last_run_at INTEGER, last_message_id TEXT, "
                "last_outcome TEXT, last_output TEXT, retry_at INTEGER, state TEXT, event_position TEXT, "
                "time_created INTEGER NOT NULL, time_updated INTEGER NOT NULL, timeout TEXT)")
    con.execute("CREATE TABLE session_v2 (id TEXT PRIMARY KEY, project_id TEXT NOT NULL, directory TEXT NOT NULL, "
                "time_created INTEGER NOT NULL, time_updated INTEGER NOT NULL)")
    con.execute("INSERT INTO session_v2 VALUES ('ses_test1', 'proj1', '/tmp/camp', 1, 2)")
    con.commit()
    con.close()
    return db


def run(db, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--db", str(db), *args],
                          capture_output=True, text=True, timeout=60)


def rows(db):
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    out = con.execute("SELECT * FROM automation").fetchall()
    con.close()
    return out


def test_idempotent_install(tmp_path):
    db = make_db(tmp_path)
    r = run(db, "--campaign", "/tmp/camp", "--session", "ses_test1")
    assert r.returncode == 0, r.stderr
    assert "created: camp-matrix-progress-30m" in r.stdout
    r = run(db, "--campaign", "/tmp/camp", "--session", "ses_test1")
    assert "updated: camp-matrix-progress-30m" in r.stdout
    rs = rows(db)
    assert len(rs) == 1, "a second install must update, never duplicate"
    row = rs[0]
    assert row["session_id"] == "ses_test1"
    assert row["directory"] == "/tmp/camp"
    assert '"every": "30 minutes"' in row["trigger"]
    action = row["action"]
    for needle in ("MONITOR TICK (HH:MM)", "| Metric | Before | Now | Delta |",
                   "matrix_progress.py --campaign /tmp/camp", "MONITOR + INTERVENE",
                   "never inside a code fence", "Do not edit escalation_ladder or findings"):
        assert needle in action, needle


def test_off_on_status(tmp_path):
    db = make_db(tmp_path)
    run(db, "--campaign", "/tmp/camp", "--session", "ses_test1")
    r = run(db, "--campaign", "/tmp/camp", "--session", "ses_test1", "--off")
    assert "paused" in r.stdout
    assert rows(db)[0]["status"] == "paused"
    r = run(db, "--campaign", "/tmp/camp", "--session", "ses_test1", "--status")
    assert "status=paused" in r.stdout
    run(db, "--campaign", "/tmp/camp", "--session", "ses_test1", "--on")
    assert rows(db)[0]["status"] == "active"


def test_dry_run_writes_nothing(tmp_path):
    db = make_db(tmp_path)
    r = run(db, "--campaign", "/tmp/camp", "--session", "ses_test1", "--dry-run")
    assert r.returncode == 0
    assert "[dry-run]" in r.stdout and "MONITOR TICK" in r.stdout
    assert rows(db) == []


def test_schema_drift_fails_loudly(tmp_path):
    db = tmp_path / "opencode.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE automation (id TEXT PRIMARY KEY)")
    con.execute("CREATE TABLE session_v2 (id TEXT PRIMARY KEY)")
    con.commit()
    con.close()
    r = run(db, "--campaign", "/tmp/camp", "--session", "ses_test1")
    assert r.returncode != 0
    assert "OpenCode changed its schema" in (r.stdout + r.stderr)
