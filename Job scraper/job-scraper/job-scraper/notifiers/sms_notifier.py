"""notifiers/sms_notifier.py — Send job alerts via Twilio SMS."""

from __future__ import annotations
from typing import List

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

from config import twilio_config
from utils.matcher import Job
from utils.logger import get_logger

log = get_logger(__name__)

# Max SMS length (Twilio splits over 160 chars but we keep it clean)
MAX_SMS_JOBS = 3   # Only SMS top N jobs (avoid SMS spam)


class SMSNotifier:
    def __init__(self):
        if twilio_config.account_sid and twilio_config.auth_token:
            self.client = Client(twilio_config.account_sid, twilio_config.auth_token)
        else:
            self.client = None

    def send(self, jobs: List[Job]) -> bool:
        if not jobs:
            return True
        if not self.client:
            log.warning("Twilio credentials not set — skipping SMS notification")
            return False
        if not twilio_config.to_number:
            log.warning("ALERT_PHONE_NUMBER not set — skipping SMS")
            return False

        # Send one SMS with top matches (max 3 to avoid flooding)
        top = jobs[:MAX_SMS_JOBS]
        body = self._build_sms(top, total=len(jobs))

        try:
            msg = self.client.messages.create(
                body=body,
                from_=twilio_config.from_number,
                to=twilio_config.to_number,
            )
            log.info(f"SMS sent: SID={msg.sid}, to={twilio_config.to_number}")
            return True
        except TwilioRestException as e:
            log.error(f"Twilio SMS failed: {e}")
            return False

    def _build_sms(self, jobs: List[Job], total: int) -> str:
        lines = [f"🔍 {total} new job match{'es' if total > 1 else ''}!\n"]
        for i, job in enumerate(jobs, 1):
            lines.append(
                f"{i}. {job.title} @ {job.company}\n"
                f"   Score: {job.score}/100 | {job.source.title()}\n"
                f"   {job.url[:60]}{'...' if len(job.url) > 60 else ''}\n"
            )
        if total > len(jobs):
            lines.append(f"+ {total - len(jobs)} more in your email.")
        return "\n".join(lines)
