"""Caido is the engine's traffic layer: scripts, skill, doctrine and wiring."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "caido-traffic" / "SKILL.md"
DOCTRINE = ROOT / "deploy" / "config" / "DOCTRINE.md"


def test_scripts_are_shipped():
    for name in ("install_caido.sh", "caido_up.sh", "caido_project.py", "caido_history.py"):
        assert (ROOT / "scripts" / name).is_file(), name
    up = (ROOT / "scripts" / "caido_up.sh").read_text(encoding="utf-8")
    assert "caido_project.py" in up and "caido_history.py" in up


def test_installer_wires_the_mcp_entry():
    src = (ROOT / "scripts" / "install_caido.sh").read_text(encoding="utf-8")
    assert "caido-mcp-server" in src
    assert '"caido"' in src or "'caido'" in src
    assert "login" in src


def test_skill_has_the_required_sections():
    text = SKILL.read_text(encoding="utf-8")
    for heading in ("## MISSION", "## INPUTS", "## IRON RULES", "## DEPTH CONTRACT",
                    "## GATES", "## OUTPUT", "## ROUTING AND BOUNDARY", "## HANDOFF (mandatory)"):
        assert heading in text, heading
    for tool in ("caido_up.sh", "caido_history.py", "CAIDO_PROXY"):
        assert tool in text, tool


def test_doctrine_names_caido():
    text = DOCTRINE.read_text(encoding="utf-8")
    assert "Caido" in text
    assert "127.0.0.1:8081" in text
    assert "caido_up.sh" in text


def test_classification_and_dispatch():
    import json
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    recon = next(c for c in cats if c["id"] == "recon")
    assert "caido-traffic" in recon["skills"]
    route = (ROOT / "skills" / "route-skills" / "SKILL.md").read_text(encoding="utf-8")
    assert "caido-traffic" in route, "route-skills must dispatch traffic work"
    assert "caido-traffic" in (ROOT / "PARTS.md").read_text(encoding="utf-8")


def test_normalizer_skips_the_generated_router():
    text = (ROOT / "scripts" / "normalize_handoff.py").read_text(encoding="utf-8")
    assert 'GENERATED = {"route-skills"}' in text
