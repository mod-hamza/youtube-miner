# youtube-miner

A Streamlit app for YouTube research. It drives a real browser with Selenium to find "How to" video titles for a niche, list a channel's "How to" videos, and rate keywords by how crowded their search results are.

## Run it

Windows only. You need Python 3.10 or newer, [uv](https://docs.astral.sh/uv/), and Firefox (or Brave).

```
uv sync
uv run streamlit run main.py
```

The app opens at http://localhost:8501. Open the Settings page first if the browser or driver is not in a standard location. Details are in [docs/setup.md](docs/setup.md).

## Tools

- Niche to Title Finder: collects long-form "How to" titles and autocomplete terms for each niche.
- Channel Scraper: lists "How to" videos from one channel that pass a minimum view count and age limit.
- Keyword Analyzer: searches YouTube for each keyword or title and tags it by competition. See [docs/usage.md](docs/usage.md).

Results download as CSV or Excel. Files are also written to `data/output/`.

## Stack

Python, Streamlit, Selenium, pandas, openpyxl. No database and no API keys.

## Layout

```
main.py            Streamlit entry point and page navigation
ui/                One module per page
core/              Config, browser base class, background job runner, logging, shared YouTube actions
tools/             Selenium scrapers, one folder per tool
.streamlit/        Streamlit theme
drivers/           Put geckodriver or chromedriver here (not tracked)
docs/              Setup, architecture, configuration, usage
tests/             Parser and tag tests
```

## Notes

This tool scrapes the YouTube web pages. Automated access may break when YouTube changes its markup and may go against YouTube's terms of service. Use it at your own risk.

## License

MIT. See [LICENSE](LICENSE).
