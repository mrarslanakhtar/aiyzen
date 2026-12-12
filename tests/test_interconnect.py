"""The engine graph must stay connected: routing, inputs, categories, handoffs."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_interconnect_clean():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_interconnect.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "hard=0" in r.stdout
