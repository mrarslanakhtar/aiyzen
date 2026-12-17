"""The harmonizer must exist and the catalogue must be fully integrated."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "harmonize_skills.py"


def test_harmonize_script_exists_and_is_in_ci_and_prepush():
    assert SCRIPT.is_file()
    workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    assert "harmonize_skills.py --check" in workflow
    hook = (ROOT / "scripts" / "pre_push_check.sh").read_text(encoding="utf-8")
    assert "harmonize_skills.py --check" in hook


def test_harmonize_check_passes():
    r = subprocess.run([sys.executable, str(SCRIPT), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "HARMONIZE CHECK OK" in r.stdout
