# Architecture

```
Streamlit page (ui/)  ->  JobManager (core/job_manager.py)  ->  scraper (tools/)  ->  Selenium browser
                                        |
                                        +-> pandas export to data/output/
```

- `main.py` registers the pages and runs the selected one.
- Each module in `ui/` draws one page. Pages keep their `JobManager` in `st.session_state`, so a run survives Streamlit reruns.
- `JobManager` runs one scraping job in a background thread. It tracks status, progress and a log, supports stop, and writes the CSV or Excel file when the job ends.
- `core/browser.py` has `BrowserScraper`, the base class for the three tools. It reads the config and starts or closes Firefox or Brave.
- Each class in `tools/` extends `BrowserScraper` and does one kind of scraping.
- `core/youtube_actions.py` holds the search, filter and channel-read helpers shared by the tools. `core/utils.py` parses view counts and ages and turns a title into a search keyword. `core/logger.py` sets up per-run log files.
- `core/config.py` loads and saves `data/config.json`. `core/paths.py` defines where every file lives.

YouTube's page layout is read through XPath constants near the top of each tool module and in `core/youtube_actions.py`. When YouTube changes its markup, those are the lines to update.
