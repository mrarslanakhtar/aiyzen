"""The SubQ council: Savant 1.4 survey + Snap 1.3 decision over the whole campaign."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
SKILL = ROOT / "skills" / "subq-council" / "SKILL.md"
sys.path.insert(0, str(SCRIPTS))

import subq_snapshot  # noqa: E402
import subq_survey  # noqa: E402
import subq_decide  # noqa: E402


def test_scripts_exist():
    for name in ("subq_model.py", "subq_snapshot.py", "subq_survey.py", "subq_decide.py", "subq_sync.py"):
        assert (SCRIPTS / name).is_file(), name


def test_official_subq_models_are_the_defaults():
    advisor = (SCRIPTS / "subq_advisor.py").read_text(encoding="utf-8")
    assert 'FORCED_MODEL = "subq/subq-savant-1.4"' in advisor
    assert 'FORCED_PROVIDER = "subq"' in advisor
    loop = (SCRIPTS / "category_loop.py").read_text(encoding="utf-8")
    assert "subq/subq-savant-1.4" in loop
    assert "opencode-go/subq-savant-1.4-free" not in loop
    inst = (SCRIPTS / "install_automations.py").read_text(encoding="utf-8")
    assert '"model": "subq/subq-savant-1.4"' in inst
    model = (SCRIPTS / "subq_model.py").read_text(encoding="utf-8")
    assert "subq/subq-snap-1.3" in model
    assert "subq/subq-savant-1.4" in model


def test_skill_has_required_sections():
    text = SKILL.read_text(encoding="utf-8")
    for heading in ("## MISSION", "## INPUTS", "## IRON RULES", "## DEPTH CONTRACT",
                    "## GATES", "## OUTPUT", "## ROUTING AND BOUNDARY",
                    "## Planner output", "## HANDOFF (mandatory)"):
        assert heading in text, heading
    assert "subq_sync.py" in text
    assert "subq/subq-savant-1.4" in text and "subq/subq-snap-1.3" in text


def test_skill_is_in_categories_and_dispatch():
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    orch = next(c for c in cats if c["id"] == "orchestration")
    assert "subq-council" in orch["skills"]
    route = (ROOT / "skills" / "route-skills" / "SKILL.md").read_text(encoding="utf-8")
    assert "subq-council" in route or "subq" in route.lower()
    assert "subq-council" in (ROOT / "PARTS.md").read_text(encoding="utf-8")


def test_handoff_block_mentions_the_council():
    src = (SCRIPTS / "normalize_handoff.py").read_text(encoding="utf-8")
    assert "SUBQ COUNCIL" in src
    assert "subq_sync.py" in src


def test_snapshot_is_deterministic_and_content_sensitive(tmp_path):
    proj = tmp_path / "proj"
    (proj / "state").mkdir(parents=True)
    (proj / "08_vault").mkdir()
    (proj / "state" / "leads.jsonl").write_text('{"id":"L1","status":"open"}\n', encoding="utf-8")
    (proj / "08_vault" / "Work Hub.md").write_text("# Work Hub\n\nL1 demo\n", encoding="utf-8")
    a = subq_snapshot.build(str(proj))
    b = subq_snapshot.build(str(proj))
    assert a["snapshot_id"] == b["snapshot_id"], "snapshot hash must not depend on a timestamp"
    assert a["state_dir"].endswith("state")
    assert a["vault_dir"].endswith("08_vault")
    assert "L1 demo" in a["text"] and "leads.jsonl" in a["text"]
    assert a["skills"] > 150
    (proj / "state" / "leads.jsonl").write_text('{"id":"L1","status":"closed"}\n', encoding="utf-8")
    c = subq_snapshot.build(str(proj))
    assert c["snapshot_id"] != a["snapshot_id"]


def test_snapshot_finds_numbered_state_dir(tmp_path):
    proj = tmp_path / "proj"
    (proj / "07_state").mkdir(parents=True)
    (proj / "07_state" / "findings.jsonl").write_text('{"id":"F1"}\n', encoding="utf-8")
    s = subq_snapshot.build(str(proj))
    assert s["state_dir"].endswith("07_state")
    assert '{"id":"F1"}' in s["text"]


def test_candidate_normalization():
    obj = {"candidates": [
        {"id": "C1", "kind": "chain", "title": "t1", "evidence_refs": ["a/b.md", "/abs/path", "../up"],
         "skill": "hunt-sqli", "confidence": 1.7, "expected_impact": "critical", "source_ids": ["F1"]},
        {"id": "C1", "kind": "weird", "title": "dup id", "skill": "no-such-skill", "confidence": "x"},
    ]}
    cands = subq_survey.normalize_candidates(obj, {"hunt-sqli"})
    assert len(cands) == 2
    assert cands[0]["id"] == "C1" and cands[1]["id"] == "C2"
    assert cands[0]["evidence_refs"] == ["a/b.md"]
    assert cands[0]["confidence"] == 1.0 and cands[0]["skill_valid"] is True
    assert cands[1]["kind"] == "lead" and cands[1]["skill_valid"] is False


def test_decide_payload_takes_top_ten_and_asks_three_questions():
    cands = [{"id": f"C{i}", "kind": "lead", "title": f"cand {i}", "confidence": 0.5}
             for i in range(1, 13)]
    payload = subq_decide.build_payload(cands, "snap123", "/tmp/proj", top=10)
    assert len(payload["short"]) == 10
    q = {x["name"]: x for x in payload["questions"]}
    assert set(q) == {"pursue_next", "escalate_best", "top_ready"}
    assert q["pursue_next"]["type"] == "choice"
    assert len(q["pursue_next"]["choices"]) == 11  # 10 candidates + none
    assert q["top_ready"]["type"] == "predicate"


def test_decide_parses_snap_answers():
    answers = [
        {"type": "choice", "name": "pursue_next", "choice": "C2",
         "probabilities": [{"value": "C2", "probability": 0.6}, {"value": "C1", "probability": 0.4}],
         "confidence": 0.8},
        {"type": "choice", "name": "escalate_best", "choice": "C1",
         "probabilities": [{"value": "C1", "probability": 0.7}, {"value": "C2", "probability": 0.3}],
         "confidence": 0.7},
        {"type": "predicate", "name": "top_ready", "probability": 0.65},
    ]
    # exercise the answer parser without a network call
    by_name = {a["name"]: a for a in answers}
    pc = subq_decide._parse_choice(by_name["pursue_next"])
    assert pc["choice"] == "C2" and pc["probability"] == 0.6 and pc["confidence"] == 0.8


def _mkproj(base, name, marker):
    import os
    d = base / name
    (d / "state").mkdir(parents=True)
    (d / "08_vault").mkdir()
    (d / "state" / "leads.jsonl").write_text(json.dumps({"id": "L1", "note": marker}) + "\n")
    (d / "08_vault" / "Work Hub.md").write_text(f"# {name}\n{marker}\n")
    return d


def test_projects_never_leak_into_each_other(tmp_path):
    a = _mkproj(tmp_path, "alpha", "ALPHA_ONLY_MARKER")
    b = _mkproj(tmp_path, "beta", "BETA_SECRET_MARKER")
    sa = subq_snapshot.build(str(a))
    sb = subq_snapshot.build(str(b))
    assert "ALPHA_ONLY_MARKER" in sa["text"] and "BETA_SECRET_MARKER" not in sa["text"]
    assert "BETA_SECRET_MARKER" in sb["text"] and "ALPHA_ONLY_MARKER" not in sb["text"]
    assert sa["snapshot_id"] != sb["snapshot_id"]
    # writing one project's snapshot never touches the other project
    before = {p: p.stat().st_mtime_ns for p in b.rglob("*") if p.is_file()}
    subq_snapshot.write_snapshot(sa["state_dir"], sa)
    after = {p: p.stat().st_mtime_ns for p in b.rglob("*") if p.is_file()}
    assert before == after
    assert not list(b.rglob("subq"))


def test_symlink_escaping_the_project_is_never_read(tmp_path):
    import os
    a = _mkproj(tmp_path, "alpha", "ALPHA_ONLY_MARKER")
    b = _mkproj(tmp_path, "beta", "BETA_SECRET_MARKER")
    os.symlink(str(b / "08_vault" / "Work Hub.md"), str(a / "08_vault" / "stolen.md"))
    os.symlink(str(b / "state"), str(a / "state" / "other_state"))
    sa = subq_snapshot.build(str(a))
    assert "BETA_SECRET_MARKER" not in sa["text"], "a symlink pulled another project into the snapshot"


def test_paths_resolved_from_the_project_only(tmp_path):
    a = _mkproj(tmp_path, "alpha", "A")
    b = _mkproj(tmp_path, "beta", "B")
    # an explicit path that points at another project is refused
    sd, vd = subq_snapshot.find_dirs(str(a), state_dir=str(b / "state"), vault_dir=str(b / "08_vault"))
    assert sd.endswith(str(a / "state")) or sd == str(a / "state")
    assert vd is None or str(b) not in str(vd)
    # the canonical 03_vaults/<target>_obsidian_vault wins over a stray 'vault' dir
    proj = tmp_path / "gamma"
    (proj / "state").mkdir(parents=True)
    (proj / "vault").mkdir()
    (proj / "03_vaults" / "gamma_obsidian_vault").mkdir(parents=True)
    sd, vd = subq_snapshot.find_dirs(str(proj))
    assert vd == str(proj / "03_vaults" / "gamma_obsidian_vault")


def test_brain_note_is_written_inside_the_projects_own_vault(tmp_path):
    import subq_sync
    a = _mkproj(tmp_path, "alpha", "A")
    b = _mkproj(tmp_path, "beta", "B")
    snap = subq_snapshot.build(str(a))
    survey = {"situation": "x", "candidates": []}
    decision = {"round": 1, "ts": "t", "chosen": "none", "ranking": [],
                "escalate_best": {}, "top_ready": 0, "chosen_probability": 0, "confidence": 0}
    note = subq_sync._write_brain_note(snap["vault_dir"], decision, survey, snap)
    assert note and str(a) in note and "/Brain/SubQ Council.md" in note
    assert not (b / "08_vault" / "Brain").exists()
