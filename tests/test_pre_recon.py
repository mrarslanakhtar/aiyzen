"""Fresh install -> before recon: agent command, cwd, env keys, recon tools."""
import importlib.util
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_default_agent_cmd_auto_approves_and_matches_loop():
    cfg = (ROOT / "aiyzen" / "config.py").read_text(encoding="utf-8")
    assert 'DEFAULT_AGENT = "opencode run --agent build --auto"' in cfg
    loop = (ROOT / "scripts" / "campaign_loop.py").read_text(encoding="utf-8")
    assert "--agent build --auto" in loop


def test_campaign_agent_runs_inside_campaign_dir():
    loop = (ROOT / "scripts" / "campaign_loop.py").read_text(encoding="utf-8")
    assert "subprocess.run(cmdv + [prompt]" in loop
    assert re.search(r"subprocess\.run\(cmdv \+ \[prompt\].*cwd=d", loop)


def test_bugcrowd_fetch_reads_aiyzen_env_file():
    spec = importlib.util.spec_from_file_location("bugcrowd_fetch", ROOT / "scripts" / "bugcrowd_fetch.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "env").write_text("BUGCROWD_API_TOKEN=Token test:value\n", encoding="utf-8")
        old_home, old_tok = os.environ.get("AIYZEN_HOME"), os.environ.pop("BUGCROWD_API_TOKEN", None)
        os.environ["AIYZEN_HOME"] = td
        try:
            mod.load_aiyzen_env()
            assert os.environ.get("BUGCROWD_API_TOKEN") == "Token test:value"
        finally:
            if old_home is None:
                os.environ.pop("AIYZEN_HOME", None)
            else:
                os.environ["AIYZEN_HOME"] = old_home
            if old_tok is None:
                os.environ.pop("BUGCROWD_API_TOKEN", None)
            else:
                os.environ["BUGCROWD_API_TOKEN"] = old_tok


def test_installer_exports_root_and_sources_env_and_installs_tools():
    sh = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert "AIYZEN_ROOT" in sh and "install_recon_tools.sh" in sh
    assert "aiyzen_launcher.sh" in sh
    launcher = (ROOT / "scripts" / "aiyzen_launcher.sh").read_text(encoding="utf-8")
    assert 'if [ -f "$AIYZEN_HOME/env" ]' in launcher
    assert 'AIYZEN_ROOT="${AIYZEN_ROOT:-$AIYZEN_HOME}"' in launcher
    tools = (ROOT / "scripts" / "install_recon_tools.sh")
    assert tools.is_file()
    text = tools.read_text(encoding="utf-8")
    for t in ("subfinder", "dnsx", "httpx", "naabu", "katana", "tlsx", "asnmap", "mapcidr", "waybackurls", "gau",
              "cdncheck", "uncover", "nuclei", "urlfinder", "chaos", "gospider", "subjs", "unfurl", "findomain", "gowitness", "amass"):
        assert t in text, t
    assert "crontab" in sh and "service cron start" in sh
    cli = (ROOT / "aiyzen" / "cli.py").read_text(encoding="utf-8")
    assert "hub_feeder.py" in cli and "--auto" in cli and "--ensure" in cli
    assert "install_recon_tools.sh" in (ROOT / "scripts" / "verify_install.py").read_text(encoding="utf-8")


def test_env_example_has_bugcrowd_token():
    env = (ROOT / "deploy" / "env.example").read_text(encoding="utf-8")
    assert "BUGCROWD_API_TOKEN=" in env
    assert "HACKER_API_TOKEN=" in env
