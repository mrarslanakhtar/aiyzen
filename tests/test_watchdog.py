"""The watchdog must catch an orphan lead and a one-attempt intent."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "watchdog.py"


def build(tmp):
    (tmp / "state").mkdir(parents=True)
    (tmp / "state/facts.jsonl").write_text("\n".join(json.dumps(x) for x in [
        {"id": "3019", "status": "lead", "text": "admin register accepts role"},
        {"id": "3040", "status": "lead", "text": "storefront write surface"},
    ]) + "\n")
    (tmp / "state/loop.jsonl").write_text("\n".join(json.dumps(x) for x in [
        {"id": "3031", "status": "done", "attempts": 1, "text": "admin probe"},
        {"id": "3050", "status": "running", "attempts": 4, "text": "loop on 3019"},
    ]) + "\n")


def test_watchdog_finds_orphan_and_shallow(tmp_path):
    build(tmp_path)
    r = subprocess.run([sys.executable, str(SCRIPT), "--dir", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "orphans=1" in r.stdout   # 3040; 3019 is referenced by text
    assert "single_attempt=1" in r.stdout  # 3031; 3050 has 4
    queue = (tmp_path / "audit/watchdog-launch.jsonl").read_text()
    assert "3040" in queue and "3031" in queue
    assert "3019" not in queue.replace("3031", "")


def test_watchdog_reads_tab_separated_loop(tmp_path):
    # state_log.py writes loop.jsonl as TSV; the watchdog must still see it.
    (tmp_path / "state").mkdir()
    (tmp_path / "state/loop.jsonl").write_text("3060\tdone\n3070\tdone\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--dir", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "single_attempt=2" in r.stdout
