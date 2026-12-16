"""Browser automation is a first-class AIYZEN capability, not a local accident."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "browse-browser" / "SKILL.md"
DOCTRINE = ROOT / "deploy" / "config" / "DOCTRINE.md"
INSTALLER = ROOT / "scripts" / "install_browse.sh"
VERIFY = ROOT / "scripts" / "verify_install.py"
BOOTSTRAP = ROOT / "bootstrap.sh"
INSTALL_MD = ROOT / "INSTALL.md"


def test_skill_is_shipped_with_the_tool_contract():
    assert SKILL.is_file()
    text = SKILL.read_text(encoding="utf-8")
    for tool in ("navigate", "snapshot", "click", "fill", "type", "select", "screenshot", "eval", "handoff"):
        assert tool in text, tool
    for rule in ("Only tabs you opened", "A returned click is not proof", "Close the tabs"):
        assert rule in text, rule


def test_doctrine_names_browse_as_the_browser_path():
    text = DOCTRINE.read_text(encoding="utf-8")
    assert "browse" in text
    assert "127.0.0.1:19988" in text
    assert "handoff" in text
    assert "install_browse.sh" in text
    assert "Never delete `/usr/bin/browse`" in text


def test_installer_script_is_idempotent_and_checkable():
    text = INSTALLER.read_text(encoding="utf-8")
    assert "--check" in text
    assert "--pair" in text
    assert "install --agent opencode" in text
    assert "/usr/bin/browse" in text, "the xdg-open alias must be documented as protected"
    assert "rm -f /usr/bin/browse" not in text


def test_verify_install_notices_a_missing_mcp_entry():
    text = VERIFY.read_text(encoding="utf-8")
    assert "browse" in text
    assert "install_browse.sh" in text


def test_bootstrap_offers_an_opt_in_flag():
    text = BOOTSTRAP.read_text(encoding="utf-8")
    assert "--with-browse" in text
    assert "install_browse.sh" in text


def test_install_docs_cover_browse():
    text = INSTALL_MD.read_text(encoding="utf-8")
    assert "--with-browse" in text
    assert "browse pair" in text


def test_browse_browser_is_recon_and_dispatched():
    import json
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    recon = next(c for c in cats if c["id"] == "recon")
    assert "browse-browser" in recon["skills"], "browse-browser must classify as recon"
    route = (ROOT / "skills" / "route-skills" / "SKILL.md").read_text(encoding="utf-8")
    assert "`browse-browser`" in route, "route-skills must dispatch browser work"
    parts = (ROOT / "PARTS.md").read_text(encoding="utf-8")
    assert "browse-browser" in parts


def test_skill_catalogue_is_generated_and_in_sync():
    cats = __import__("json").loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    doc = (ROOT / "docs" / "SKILL-CATEGORIES.md").read_text(encoding="utf-8")
    total = sum(c["count"] for c in cats)
    assert f"ships **{total} skills**" in doc, "catalogue total drifted"
    assert "browse-browser" in doc
    assert (ROOT / "scripts" / "build_skill_categories_doc.py").is_file()


def test_readme_counts_match_categories():
    import json
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    total = sum(c["count"] for c in cats)
    assert f"ships **{total} skills**" in readme
    assert f"| **Total** | **{total}** |" in readme
    for c in cats:
        assert f"(`{c['id']}`) | {c['count']} |" in readme, c["id"]
