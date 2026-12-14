# Step 10a: connection test only. This creates NOTHING in AWS.
# It asks AWS "who am I?" so we can prove Terraform is connected to the right account and user.
data "aws_caller_identity" "current" {}

output "connected_as" {
  description = "The AWS user Terraform is acting as."
  value       = data.aws_caller_identity.current.arn
}
