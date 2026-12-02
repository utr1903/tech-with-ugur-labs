data "aws_caller_identity" "current" {}

# Fails the plan early if the model id does not exist in the region.
data "aws_bedrock_foundation_model" "agent" {
  model_id = var.model_id
}
