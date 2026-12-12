"""The vault graph must pass a good vault and fail a broken one."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "vault_graph.py"

GOOD = """---
type: finding
engine_id: F1
status: confirmed
source: "captures/f1.txt"
evidence: "evidence/f1.txt"
root_cause: "[[Root Causes/RC1]]"
report: "[[Reports/R1]]"
---
# F1

[[Targets/t/Root Causes/RC1]] [[Targets/t/Reports/R1]] [[Targets/t/Evidence/Index]]
"""


def build(tmp):
    (tmp / "Targets/t/Root Causes").mkdir(parents=True)
    (tmp / "Targets/t/Reports").mkdir(parents=True)
    (tmp / "Targets/t/Evidence").mkdir(parents=True)
    (tmp / "Targets/t/Findings").mkdir(parents=True)
    (tmp / "Targets/t/Findings/F1.md").write_text(GOOD)
    (tmp / "Targets/t/Root Causes/RC1.md").write_text("---\ntype: root-cause\n---\n[[Targets/t/Findings/F1]]\n")
    (tmp / "Targets/t/Reports/R1.md").write_text("---\ntype: report\nfindings: [F1]\n---\n[[Targets/t/Findings/F1]]\n")
    (tmp / "Targets/t/Evidence/Index.md").write_text("---\ntype: evidence\n---\n[[Targets/t/Findings/F1]]\n")
    (tmp / "Targets/t/Overview.md").write_text("---\ntype: target\n---\n[[Targets/t/Findings/F1]]\n")


def run(tmp):
    return subprocess.run([sys.executable, str(SCRIPT), "--vault", str(tmp), "--check"],
                          capture_output=True, text=True)


def test_good_vault_passes(tmp_path):
    build(tmp_path)
    r = run(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "gaps=0" in r.stdout


def test_missing_provenance_fails(tmp_path):
    build(tmp_path)
    p = tmp_path / "Targets/t/Findings/F1.md"
    p.write_text(p.read_text().replace('evidence: "evidence/f1.txt"', ""))
    r = run(tmp_path)
    assert r.returncode == 1
    assert "finding-no-evidence" in (tmp_path / "vault-gaps.tsv").read_text()
