"""scrapers/base.py — Base scraper with shared Selenium setup."""

from __future__ import annotations
import time
import random
from abc import ABC, abstractmethod
from typing import List

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from config import scraper_config
from utils.logger import get_logger
from utils.matcher import Job

log = get_logger(__name__)


class BaseScraper(ABC):
    """Base class for all job board scrapers."""

    source: str = ""  # Override in subclass

    def __init__(self):
        self.driver: webdriver.Chrome | None = None
        self.cfg = scraper_config

    def _build_driver(self) -> webdriver.Chrome:
        options = Options()
        if self.cfg.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"--user-agent={self.cfg.user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        # Lambda layer path for Chromium
        if self.cfg.headless:
            options.binary_location = "/opt/chrome/chrome"
            service = Service("/opt/chromedriver/chromedriver")
        else:
            service = Service()

        driver = webdriver.Chrome(service=service, options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver

    def wait_for(self, by, selector, timeout: int = None) -> object:
        timeout = timeout or self.cfg.timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )

    def wait_for_all(self, by, selector, timeout: int = None) -> list:
        timeout = timeout or self.cfg.timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_all_elements_located((by, selector))
        )

    def sleep(self, base: float = None):
        """Random sleep to avoid rate limiting."""
        base = base or self.cfg.request_delay
        time.sleep(base + random.uniform(0.5, 1.5))

    def get_page(self, url: str) -> bool:
        """Navigate to URL, return True on success."""
        try:
            self.driver.get(url)
            self.sleep(1.0)
            return True
        except WebDriverException as e:
            log.error(f"Failed to load {url}: {e}")
            return False

    def scrape(self, titles: List[str], locations: List[str]) -> List[Job]:
        """Entry point — scrape all title+location combos."""
        jobs = []
        try:
            self.driver = self._build_driver()
            for title in titles:
                for location in locations:
                    try:
                        log.info(f"Scraping {self.source}", extra={
                            "extra": {"title": title, "location": location}
                        })
                        found = self._scrape_query(title, location)
                        jobs.extend(found)
                        self.sleep()
                    except Exception as e:
                        log.error(f"{self.source} scrape error: {e}", exc_info=True)
        finally:
            if self.driver:
                self.driver.quit()

        # Deduplicate within this run by uid
        seen = set()
        unique = []
        for job in jobs:
            if job.uid not in seen:
                seen.add(job.uid)
                unique.append(job)

        log.info(f"{self.source}: {len(unique)} unique jobs found")
        return unique[:scraper_config.max_jobs_per_board]

    @abstractmethod
    def _scrape_query(self, title: str, location: str) -> List[Job]:
        """Implement per-board scraping logic."""
        ...
