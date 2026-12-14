"""config.home resolution and the pip-install engine data contract."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aiyzen import config  # noqa: E402


def test_home_env_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("AIYZEN_HOME", str(tmp_path / "custom"))
    assert config.home() == tmp_path / "custom"


def test_home_prefers_existing_dot_aiyzen(tmp_path, monkeypatch):
    monkeypatch.delenv("AIYZEN_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / ".aiyzen").mkdir()
    assert config.home() == tmp_path / ".aiyzen"


def test_pyproject_ships_engine_data():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.setuptools.data-files]" in text
    assert '"share/aiyzen/scripts"' in text
    assert '"share/aiyzen/deploy/config"' in text
