"""Run the advisor-live package unit tests under pytest."""
import subprocess
import sys
from pathlib import Path


def test_advisor_live_unit():
    app = Path(__file__).resolve().parents[1] / "apps" / "advisor-live"
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(app / "tests")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
