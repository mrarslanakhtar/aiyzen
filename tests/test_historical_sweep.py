"""Historical sweep: relations gate, all-root plan, lead routing, planner feed."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "historical_sweep.py"
PLAN = ROOT / "scripts" / "plan_next.py"


def build(tmp):
    (tmp / "osint").mkdir()
    (tmp / "recon").mkdir()
    (tmp / "state").mkdir()
    (tmp / "urls").mkdir()
    rows = [
        {"domain": "acme.com", "related_domain": "acme.com", "relation": "main", "source": "scope"},
        {"domain": "acme.com", "related_domain": "acme.co.uk", "relation": "alias", "source": "rdap"},
        {"domain": "acme.com", "related_domain": "oldco.com", "relation": "acquisition", "source": "press"},
    ]
    (tmp / "osint/relations.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (tmp / "hosts.txt").write_text("www.acme.com\n")
    (tmp / "recon/ledger.tsv").write_text("source\tcount\ncrtsh\t10\n")
    (tmp / "state/disposition.tsv").write_text("host\tstate\nwww.acme.com\tlive\n")
    (tmp / "urls/clean.txt").write_text("https://www.acme.com/\n")
    (tmp / "state/scope.json").write_text("{}")


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def test_gate_requires_relations(tmp_path):
    build(tmp_path)
    r = run("gate", "--dir", str(tmp_path))
    assert r.returncode == 0, r.stdout
    (tmp_path / "osint/relations.jsonl").write_text(
        json.dumps({"domain": "acme.com", "related_domain": "acme.com", "relation": "main"}) + "\n")
    r = run("gate", "--dir", str(tmp_path))
    assert r.returncode == 1
    assert "osint-footprint" in r.stdout


def test_plan_covers_every_related_root(tmp_path):
    build(tmp_path)
    out = tmp_path / "historical/plan.sh"
    r = run("plan", "--dir", str(tmp_path), "--out", str(out))
    assert r.returncode == 0, r.stderr
    text = out.read_text()
    for d in ("acme.com", "acme.co.uk", "oldco.com"):
        assert f"subfinder -d {d}" in text
        assert f"waymore -i {d}" in text


def test_leads_write_owner(tmp_path):
    build(tmp_path)
    (tmp_path / "historical").mkdir()
    (tmp_path / "historical/urls.clean.txt").write_text(
        "https://x.acme.com/wt-api/hubdb/get_rows?tableId=1&portalId=2\n"
        "https://x.acme.com/upload/avatar\n"
        "https://x.acme.com/login/oauth\n")
    r = run("leads", "--dir", str(tmp_path), "--write")
    assert r.returncode == 0, r.stderr
    rows = [json.loads(l) for l in (tmp_path / "state/historical/leads.jsonl").read_text().splitlines()]
    owners = {r["next_skill"] for r in rows}
    assert "hunt-idor" in owners
    assert "hunt-file-upload" in owners
    assert "hunt-auth-bypass" in owners


def test_planner_reads_historical_leads(tmp_path):
    (tmp_path / "state/historical").mkdir(parents=True)
    (tmp_path / "state/historical/leads.jsonl").write_text(json.dumps(
        {"id": "H1", "next_skill": "hunt-idor", "next_test": "replay", "success": "object", "priority": 0}) + "\n")
    r = subprocess.run([sys.executable, str(PLAN), "--root", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "hunt-idor" in r.stdout
