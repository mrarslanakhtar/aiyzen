"""Burp is out of the engine: no skill, no MCP guard, no dispatch entry."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_skill_is_gone():
    assert not (ROOT / "skills" / "burp-mcp").exists()
    assert not (ROOT / "scripts" / "burp_sync.py").exists()


def test_no_dispatch_or_parts_entry():
    for p in ("PARTS.md", "categories.json", "docs/routing-index.md",
              Path("skills") / "route-skills" / "SKILL.md"):
        text = (ROOT / p).read_text(encoding="utf-8")
        assert "burp-mcp" not in text, f"burp-mcp still listed in {p}"
        assert "127.0.0.1:9876" not in text, f"burp endpoint still in {p}"


def test_guard_does_not_restore_burp():
    text = (ROOT / "deploy" / "bin" / "mcp_guard.py").read_text(encoding="utf-8")
    assert "BURP" not in text
    assert "9876" not in text


def test_classifier_and_handoff_have_no_burp():
    for p in ("scripts/build_categories.py", "scripts/normalize_handoff.py"):
        assert "burp" not in (ROOT / p).read_text(encoding="utf-8").lower(), p
