variable "region" {
  description = "AWS region that serves the Bedrock model."
  type        = string
  default     = "us-east-1"
}

variable "model_id" {
  description = "Bedrock foundation model the agent may invoke (and nothing else)."
  type        = string
  default     = "zai.glm-4.7"
}

variable "name" {
  description = "Name of the IAM user and prefix for related resources."
  type        = string
  default     = "twu-hermes-sidekick"
}

variable "key_age_days" {
  description = "Lifetime of the Bedrock API key in days (1-30). The key expires on its own."
  type        = number
  default     = 7

  validation {
    condition     = var.key_age_days >= 1 && var.key_age_days <= 30
    error_message = "key_age_days must be between 1 and 30."
  }
}
