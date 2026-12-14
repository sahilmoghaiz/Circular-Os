# Step 10a: connection test. Asks AWS "who am I?" (creates nothing).
data "aws_caller_identity" "current" {}

output "connected_as" {
  description = "The AWS user Terraform is acting as."
  value       = data.aws_caller_identity.current.arn
}

# Step 10b: three S3 buckets, one per data stage (the medallion idea, as storage):
#   raw        - files exactly as they arrived (never edited)
#   clean      - data after cleaning and validation
#   quarantine - rejected rows, kept for review and for the poster notification
#
# S3 bucket names are unique across ALL of AWS, so we put your account number in the name.
locals {
  stages      = toset(["raw", "clean", "quarantine"])
  name_prefix = "circularos-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket" "stage" {
  for_each = local.stages

  bucket = "${local.name_prefix}-${each.key}"

  # Safety: Terraform refuses to delete a bucket that still contains files.
  force_destroy = false

  tags = {
    Stage = each.key
  }
}

output "bucket_names" {
  description = "Names of the three data buckets."
  value       = { for stage, b in aws_s3_bucket.stage : stage => b.bucket }
}
