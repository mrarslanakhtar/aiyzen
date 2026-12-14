"""One plugin, one source: the shipped copies must never drift silently."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_advisor_feed_copies_identical():
    canonical = (ROOT / "plugins" / "advisor-feed.ts").read_bytes()
    for rel in ("deploy/plugins/advisor-feed.ts", "apps/advisor-live/plugin/advisor-feed.ts"):
        assert (ROOT / rel).read_bytes() == canonical, f"{rel} drifted from plugins/advisor-feed.ts"


def test_vault_autosync_copies_identical():
    canonical = (ROOT / "plugins" / "vault-autosync.ts").read_bytes()
    assert (ROOT / "deploy/plugins/vault-autosync.ts").read_bytes() == canonical
