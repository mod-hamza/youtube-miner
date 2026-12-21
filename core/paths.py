"""Where the app keeps its files: one ``data/`` folder in the project root."""

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
CONFIG_FILE = DATA_DIR / "config.json"
OUTPUT_DIR = DATA_DIR / "output"
LOG_DIR = DATA_DIR / "logs"
DRIVERS_DIR = PROJECT_DIR / "drivers"
