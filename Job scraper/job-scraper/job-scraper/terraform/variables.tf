# terraform/variables.tf

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "dynamodb_table_name" {
  description = "DynamoDB table name for job deduplication"
  type        = string
  default     = "job-scraper-seen"
}

variable "alert_email" {
  description = "Email address to send job alerts to"
  type        = string
}

variable "from_email" {
  description = "SES verified sender email"
  type        = string
}

variable "alert_phone_number" {
  description = "Phone number to SMS alerts (E.164 format: +12125551234)"
  type        = string
}

variable "twilio_account_sid" {
  description = "Twilio Account SID"
  type        = string
  sensitive   = true
}

variable "twilio_auth_token" {
  description = "Twilio Auth Token"
  type        = string
  sensitive   = true
}

variable "twilio_from_number" {
  description = "Twilio sender phone number (E.164 format)"
  type        = string
}

variable "linkedin_email" {
  description = "LinkedIn login email"
  type        = string
  sensitive   = true
}

variable "linkedin_password" {
  description = "LinkedIn login password"
  type        = string
  sensitive   = true
}

variable "chromium_layer_arn" {
  description = "ARN of the Chromium Lambda layer (serverless-chrome)"
  type        = string
  # Get latest ARN from: https://github.com/shelfio/chrome-aws-lambda-layer
  default = "arn:aws:lambda:us-east-1:764866452798:layer:chrome-aws-lambda:45"
}

variable "schedule_expression" {
  description = "EventBridge schedule expression"
  type        = string
  default     = "rate(2 hours)"
  # Other options:
  # "rate(1 hour)"
  # "cron(0 9,12,15,18 * * ? *)"  — 9am, 12pm, 3pm, 6pm UTC
}
