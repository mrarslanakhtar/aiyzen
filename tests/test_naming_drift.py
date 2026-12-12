"""Skills and scripts must not drift back to report.md or a shared vault."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_naming_drift_clean():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_naming_drift.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "clean" in r.stdout
