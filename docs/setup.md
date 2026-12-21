# Setup

## Requirements

- Python 3.10 or newer
- [uv](https://docs.astral.sh/uv/)
- Firefox, or Brave with a matching chromedriver
- geckodriver (Firefox only, optional)

## Install

```
uv sync
```

## Run

```
uv run streamlit run main.py
```

Streamlit serves the app on http://localhost:8501.

## Browser driver

For Firefox, Selenium Manager downloads a driver automatically if none is configured. To pin one, put the binary in `drivers/` (named `geckodriver.exe` on Windows) or set its path in Settings.

For Brave, download a chromedriver that matches your Brave version. Set the Brave binary path and the chromedriver path in Settings.

## Logged-in scraping

Set a Firefox or Brave profile path in Settings to reuse an existing profile. Close that browser first, or the profile will be locked.

## Files the app writes

- `config.json`: your settings, created by the Settings page.
- `output/`: CSV and Excel results.
- `logs/`: one log file per run. Empty files and files older than 7 days are deleted on the next run.

All three are git-ignored (`output` and `*.log` through the existing rules).

## Development

```
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
```

The tests cover the text parsers and the tag rules. They do not start a browser.

## Platform

Developed and tested on Windows. The default browser and driver paths are Windows paths. On Linux and macOS, set the paths in Settings or leave them empty so Selenium Manager finds a driver.
