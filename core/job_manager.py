"""Background job runner used by the Streamlit pages.

One ``JobManager`` runs one scraping job at a time in a daemon thread. The page
polls its public attributes (``status``, ``progress``, ``logs``, ``results``,
``output_file``, ``error``) on each Streamlit rerun.
"""

import datetime
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd

from core.browser import BrowserScraper
from core.paths import OUTPUT_DIR
from tools.channel_scraper.channel_scraper import ChannelScraper
from tools.keyword_analyzer.keyword_analyzer import KeywordAnalyzer
from tools.niche_title_finder.niche_title_scraper import YouTubeNicheTitleScraper

MAX_LOG_LINES = 100

KEYWORD_COLUMNS = [
    "Input Title",
    "Title Found",
    "Views",
    "Channel Name",
    "Subs",
    "Age",
    "Duration",
    "Matches",
    "Search Position",
    "Tags",
]


def _output_path(prefix: str, extension: str) -> Path:
    """Return a timestamped path inside ``data/output/``, creating the folder."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    return OUTPUT_DIR / f"{prefix}_{stamp}.{extension}"


class JobManager:
    """Runs one scraping job at a time and exposes its state to the UI."""

    def __init__(self) -> None:
        self.thread: threading.Thread | None = None
        self.is_running = False
        self.progress = 0
        self.status = ""
        self.results: list[Any] = []
        self.current_niche = ""
        self.output_file: str | None = None
        self.should_stop = False
        self.error: str | None = None
        self.logs: list[str] = []

    def add_log(self, message: str) -> None:
        """Append a timestamped line, keeping only the newest ``MAX_LOG_LINES``."""
        self.logs.append(f"{time.strftime('%H:%M:%S')} - {message}")
        if len(self.logs) > MAX_LOG_LINES:
            self.logs.pop(0)

    def reset_state(self) -> None:
        """Clear results, logs and status so the page can start fresh."""
        self.results = []
        self.logs = []
        self.status = ""
        self.error = None
        self.output_file = None
        self.progress = 0
        self.is_running = False

    def stop_scraping(self) -> None:
        """Ask the running job to stop at its next check."""
        self.should_stop = True
        self.add_log("Stopping...")

    def _start(self, status: str, work: Callable[[], None]) -> None:
        """Reset state and run ``work`` in a thread. Does nothing if a job is running."""
        if self.is_running:
            return
        self.should_stop = False
        self.reset_state()
        self.status = status
        self.is_running = True
        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()

    def _run(self, make_scraper: Callable[[], BrowserScraper], work: Callable[[Any], None]) -> None:
        """Create the scraper, run ``work`` with it, record any error, close the browser."""
        scraper = None
        try:
            scraper = make_scraper()
            work(scraper)
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            self.status = "Failed"
            self.add_log(f"Error: {self.error}")
        finally:
            self.is_running = False
            if scraper:
                self.add_log("Closing browser...")
                try:
                    scraper.close_driver()
                except Exception as e:
                    self.add_log(f"Could not close browser: {e}")

    def _open(self, scraper: BrowserScraper) -> bool:
        """Start the browser and open YouTube. Returns False if the user stopped the job."""
        scraper.initialize_driver()
        if self.should_stop:
            self.status = "Stopped"
            return False
        self.status = "Opening YouTube..."
        self.add_log("Opening YouTube...")
        scraper.open_youtube()
        return True

    # Niche to title finder

    def start_scraping(
        self,
        niches: list[str],
        max_videos: int,
        output_format: str,
        geckodriver_path: str | None = None,
    ) -> None:
        """Collect "How to" titles for each niche and export CSV or Excel."""

        def work() -> None:
            self._run(
                lambda: YouTubeNicheTitleScraper(geckodriver_path=geckodriver_path),
                lambda s: self._niche_job(s, niches, max_videos, output_format),
            )

        self._start("Starting...", work)

    def _niche_job(
        self,
        scraper: YouTubeNicheTitleScraper,
        niches: list[str],
        max_videos: int,
        output_format: str,
    ) -> None:
        self.status = "Initializing..."
        self.add_log("Initializing scraper...")
        if not self._open(scraper):
            return
        self.progress = 10

        span = 80.0 / max(len(niches), 1)
        for idx, niche in enumerate(niches):
            if self.should_stop:
                break
            self.current_niche = niche
            self.status = f"Scraping niche: {niche}"
            self.add_log(f"Scraping niche {idx + 1}/{len(niches)}: {niche}")
            base = 10.0 + idx * span
            self.progress = int(base)
            found = 0

            def on_video(video: dict[str, Any], niche: str = niche, base: float = base) -> None:
                nonlocal found
                found += 1
                self.status = (
                    f"Scraping {niche}: {found}/{max_videos} - Found: {video['title'][:40]}..."
                )
                self.progress = int(base + min(found / max_videos, 1.0) * span)

            result = scraper.scrape_niche_titles(
                niche, max_videos=max_videos, on_video_found=on_video
            )
            self.results.append(result)
            self.add_log(f"Found {len(result['titles'])} videos for '{niche}'")

        if self.should_stop:
            self.status = "Stopped"
            self.add_log("Scraping stopped by user.")
        elif self.results:
            self.status = "Exporting results..."
            self.add_log(f"Exporting results to {output_format.upper()}...")
            self.progress = 90
            if output_format == "excel":
                path = _output_path("youtube_titles", "xlsx")
                rows = [
                    {
                        "niche": res["niche"],
                        "keyword": video.get("keyword", ""),
                        "title": video["title"],
                        "url": video["url"],
                        "duration": video["duration"],
                    }
                    for res in self.results
                    for video in res["titles"]
                ]
                pd.DataFrame(rows).to_excel(path, index=False)
                self.output_file = str(path)
            else:
                path = _output_path("youtube_titles", "csv")
                self.output_file = scraper.export_to_csv(self.results, str(path))
            self.status = "Completed"
            self.add_log("Scraping completed successfully!")
            self.progress = 100

    # Channel scraper

    def start_channel_scraping(
        self,
        handle: str,
        min_views: int = 1000,
        max_lookback: int = 30,
        max_subs: int = 100000,
        geckodriver_path: str | None = None,
    ) -> None:
        """List a channel's videos that pass the view and age limits and export Excel.

        ``max_subs`` is accepted for the UI but not used by the scraper yet.
        """

        def work() -> None:
            self._run(
                lambda: ChannelScraper(geckodriver_path=geckodriver_path),
                lambda s: self._channel_job(s, handle, min_views, max_lookback, max_subs),
            )

        self._start("Starting Channel Scraper...", work)

    def _channel_job(
        self,
        scraper: ChannelScraper,
        handle: str,
        min_views: int,
        max_lookback: int,
        max_subs: int,
    ) -> None:
        self.status = "Initializing..."
        self.add_log(f"Initializing channel scraper for @{handle}...")
        self.add_log(
            f"Settings: Min Views={min_views}, Lookback={max_lookback} days, Max Subs={max_subs}"
        )
        scraper.initialize_driver()
        self.progress = 20
        if self.should_stop:
            self.status = "Stopped"
            self.progress = 0
            self.add_log("Stop requested, closing browser...")
            return

        self.status = f"Scraping channel @{handle}..."
        self.add_log(f"Starting scrape for @{handle}...")
        min_date = datetime.date.today() - datetime.timedelta(days=max_lookback)
        self.results = scraper.scrape_videos(handle, min_views, min_date)
        self.add_log(f"Scraping finished. Found {len(self.results)} videos.")
        self.progress = 100

        if self.results:
            self.status = "Exporting results..."
            self.add_log("Exporting results to Excel...")
            safe_handle = "".join(c for c in handle if c.isalnum() or c in "-_").strip()
            path = _output_path(f"channel_{safe_handle}", "xlsx")
            rows = [
                {
                    "Keyword": video.get("keyword", ""),
                    "Title": video.get("title", ""),
                    "Views": video.get("views", 0),
                    "Uploaded": video.get("age", ""),
                }
                for video in self.results
            ]
            pd.DataFrame(rows).to_excel(path, index=False)
            self.output_file = str(path)
            self.add_log(f"Exported to {path.name}")
        self.status = "Completed"

    # Keyword analyzer

    def start_keyword_analysis(
        self,
        keywords: list[str],
        params: dict[str, Any],
        output_format: str,
        geckodriver_path: str | None = None,
    ) -> None:
        """Analyze each keyword's competition and export CSV or Excel.

        ``params`` holds the analyzer limits: ``max_videos``, ``similarity_threshold``,
        ``min_views``, ``max_subs``, ``max_age_days`` and ``max_duration_seconds``.
        """

        def work() -> None:
            self._run(
                lambda: KeywordAnalyzer(geckodriver_path=geckodriver_path),
                lambda s: self._keyword_job(s, keywords, params, output_format),
            )

        self._start("Starting Keyword Analysis...", work)

    def _keyword_job(
        self,
        analyzer: KeywordAnalyzer,
        keywords: list[str],
        params: dict[str, Any],
        output_format: str,
    ) -> None:
        self.status = "Initializing..."
        self.add_log("Initializing Keyword Analyzer...")
        if not self._open(analyzer):
            return
        self.progress = 15

        for i, kw in enumerate(keywords):
            if self.should_stop:
                break
            self.status = f"Analyzing {i + 1}/{len(keywords)}: {kw}"
            self.add_log(f"Analyzing keyword: {kw}")
            self.results.extend(
                analyzer.analyze_keywords(
                    [kw],
                    max_videos=params.get("max_videos", 5),
                    similarity_threshold=params.get("similarity_threshold", 0),
                    min_views=params.get("min_views", 0),
                    max_subs=params.get("max_subs", 0),
                    max_age_days=params.get("max_age_days", 0),
                    max_duration_seconds=params.get("max_duration_seconds", 0),
                )
            )
            self.progress = 15 + int((i + 1) / len(keywords) * 75)

        if self.should_stop:
            self.status = "Stopped"
            self.add_log("Analysis stopped by user.")
        elif self.results:
            self.status = "Exporting results..."
            self.add_log("Exporting results...")
            excel = output_format.lower() == "excel"
            path = _output_path("keyword_analysis", "xlsx" if excel else "csv")
            df = pd.DataFrame(self.results, columns=KEYWORD_COLUMNS)
            if excel:
                df.to_excel(path, index=False)
            else:
                df.to_csv(path, index=False)
            self.output_file = str(path)
            self.status = "Completed"
            self.add_log(f"Analysis completed. Saved to {path.name}")
            self.progress = 100
