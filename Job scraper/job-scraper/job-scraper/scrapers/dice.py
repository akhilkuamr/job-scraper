"""scrapers/dice.py — Dice.com job scraper (great for C2C/contract roles)."""

from __future__ import annotations
import urllib.parse
from typing import List

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException

from scrapers.base import BaseScraper
from utils.matcher import Job
from utils.logger import get_logger

log = get_logger(__name__)

BASE_URL = "https://www.dice.com/jobs"


class DiceScraper(BaseScraper):
    source = "dice"

    def _build_url(self, title: str, location: str) -> str:
        params = {
            "q": title,
            "location": location,
            "filters.postedDate": "ONE_DAY",
            "filters.workplaceTypes": "Remote|Hybrid",
            "filters.employmentType": "CONTRACTS",
            "page": "1",
            "pageSize": "20",
            "language": "en",
        }
        return f"{BASE_URL}?{urllib.parse.urlencode(params)}"

    def _scrape_query(self, title: str, location: str) -> List[Job]:
        url = self._build_url(title, location)
        if not self.get_page(url):
            return []

        jobs = []
        page = 1

        while page <= 3:
            try:
                cards = self.wait_for_all(
                    By.CSS_SELECTOR,
                    "dhi-search-card, div[data-cy='card']",
                    timeout=10
                )
            except TimeoutException:
                log.info(f"Dice: no cards on page {page}")
                break

            for card in cards:
                job = self._parse_card(card)
                if job:
                    jobs.append(job)

            # Next page
            try:
                next_btn = self.driver.find_element(
                    By.CSS_SELECTOR, "li.pagination-next a, button[aria-label='Next page']"
                )
                if "disabled" in next_btn.get_attribute("class"):
                    break
                next_btn.click()
                self.sleep()
                page += 1
            except NoSuchElementException:
                break

        return jobs

    def _parse_card(self, card) -> Job | None:
        try:
            title_el = card.find_element(By.CSS_SELECTOR, "a.card-title-link, h5 a, [data-cy='card-title']")
            title = title_el.text.strip()
            job_url = title_el.get_attribute("href") or ""
        except NoSuchElementException:
            return None

        try:
            company = card.find_element(By.CSS_SELECTOR, "[data-cy='search-result-company-name'], .card-company").text.strip()
        except NoSuchElementException:
            company = "Unknown"

        try:
            location = card.find_element(By.CSS_SELECTOR, "[data-cy='search-result-location'], .card-location").text.strip()
        except NoSuchElementException:
            location = ""

        try:
            posted = card.find_element(By.CSS_SELECTOR, "[data-cy='card-posted-date'], .posted-date").text.strip()
        except NoSuchElementException:
            posted = None

        try:
            salary = card.find_element(By.CSS_SELECTOR, "[data-cy='card-salary']").text.strip()
        except NoSuchElementException:
            salary = None

        try:
            job_type = card.find_element(By.CSS_SELECTOR, "[data-cy='employment-type']").text.strip()
        except NoSuchElementException:
            job_type = "Contract"

        description = self._get_description(job_url)

        return Job(
            title=title,
            company=company,
            location=location,
            url=job_url,
            description=description,
            source=self.source,
            salary=salary,
            posted_date=posted,
            job_type=job_type,
        )

    def _get_description(self, url: str) -> str:
        if not url:
            return ""
        try:
            self.get_page(url)
            desc_el = self.wait_for(
                By.CSS_SELECTOR,
                "div.job-description, [data-cy='jobDescription']",
                timeout=8
            )
            desc = desc_el.text.strip()
            self.driver.back()
            self.sleep(1.0)
            return desc
        except Exception:
            return ""
