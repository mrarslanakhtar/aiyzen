"""The ONE advisor: one-shot rounds, auto-increment, canonical json, no daemon left behind."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "subq_advisor.py"

STUB = """#!/bin/bash
python3 - <<'PY'
import json
inner = {"targets": [{"target": "a.example.com", "state": "exhausted", "skills": ["hunt-idor"]}],
         "leads": [{"id": "https://a.example.com/api", "status": "CHAINABLE", "skills": ["hunt-idor", "chain-hunt"],
                    "next_action": "chain F-1 and re-gate"}],
         "questions_answers": {"model_analysis": "the api lead chains with F-1"}}
print(json.dumps({"type": "step_start", "part": {}}))
print(json.dumps({"type": "text", "part": {"text": json.dumps(inner)}}))
PY
"""


def project(tmp):
    d = tmp / "kraken"
    (d / "state").mkdir(parents=True)
    (d / "03_vaults" / "kraken_obsidian_vault" / "Brain").mkdir(parents=True)
    (d / "state" / "scope.json").write_text(json.dumps({"in_scope": ["a.example.com"]}))
    (d / "state" / "leads.jsonl").write_text(
        json.dumps({"value": "https://a.example.com/api", "kind": "api", "category": "hunt-idor"}) + "\n"
        + json.dumps({"value": "b.example.com", "kind": "host", "category": "hunt-ssrf"}) + "\n")
    (d / "state" / "lead_status.jsonl").write_text(
        json.dumps({"lead": "b.example.com", "result": "partial", "next_skill": "hunt-ssrf", "attempt": 1}) + "\n")
    (d / "state" / "findings.jsonl").write_text(
        json.dumps({"fid": "F-1", "severity": "High", "host": "a.example.com", "end_state": "open", "title": "idor"}) + "\n")
    (d / "Brain").mkdir()
    (d / "Brain" / "TOP.md").write_text("# TOP\n")
    return d


def run(d, env_extra=None, *args):
    env = dict(os.environ, HOME=str(d), **(env_extra or {}))
    return subprocess.run([sys.executable, str(SCRIPT), "--project", str(d), *args],
                          capture_output=True, text=True, env=env, timeout=120)


def test_round_files_and_increment(tmp_path):
    d = project(tmp_path)
    r = run(d, None, "--no-model")
    assert r.returncode == 0, r.stderr
    j1 = d / "kraken_SUBQ_ADVISOR_ROUND_1.json"
    m1 = d / "kraken_SUBQ_ADVISOR_ROUND_1.md"
    assert j1.is_file() and m1.is_file()
    data = json.loads(j1.read_text())
    for key in ("round", "project", "generated_at", "targets", "leads", "counts",
                "questions_answers", "actionable_leads"):
        assert key in data
    assert data["round"] == 1
    assert data["project"] == "kraken"
    assert data["counts"]["leads"] == 2
    assert set(data["actionable_leads"]) == {"b.example.com", "https://a.example.com/api"}
    # the json is canonical: the md is rendered from the same round
    assert "SubQ Advisor - Round 1" in m1.read_text()

    r = run(d, None, "--no-model")
    assert r.returncode == 0
    assert (d / "kraken_SUBQ_ADVISOR_ROUND_2.json").is_file()
    assert (d / "kraken_SUBQ_ADVISOR_ROUND_2.md").is_file()
    assert json.loads((d / "kraken_SUBQ_ADVISOR_ROUND_2.json").read_text())["round"] == 2
    # one-shot: no pid, no daemon state left in the project
    assert not list(d.glob("*.pid"))


def test_round_scan_is_case_insensitive(tmp_path):
    d = project(tmp_path)
    (d / "Kraken_SUBQ_ADVISOR_ROUND_7.md").write_text("old")
    r = run(d, None, "--no-model")
    assert r.returncode == 0
    assert (d / "kraken_SUBQ_ADVISOR_ROUND_8.json").is_file()


def test_model_round_merges_and_stays_canonical(tmp_path):
    d = project(tmp_path)
    stub = tmp_path / "stub.sh"
    stub.write_text(STUB)
    stub.chmod(0o755)
    r = run(d, {"AIYZEN_ADVISOR_CMD": str(stub)}, "--timeout", "60")
    assert r.returncode == 0, r.stderr
    data = json.loads((d / "kraken_SUBQ_ADVISOR_ROUND_1.json").read_text())
    assert data["model_status"] == "ok"
    assert data["targets"][0]["target"] == "a.example.com"
    assert data["questions_answers"]["model_analysis"] == "the api lead chains with F-1"
    # counts/actionable ids are recomputed from the merged lead set, never trusted from the model
    assert data["counts"]["leads"] == len(data["leads"])
    assert set(data["actionable_leads"]) == {l["id"] for l in data["leads"] if l.get("actionable")}


def test_failed_model_still_writes_the_round(tmp_path):
    d = project(tmp_path)
    r = run(d, {"AIYZEN_ADVISOR_CMD": "false"}, "--timeout", "20")
    assert r.returncode == 0, r.stderr
    data = json.loads((d / "kraken_SUBQ_ADVISOR_ROUND_1.json").read_text())
    assert data["model_status"].startswith("model exit")
    assert data["counts"]["leads"] == 2


def test_missing_project_is_an_error(tmp_path):
    r = subprocess.run([sys.executable, str(SCRIPT), "--project", str(tmp_path / "nope")],
                       capture_output=True, text=True)
    assert r.returncode == 2
    assert "not a directory" in r.stderr
