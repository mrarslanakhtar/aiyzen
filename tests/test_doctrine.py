"""The master doctrine is shipped, complete, and loaded first in every session."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCTRINE = ROOT / "deploy" / "config" / "DOCTRINE.md"
INSTALLER = ROOT / "scripts" / "install_automations.py"
INSTALL_SH = ROOT / "install.sh"
RULES = ROOT / "deploy" / "config" / "RULES.md"
AGENTS = ROOT / "deploy" / "config" / "AGENTS.md"


def test_doctrine_is_shipped():
    assert DOCTRINE.is_file()
    text = DOCTRINE.read_text(encoding="utf-8")
    for phrase in (
        "MASTER",
        "overrules policy",
        "scope-expansion trigger",
        "RTX 5080",
        "GPU",
        "Nothing stops below Critical" if "Nothing stops below Critical" in text else "total kill",
    ):
        assert phrase in text, phrase


def test_doctrine_covers_the_scope_directive():
    text = DOCTRINE.read_text(encoding="utf-8").lower()
    for phrase in ("subsidiary", "parent", "connected to the target", "never leave"):
        assert phrase in text, phrase


def test_doctrine_covers_the_gpu_rule():
    text = DOCTRINE.read_text(encoding="utf-8")
    for phrase in ("nvidia", "nvrtc", "13.4", "gpu-check", "hashcat"):
        assert phrase.lower() in text.lower(), phrase


def test_installer_registers_doctrine_first():
    src = INSTALLER.read_text(encoding="utf-8")
    assert "DOCTRINE.md" in src
    assert "ins.insert(0" in src, "the doctrine must be prepended to instructions"


def test_installer_copies_doctrine():
    assert '"DOCTRINE.md", "RULES.md", "AGENTS.md"' in INSTALLER.read_text(encoding="utf-8")


def test_uninstall_treats_doctrine_as_managed():
    assert "DOCTRINE.md" in INSTALL_SH.read_text(encoding="utf-8")


def test_rule_files_point_back_to_doctrine():
    for p in (RULES, AGENTS):
        assert "DOCTRINE.md" in p.read_text(encoding="utf-8"), p.name


def test_doctrine_has_project_separation():
    text = DOCTRINE.read_text(encoding="utf-8")
    assert "## 5. Project separation (hard)" in text
    low = text.lower()
    assert "never mix projects" in low
    assert "sibling project" in low
    assert "never write out" in low
    assert "categories.json" in text
