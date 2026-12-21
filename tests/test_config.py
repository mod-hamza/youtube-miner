from pathlib import Path

import pytest

from core import config


def test_save_and_load_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "data" / "config.json")
    assert config.load_config() == config.DEFAULTS
    config.save_config({"headless": True})
    loaded = config.load_config()
    assert loaded["headless"] is True
    assert loaded["browser_type"] == "Firefox"  # missing keys come from DEFAULTS
