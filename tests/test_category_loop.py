"""category_loop: --base campaigns are drivable, state is atomic, bogus skills are rejected."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "category_loop.py"


def run(home, *args):
    env = dict(os.environ, HOME=str(home))
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, env=env)


def test_base_campaign_init_next_advance(tmp_path):
    base = tmp_path / "proj"
    r = run(tmp_path, "init", "--category", "recon", "--target", "demo", "--base", str(base))
    assert r.returncode == 0, r.stderr
    state = base / "demo" / "state" / "category_loop.json"
    assert state.is_file()
    # the loop must not depend on ~/recon when --base is given
    assert not (tmp_path / "recon" / "demo").exists()

    r = run(tmp_path, "next", "--target", "demo", "--base", str(base))
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["action"] == "launch_parallel"
    st = json.loads(state.read_text())
    assert st["pending_batch"] == sum(len(b["skills"]) for b in out["batches"])
    assert st["pending_batch"] > 0

    r = run(tmp_path, "advance", "--target", "demo", "--base", str(base),
            "--result", "ok", "--next-skill", "hunt-ssrf")
    assert r.returncode == 0, r.stderr
    st = json.loads(state.read_text())
    assert st["advances"] == 1
    assert st["last_next_skill"] == "hunt-ssrf"


def test_bogus_next_skill_rejected_without_writing(tmp_path):
    base = tmp_path / "proj"
    assert run(tmp_path, "init", "--target", "demo", "--base", str(base)).returncode == 0
    r = run(tmp_path, "advance", "--target", "demo", "--base", str(base),
            "--result", "ok", "--next-skill", "totally-bogus-skill")
    assert r.returncode == 2
    assert "unknown skill" in r.stderr
    st = json.loads((base / "demo" / "state" / "category_loop.json").read_text())
    assert "last_next_skill" not in st
    assert not (base / "demo" / "state" / "lead_status.jsonl").exists()


def test_brief_reports_campaign_vault(tmp_path):
    base = tmp_path / "proj"
    assert run(tmp_path, "init", "--target", "demo", "--base", str(base)).returncode == 0
    r = run(tmp_path, "brief", "--target", "demo", "--base", str(base))
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["vault"] == str(base / "demo" / "03_vaults" / "demo_obsidian_vault")
