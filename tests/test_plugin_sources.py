"""One plugin, one source: the shipped copies must never drift silently."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_vault_autosync_copies_identical():
    canonical = (ROOT / "plugins" / "vault-autosync.ts").read_bytes()
    assert (ROOT / "deploy/plugins/vault-autosync.ts").read_bytes() == canonical
