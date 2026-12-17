"""Fresh-machine install path: prompt in repo + README + manual commands + installer guards."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_install_prompt_exists_and_is_linked_from_readme():
    prompt = ROOT / "INSTALL-PROMPT.md"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert prompt.is_file()
    text = prompt.read_text(encoding="utf-8")
    assert "curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash" in text
    assert "python3 ~/.aiyzen/scripts/ready.py" in text
    assert "AIYZEN IS CONFIGURED AND READY TO USE" in text
    assert "git clone https://github.com/mrarslanakhtar/aiyzen.git" in text
    assert "INSTALL-PROMPT.md" in readme
    assert "ready.py" in readme
    assert "git clone https://github.com/mrarslanakhtar/aiyzen.git" in readme


def test_installer_handles_fresh_machine():
    sh = (ROOT / "install.sh").read_text(encoding="utf-8")
    # git is ensured before the curl|bash clone, instead of silently exiting 127
    assert "git is required to install AIYZEN" in sh
    assert "ensure_cmd pip3 python3-pip" in sh
    assert "build_categories.py" in sh
    # ready.py gate remains the final word
    assert "ready.py" in sh


def test_verify_install_checks_commands():
    v = (ROOT / "scripts" / "verify_install.py").read_text(encoding="utf-8")
    assert "opencode skill commands missing" in v
    assert "category command missing" in v
