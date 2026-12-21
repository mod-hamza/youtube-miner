"""Rate YouTube keywords by how much competition their search results show."""

import datetime
import math
import re
import time
from collections.abc import Callable
from typing import Any

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.browser import BrowserScraper
from core.logger import setup_logger
from core.utils import convert_to_keyword, parse_age, parse_count
from core.youtube_actions import click_videos_filter, read_channel, search_youtube

logger = setup_logger(__name__, "keyword_analyzer")

Row = list[Any]

CONSENT_XPATH = (
    "/html/body/ytd-app/ytd-consent-bump-v2-lightbox/tp-yt-paper-dialog/"
    "div[4]/div[2]/div[6]/div[1]/ytd-button-renderer[1]/yt-button-shape/button"
)
SIGNIN_XPATH = (
    "/html/body/ytd-app/div[1]/div[2]/ytd-masthead/div[4]/div[3]/div[3]/"
    "ytd-button-renderer/yt-button-shape/a/yt-touch-feedback-shape"
)


def within_limits(
    *,
    similarity: int,
    views: int,
    subs: int,
    age_date: datetime.date | None,
    duration_seconds: int,
    similarity_threshold: int,
    min_views: int,
    max_subs: int,
    max_age_days: int,
    max_duration_seconds: int,
) -> bool:
    """Return True if a video passes every limit. A limit of 0 is off.

    A video with an unreadable age (``age_date`` None) or subscriber count (0)
    is not rejected by that limit.
    """
    if similarity_threshold > 0 and similarity < similarity_threshold:
        return False
    if min_views > 0 and views < min_views:
        return False
    if max_subs > 0 and subs > max_subs:
        return False
    if max_age_days > 0 and age_date and (datetime.date.today() - age_date).days > max_age_days:
        return False
    return not (max_duration_seconds > 0 and duration_seconds > max_duration_seconds)


class KeywordAnalyzer(BrowserScraper):
    def open_youtube(self) -> None:
        """Open YouTube, accept the cookie banner and click Sign in if configured.

        Both clicks are best effort. A missing button is logged and skipped.
        """
        if not self.driver or not self.wait:
            raise RuntimeError("Driver or Wait not initialized")
        self.driver.get("https://www.youtube.com")

        self._click_if_present(CONSENT_XPATH, pause=1)
        if self.config.get("click_signin", True):
            self._click_if_present(SIGNIN_XPATH, pause=2)

        self.wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".ytSearchboxComponentInput"))
        )

    def _click_if_present(self, xpath: str, pause: float) -> None:
        """Click the element at ``xpath`` if it becomes clickable within 5 seconds."""
        assert self.driver is not None
        try:
            button = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            button.click()
            time.sleep(pause)
        except Exception as e:
            logger.debug(f"Could not click {xpath}: {type(e).__name__}")

    def scrape_search_results(
        self,
        input_keyword: str,
        max_videos: int,
        similarity_threshold: int = 0,
        min_views: int = 0,
        max_subs: int = 0,
        max_age_days: int = 0,
        max_duration_seconds: int = 0,
    ) -> dict[str, Any]:
        """Read the first ``max_videos`` results on the current search page.

        ``input_keyword`` is the keyword form of the user's title. A video matches
        when its keyword shares enough words with it (``similarity_threshold`` in
        percent) and passes the view, age and duration limits. A limit of 0 is off.
        ``max_subs`` is the largest channel allowed. A channel whose subscriber
        count could not be read is kept.

        Returns ``{"matches": [...], "fallback": {...} | None}``. ``fallback`` is
        the video with the highest similarity, whether or not it matched.
        """
        collected_data: list[dict[str, Any]] = []
        best_fallback: dict[str, Any] | None = None
        best_fallback_similarity = -1
        processed_urls = set()

        if not self.driver:
            return {"matches": [], "fallback": None}

        try:
            self.driver.execute_script("window.scrollTo(0, 500);")
            time.sleep(1)

            videos = self.driver.find_elements(By.TAG_NAME, "ytd-video-renderer")
            logger.info(f"Found {len(videos)} videos on the current page")

            for index in range(len(videos)):
                if index + 1 > max_videos:
                    break

                try:
                    current_videos = self.driver.find_elements(By.TAG_NAME, "ytd-video-renderer")
                    if index >= len(current_videos):
                        continue
                    video = current_videos[index]

                    title_el = video.find_element(By.ID, "video-title")
                    title = title_el.text.strip()
                    url = title_el.get_attribute("href")

                    if url in processed_urls:
                        continue
                    processed_urls.add(url)

                    if not title:
                        continue

                    found_keyword = convert_to_keyword(title)

                    input_words = set(input_keyword.lower().strip().split())
                    found_words = set(found_keyword.lower().strip().split())
                    matching_words = len(input_words & found_words)
                    total_words = len(found_words) if found_words else 1
                    sim_percent = math.ceil((matching_words / total_words) * 100)

                    try:
                        views_text = video.find_element(
                            By.XPATH, ".//ytd-video-meta-block/div[1]/div[2]/span[1]"
                        ).text.strip()
                        views = parse_count(views_text)
                    except Exception:
                        views = 0

                    try:
                        age_text = video.find_element(
                            By.XPATH, ".//ytd-video-meta-block/div[1]/div[2]/span[2]"
                        ).text.strip()
                        video_age_date = parse_age(age_text)
                    except Exception:
                        age_text = ""
                        video_age_date = None

                    channel_name, channel_subs = read_channel(video, self.browser_type == "Brave")

                    try:
                        duration_el = video.find_element(
                            By.XPATH,
                            ".//ytd-thumbnail-overlay-time-status-renderer//div[contains(@class,'badge-shape')]",
                        )
                        duration = duration_el.get_attribute("innerText") or ""
                        duration = re.sub(r"\s+", "", duration)
                        dur_seconds = 0
                        parts = duration.split(":")
                        if len(parts) == 2:
                            dur_seconds = int(parts[0]) * 60 + int(parts[1])
                        elif len(parts) == 3:
                            dur_seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
                    except Exception:
                        duration = ""
                        dur_seconds = 0

                    video_data = {
                        "title": title,
                        "keyword": found_keyword,
                        "url": url,
                        "views": views,
                        "channel_name": channel_name,
                        "subs": channel_subs,
                        "age": age_text,
                        "duration": duration,
                        "search_position": index + 1,
                        "similarity": sim_percent,
                    }

                    if sim_percent > best_fallback_similarity:
                        best_fallback_similarity = sim_percent
                        best_fallback = video_data.copy()

                    passes_filters = within_limits(
                        similarity=sim_percent,
                        views=views,
                        subs=channel_subs,
                        age_date=video_age_date,
                        duration_seconds=dur_seconds,
                        similarity_threshold=similarity_threshold,
                        min_views=min_views,
                        max_subs=max_subs,
                        max_age_days=max_age_days,
                        max_duration_seconds=max_duration_seconds,
                    )

                    if passes_filters:
                        collected_data.append(video_data)
                        logger.info(f"Matched video: {title} | Views: {views} | Age: {age_text}")

                except Exception as e:
                    logger.error(f"Error scraping video {index}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error iterating videos: {e}")

        return {"matches": collected_data, "fallback": best_fallback}

    def analyze_keywords(
        self,
        keywords: list[str],
        max_videos: int = 10,
        similarity_threshold: int = 0,
        min_views: int = 0,
        max_subs: int = 0,
        max_age_days: int = 0,
        max_duration_seconds: int = 0,
        callback: Callable[[str], None] | None = None,
    ) -> list[Row]:
        """Search YouTube for each keyword and rate how crowded it is.

        Returns one row per non-empty keyword: the most viewed matching video, or
        the closest non-matching video if nothing matched. Each row is
        ``[input_title, title_found, views, channel_name, subs, age, duration,
        matches, search_position, tags]``. ``callback`` receives progress text.
        """
        if not self.driver:
            self.initialize_driver()
            try:
                self.open_youtube()
            except Exception as e:
                logger.error(f"Failed to open YouTube: {e}")
                return []

        results: list[Row] = []
        rejected_titles: set[str] = set()
        all_matches_data: dict[str, list[dict[str, Any]]] = {}

        for index, input_title in enumerate(keywords):
            if index > 0:
                time.sleep(2)

            input_title = (input_title or "").strip()
            if not input_title:
                continue
            input_keyword = convert_to_keyword(input_title)

            logger.info(f"Analyzing: {input_title} -> Keyword: {input_keyword}")
            if callback:
                callback(f"Searching: {input_keyword}")

            try:
                search_youtube(self.driver, self.wait, input_keyword)
                time.sleep(2)
                click_videos_filter(self.driver, self.wait, logger)
                time.sleep(2)

                logger.info(f"Scraping top {max_videos} videos for '{input_keyword}'")
                scrape_result = self.scrape_search_results(
                    input_keyword,
                    max_videos,
                    similarity_threshold=similarity_threshold,
                    min_views=min_views,
                    max_subs=max_subs,
                    max_age_days=max_age_days,
                    max_duration_seconds=max_duration_seconds,
                )
                matches = scrape_result["matches"]
                fallback = scrape_result["fallback"]
                logger.info(f"Searched for {input_keyword}, found {len(matches)} matching videos")
                all_matches_data[input_title] = matches

                if matches:
                    video = max(matches, key=lambda m: m["views"])
                    count = len(matches)
                elif fallback:
                    rejected_titles.add(input_title)
                    video = fallback
                    count = 1  # the fallback counts as one match, tagged "Rejected"
                else:
                    results.append([input_title, "", 0, "", 0, "", "", 0, 0])
                    continue
                results.append(
                    [
                        input_title,
                        video["title"],
                        video["views"],
                        video["channel_name"],
                        video["subs"],
                        video["age"],
                        video["duration"],
                        count,
                        video["search_position"],
                    ]
                )
            except Exception as e:
                logger.error(f"Error searching {input_title}: {e}")

        return self.add_tags(results, all_matches_data, rejected_titles)

    def add_tags(
        self,
        results: list[Row],
        all_matches_data: dict[str, list[dict[str, Any]]] | None = None,
        rejected_titles: set[str] | None = None,
    ) -> list[Row]:
        """Append a comma-separated tags string to each row.

        Tags, by number of matches (``row[7]``):

        - Rejected: no video matched, so the closest one was used
        - The Open Road: 0 matches
        - High Priority - 1 Match / High Priority - 2 Match: 1 or 2 matches
        - 3 Match: exactly 3
        - Saturation: 4 or more
        - Saturation - High Demand: 4 or more, and every match has 1000+ views
        """
        all_matches_data = all_matches_data or {}
        rejected_titles = rejected_titles or set()

        tagged: list[Row] = []
        for row in results:
            input_title, matches = row[0], row[7]
            tags: list[str] = []
            if input_title in rejected_titles:
                tags.append("Rejected")
            if matches == 0:
                tags.append("The Open Road")
            elif matches in (1, 2):
                tags.append(f"High Priority - {matches} Match")
            elif matches == 3:
                tags.append("3 Match")
            else:
                match_list = all_matches_data.get(input_title, [])
                high_demand = bool(match_list) and all(
                    m.get("views", 0) >= 1000 for m in match_list
                )
                tags.append("Saturation - High Demand" if high_demand else "Saturation")
            tagged.append([*row, ", ".join(tags)])
        return tagged
