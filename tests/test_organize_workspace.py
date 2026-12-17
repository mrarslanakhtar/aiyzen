"""Workspace organizer: dry run, apply, vault move, reference update."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "organize_workspace.py"


def build(tmp):
    (tmp / "memory").mkdir()
    (tmp / "working").mkdir()
    (tmp / "archives").mkdir()
    (tmp / "proj_obsidian_vault" / ".obsidian").mkdir(parents=True)
    (tmp / "AGENTS.md").write_text("Daily notes: `memory/YYYY-MM-DD.md`\n")
    (tmp / "README.md").write_text("root file must stay\n")


def run(tmp, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--dir", str(tmp), *args],
                          capture_output=True, text=True)


def test_dry_run_moves_nothing(tmp_path):
    build(tmp_path)
    r = run(tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "memory").is_dir()
    assert "move memory/ -> 00_memory/" in r.stdout
    assert "dry run" in r.stdout


def test_apply_numbers_and_maps(tmp_path):
    build(tmp_path)
    r = run(tmp_path, "--apply")
    assert r.returncode == 0, r.stderr
    for d in ("00_memory", "01_working", "09_archives", "03_vaults/proj_obsidian_vault"):
        assert (tmp_path / d).is_dir(), d
    assert not (tmp_path / "memory").exists()
    assert (tmp_path / "README.md").exists()
    assert "00_memory/" in (tmp_path / "AGENTS.md").read_text()
    pm = (tmp_path / "PATH-MAP.md").read_text()
    assert "memory/" in pm and "00_memory/" in pm


def test_unknown_directory_is_left(tmp_path):
    build(tmp_path)
    (tmp_path / "mystery").mkdir()
    r = run(tmp_path, "--apply")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "mystery").is_dir()
    assert "leave mystery/" in r.stdout


def test_odd_reports_name_becomes_10_reports(tmp_path):
    (tmp_path / "01_reports").mkdir()
    (tmp_path / "working").mkdir()
    r = run(tmp_path, "--apply")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "10_reports").is_dir()
    assert not (tmp_path / "01_reports").exists()


def test_nested_reports_is_lifted_to_root(tmp_path):
    (tmp_path / "working" / "reports").mkdir(parents=True)
    r = run(tmp_path, "--apply")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "10_reports").is_dir()
    assert not (tmp_path / "01_working" / "reports").exists()


def test_vault_and_memory_reports_are_not_lifted(tmp_path):
    vault = tmp_path / f"{tmp_path.name}_obsidian_vault"
    (vault / "Reports").mkdir(parents=True)
    (vault / ".obsidian").mkdir()
    (tmp_path / "00_memory" / "reports").mkdir(parents=True)
    r = run(tmp_path, "--apply")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "03_vaults" / vault.name / "Reports").is_dir()
    assert (tmp_path / "00_memory" / "reports").is_dir()
    assert not (tmp_path / "10_reports").exists()


def test_numbered_vault_is_never_numbered(tmp_path):
    (tmp_path / "08_vault" / "Reports").mkdir(parents=True)
    (tmp_path / "08_vault" / ".obsidian").mkdir()
    (tmp_path / "working").mkdir()
    r = run(tmp_path, "--apply")
    assert r.returncode == 0, r.stderr
    want = tmp_path / "03_vaults" / f"{tmp_path.name}_obsidian_vault"
    assert want.is_dir(), r.stdout
    assert (want / "Reports").is_dir()
    assert not (tmp_path / "08_vault").exists()
    assert "08_vault/" in (tmp_path / "PATH-MAP.md").read_text()
