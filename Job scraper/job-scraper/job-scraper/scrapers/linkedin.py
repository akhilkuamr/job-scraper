"""scrapers/linkedin.py — LinkedIn job scraper with login."""

from __future__ import annotations
import urllib.parse
from typing import List

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException, TimeoutException

from scrapers.base import BaseScraper
from config import linkedin_config
from utils.matcher import Job
from utils.logger import get_logger

log = get_logger(__name__)

LOGIN_URL = "https://www.linkedin.com/login"
JOBS_URL = "https://www.linkedin.com/jobs/search"


class LinkedInScraper(BaseScraper):
    source = "linkedin"
    _logged_in = False

    def _login(self) -> bool:
        if self._logged_in:
            return True
        if not linkedin_config.email or not linkedin_config.password:
            log.warning("LinkedIn credentials not set — skipping LinkedIn scraper")
            return False
        try:
            self.get_page(LOGIN_URL)
            email_el = self.wait_for(By.ID, "username")
            email_el.send_keys(linkedin_config.email)
            pw_el = self.driver.find_element(By.ID, "password")
            pw_el.send_keys(linkedin_config.password)
            pw_el.send_keys(Keys.RETURN)
            self.sleep(3.0)
            # Check if login succeeded
            if "feed" in self.driver.current_url or "checkpoint" in self.driver.current_url:
                self._logged_in = True
                log.info("LinkedIn: logged in successfully")
                return True
            log.error("LinkedIn: login failed — check credentials")
            return False
        except Exception as e:
            log.error(f"LinkedIn login error: {e}")
            return False

    def _build_url(self, title: str, location: str) -> str:
        params = {
            "keywords": title,
            "location": location,
            "f_TPR": "r86400",         # Past 24 hours
            "f_WT": "2",               # Remote
            "sortBy": "DD",            # Date posted
            "f_JT": "C",              # Contract
        }
        return f"{JOBS_URL}?{urllib.parse.urlencode(params)}"

    def _scrape_query(self, title: str, location: str) -> List[Job]:
        if not self._login():
            return []

        url = self._build_url(title, location)
        if not self.get_page(url):
            return []

        jobs = []
        scroll_count = 0

        while scroll_count < 5:
            try:
                cards = self.wait_for_all(
                    By.CSS_SELECTOR,
                    "li.scaffold-layout__list-item, div.job-card-container",
                    timeout=10
                )
            except TimeoutException:
                break

            for card in cards:
                job = self._parse_card(card)
                if job and job.uid not in {j.uid for j in jobs}:
                    jobs.append(job)

            # Scroll to load more
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            self.sleep(2.0)
            scroll_count += 1

            # Check if "See more jobs" button exists
            try:
                more_btn = self.driver.find_element(By.CSS_SELECTOR, "button.infinite-scroller__show-more-button")
                more_btn.click()
                self.sleep(2.0)
            except NoSuchElementException:
                pass

        return jobs

    def _parse_card(self, card) -> Job | None:
        try:
            title_el = card.find_element(
                By.CSS_SELECTOR,
                "a.job-card-list__title, a.job-card-container__link, .job-card-list__title--link"
            )
            title = title_el.text.strip()
            job_url = title_el.get_attribute("href") or ""
            # Clean tracking params
            if "?" in job_url:
                job_url = job_url.split("?")[0]
        except NoSuchElementException:
            return None

        try:
            company = card.find_element(
                By.CSS_SELECTOR,
                ".job-card-container__primary-description, .artdeco-entity-lockup__subtitle span"
            ).text.strip()
        except NoSuchElementException:
            company = "Unknown"

        try:
            location = card.find_element(
                By.CSS_SELECTOR,
                ".job-card-container__metadata-item, .artdeco-entity-lockup__caption span"
            ).text.strip()
        except NoSuchElementException:
            location = ""

        try:
            posted = card.find_element(By.CSS_SELECTOR, "time").get_attribute("datetime")
        except NoSuchElementException:
            posted = None

        description = self._get_description(job_url)

        return Job(
            title=title,
            company=company,
            location=location,
            url=job_url,
            description=description,
            source=self.source,
            posted_date=posted,
        )

    def _get_description(self, url: str) -> str:
        if not url:
            return ""
        try:
            self.get_page(url)
            desc_el = self.wait_for(
                By.CSS_SELECTOR,
                "div.jobs-description-content__text, div.show-more-less-html__markup",
                timeout=8
            )
            return desc_el.text.strip()
        except Exception:
            return ""
