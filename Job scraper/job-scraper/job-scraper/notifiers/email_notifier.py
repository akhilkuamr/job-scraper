"""notifiers/email_notifier.py — Send job alerts via AWS SES."""

from __future__ import annotations
from typing import List

import boto3
from botocore.exceptions import ClientError

from config import aws_config, email_config
from utils.matcher import Job
from utils.logger import get_logger

log = get_logger(__name__)


class EmailNotifier:
    def __init__(self):
        self.ses = boto3.client("ses", region_name=aws_config.region)

    def send(self, jobs: List[Job]) -> bool:
        if not jobs:
            return True
        if not email_config.alert_email:
            log.warning("ALERT_EMAIL not set — skipping email notification")
            return False

        subject = f"🔍 {len(jobs)} New Job Match{'es' if len(jobs) > 1 else ''} — Job Alert"
        html_body = self._build_html(jobs)
        text_body = self._build_text(jobs)

        try:
            self.ses.send_email(
                Source=email_config.from_email,
                Destination={"ToAddresses": [email_config.alert_email]},
                Message={
                    "Subject": {"Data": subject, "Charset": "UTF-8"},
                    "Body": {
                        "Text": {"Data": text_body, "Charset": "UTF-8"},
                        "Html": {"Data": html_body, "Charset": "UTF-8"},
                    },
                },
            )
            log.info(f"Email sent: {len(jobs)} jobs to {email_config.alert_email}")
            return True
        except ClientError as e:
            log.error(f"SES send_email failed: {e}")
            return False

    def _build_html(self, jobs: List[Job]) -> str:
        cards = ""
        for job in jobs:
            score_color = "#22c55e" if job.score >= 70 else "#f59e0b" if job.score >= 50 else "#6b7280"
            keywords = ", ".join(job.matched_keywords[:8])
            salary_row = f"<p style='margin:4px 0;color:#6b7280;'>💰 {job.salary}</p>" if job.salary else ""
            cards += f"""
            <div style="border:1px solid #e5e7eb;border-radius:8px;padding:16px;margin-bottom:16px;">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                <div>
                  <h2 style="margin:0 0 4px;font-size:18px;">
                    <a href="{job.url}" style="color:#1d4ed8;text-decoration:none;">{job.title}</a>
                  </h2>
                  <p style="margin:0 0 4px;font-weight:600;color:#374151;">{job.company}</p>
                  <p style="margin:4px 0;color:#6b7280;">📍 {job.location}</p>
                  {salary_row}
                  <p style="margin:4px 0;color:#6b7280;">🏢 Source: <strong>{job.source.title()}</strong>
                    {' · 🕐 ' + job.posted_date if job.posted_date else ''}
                  </p>
                </div>
                <div style="text-align:center;min-width:60px;">
                  <div style="font-size:22px;font-weight:700;color:{score_color};">{job.score}</div>
                  <div style="font-size:11px;color:#9ca3af;">/ 100</div>
                </div>
              </div>
              <div style="margin-top:10px;padding-top:10px;border-top:1px solid #f3f4f6;">
                <p style="margin:0;font-size:13px;color:#6b7280;">
                  <strong>Matched:</strong> {keywords}
                </p>
              </div>
              <div style="margin-top:10px;">
                <a href="{job.url}" style="background:#1d4ed8;color:white;padding:8px 16px;
                   border-radius:6px;text-decoration:none;font-size:14px;">Apply Now →</a>
              </div>
            </div>
            """

        return f"""
        <!DOCTYPE html>
        <html>
        <body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
                     max-width:640px;margin:0 auto;padding:20px;background:#f9fafb;">
          <div style="background:white;border-radius:12px;padding:24px;border:1px solid #e5e7eb;">
            <h1 style="margin:0 0 8px;color:#111827;">🔍 {len(jobs)} New Job Alert{'s' if len(jobs) > 1 else ''}</h1>
            <p style="color:#6b7280;margin:0 0 24px;">
              Found {len(jobs)} new matching role{'s' if len(jobs) > 1 else ''} across Indeed, Dice, and LinkedIn.
            </p>
            {cards}
            <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0;">
            <p style="color:#9ca3af;font-size:12px;margin:0;">
              Job Scraper Alert System · Running on AWS Lambda · 
              <a href="https://github.com/akhilkumar998/job-scraper" style="color:#6b7280;">GitHub</a>
            </p>
          </div>
        </body>
        </html>
        """

    def _build_text(self, jobs: List[Job]) -> str:
        lines = [f"🔍 {len(jobs)} New Job Alert(s)\n", "=" * 50]
        for i, job in enumerate(jobs, 1):
            lines += [
                f"\n{i}. {job.title}",
                f"   Company:  {job.company}",
                f"   Location: {job.location}",
                f"   Score:    {job.score}/100",
                f"   Source:   {job.source.title()}",
                f"   URL:      {job.url}",
            ]
            if job.salary:
                lines.append(f"   Salary:   {job.salary}")
            if job.matched_keywords:
                lines.append(f"   Keywords: {', '.join(job.matched_keywords[:6])}")
        return "\n".join(lines)
