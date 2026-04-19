"""
lambda_handler.py — AWS Lambda entry point for Job Scraper.

EventBridge triggers this every N hours.
Scrapes Indeed, Dice, LinkedIn → scores → deduplicates → notifies via Email + SMS.
"""

from __future__ import annotations
import json
import sys
import argparse
from typing import List

from config import job_profile
from scrapers.indeed import IndeedScraper
from scrapers.dice import DiceScraper
from scrapers.linkedin import LinkedInScraper
from notifiers.email_notifier import EmailNotifier
from notifiers.sms_notifier import SMSNotifier
from utils.matcher import JobMatcher, Job
from utils.dedup import DedupStore
from utils.logger import get_logger

log = get_logger("job-scraper")


def run_scrapers() -> List[Job]:
    """Run all three scrapers and combine results."""
    all_jobs: List[Job] = []
    scrapers = [
        IndeedScraper(),
        DiceScraper(),
        LinkedInScraper(),
    ]

    for scraper in scrapers:
        try:
            log.info(f"Starting scraper: {scraper.source}")
            jobs = scraper.scrape(
                titles=job_profile.job_titles,
                locations=job_profile.locations,
            )
            log.info(f"{scraper.source}: scraped {len(jobs)} jobs")
            all_jobs.extend(jobs)
        except Exception as e:
            log.error(f"Scraper {scraper.source} crashed: {e}", exc_info=True)

    return all_jobs


def handler(event: dict, context: object) -> dict:
    """
    AWS Lambda handler.
    Called by EventBridge on a schedule.
    """
    log.info("Lambda invoked", extra={"extra": {"event": event}})

    try:
        # 1. Scrape all boards
        raw_jobs = run_scrapers()
        log.info(f"Total raw jobs: {len(raw_jobs)}")

        # 2. Score and filter by match quality
        matcher = JobMatcher()
        matched_jobs = matcher.filter(raw_jobs)
        log.info(f"Jobs passing score filter: {len(matched_jobs)}")

        # 3. Deduplicate against previously seen jobs (DynamoDB)
        dedup = DedupStore()
        new_jobs = dedup.filter_new(matched_jobs)
        log.info(f"New jobs (not previously alerted): {len(new_jobs)}")

        if not new_jobs:
            log.info("No new jobs to alert — exiting cleanly")
            return _response(200, {"message": "No new jobs", "scraped": len(raw_jobs)})

        # 4. Send notifications
        email_ok = EmailNotifier().send(new_jobs)
        sms_ok = SMSNotifier().send(new_jobs)

        result = {
            "scraped": len(raw_jobs),
            "matched": len(matched_jobs),
            "new": len(new_jobs),
            "email_sent": email_ok,
            "sms_sent": sms_ok,
            "top_jobs": [
                {
                    "title": j.title,
                    "company": j.company,
                    "score": j.score,
                    "source": j.source,
                }
                for j in new_jobs[:5]
            ],
        }

        log.info("Run complete", extra={"extra": result})
        return _response(200, result)

    except Exception as e:
        log.error(f"Lambda handler crashed: {e}", exc_info=True)
        return _response(500, {"error": str(e)})


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "body": json.dumps(body, indent=2),
    }


# ── Local run mode ─────────────────────────────────────────────────────────────

def local_run(dry_run: bool = False):
    """Run locally without DynamoDB or real notifications."""
    print("🔍 Job Scraper — Local Mode")
    print("=" * 50)

    raw_jobs = run_scrapers()
    print(f"\n✅ Scraped {len(raw_jobs)} raw jobs")

    matcher = JobMatcher()
    matched = matcher.filter(raw_jobs)
    print(f"✅ {len(matched)} jobs passed score filter (min={job_profile.min_score})")

    if not matched:
        print("No jobs matched your profile. Try lowering min_score in config.py")
        return

    print(f"\n{'─'*50}")
    print(f"TOP {min(10, len(matched))} MATCHES:")
    print(f"{'─'*50}")
    for i, job in enumerate(matched[:10], 1):
        print(f"\n{i}. [{job.score}/100] {job.title}")
        print(f"   📍 {job.company} · {job.location}")
        print(f"   🏢 {job.source.title()}")
        if job.salary:
            print(f"   💰 {job.salary}")
        print(f"   🔗 {job.url}")
        print(f"   🏷  {', '.join(job.matched_keywords[:6])}")

    if not dry_run:
        print(f"\n{'─'*50}")
        confirm = input(f"\nSend alerts for {len(matched)} jobs? [y/N]: ").strip().lower()
        if confirm == "y":
            EmailNotifier().send(matched)
            SMSNotifier().send(matched)
            print("✅ Alerts sent!")
        else:
            print("Skipped sending alerts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Job Scraper")
    parser.add_argument("--local", action="store_true", help="Run locally")
    parser.add_argument("--dry-run", action="store_true", help="Local run without sending alerts")
    args = parser.parse_args()

    if args.local or args.dry_run:
        local_run(dry_run=args.dry_run)
    else:
        # Simulate Lambda invocation
        result = handler({}, None)
        print(json.dumps(json.loads(result["body"]), indent=2))
