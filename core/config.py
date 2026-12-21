"""Load and save the user's settings in ``config.json``."""

import json
from pathlib import Path
from typing import Any

CONFIG_FILE = Path("config.json")

DEFAULTS: dict[str, Any] = {
    "browser_type": "Firefox",
    "firefox_profile": "",
    "geckodriver_path": "",
    "brave_binary": "",
    "brave_profile": "",
    "chromedriver_path": "",
    "headless": False,
    "click_signin": True,
    "channel_max_lookback": 2190,
    "channel_min_views": 1000,
    "ka_top_videos": 5,
    "ka_min_views": 500,
    "ka_max_subs": 6000,
    "ka_similarity": 85,
    "ka_lookback_val": 7,
    "ka_lookback_unit": "Years",
}


def load_config() -> dict[str, Any]:
    """Return the saved settings merged over ``DEFAULTS``.

    Keys in the file that the app does not know are kept as they are.
    """
    if not CONFIG_FILE.exists():
        return dict(DEFAULTS)
    with CONFIG_FILE.open(encoding="utf-8") as f:
        return {**DEFAULTS, **json.load(f)}


def save_config(config: dict[str, Any]) -> None:
    """Write ``config`` to ``config.json``."""
    with CONFIG_FILE.open("w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)
