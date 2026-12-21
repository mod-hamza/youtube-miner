"""Clicks and reads on YouTube search pages, shared by the scrapers."""

import logging

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.utils import parse_count

# YouTube markup changes often. If a click or read stops working, check these first.
FILTER_CHIP_XPATH = (
    "/html/body/ytd-app/div[1]/ytd-page-manager/ytd-search/div[1]/div[1]/"
    "ytd-search-header-renderer/div[1]/yt-chip-cloud-renderer/div/div[2]/iron-selector/"
    "yt-chip-cloud-chip-renderer[{}]/div/chip-shape/button"
)
CHANNEL_NAME_XPATH = ".//div[1]/div/div[2]/ytd-channel-name/div/div/yt-formatted-string/a"
CHANNEL_SUBS_XPATH = ".//div[1]/div/div[2]/div[3]/div/div/p[1]"
MAX_FILTER_CHIPS = 5


def search_youtube(driver: WebDriver | None, wait: WebDriverWait | None, query: str) -> None:
    """Type ``query`` into the YouTube search box and press Enter."""
    if not driver or not wait:
        raise RuntimeError("Driver or Wait not initialized")

    search = wait.until(EC.element_to_be_clickable((By.NAME, "search_query")))
    search.clear()
    search.send_keys(query)
    search.send_keys(Keys.RETURN)


def click_videos_filter(
    driver: WebDriver | None,
    wait: WebDriverWait | None,
    logger: logging.Logger | None = None,
) -> None:
    """Click the "Videos" chip on a search results page.

    The chip position varies, so the first ``MAX_FILTER_CHIPS`` chips are checked.
    Failures are logged as warnings, not raised.
    """
    if not driver or not wait:
        raise RuntimeError("Driver or Wait not initialized")

    for i in range(1, MAX_FILTER_CHIPS + 1):
        button_xpath = FILTER_CHIP_XPATH.format(i)
        try:
            label = driver.find_element(By.XPATH, f"{button_xpath}/div").text.strip()
            if label == "Videos":
                wait.until(EC.element_to_be_clickable((By.XPATH, button_xpath))).click()
                return
        except Exception:
            continue

    if logger:
        logger.warning(f"Could not find 'Videos' filter chip in the first {MAX_FILTER_CHIPS}")


def read_channel(video: WebElement, brave: bool) -> tuple[str, int]:
    """Read the channel name and subscriber count from a search result.

    Brave shows "Name (1.2K subscribers)" in one element. Firefox shows the
    count in a separate element. Missing parts come back as "" and 0.
    """
    name, subs = "", 0
    try:
        if brave:
            text = video.find_element(By.XPATH, CHANNEL_NAME_XPATH).text.strip()
            if "(" in text and ")" in text:
                name = text[: text.rfind("(")].strip()
                subs = parse_count(text[text.rfind("(") + 1 : text.rfind(")")])
            else:
                name = text
        else:
            try:
                name = video.find_element(By.XPATH, CHANNEL_NAME_XPATH).text.strip()
            except NoSuchElementException:
                pass
            subs = parse_count(video.find_element(By.XPATH, CHANNEL_SUBS_XPATH).text.strip())
    except Exception:
        pass  # keep whatever was read before the failure
    return name, subs
