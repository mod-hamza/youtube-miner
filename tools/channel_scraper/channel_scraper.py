"""Scrape a channel's "How to" videos with Selenium."""

import datetime
import re
import time
from typing import Any

import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC

from core.browser import BrowserScraper
from core.logger import setup_logger
from core.utils import convert_to_keyword, parse_age, parse_count

logger = setup_logger(__name__, "channel_scraper")

# YouTube markup changes often. If scraping returns nothing, check these first.
_GRID = (
    "/html/body/ytd-app/div[1]/ytd-page-manager/ytd-browse/"
    "ytd-two-column-browse-results-renderer/div[1]/ytd-rich-grid-renderer"
)
LATEST_BUTTON_XPATH = (
    f"{_GRID}/div[1]/ytd-feed-filter-chip-bar-renderer/div/div[1]/div[3]/"
    "iron-selector/yt-chip-cloud-chip-renderer[1]/div/chip-shape/button"
)
ITEM_XPATH = f"{_GRID}/div[5]/ytd-rich-item-renderer[{{}}]"
_META = "/div/ytd-rich-grid-media/div[1]/div[3]/div[2]"
TITLE_SUFFIX = f"{_META}/h3/a/yt-formatted-string"
VIEWS_SUFFIX = f"{_META}/ytd-video-meta-block/div[1]/div[2]/span[1]"
DATE_SUFFIX = f"{_META}/ytd-video-meta-block/div[1]/div[2]/span[2]"


class ChannelScraper(BrowserScraper):
    """Lists a channel's recent videos whose titles contain "how to"."""

    def _extract_handle(self, text: str) -> str:
        """Return the handle from a handle or channel URL, without the "@"."""
        match = re.search(r"youtube\.com/@([\w.-]+)", text)
        if match:
            return match.group(1)
        return text.lstrip("@").split("/")[-1]

    def validate_handle(self, handle: str) -> bool:
        """Return True if the channel page exists. Network errors count as invalid."""
        url = f"https://www.youtube.com/@{self._extract_handle(handle)}"
        try:
            r = requests.get(url, allow_redirects=True, timeout=10)
        except requests.RequestException as e:
            logger.error(f"Error validating handle {handle}: {e}")
            return False
        html = r.text.lower()
        return r.status_code == 200 and ("channelid" in html or "canonicalbaseurl" in html)

    def open_channel(self, handle: str) -> None:
        """Open the channel's Videos tab and switch to the Latest sort."""
        if not self.driver or not self.wait:
            raise RuntimeError("Driver not initialized")

        clean_handle = self._extract_handle(handle)
        url = f"https://www.youtube.com/@{clean_handle}/videos"

        logger.info(f"Opening channel URL: {url}")
        self.driver.get(url)

        try:
            logger.info("Clicking 'Latest' button to confirm...")
            button = self.wait.until(EC.element_to_be_clickable((By.XPATH, LATEST_BUTTON_XPATH)))
            button.click()
            time.sleep(1)  # Slight pause to allow UI to update
        except Exception as e:
            logger.warning(f"Failed to click 'Latest' button: {e}")

    def scrape_videos(
        self, handle: str, min_views: int, min_date: datetime.date
    ) -> list[dict[str, Any]]:
        """Scrape a channel from newest to oldest.

        Keeps videos with at least ``min_views`` views and "how to" in the title.
        Stops at the first video older than ``min_date``. Each result has
        ``keyword``, ``title``, ``views``, ``age`` and ``date``. Returns an empty
        list if the handle is invalid or the channel cannot be opened.
        """

        if not self.validate_handle(handle):
            logger.error(f"Invalid handle: {handle}")
            return []

        try:
            self.open_channel(handle)
        except Exception as e:
            logger.error(f"Failed to open channel: {e}")
            return []

        results: list[dict[str, Any]] = []
        index = 1

        if not self.driver:
            logger.error("Driver initialization failed")
            return []

        while True:
            try:
                item = ITEM_XPATH.format(index)
                title_xpath = item + TITLE_SUFFIX
                views_xpath = item + VIEWS_SUFFIX
                date_xpath = item + DATE_SUFFIX

                elements = self.driver.find_elements(By.XPATH, title_xpath)

                if not elements:
                    self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.END)
                    time.sleep(2)
                    elements = self.driver.find_elements(By.XPATH, title_xpath)

                    if not elements:
                        logger.info(f"No more videos found at index {index}. Stopping.")
                        break

                title_el = elements[0]
                title = title_el.text

                view_els = self.driver.find_elements(By.XPATH, views_xpath)
                views_text = view_els[0].text if view_els else "0 views"
                date_els = self.driver.find_elements(By.XPATH, date_xpath)
                date_text = date_els[0].text if date_els else ""

                video_date = parse_age(date_text)
                video_views = parse_count(views_text)

                if video_date:
                    if video_date < min_date:
                        logger.info(
                            f"Video '{title}' ({date_text}) is older than {min_date}. Stopping."
                        )
                        break
                else:
                    logger.warning(f"Could not parse date for video '{title}': {date_text}")

                fail_reasons = []
                if video_views < min_views:
                    fail_reasons.append(f"Views {video_views} < {min_views}")

                title_lower = title.lower()
                if "how to" not in title_lower:
                    fail_reasons.append("Title missing 'how to'")

                if not fail_reasons:
                    keyword = convert_to_keyword(title)
                    logger.info(
                        f"PASS | {title} | Keyword: {keyword} | Views: {video_views} | Date: {date_text}"
                    )
                    video_data = {
                        "keyword": keyword,
                        "title": title,
                        "views": video_views,
                        "age": date_text,
                        "date": video_date,
                    }
                    results.append(video_data)
                else:
                    reason_str = ", ".join(fail_reasons)
                    logger.info(
                        f"FAIL | {title} | Views: {video_views} | Date: {date_text} | Reason: {reason_str}"
                    )

                index += 1

            except Exception as e:
                logger.error(f"Error scraping video at index {index}: {e}")
                index += 1

        return results
