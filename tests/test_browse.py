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
