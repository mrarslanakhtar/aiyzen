"""File-write candidates from corpus and vault become RCE leads."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "rce_leads.py"


def test_collects_write_candidates(tmp_path):
    (tmp_path / "urls").mkdir()
    (tmp_path / "historical").mkdir()
    (tmp_path / "historical/legacy.tsv").write_text(
        "rank\tscore\tarchived_only\thost\tendpoint\tclass\tnext_skill\n"
        "1\t9\t1\tx.example\thttps://x.example/export?filename=b.txt\tlegacy-api/upload\thunt-file-upload\n")
    (tmp_path / "urls/clean.txt").write_text(
        "https://x.example/upload/avatar\n"
        "https://x.example/export?filename=a.txt\n"
        "https://x.example/report/render?template=a\n"
        "https://x.example/about\n")
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "note.md").write_text("see https://x.example/download?file=../../etc/passwd\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--dir", str(tmp_path),
                        "--vault", str(vault), "--write"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = [json.loads(l) for l in (tmp_path / "state/rce/leads.jsonl").read_text().splitlines()]
    owners = {x["next_skill"] for x in rows}
    assert "hunt-file-upload" in owners
    assert "hunt-rce" in owners or "hunt-ssti" in owners
    assert all("about" not in x["endpoint"] for x in rows)
    assert any("template" in x["endpoint"] for x in rows)
