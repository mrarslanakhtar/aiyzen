"""Configuration and paths for AIYZEN."""
from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_AGENT = "opencode run --agent build --auto"


def home() -> Path:
    env = os.environ.get("AIYZEN_HOME")
    if env:
        return Path(env).expanduser()
    p = Path.home() / ".aiyzen"
    if p.exists():
        return p
    # pip install: the engine data lives under <prefix>/share/aiyzen
    try:
        import sysconfig
        inst = Path(sysconfig.get_path("data")) / "share" / "aiyzen"
        if (inst / "scripts").is_dir():
            return inst
    except Exception:
        pass
    return p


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
        "vault": str(Path.home() / ".aiyzen" / "aiyzen-vault"),
        "checkpoint": "normal",
        "base": str(recon_base()),
        "bases": {},
    }


def load() -> dict:
    data = defaults()
    p = config_path()
    if p.exists():
        try:
            data.update(json.loads(p.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            # Do not silently discard a corrupt user config: back it up and warn,
            # so the next save does not overwrite the old file without a trace.
            import shutil as _sh
            import sys as _sys
            bak = p.with_suffix(p.suffix + ".corrupt.bak")
            try:
                _sh.copy2(p, bak)
            except OSError:
                bak = None
            print(f"warning: config {p} is corrupt; defaults in use"
                  + (f"; backup at {bak}" if bak else ""), file=_sys.stderr)
    return data


def save(data: dict) -> None:
    config_path().parent.mkdir(parents=True, exist_ok=True)
    config_path().write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def resolve_base(target: str, base: str | None = None) -> Path:
    """Pick the directory the engagement lives in.

    Order: explicit --base, config bases map, an existing ~/ <target> dir,
    then the configured base, then ~/recon.
    """
    if base:
        return Path(base).expanduser()
    data = load()
    bases = data.get("bases", {}) or {}
    if target in bases:
        return Path(bases[target]).expanduser()
    cand = Path.home() / target
    if cand.is_dir():
        return cand.parent
    cfg_base = data.get("base")
    if cfg_base:
        return Path(cfg_base).expanduser()
    return recon_base()


def target_dir(target: str, base: str | None = None) -> Path:
    return resolve_base(target, base) / target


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
