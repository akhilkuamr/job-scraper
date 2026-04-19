"""utils/matcher.py — Score jobs against your profile."""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional

from config import job_profile
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class Job:
    """Normalized job record from any scraper."""
    title: str
    company: str
    location: str
    url: str
    description: str
    source: str                        # "indeed" | "dice" | "linkedin"
    posted_date: Optional[str] = None
    salary: Optional[str] = None
    job_type: Optional[str] = None     # "contract" | "full-time" etc.
    score: int = 0
    matched_keywords: List[str] = field(default_factory=list)
    uid: str = ""                      # hash for dedup

    def __post_init__(self):
        if not self.uid:
            import hashlib
            raw = f"{self.title}{self.company}{self.url}"
            self.uid = hashlib.md5(raw.encode()).hexdigest()

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "url": self.url,
            "description": self.description[:500],
            "source": self.source,
            "posted_date": self.posted_date,
            "salary": self.salary,
            "job_type": self.job_type,
            "score": self.score,
            "matched_keywords": self.matched_keywords,
            "uid": self.uid,
        }


class JobMatcher:
    """
    Scores a Job against job_profile keywords.
    Score 0-100:
      - preferred keyword match:  +8 each  (max 60)
      - bonus keyword match:      +5 each  (max 25)
      - title match:              +15
      - negative keyword penalty: -10 each
    """

    def score(self, job: Job) -> Job:
        text = f"{job.title} {job.description} {job.location}".lower()
        score = 0
        matched = []

        # Title match bonus
        for title in job_profile.job_titles:
            if title.lower() in job.title.lower():
                score += 15
                matched.append(f"[title] {title}")
                break

        # Preferred keyword matches
        for kw in job_profile.preferred_keywords:
            if re.search(rf"\b{re.escape(kw.lower())}\b", text):
                score += 8
                matched.append(kw)

        # Cap preferred at 60
        score = min(score, 60 + 15)

        # Bonus keyword matches
        for kw in job_profile.bonus_keywords:
            if re.search(rf"\b{re.escape(kw.lower())}\b", text):
                score += 5
                matched.append(f"[+] {kw}")

        # Negative keyword penalties
        for kw in job_profile.negative_keywords:
            if re.search(rf"\b{re.escape(kw.lower())}\b", text):
                score -= 10
                matched.append(f"[-] {kw}")

        job.score = max(0, min(100, score))
        job.matched_keywords = matched

        log.info(f"Scored job", extra={
            "extra": {"title": job.title, "company": job.company, "score": job.score}
        })
        return job

    def filter(self, jobs: List[Job]) -> List[Job]:
        """Score all jobs and return those above min_score, sorted by score."""
        scored = [self.score(j) for j in jobs]
        passing = [j for j in scored if j.score >= job_profile.min_score]
        passing.sort(key=lambda j: j.score, reverse=True)
        log.info(f"Matcher: {len(jobs)} total → {len(passing)} passed filter")
        return passing
