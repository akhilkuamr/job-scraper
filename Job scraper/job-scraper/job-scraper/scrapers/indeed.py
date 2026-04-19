"""scrapers/indeed.py — Indeed job scraper."""

from __future__ import annotations
import urllib.parse
from typing import List

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException

from scrapers.base import BaseScraper
from utils.matcher import Job
from utils.logger import get_logger

log = get_logger(__name__)

BASE_URL = "https://www.indeed.com/jobs"


class IndeedScraper(BaseScraper):
    source = "indeed"

    def _build_url(self, title: str, location: str) -> str:
        params = {
            "q": title,
            "l": location,
            "fromage": "1",       # Posted within 1 day
            "sort": "date",
            "radius": "25",
        }
        return f"{BASE_URL}?{urllib.parse.urlencode(params)}"

    def _scrape_query(self, title: str, location: str) -> List[Job]:
        url = self._build_url(title, location)
        if not self.get_page(url):
            return []

        jobs = []
        page = 0

        while page < 3:  # Max 3 pages per query
            try:
                cards = self.wait_for_all(By.CSS_SELECTOR, "div.job_seen_beacon", timeout=10)
            except TimeoutException:
                log.info(f"Indeed: no cards found on page {page}")
                break

            for card in cards:
                job = self._parse_card(card)
                if job:
                    jobs.append(job)

            # Next page
            try:
                next_btn = self.driver.find_element(By.CSS_SELECTOR, "a[data-testid='pagination-page-next']")
                next_btn.click()
                self.sleep()
                page += 1
            except NoSuchElementException:
                break

        return jobs

    def _parse_card(self, card) -> Job | None:
        try:
            title = card.find_element(By.CSS_SELECTOR, "h2.jobTitle span[title]").get_attribute("title")
        except NoSuchElementException:
            try:
                title = card.find_element(By.CSS_SELECTOR, "h2.jobTitle").text.strip()
            except NoSuchElementException:
                return None

        try:
            company = card.find_element(By.CSS_SELECTOR, "[data-testid='company-name']").text.strip()
        except NoSuchElementException:
            company = "Unknown"

        try:
            location = card.find_element(By.CSS_SELECTOR, "[data-testid='text-location']").text.strip()
        except NoSuchElementException:
            location = ""

        try:
            job_url_el = card.find_element(By.CSS_SELECTOR, "h2.jobTitle a")
            job_id = job_url_el.get_attribute("data-jk") or ""
            job_url = f"https://www.indeed.com/viewjob?jk={job_id}"
        except NoSuchElementException:
            job_url = self.driver.current_url

        try:
            salary = card.find_element(By.CSS_SELECTOR, "[data-testid='attribute_snippet_testid']").text.strip()
        except NoSuchElementException:
            salary = None

        try:
            posted = card.find_element(By.CSS_SELECTOR, "span[data-testid='myJobsStateDate']").text.strip()
        except NoSuchElementException:
            posted = None

        # Get full description by clicking card
        description = self._get_description(card)

        return Job(
            title=title,
            company=company,
            location=location,
            url=job_url,
            description=description,
            source=self.source,
            salary=salary,
            posted_date=posted,
        )

    def _get_description(self, card) -> str:
        try:
            card.click()
            self.sleep(1.0)
            desc_el = self.wait_for(By.CSS_SELECTOR, "#jobDescriptionText", timeout=5)
            return desc_el.text.strip()
        except Exception:
            return ""
