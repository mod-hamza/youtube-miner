"""Collect "How to" video titles and autocomplete terms for a niche."""

import re
import time
from collections.abc import Callable
from typing import Any

import pandas as pd
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from core.browser import BrowserScraper
from core.logger import setup_logger
from core.utils import convert_to_keyword, parse_count
from core.youtube_actions import click_videos_filter, read_channel, search_youtube

logger = setup_logger(__name__, "youtube_scraper")

# YouTube markup changes often. If scraping returns nothing, check these first.
SEARCH_BOX_XPATH = (
    "/html/body/ytd-app/div[1]/div[2]/ytd-masthead/div[4]/div[2]/yt-searchbox/div[1]/form/input"
)
SUGGESTIONS_XPATH = (
    "/html/body/ytd-app/div[1]/div[2]/ytd-masthead/div[4]/div[2]/yt-searchbox/div[2]"
)
DURATION_XPATH = (
    ".//ytd-thumbnail-overlay-time-status-renderer//div[contains(@class,'badge-shape')]"
)
VIEWS_XPATH = ".//ytd-video-meta-block/div[1]/div[2]/span[1]"
DURATION_FORMAT = re.compile(r"(?:\d{1,2}:)?\d{1,2}:\d{2}")


class YouTubeNicheTitleScraper(BrowserScraper):
    """Finds long-form "How to" titles for a niche through search and autocomplete."""

    def get_autocomplete_suggestions(self, query: str, max_suggestions: int = 10) -> list[str]:
        """Type ``query`` in the search box and return up to ``max_suggestions`` suggestions."""
        if not self.driver or not self.wait:
            raise RuntimeError("Driver not initialized")

        logger.info(f"Getting autocomplete suggestions for: {query}")

        search = self.wait.until(EC.element_to_be_clickable((By.XPATH, SEARCH_BOX_XPATH)))

        search.clear()
        search.send_keys(query)
        suggestions: list[str] = []
        base_xpath = SUGGESTIONS_XPATH

        try:
            first_suggestion_xpath = f"{base_xpath}/div[1]/div[1]/div/span"
            self.wait.until(EC.presence_of_element_located((By.XPATH, first_suggestion_xpath)))

            for i in range(1, max_suggestions + 1):
                try:
                    suggestion_xpath = f"{base_xpath}/div[{i}]/div[1]/div/span"
                    suggestion_container = self.driver.find_element(By.XPATH, suggestion_xpath)

                    child_spans = suggestion_container.find_elements(By.XPATH, "./span")
                    text = " ".join(span.text for span in child_spans if span.text).strip()

                    if text and text not in suggestions:
                        suggestions.append(text)
                        logger.info(f"Suggestion {i}: {text}")

                except NoSuchElementException:
                    break

        except Exception as e:
            logger.warning(f"Autocomplete scraping failed: {e}")

        logger.info(f"Collected {len(suggestions)} suggestions")
        return suggestions

    def scrape_video_titles(
        self,
        niche: str,
        max_videos: int,
        on_video_found: Callable[[dict[str, Any]], None] | None = None,
    ) -> list[dict[str, Any]]:
        """Scroll the search results and collect matching long-form videos.

        A video counts when its title has "how to" and the niche, it is not a
        Short, and it has a timed duration. Stops after ``max_videos`` or when
        YouTube says there are no more results. ``on_video_found`` is called with
        each video's data (keyword, title, views, channel, duration, url).
        """
        collected: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        if not self.driver or not self.wait:
            raise RuntimeError("Driver not initialized")

        logger.debug(f"Starting scraping loop for niche '{niche}' (Target: {max_videos})")

        while len(collected) < max_videos:
            try:
                no_more_results = self.driver.find_element(By.XPATH, "//*[@id='message']")
                if no_more_results and "No more results" in no_more_results.text:
                    logger.info("No more results found - stopping scraper")
                    break
            except NoSuchElementException:
                pass

            videos = self.driver.find_elements(By.TAG_NAME, "ytd-video-renderer")
            logger.debug(
                f"Found {len(videos)} video elements on page. Current collected: {len(collected)}"
            )

            for idx, video in enumerate(videos):
                if len(collected) >= max_videos:
                    logger.debug("Max videos reached, breaking loop")
                    break

                try:
                    title_el = video.find_element(By.ID, "video-title")
                    title = title_el.text.strip()
                    url = title_el.get_attribute("href")

                    if not title or not url:
                        logger.debug(f"Skipping element {idx} - No title or URL")
                        continue

                    if url in seen_urls:
                        continue

                    seen_urls.add(url)
                    logger.debug(f"Examining: {title}")

                    if "/shorts/" in url:
                        logger.info(f"FAIL | {title} | Video is a SHORT")
                        continue

                    title_lower = title.lower()
                    if "how to" not in title_lower or niche.lower() not in title_lower:
                        logger.info(f"FAIL | {title} | Video title does not match the niche")
                        continue

                    try:
                        duration_el = video.find_element(By.XPATH, DURATION_XPATH)
                        duration = duration_el.get_attribute("innerText") or ""
                        duration = re.sub(r"\s+", "", duration)
                    except NoSuchElementException:
                        logger.info(f"FAIL | {title} | NO DURATION found in element")
                        continue

                    if not duration or any(
                        x in duration.lower() for x in ("live", "upcoming", "premiere")
                    ):
                        logger.info(f"FAIL | {title} | NON-TIMED VIDEO: {duration}")
                        continue

                    if not DURATION_FORMAT.fullmatch(duration):
                        logger.info(f"FAIL | {title} | INVALID DURATION: {duration}")
                        continue

                    channel_name, channel_subs = read_channel(video, self.browser_type == "Brave")

                    try:
                        views_text = video.find_element(By.XPATH, VIEWS_XPATH).text.strip()
                        views = parse_count(views_text)
                    except NoSuchElementException:
                        views = 0

                    keyword = convert_to_keyword(title)

                    logger.info(
                        f"PASS | Video: {title} | Views: {views} | Channel: {channel_name} | Subs: {channel_subs} | Duration: {duration}"
                    )

                    video_data = {
                        "keyword": keyword,
                        "title": title,
                        "views": views,
                        "channel_name": channel_name,
                        "channel_subs": channel_subs,
                        "duration": duration,
                        "url": url,
                    }

                    collected.append(video_data)

                    if on_video_found:
                        on_video_found(video_data)

                except Exception:
                    continue

            self.driver.execute_script("window.scrollTo(0, document.documentElement.scrollHeight);")
            time.sleep(1)  # Give it a moment to render new items

        return collected

    def scrape_niche_titles(
        self,
        niche: str,
        max_videos: int,
        on_video_found: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Run the full search for one niche.

        Returns ``{"niche", "autocomplete", "titles", "total_titles"}``.
        """
        autocomplete = self.get_autocomplete_suggestions(f"how to _ in {niche} ")

        search_youtube(self.driver, self.wait, f'"How to" AND "{niche}"')
        click_videos_filter(self.driver, self.wait, logger)

        titles = self.scrape_video_titles(niche, max_videos, on_video_found=on_video_found)

        return {
            "niche": niche,
            "autocomplete": autocomplete,
            "titles": titles,
            "total_titles": len(titles),
        }

    def export_to_csv(self, results: list[dict[str, Any]], output_path: str) -> str:
        """Write the titles from ``scrape_niche_titles`` results to a CSV and return its path."""
        rows = []

        for result in results:
            niche = result["niche"]
            for video in result["titles"]:
                rows.append(
                    {
                        "niche": niche,
                        "keyword": video.get("keyword", ""),
                        "title": video["title"],
                        "views": video.get("views", 0),
                        "channel_name": video.get("channel_name", ""),
                        "channel_subs": video.get("channel_subs", 0),
                        "duration": video.get("duration", ""),
                    }
                )

        df = pd.DataFrame(rows)
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        return output_path
