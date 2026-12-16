"""Every automation ships with the installer, so a new session and a new user get it."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "deploy" / "plugins"
CRON = ROOT / "deploy" / "cron" / "aiyzen.cron.template"
INSTALLER = ROOT / "scripts" / "install_automations.py"
BIN = ROOT / "deploy" / "bin"

EXPECTED_PLUGINS = {"auto-fallback.ts", "vault-autosync.ts", "advisor-feed.ts"}
EXPECTED_JOBS = {
    "mcp_guard_ensure.sh",
    "caido_start.sh",
    "sync-harnesses.sh",
    "hub_feeder.py",
    "skill_sync.py",
    "aiyzen-sync",
    "doctrine_guard.py",
}


def test_every_plugin_is_shipped():
    have = {p.name for p in PLUGINS.glob("*.ts")}
    missing = EXPECTED_PLUGINS - have
    assert not missing, f"plugins not shipped to new installs: {sorted(missing)}"


def test_cron_template_has_every_job():
    text = CRON.read_text(encoding="utf-8")
    missing = {j for j in EXPECTED_JOBS if j not in text}
    assert not missing, f"jobs missing from the cron template: {sorted(missing)}"


def test_cron_template_has_no_hardcoded_campaign():
    text = CRON.read_text(encoding="utf-8")
    assert "--target kraken" not in text
    assert "--auto" in text, "background jobs must scan campaigns, not one hardcoded target"


def test_keeper_scripts_are_shipped():
    for name in ("mcp_guard_ensure.sh", "caido_start.sh", "caido_login.sh", "sync-harnesses.sh"):
        assert (BIN / name).is_file(), name
    for name in ("aiyzen-sync", "opencode-snapshot-health.sh"):
        assert (BIN / name).is_file(), name


def test_snapshot_health_is_opt_out():
    src = INSTALLER.read_text(encoding="utf-8")
    assert "no-snapshot-health" in src
    assert "opencode-snapshot-health.sh" in CRON.read_text(encoding="utf-8")


def test_installer_installs_plugins_bin_and_cron():
    src = INSTALLER.read_text(encoding="utf-8")
    for needle in ('"deploy", "plugins"', '"deploy", "bin"', '"cron"'):
        assert needle in src or needle.replace('"', "") in src, needle
