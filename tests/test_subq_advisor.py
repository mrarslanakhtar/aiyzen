"""The ONE advisor: strict project isolation, JSON-only rounds, forced subq model, no daemon.

The model backend is a stub script (AIYZEN_ADVISOR_CMD) so these run offline; the stub
receives exactly the prompt and environment the runner would hand to the opencode CLI.
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "subq_advisor.py"
FORCED = "opencode-go/subq-savant-1.4-free"

STUB = """#!/bin/bash
for a in "$@"; do last="$a"; done
printf '%s' "$last" > "$STUB_PROMPT_OUT"
printf '%s' "$OPENCODE_CONFIG_CONTENT" > "$STUB_CONFIG_OUT"
if [ -n "$STUB_FAIL_ONCE" ] && [ ! -f "$STUB_FAIL_ONCE" ]; then
  : > "$STUB_FAIL_ONCE"
  echo '{"type":"error","error":{"message":"rate limited, x-opencode-session rejected"}}'
  exit 1
fi
if [ -n "$STUB_WRONG_MODEL" ]; then
  echo '{"type":"step_start","modelID":"qwen4-35b-abliterated","providerID":"refuseless","part":{}}'
  exit 0
fi
python3 - <<'PY'
import json
inner = {"targets": [{"target": "a.example.com", "state": "exhausted", "skills": ["hunt-idor"]}],
         "leads": [{"id": "https://a.example.com/api", "status": "CHAINABLE",
                    "skills": ["hunt-idor", "chain-hunt"], "evidence_refs": ["state/ok", "/etc/passwd", "../projB/x"],
                    "next_action": "chain F-1 and re-gate"}],
         "questions_answers": {"model_analysis": "the api lead chains with F-1"}}
print(json.dumps({"type": "step_start", "modelID": "opencode-go/subq-savant-1.4-free",
                  "providerID": "opencode-go", "part": {}}))
body = json.dumps(inner)
print(json.dumps({"type": "text", "part": {"text": body}}))
print(json.dumps({"type": "step_finish", "part": {"type": "step-finish", "cost": 0,
                  "tokens": {"input": 1234, "output": 56}}}))
PY
"""


def make_project(base, name, marker):
    d = base / name
    (d / "state").mkdir(parents=True)
    (d / "03_vaults" / f"{name}_obsidian_vault" / "Brain").mkdir(parents=True)
    (d / "notes.md").write_text(f"# {name}\n{marker}\n")
    (d / "state" / "scope.json").write_text(json.dumps({"in_scope": ["a.example.com"]}))
    (d / "state" / "leads.jsonl").write_text(
        json.dumps({"value": "https://a.example.com/api", "kind": "api", "category": "hunt-idor"}) + "\n"
        + json.dumps({"value": "b.example.com", "kind": "host", "category": "hunt-ssrf"}) + "\n")
    (d / "state" / "lead_status.jsonl").write_text(
        json.dumps({"lead": "b.example.com", "result": "partial", "next_skill": "hunt-ssrf", "attempt": 1}) + "\n")
    (d / "state" / "findings.jsonl").write_text(
        json.dumps({"fid": "F-1", "severity": "High", "host": "a.example.com", "end_state": "open", "title": "idor"}) + "\n")
    (d / "Brain").mkdir()
    (d / "Brain" / "TOP.md").write_text(f"# TOP {marker}\n")
    return d


def snapshot(d):
    out = {}
    for p in sorted(Path(d).rglob("*")):
        rel = str(p.relative_to(d))
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir"
    return out


def run(project, tmp_path, *args, fail_once=False, wrong_model=False):
    stub = tmp_path / "stub.sh"
    stub.write_text(STUB)
    stub.chmod(0o755)
    env = dict(os.environ,
               STUB_PROMPT_OUT=str(tmp_path / "prompt.txt"),
               STUB_CONFIG_OUT=str(tmp_path / "config.txt"),
               AIYZEN_ADVISOR_CMD=str(stub))
    if fail_once:
        env["STUB_FAIL_ONCE"] = str(tmp_path / "failed.marker")
    if wrong_model:
        env["STUB_WRONG_MODEL"] = "1"
    return subprocess.run([sys.executable, str(SCRIPT), "--project", str(project), "--timeout", "60", *args],
                          capture_output=True, text=True, env=env, timeout=180)


def test_isolation_two_projects(tmp_path):
    projA = make_project(tmp_path, "projA", "CONTENT_A_MARKER")
    projB = make_project(tmp_path, "projB", "PROJB_SECRET_XYZ")
    beforeB = snapshot(projB)

    r = run(projA, tmp_path)
    assert r.returncode == 0, r.stderr
    r = run(projA, tmp_path)
    assert r.returncode == 0, r.stderr

    # projB untouched: identical listing + hashes, no new files
    assert snapshot(projB) == beforeB
    assert not list(projB.glob("*SUBQ_ADVISOR_ROUND*"))
    # only projA has rounds, and they increment there
    rounds = sorted(p.name for p in projA.glob("*SUBQ_ADVISOR_ROUND*.json"))
    assert rounds == ["proja_SUBQ_ADVISOR_ROUND_1.json", "proja_SUBQ_ADVISOR_ROUND_2.json"]
    # no projB content ever entered the prompt/context or the JSON
    prompt = (tmp_path / "prompt.txt").read_text()
    assert "PROJB_SECRET_XYZ" not in prompt
    data = json.loads((projA / "proja_SUBQ_ADVISOR_ROUND_2.json").read_text())
    assert "PROJB_SECRET_XYZ" not in json.dumps(data)
    assert str(projB) not in json.dumps(data)
    assert data["project"] == str(projA)
    assert data["project_name"] == "proja"
    assert data["task_id"] == "proja"


def test_json_only_and_round_increment(tmp_path):
    d = make_project(tmp_path, "kraken", "A")
    r = run(d, tmp_path)
    assert r.returncode == 0, r.stderr
    assert (d / "kraken_SUBQ_ADVISOR_ROUND_1.json").is_file()
    assert not list(d.glob("*SUBQ_ADVISOR_ROUND*.md"))
    # no temp file left behind (atomic write completed)
    assert not list(d.glob("*SUBQ_ADVISOR_ROUND*.tmp*"))
    data = json.loads((d / "kraken_SUBQ_ADVISOR_ROUND_1.json").read_text())
    for key in ("round", "project", "project_name", "task_id", "generated_at", "targets", "leads",
                "counts", "questions_answers", "actionable_leads", "model", "model_provider",
                "session", "session_header", "model_enforced", "model_verified", "tokens", "attempts"):
        assert key in data, key
    assert data["round"] == 1
    # a legacy .md round must still advance the numbering, never be written
    (d / "KRAKEN_SUBQ_ADVISOR_ROUND_7.MD").write_text("old")
    r = run(d, tmp_path)
    assert r.returncode == 0
    assert (d / "kraken_SUBQ_ADVISOR_ROUND_8.json").is_file()
    assert not (d / "kraken_SUBQ_ADVISOR_ROUND_8.md").exists()


def test_model_forced_and_header_proven(tmp_path):
    d = make_project(tmp_path, "p", "A")
    r = run(d, tmp_path)
    assert r.returncode == 0, r.stderr
    data = json.loads((d / "p_SUBQ_ADVISOR_ROUND_1.json").read_text())
    assert data["model"] == FORCED
    assert data["model_provider"] == "opencode-go"
    assert data["session_header"] == "x-opencode-session"
    assert data["session"].startswith("ses_advisor")
    assert data["model_verified"] == "event-stream"
    assert data["tokens"].get("input") == 1234
    # the per-run header really is in the provider config handed to the agent command
    cfg = json.loads((tmp_path / "config.txt").read_text())
    assert cfg["provider"]["opencode-go"]["options"]["headers"]["x-opencode-session"] == data["session"]
    # model output refs are sanitized to project-relative paths
    lead = next(l for l in data["leads"] if l["id"] == "https://a.example.com/api")
    assert lead["evidence_refs"] == ["state/ok"]


def test_wrong_model_fails_loudly_without_a_round_file(tmp_path):
    d = make_project(tmp_path, "p", "A")
    r = run(d, tmp_path, wrong_model=True)
    assert r.returncode == 1
    assert "WRONG MODEL" in r.stderr
    assert not list(d.glob("*SUBQ_ADVISOR_ROUND*.json"))


def test_other_model_option_is_refused(tmp_path):
    d = make_project(tmp_path, "p", "A")
    r = run(d, tmp_path, "--model", "refuseless/qwen4-35b-abliterated")
    assert r.returncode == 2
    assert "REFUSED model" in r.stderr
    assert not list(d.glob("*SUBQ_ADVISOR_ROUND*.json"))


def test_retry_once_with_a_fresh_session(tmp_path):
    d = make_project(tmp_path, "p", "A")
    r = run(d, tmp_path, fail_once=True)
    assert r.returncode == 0, r.stderr
    data = json.loads((d / "p_SUBQ_ADVISOR_ROUND_1.json").read_text())
    assert len(data["attempts"]) == 2
    s1, s2 = data["attempts"][0]["session"], data["attempts"][1]["session"]
    assert s1 != s2
    assert data["attempts"][0]["error"]
    assert data["session"] == s2


def test_one_shot_leaves_nothing_behind(tmp_path):
    d = make_project(tmp_path, "p", "A")
    assert run(d, tmp_path).returncode == 0
    assert not list(d.glob("*.pid"))
    assert not list(d.rglob("*daemon*"))
