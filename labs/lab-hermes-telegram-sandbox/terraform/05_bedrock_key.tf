# An expiring Bedrock API key for the IAM user above.
resource "aws_iam_service_specific_credential" "bedrock" {
  service_name        = "bedrock.amazonaws.com"
  user_name           = aws_iam_user.agent.name
  credential_age_days = var.key_age_days

  depends_on = [aws_iam_user_policy.bedrock_invoke]
}

output "bedrock_api_key" {
  description = "Bedrock API key (bearer token)."
  value       = aws_iam_service_specific_credential.bedrock.service_credential_secret
  sensitive   = true
}

output "bedrock_key_expires" {
  description = "When the Bedrock API key expires."
  value       = aws_iam_service_specific_credential.bedrock.expiration_date
}

output "bedrock_region" {
  description = "Region to call Bedrock in."
  value       = var.region
}

output "bedrock_model_id" {
  description = "Model the key is allowed to invoke."
  value       = var.model_id
}
