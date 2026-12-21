# Usage

Run the app, pick a page in the sidebar, enter input, press the start button. Progress and logs show on the page. When the job ends, download the file or find it in `data/output/`.

## Niche to Title Finder

Enter one or more niches. For each, the tool searches `"How to" AND "<niche>"`, filters to videos, and collects titles that contain "how to" and the niche. Shorts, live streams and premieres are skipped. It also reads autocomplete suggestions. Choose CSV or Excel.

## Channel Scraper

Enter a channel handle (`mkbhd`) or URL. The tool checks that the channel exists, then reads its videos from newest to oldest. It keeps videos with "how to" in the title and at least the minimum views. It stops at the first video older than the lookback limit. Results export to Excel.

## Keyword Analyzer

Paste keywords or titles, or upload a `.csv` or `.xlsx` file with a `keyword` column. Each input is turned into a keyword and searched on YouTube. The top results are compared with it by shared words. Each input produces one row: the most viewed matching video, or the closest result if nothing matched.

The advanced settings set how many results to inspect, the minimum views, the minimum word similarity, the age limit and the duration limit. A value of 0 turns a limit off. "Max Channel Subs" skips videos from larger channels. A channel whose subscriber count could not be read is kept.

### Tags

| Tag | Condition |
| --- | --- |
| The Open Road | 0 matches |
| High Priority - 1 Match | 1 match |
| High Priority - 2 Match | 2 matches |
| 3 Match | 3 matches |
| Saturation | 4 or more matches |
| Saturation - High Demand | 4 or more matches, and every match has 1,000 or more views |
| Rejected | Nothing matched, so the closest result was used (added to the tag above) |
