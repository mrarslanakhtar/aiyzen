"""Report lifecycle: gates must pass before ready, and every move updates the index."""
import json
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
    return root, b


def run(root, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--reports-root", str(root), *args],
                          capture_output=True, text=True)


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
