variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "eu-central-1"
}

variable "project" {
  description = "Project name used for naming and tagging"
  type        = string
  default     = "knowledge-api"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "instance_type" {
  description = "EC2 instance type (free-tier eligible by default)"
  type        = string
  default     = "t3.micro"
}

variable "image_tag" {
  description = "Container image tag in ECR to run"
  type        = string
  default     = "latest"
}

variable "allowed_cidr" {
  description = "CIDR allowed to reach the API on port 8000"
  type        = string
  default     = "0.0.0.0/0"
}
