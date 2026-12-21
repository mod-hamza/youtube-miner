"""Shared Selenium browser start-up for the scraping tools."""

import logging
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from core.config import load_config

logger = logging.getLogger(__name__)

DRIVERS_DIR = Path(__file__).resolve().parent.parent / "drivers"

FIREFOX_PATHS = (
    r"C:\Program Files\Mozilla Firefox\firefox.exe",
    r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
)
BRAVE_PATHS = (
    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
)


def _first_existing(paths: tuple[str, ...]) -> str | None:
    """Return the first path in ``paths`` that exists, or None."""
    return next((p for p in paths if Path(p).exists()), None)


class BrowserScraper:
    """Base class that owns one Firefox or Brave session.

    Subclasses add the scraping logic. The browser, driver and profile paths
    come from ``config.json`` (see ``core.config``).
    """

    def __init__(self, geckodriver_path: str | None = None) -> None:
        """Read settings. ``geckodriver_path`` overrides the configured path."""
        self.config = load_config()
        self.browser_type: str = self.config.get("browser_type", "Firefox")
        self.geckodriver_path: str = (
            geckodriver_path
            or self.config.get("geckodriver_path")
            or str(DRIVERS_DIR / "geckodriver.exe")
        )
        self.chromedriver_path: str = self.config.get("chromedriver_path") or str(
            DRIVERS_DIR / "chromedriver.exe"
        )
        self.firefox_profile: str = self.config.get("firefox_profile", "")
        self.brave_binary: str = self.config.get("brave_binary", "")
        self.brave_profile: str = self.config.get("brave_profile", "")

        self.driver: WebDriver | None = None
        self.wait: WebDriverWait | None = None

    def initialize_driver(self) -> None:
        """Start the configured browser and set the implicit and explicit waits."""
        if self.browser_type == "Brave":
            driver = self._start_brave()
        else:
            driver = self._start_firefox()
        driver.implicitly_wait(10)
        self.driver = driver
        self.wait = WebDriverWait(driver, 15)

    def _find_firefox_binary(self) -> str | None:
        """Return the configured or default Firefox executable, if any."""
        return self.config.get("firefox_binary") or _first_existing(FIREFOX_PATHS)

    def _find_brave_binary(self) -> str | None:
        """Return the configured or default Brave executable, if any."""
        if self.brave_binary and Path(self.brave_binary).exists():
            return self.brave_binary
        return _first_existing(BRAVE_PATHS)

    def _start_firefox(self) -> WebDriver:
        """Create a Firefox driver. Falls back to Selenium Manager for geckodriver."""
        options = webdriver.FirefoxOptions()
        if self.firefox_profile and Path(self.firefox_profile).exists():
            options.profile = self.firefox_profile
        if self.config.get("headless"):
            options.add_argument("--headless")
        binary = self._find_firefox_binary()
        if binary:
            options.binary_location = binary

        if self.geckodriver_path and Path(self.geckodriver_path).exists():
            return webdriver.Firefox(service=FirefoxService(self.geckodriver_path), options=options)
        return webdriver.Firefox(options=options)

    def _start_brave(self) -> WebDriver:
        """Create a Brave driver. Raises RuntimeError if Brave cannot be found."""
        options = webdriver.ChromeOptions()
        binary = self._find_brave_binary()
        if not binary:
            raise RuntimeError("Brave browser binary not found. Please set the path in Settings.")
        options.binary_location = binary
        if self.config.get("headless"):
            options.add_argument("--headless=new")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])

        if self.brave_profile and Path(self.brave_profile).exists():
            profile = Path(self.brave_profile)
            options.add_argument(f"--user-data-dir={profile.parent}")
            options.add_argument(f"--profile-directory={profile.name}")

        if self.chromedriver_path and Path(self.chromedriver_path).exists():
            return webdriver.Chrome(service=ChromeService(self.chromedriver_path), options=options)
        return webdriver.Chrome(options=options)

    def close_driver(self) -> None:
        """Quit the browser. Safe to call more than once."""
        if self.driver:
            try:
                self.driver.quit()
            finally:
                self.driver = None
                self.wait = None

    def open_youtube(self) -> None:
        """Open the YouTube home page."""
        if not self.driver:
            raise RuntimeError("Driver not initialized")
        self.driver.get("https://www.youtube.com")
