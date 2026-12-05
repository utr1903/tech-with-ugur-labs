# A dedicated user that can do exactly one thing: call one model.
resource "aws_iam_user" "agent" {
  name = var.name
}

resource "aws_iam_user_policy" "bedrock_invoke" {
  name = "${var.name}-bedrock-invoke"
  user = aws_iam_user.agent.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "InvokeOneModel"
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream",
        ]
        Resource = data.aws_bedrock_foundation_model.agent.model_arn
      },
      {
        # Lets the user authenticate with a Bedrock API key.
        Sid      = "AllowBearerToken"
        Effect   = "Allow"
        Action   = "bedrock:CallWithBearerToken"
        Resource = "*"
      },
    ]
  })
}

output "iam_user_name" {
  description = "Name of the Bedrock-only IAM user."
  value       = aws_iam_user.agent.name
}
