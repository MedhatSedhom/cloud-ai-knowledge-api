output "api_url" {
  description = "Public URL of the API"
  value       = "http://${aws_instance.api.public_dns}:8000"
}

output "ecr_repository_url" {
  description = "Push the Docker image here"
  value       = aws_ecr_repository.api.repository_url
}

output "documents_bucket" {
  description = "S3 bucket for document backups"
  value       = aws_s3_bucket.documents.bucket
}

output "log_group" {
  description = "CloudWatch log group for API logs"
  value       = aws_cloudwatch_log_group.api.name
}
