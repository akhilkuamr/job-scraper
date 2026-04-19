# terraform/main.tf — Lambda + EventBridge + DynamoDB + IAM

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ── DynamoDB — job deduplication store ────────────────────────────────────────

resource "aws_dynamodb_table" "job_seen" {
  name         = var.dynamodb_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "uid"

  attribute {
    name = "uid"
    type = "S"
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  tags = {
    Project = "job-scraper"
  }
}

# ── SNS Topic — email notifications ───────────────────────────────────────────

resource "aws_sns_topic" "job_alerts" {
  name = "job-scraper-alerts"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.job_alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# ── IAM Role for Lambda ────────────────────────────────────────────────────────

resource "aws_iam_role" "lambda_role" {
  name = "job-scraper-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "job-scraper-lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query"
        ]
        Resource = aws_dynamodb_table.job_seen.arn
      },
      {
        Effect   = "Allow"
        Action   = ["ses:SendEmail", "ses:SendRawEmail"]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = aws_sns_topic.job_alerts.arn
      },
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = "arn:aws:secretsmanager:${var.aws_region}:*:secret:job-scraper/*"
      }
    ]
  })
}

# ── Lambda Function ────────────────────────────────────────────────────────────

resource "aws_lambda_function" "job_scraper" {
  function_name    = "job-scraper"
  role             = aws_iam_role.lambda_role.arn
  handler          = "lambda_handler.handler"
  runtime          = "python3.11"
  filename         = "${path.module}/../lambda_package.zip"
  source_code_hash = filebase64sha256("${path.module}/../lambda_package.zip")
  timeout          = 900   # 15 minutes (scraping takes time)
  memory_size      = 2048  # 2GB for Chromium

  # Chromium Lambda layer (serverless-chrome)
  layers = [var.chromium_layer_arn]

  environment {
    variables = {
      DYNAMODB_TABLE       = aws_dynamodb_table.job_seen.name
      SNS_TOPIC_ARN        = aws_sns_topic.job_alerts.arn
      AWS_REGION_NAME      = var.aws_region
      ALERT_EMAIL          = var.alert_email
      ALERT_PHONE_NUMBER   = var.alert_phone_number
      FROM_EMAIL           = var.from_email
      HEADLESS             = "true"
      TWILIO_ACCOUNT_SID   = var.twilio_account_sid
      TWILIO_AUTH_TOKEN    = var.twilio_auth_token
      TWILIO_FROM_NUMBER   = var.twilio_from_number
      LINKEDIN_EMAIL       = var.linkedin_email
      LINKEDIN_PASSWORD    = var.linkedin_password
    }
  }

  tags = {
    Project = "job-scraper"
  }
}

# ── CloudWatch Log Group ───────────────────────────────────────────────────────

resource "aws_cloudwatch_log_group" "job_scraper" {
  name              = "/aws/lambda/job-scraper"
  retention_in_days = 14
}

# ── EventBridge — schedule ────────────────────────────────────────────────────

resource "aws_cloudwatch_event_rule" "schedule" {
  name                = "job-scraper-schedule"
  description         = "Trigger job scraper every 2 hours"
  schedule_expression = var.schedule_expression
}

resource "aws_cloudwatch_event_target" "lambda" {
  rule      = aws_cloudwatch_event_rule.schedule.name
  target_id = "job-scraper-lambda"
  arn       = aws_lambda_function.job_scraper.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.job_scraper.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule.arn
}
