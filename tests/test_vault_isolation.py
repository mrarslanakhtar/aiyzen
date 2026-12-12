"""A vault is a project boundary: nested, shared and multi-target vaults are refused."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_vault_isolation.py"


def run(vault, target="acme"):
    return subprocess.run([sys.executable, str(SCRIPT), "--vault", str(vault), "--target", target],
                          capture_output=True, text=True)


def test_clean_sibling_vault_passes(tmp_path):
    v = tmp_path / "acme_obsidian_vault"
    (v / "Targets" / "acme").mkdir(parents=True)
    r = run(v)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "isolated" in r.stdout


def test_nested_vault_is_refused(tmp_path):
    parent = tmp_path / "project"
    (parent / ".obsidian").mkdir(parents=True)
    v = parent / "acme_obsidian_vault"
    v.mkdir()
    r = run(v)
    assert r.returncode == 1
    assert "nested" in r.stdout


def test_second_target_is_refused(tmp_path):
    v = tmp_path / "acme_obsidian_vault"
    (v / "Targets" / "acme").mkdir(parents=True)
    (v / "Targets" / "rapyd").mkdir()
    r = run(v)
    assert r.returncode == 1
    assert "another target" in r.stdout


def test_wrong_name_is_refused(tmp_path):
    v = tmp_path / "acme-vault"
    v.mkdir()
    r = run(v)
    assert r.returncode == 1
    assert "_obsidian_vault" in r.stdout
