"""peer_brain_sync: pushes state/vault to the peer snapshot, pulls peer leads
into a deduped delta and new in-scope frontier hosts, with per-task isolation."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "peer_brain_sync.py"


def _campaign(tmp_path):
    camp = tmp_path / "recon" / "t1"
    st = camp / "state"
    st.mkdir(parents=True)
    (st / "scope.json").write_text(json.dumps({"in_scope": {"domains": ["kraken.com", "payward.com"]}}))
    (st / "leads.jsonl").write_text(json.dumps({"kind": "surface", "value": "https://www.kraken.com/x"}) + "\n")
    (st / "findings.jsonl").write_text(json.dumps({"id": "F-1", "fid": "F-1", "host": "api.kraken.com"}) + "\n")
    (st / "frontier.jsonl").write_text(json.dumps({"host": "known.kraken.com"}) + "\n")
    vault = tmp_path / "recon" / "03_vaults" / "t1_obsidian_vault"
    (vault / "Targets" / "t1").mkdir(parents=True)
    (vault / "Targets" / "t1" / "note.md").write_text("# note\n")
    (vault / "Brain").mkdir()
    (vault / "Brain" / "TOP.md").write_text("# TOP\n")
    (vault / "Brain" / "hub.duckdb").write_text("live-db-must-not-copy")
    peer = tmp_path / "peer" / "task1"
    (peer / "lead-brain").mkdir(parents=True)
    recs = [
        {"host": "www.kraken.com", "title": "already in our brain"},
        {"host": "new.kraken.com", "title": "new in-scope host", "vulnclass": "AUTH_SESSION"},
        {"host": "outside.example.org", "title": "out of scope host"},
    ]
    (peer / "lead-brain" / "lead_db.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    return camp, peer


def _run(tmp_path, peer, *extra):
    return subprocess.run([sys.executable, str(SCRIPT), "--target", "t1", "--base", str(tmp_path / "recon"),
                           "--peer-dir", str(peer), "--peer-subdir", "t1", *extra],
                          capture_output=True, text=True)


def test_push_and_pull(tmp_path):
    camp, peer = _campaign(tmp_path)
    r = _run(tmp_path, peer)
    assert r.returncode == 0, r.stderr
    snap = peer / "t1"
    assert (snap / "01_recon/state/leads.jsonl").is_file()
    assert (snap / "01_recon/state/findings.jsonl").is_file()
    vault_copy = snap / "03_vaults/t1_obsidian_vault"
    assert (vault_copy / "Targets/t1/note.md").is_file()
    assert (vault_copy / "Brain/TOP.md").is_file()
    assert not (vault_copy / "Brain/hub.duckdb").exists()  # live DB never mirrored
    delta = [json.loads(l) for l in (camp / "state/peer_sync/delta_latest.jsonl").read_text().splitlines()]
    hosts = {d.get("host") for d in delta}
    assert hosts == {"new.kraken.com", "outside.example.org"}  # matched record excluded
    frontier = [json.loads(l)["host"] for l in (camp / "state/frontier.jsonl").read_text().splitlines()]
    assert "new.kraken.com" in frontier
    assert "outside.example.org" not in frontier  # scope filter
    assert (camp / "state/peer_sync/sync.log").is_file()


def test_pull_is_deduped(tmp_path):
    camp, peer = _campaign(tmp_path)
    assert _run(tmp_path, peer).returncode == 0
    n1 = len((camp / "state/frontier.jsonl").read_text().splitlines())
    assert _run(tmp_path, peer).returncode == 0
    n2 = len((camp / "state/frontier.jsonl").read_text().splitlines())
    assert n1 == n2  # second run adds no duplicate host


def test_subdir_escape_refused(tmp_path):
    _camp, peer = _campaign(tmp_path)
    r = subprocess.run([sys.executable, str(SCRIPT), "--target", "t1", "--base", str(tmp_path / "recon"),
                        "--peer-dir", str(peer), "--peer-subdir", "../escape"],
                       capture_output=True, text=True)
    assert r.returncode != 0
    assert "escapes" in (r.stdout + r.stderr)
