"""
config.py — Central configuration for job scraper.
Edit this file to customize your job search profile.
"""

import os
from dataclasses import dataclass, field
from typing import List

# ── Job Search Profile ─────────────────────────────────────────────────────────

@dataclass
class JobProfile:
    """Your job search preferences. Edit these to match your target roles."""

    # Job titles to search (any match triggers a scrape)
    job_titles: List[str] = field(default_factory=lambda: [
        "Java Developer",
        "Full Stack Developer",
        "Java Full Stack",
        "Senior Java Developer",
        "Software Engineer Java",
        "Backend Engineer Java",
        "Spring Boot Developer",
    ])

    # Keywords that MUST appear in job description (scored, not filtered)
    preferred_keywords: List[str] = field(default_factory=lambda: [
        "Java", "Spring Boot", "Microservices", "React",
        "Kafka", "AWS", "REST API", "GraphQL", "Docker",
        "Kubernetes", "Angular", "TypeScript", "Go",
    ])

    # Keywords that BOOST match score
    bonus_keywords: List[str] = field(default_factory=lambda: [
        "remote", "hybrid", "C2C", "corp to corp", "contract",
        "1099", "third party", "W2",
    ])

    # Keywords that lower score (not hard filters)
    negative_keywords: List[str] = field(default_factory=lambda: [
        "Ruby on Rails", "PHP", "Cobol", "Mainframe",
        "10+ years", "15+ years", "clearance required",
    ])

    # Locations to search (empty = remote/nationwide)
    locations: List[str] = field(default_factory=lambda: [
        "Baltimore, MD",
        "Remote",
        "Washington, DC",
    ])

    # Min match score (0-100) to trigger alert
    min_score: int = 40

    # Max job age in hours to consider (filters old postings)
    max_age_hours: int = 24

    # Employment types to include
    employment_types: List[str] = field(default_factory=lambda: [
        "contract", "full-time", "part-time"
    ])


# ── AWS Config ─────────────────────────────────────────────────────────────────

@dataclass
class AWSConfig:
    region: str = field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))
    dynamodb_table: str = field(default_factory=lambda: os.getenv("DYNAMODB_TABLE", "job-scraper-seen"))
    sns_topic_arn: str = field(default_factory=lambda: os.getenv("SNS_TOPIC_ARN", ""))


# ── Twilio Config ──────────────────────────────────────────────────────────────

@dataclass
class TwilioConfig:
    account_sid: str = field(default_factory=lambda: os.getenv("TWILIO_ACCOUNT_SID", ""))
    auth_token: str = field(default_factory=lambda: os.getenv("TWILIO_AUTH_TOKEN", ""))
    from_number: str = field(default_factory=lambda: os.getenv("TWILIO_FROM_NUMBER", ""))
    to_number: str = field(default_factory=lambda: os.getenv("ALERT_PHONE_NUMBER", ""))


# ── Email Config ───────────────────────────────────────────────────────────────

@dataclass
class EmailConfig:
    alert_email: str = field(default_factory=lambda: os.getenv("ALERT_EMAIL", ""))
    from_email: str = field(default_factory=lambda: os.getenv("FROM_EMAIL", os.getenv("ALERT_EMAIL", "")))


# ── LinkedIn Config ────────────────────────────────────────────────────────────

@dataclass
class LinkedInConfig:
    email: str = field(default_factory=lambda: os.getenv("LINKEDIN_EMAIL", ""))
    password: str = field(default_factory=lambda: os.getenv("LINKEDIN_PASSWORD", ""))


# ── Scraper Config ─────────────────────────────────────────────────────────────

@dataclass
class ScraperConfig:
    # Headless browser (True for Lambda, False for local debug)
    headless: bool = field(default_factory=lambda: os.getenv("HEADLESS", "true").lower() == "true")
    # Seconds to wait between requests (be polite to servers)
    request_delay: float = 2.0
    # Max jobs to fetch per board per run
    max_jobs_per_board: int = 50
    # Selenium timeout in seconds
    timeout: int = 30
    # User agent to use for requests
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )


# ── Singleton Instances ────────────────────────────────────────────────────────

job_profile = JobProfile()
aws_config = AWSConfig()
twilio_config = TwilioConfig()
email_config = EmailConfig()
linkedin_config = LinkedInConfig()
scraper_config = ScraperConfig()
