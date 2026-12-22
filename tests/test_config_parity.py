"""The system and user OpenCode configs must not drift (auto-skips on CI)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_config_parity():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "config_parity.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
