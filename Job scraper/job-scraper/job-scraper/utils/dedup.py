"""utils/dedup.py — DynamoDB-backed deduplication to avoid repeat alerts."""

from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import List

import boto3
from botocore.exceptions import ClientError

from config import aws_config
from utils.logger import get_logger
from utils.matcher import Job

log = get_logger(__name__)

# Jobs older than this are purged from DynamoDB (TTL)
TTL_DAYS = 30


class DedupStore:
    def __init__(self):
        self.dynamodb = boto3.resource("dynamodb", region_name=aws_config.region)
        self.table = self.dynamodb.Table(aws_config.dynamodb_table)

    def _ttl(self) -> int:
        expiry = datetime.now(timezone.utc) + timedelta(days=TTL_DAYS)
        return int(expiry.timestamp())

    def is_seen(self, uid: str) -> bool:
        """Returns True if this job uid has already been alerted."""
        try:
            resp = self.table.get_item(Key={"uid": uid})
            return "Item" in resp
        except ClientError as e:
            log.error(f"DynamoDB get_item error: {e}")
            return False

    def mark_seen(self, uid: str) -> None:
        """Mark a job uid as seen with TTL."""
        try:
            self.table.put_item(Item={
                "uid": uid,
                "seen_at": datetime.now(timezone.utc).isoformat(),
                "ttl": self._ttl(),
            })
        except ClientError as e:
            log.error(f"DynamoDB put_item error: {e}")

    def filter_new(self, jobs: List[Job]) -> List[Job]:
        """Return only jobs not previously seen, and mark them as seen."""
        new_jobs = []
        for job in jobs:
            if not self.is_seen(job.uid):
                new_jobs.append(job)
                self.mark_seen(job.uid)
            else:
                log.info(f"Dedup: skipping seen job", extra={"extra": {"uid": job.uid}})
        log.info(f"Dedup: {len(jobs)} total → {len(new_jobs)} new")
        return new_jobs
