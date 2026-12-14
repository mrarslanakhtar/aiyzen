"""Report lifecycle: gates must pass before ready, and every move updates the index."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "report_lifecycle.py"


def bundle(tmp):
    root = tmp / "10_reports"
    b = root / "03_tenant-idor-invoices_p2"
    (b / "audit").mkdir(parents=True)
    (b / "tenant-idor-invoices_p2.md").write_text("# report\n")
    (b / "bugcrowd_description_tenant-idor-invoices_p2.md").write_text("body\n")
    (b / "audit/report_gate.tsv").write_text("summary\tpass\nimpact\tpass\n")
    (b / "audit/hostile.json").write_text(json.dumps({"status": "pass", "counts": {"P0": 0}}))
    (b / "audit/hostile-57.json").write_text(json.dumps(
        {"accept_valid": True, "reproduce": "yes", "defects": []}))
    (b / "audit/sandbox-run-57.json").write_text(json.dumps({"cycles": [{}, {}]}))
    # campaign for the doctrine gate: one proven P1
    st = tmp / "recon" / "t" / "state"
    st.mkdir(parents=True)
    (st / "findings.jsonl").write_text(json.dumps(
        {"fid": "T-1", "severity": "Critical", "end_state": "proven_p1", "total_kill": True}) + "\n")
    (st / "escalations.jsonl").write_text(json.dumps(
        {"id": "T-1", "end_state": "proven_p1", "result": "total_kill", "premise": "identity"}) + "\n")
    return root, b


def run(root, *args):
    env = dict(os.environ, AIYZEN_TARGET="t", HOME=str(Path(root).parent))
    return subprocess.run([sys.executable, str(SCRIPT), "--reports-root", str(root), *args],
                          capture_output=True, text=True, env=env)


def test_promote_only_when_gates_pass(tmp_path):
    root, b = bundle(tmp_path)
    (b / "audit/hostile.json").write_text(json.dumps({"status": "fail", "counts": {"P0": 1}}))
    r = run(root, "promote", "--bundle", str(b))
    assert r.returncode == 2
    assert "gates are not all pass" in r.stderr


def test_full_lifecycle(tmp_path):
    root, b = bundle(tmp_path)
    r = run(root, "promote", "--bundle", str(b))
    assert r.returncode == 0, r.stderr
    ready = root / "ready_for_operator_review" / b.name
    assert ready.is_dir()

    r = run(root, "filed", "--bundle", str(ready), "--platform", "bugcrowd", "--ref", "H1-123")
    assert r.returncode == 0, r.stderr
    opened = root / "submitted" / "open" / b.name
    assert opened.is_dir()
    assert "H1-123" in (opened / "SUBMISSION_RECORD.md").read_text()

    r = run(root, "decided", "--bundle", str(opened), "--verdict", "accepted", "--reward", "$500")
    assert r.returncode == 0, r.stderr
    decided = root / "submitted" / "decided" / b.name
    assert decided.is_dir()
    record = (decided / "SUBMISSION_RECORD.md").read_text()
    assert "accepted" in record and "$500" in record
    index = (root / "INDEX.md").read_text()
    assert "submitted/decided" not in index  # state column is the short name
    assert "decided" in index


def test_filed_refuses_before_ready(tmp_path):
    root, b = bundle(tmp_path)
    r = run(root, "filed", "--bundle", str(b), "--platform", "bugcrowd", "--ref", "x")
    assert r.returncode == 2
    assert "expected ready" in r.stderr


def test_missing_counts_is_refused(tmp_path):
    root, b = bundle(tmp_path)
    (b / "audit/hostile.json").write_text(json.dumps({"status": "pass"}))
    r = run(root, "promote", "--bundle", str(b))
    assert r.returncode == 2
    assert "no counts object" in r.stderr


def test_pass_with_notes_is_accepted(tmp_path):
    root, b = bundle(tmp_path)
    (b / "audit/hostile.json").write_text(json.dumps(
        {"status": "pass_with_notes", "counts": {"P0": 0, "P1": 0, "P2": 2}}))
    r = run(root, "promote", "--bundle", str(b))
    assert r.returncode == 0, r.stderr


def test_stale_gate_is_refused(tmp_path):
    import os
    import time
    root, b = bundle(tmp_path)
    old = time.time() - 100
    for f in ("audit/hostile.json", "audit/hostile-57.json", "audit/sandbox-run-57.json"):
        os.utime(b / f, (old, old))
    r = run(root, "promote", "--bundle", str(b))
    assert r.returncode == 2
    assert "older than the report" in r.stderr


def test_transitions_and_status_recorded(tmp_path):
    root, b = bundle(tmp_path)
    assert run(root, "promote", "--bundle", str(b)).returncode == 0
    ready = root / "ready_for_operator_review" / b.name
    assert run(root, "filed", "--bundle", str(ready), "--platform", "bugcrowd",
               "--ref", "H1-9").returncode == 0
    opened = root / "submitted" / "open" / b.name
    assert run(root, "decided", "--bundle", str(opened), "--verdict", "duplicate").returncode == 0
    decided = root / "submitted" / "decided" / b.name
    lc = json.loads((decided / "LIFECYCLE.json").read_text())
    assert [t["state"] for t in lc["transitions"]] == ["ready", "open", "decided"]
    record = (decided / "SUBMISSION_RECORD.md").read_text()
    assert "Status: decided (duplicate)" in record
    state = tmp_path / "state" / "reports" / "tenant-idor-invoices.json"
    assert state.is_file()
    assert json.loads(state.read_text())["state"] == "decided"


def test_park_and_filed_idempotent(tmp_path):
    root, b = bundle(tmp_path)
    assert run(root, "promote", "--bundle", str(b)).returncode == 0
    ready = root / "ready_for_operator_review" / b.name
    assert run(root, "filed", "--bundle", str(ready), "--platform", "bugcrowd", "--ref", "x").returncode == 0
    assert run(root, "filed", "--bundle", str(ready), "--platform", "bugcrowd", "--ref", "x").returncode == 0
    opened = root / "submitted" / "open" / b.name
    assert run(root, "park", "--bundle", str(opened), "--reason", "vendor silence").returncode == 0
    parked = root / "parked" / b.name
    assert parked.is_dir()


def test_wrong_reports_root_is_refused(tmp_path):
    bad = tmp_path / "01_reports"
    bad.mkdir()
    r = subprocess.run([sys.executable, str(SCRIPT), "--reports-root", str(bad), "status"],
                       capture_output=True, text=True)
    assert r.returncode == 2
    assert "must be <project>/10_reports" in r.stderr
