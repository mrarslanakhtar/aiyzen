"""Subagent test reports become deduped verdict leads in the hub."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hub_leads  # noqa: E402


def test_report_json_becomes_verdict_lead(tmp_path):
    tdir = tmp_path / "state/tests/worker-a"
    tdir.mkdir(parents=True)
    (tdir / "report.json").write_text(json.dumps({
        "finding": "AI-R1-1", "verdict": "P1 NO", "gate": "consent-requires-account",
        "next_skill": "hunt-oauth-dcr"}))
    (tdir / "results.jsonl").write_text(json.dumps({
        "surface": "https://x.example/api", "next_skill": "hunt-idor"}) + "\n")

    rd = tmp_path / "state/tests/worker-b/rot/m1"
    rd.mkdir(parents=True)
    (rd / "report.json").write_text(json.dumps({
        "finding": "CB-1", "verdict": {"p1": False, "gate": "trading-demo"},
        "next_skill": "chain-hunt"}))

    rc = tmp_path / "state/tests/worker-c"
    rc.mkdir(parents=True)
    (rc / "report.json").write_text('{"verdict": "POSITIVE"}\n{"verdict": "extra"}\n')

    leads = hub_leads.build_leads(str(tmp_path))
    verdicts = [l for l in leads if l["kind"] == "verdict"]
    assert len(verdicts) == 3
    vals = "\n".join(l["value"] for l in verdicts)
    assert "worker-a [AI-R1-1]: P1 NO - gate: consent-requires-account" in vals
    assert "worker-b/rot/m1 [CB-1]: P1 NO - gate: trading-demo" in vals
    assert "worker-c: POSITIVE" in vals
    assert all(l["priority"] == 62 for l in verdicts)

    intents = [l for l in leads if l["kind"] == "intent"]
    assert any("x.example/api" in l["value"] for l in intents)


def test_no_report_json_no_verdict(tmp_path):
    (tmp_path / "state").mkdir()
    leads = hub_leads.build_leads(str(tmp_path))
    assert not [l for l in leads if l["kind"] == "verdict"]


def test_string_no_p1_is_not_p1_yes(tmp_path):
    """report.json often stores p1 as the string "NO" - truthy in Python."""
    d = tmp_path / "state/tests/worker-s"
    d.mkdir(parents=True)
    (d / "report.json").write_text(json.dumps({"finding": "CB-2", "verdict": {"p1": "NO", "gate": "settlement-sensitivity-confirmation"}}))
    (tmp_path / "state/tests/worker-t").mkdir(parents=True)
    (tmp_path / "state/tests/worker-t/report.json").write_text(json.dumps({"verdict": {"p1": "yes"}}))
    leads = hub_leads.build_leads(str(tmp_path))
    vals = "\n".join(l["value"] for l in leads if l["kind"] == "verdict")
    assert "P1 NO" in vals and "P1 YES" not in vals.split("worker-t")[0]
    assert vals.count("P1 YES") == 1  # only worker-t
