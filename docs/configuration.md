# Configuration

The app reads no environment variables. All settings live in `config.json` in the working directory. The Settings page writes it. If the file is missing, the defaults from `core/config.py` apply.

| Key | Meaning |
| --- | --- |
| `browser_type` | `Firefox` or `Brave` |
| `firefox_profile` | Path to a Firefox profile folder, or empty |
| `geckodriver_path` | Path to geckodriver, or empty to use `drivers/geckodriver.exe` or `PATH` |
| `brave_binary` | Path to the Brave executable |
| `brave_profile` | Path to a Brave profile folder, or empty |
| `chromedriver_path` | Path to chromedriver, used for Brave |
| `headless` | Run the browser without a window |
| `click_signin` | Click the sign-in button when YouTube opens |
| `channel_max_lookback` | Channel Scraper: how far back to look, in days |
| `channel_min_views` | Channel Scraper: minimum views per video |
| `ka_top_videos` | Keyword Analyzer: search results to inspect per keyword |
| `ka_min_views` | Keyword Analyzer: minimum views for a match |
| `ka_max_subs` | Keyword Analyzer: subscriber threshold used by the tags |
| `ka_similarity` | Keyword Analyzer: minimum title similarity, in percent |
| `ka_lookback_val`, `ka_lookback_unit` | Keyword Analyzer: age limit for matches |
| `ka_dur_h`, `ka_dur_m`, `ka_dur_s` | Keyword Analyzer: duration limit |

The tool pages also save the values you enter there back to this file.
