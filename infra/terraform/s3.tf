# S3: three buckets, one per data stage (the bronze/silver idea, as cloud storage):
#   raw        - files exactly as they arrived (never edited)
#   clean      - data after cleaning and validation
#   quarantine - rejected rows, kept for review and for the poster notification

locals {
  stages = toset(["raw", "clean", "quarantine"])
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
