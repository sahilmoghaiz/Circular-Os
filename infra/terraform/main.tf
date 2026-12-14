# main.tf holds only what is SHARED by every service file.
# Each AWS service gets its own file: s3.tf, and later bedrock.tf, ses.tf, textract.tf, ...

# Asks AWS "who am I?" (creates nothing). Used for the connection test and for naming.
data "aws_caller_identity" "current" {}

locals {
  # Common prefix for resource names. Your account number makes global names (like S3 buckets) unique.
  name_prefix = "circularos-${data.aws_caller_identity.current.account_id}"
}

output "connected_as" {
  description = "The AWS user Terraform is acting as."
  value       = data.aws_caller_identity.current.arn
}
