"""The bulk-root loop must run in the current shell (process substitution), not a pipe."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_bulk_loop_not_in_subshell():
    text = (ROOT / "deploy" / "bin" / "opencode-snapshot-health.sh").read_text()
    assert "done < <(awk" in text
    assert "}' \"$LIST\" |\nwhile read -r root" not in text
