"""escalation_log: a proven_p1 needs a verify artifact that actually says PASS."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "escalation_log.py"


def run(tmp_path, *args):
    env = dict(os.environ, HOME=str(tmp_path))
    return subprocess.run([sys.executable, str(SCRIPT), "--target", "t",
                           "--base", str(tmp_path / "recon"), *args],
                          capture_output=True, text=True, env=env)


def test_verify_artifact_requires_a_pass_verdict(tmp_path):
    (tmp_path / "recon" / "t" / "state").mkdir(parents=True)
    art = tmp_path / "verification.json"
    art.write_text('{"gate": "reachability"}\n', encoding="utf-8")
    common = ("--finding", "F-1", "--premise", "identity", "--test", "replay the token",
              "--result", "total_kill", "--evidence", "req/resp pair",
              "--verify-artifact", str(art))
    r = run(tmp_path, *common)
    assert r.returncode == 3
    assert "verdict" in r.stdout.lower()
    # a non-empty file alone is not proof
    art.write_text("x" * 40, encoding="utf-8")
    assert run(tmp_path, *common).returncode == 3
    art.write_text('{"verdict": "PASS", "owner_skill": "hunt-ato"}\n', encoding="utf-8")
    r = run(tmp_path, *common)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "end_state=proven_p1" in r.stdout
