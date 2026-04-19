# terraform/outputs.tf

output "lambda_function_arn" {
  description = "ARN of the job scraper Lambda function"
  value       = aws_lambda_function.job_scraper.arn
}

output "lambda_function_name" {
  description = "Name of the job scraper Lambda function"
  value       = aws_lambda_function.job_scraper.function_name
}

output "dynamodb_table_name" {
  description = "DynamoDB table used for deduplication"
  value       = aws_dynamodb_table.job_seen.name
}

output "sns_topic_arn" {
  description = "SNS topic ARN for job alert emails"
  value       = aws_sns_topic.job_alerts.arn
}

output "schedule" {
  description = "EventBridge schedule expression"
  value       = aws_cloudwatch_event_rule.schedule.schedule_expression
}

output "cloudwatch_logs" {
  description = "CloudWatch log group for Lambda"
  value       = aws_cloudwatch_log_group.job_scraper.name
}
