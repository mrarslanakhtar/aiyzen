"""matrix_progress.py keeps the operator presentation format."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "matrix_progress.py"


def make_campaign(tmp_path):
    C = tmp_path / "acme"
    S = C / "state"
    V = C / "03_vaults" / "acme_obsidian_vault"
    S.mkdir(parents=True)
    (V / "Targets").mkdir(parents=True)
    (V / "Work Hub.md").write_text("hub\n")
    matrix = {"skills": ["s1", "s2"], "models": ["m1"],
              "matrix": {"s1": {"m1": {"status": "done"}}, "s2": {"m1": {"status": "pending"}}}}
    (S / "recon_matrix.json").write_text(json.dumps(matrix))
    (S / "model_pool.json").write_text(json.dumps(
        {"models": {"m1": {"status": "working", "last_probe": "2026-12-22T00:00:00"},
                    "m2": {"status": "dead"}}}))
    (S / "leads.jsonl").write_text('{"id": "l1"}\n{"id": "l2"}\n')
    (S / "lead_graph.json").write_text(json.dumps({"nodes": [{"id": "n1"}], "edges": [{"a": 1}]}))
    cp = {"ts": "2026-12-22T10:00:00Z", "vault_files": 1,
          "state_files": {"leads.jsonl": {"rows": 1}, "findings.jsonl": {"rows": 0},
                          "recon_matrix.json": {"sha256": "a" * 64}}}
    (S / "CHECKPOINT_pre_test.json").write_text(json.dumps(cp))
    return C


def test_presentation_format(tmp_path):
    C = make_campaign(tmp_path)
    r = subprocess.run([sys.executable, str(SCRIPT), "--campaign", str(C), "--no-brain"],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert out.startswith("MONITOR TICK (")
    assert "1. MATRIX: **1/2** terminal" in out
    assert "Lanes **1/2** primary working" in out
    assert "2. COMPARISON TABLE (checkpoint aaaaaaaaaaaaaaaa, 2026-12-22 10:00Z" in out
    assert "| Metric | Before | Now | Delta |" in out
    assert "| Leads (brain) | 1 |" in out
    assert "| **Escalation gaps (key marker)** | - | **0** | - |" in out
    assert out.rstrip().splitlines()[-1] in (
        "Koi stall ya backend mismatch nahi - runner alive, cells advance ho rahe hain.",
        "ATTENTION: runner band hai magar pending cells bache hain - bounded run relaunch karo.",
        "Matrix complete - koi pending cell nahi.")


def test_read_only_and_missing_campaign(tmp_path):
    C = make_campaign(tmp_path)
    before = sorted(p.as_posix() for p in C.rglob("*"))
    r = subprocess.run([sys.executable, str(SCRIPT), "--campaign", str(C), "--no-brain"],
                       capture_output=True, text=True, timeout=120)
    after = sorted(p.as_posix() for p in C.rglob("*"))
    assert r.returncode == 0
    assert before == after, "matrix_progress must not write to the campaign"
