"""Configuration and paths for AIYZEN."""
import json
import os
from pathlib import Path

DEFAULT_AGENT = "opencode run --agent build"


def home() -> Path:
    return Path(os.environ.get("AIYZEN_HOME", Path.home() / ".aiyzen")).expanduser()


def recon_base() -> Path:
    return Path(os.environ.get("AIYZEN_RECON", Path.home() / "recon")).expanduser()


def config_path() -> Path:
    return home() / "config.json"


def defaults() -> dict:
    return {
        "agent_cmd": os.environ.get("AIYZEN_AGENT_CMD", DEFAULT_AGENT),
        "max_rounds": 6,
        "max_minutes": 240,
        "phase_timeout": 3600,
        "platform": "hackerone",
        "vault": str(Path.home() / "Documents" / "Obsidian" / "Main"),
        "checkpoint": "normal",
        "base": str(recon_base()),
    }


def load() -> dict:
    data = defaults()
    if config_path().exists():
        try:
            data.update(json.loads(config_path().read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            pass
    return data


def save(data: dict) -> None:
    config_path().parent.mkdir(parents=True, exist_ok=True)
    config_path().write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def target_dir(target: str, base: str | None = None) -> Path:
    root = Path(base).expanduser() if base else recon_base()
    return root / target


def target_state(target: str, base: str | None = None) -> Path:
    return target_dir(target, base) / "state" / "aiyzen.json"


def load_target(target: str, base: str | None = None) -> dict:
    p = target_state(target, base)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {}


def save_target(target: str, data: dict, base: str | None = None) -> None:
    p = target_state(target, base)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
