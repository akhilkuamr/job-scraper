# 🔍 Job Scraper & Intelligent Job Alert System

Automated job discovery platform that scrapes Indeed, Dice, and LinkedIn, matches roles against your profile, and delivers real-time Email + SMS alerts via AWS Lambda.

## Architecture

```
EventBridge (cron) → Lambda → [Indeed, Dice, LinkedIn scrapers]
                            → DynamoDB (dedup)
                            → SNS → Email + Twilio SMS
```

## Project Structure

```
job-scraper/
├── lambda_handler.py        # AWS Lambda entry point
├── config.py                # All config & keywords
├── scrapers/
│   ├── base.py              # Base scraper class
│   ├── indeed.py            # Indeed scraper
│   ├── dice.py              # Dice scraper
│   └── linkedin.py          # LinkedIn scraper
├── notifiers/
│   ├── email_notifier.py    # AWS SES email
│   └── sms_notifier.py      # Twilio SMS
├── utils/
│   ├── dedup.py             # DynamoDB dedup
│   ├── matcher.py           # Job matching/scoring
│   └── logger.py            # Structured logging
├── tests/
│   ├── test_scrapers.py
│   └── test_matcher.py
├── terraform/
│   ├── main.tf              # Lambda + EventBridge + DynamoDB
│   ├── variables.tf
│   └── outputs.tf
├── requirements.txt
├── deploy.sh                # One-command deploy
└── .env.example
```

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Fill in your credentials
```

### 3. Test locally
```bash
python lambda_handler.py --local
```

### 4. Deploy to AWS
```bash
chmod +x deploy.sh
./deploy.sh
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `TWILIO_ACCOUNT_SID` | Twilio account SID |
| `TWILIO_AUTH_TOKEN` | Twilio auth token |
| `TWILIO_FROM_NUMBER` | Your Twilio phone number |
| `ALERT_PHONE_NUMBER` | Your personal phone number |
| `ALERT_EMAIL` | Your email address |
| `AWS_REGION` | AWS region (default: us-east-1) |
| `DYNAMODB_TABLE` | DynamoDB table name for dedup |
| `SNS_TOPIC_ARN` | SNS topic ARN for email alerts |
| `LINKEDIN_EMAIL` | LinkedIn login email |
| `LINKEDIN_PASSWORD` | LinkedIn login password |

## Scheduling

By default runs every 2 hours via EventBridge. Change in `terraform/main.tf`:
```hcl
schedule_expression = "rate(2 hours)"
```
