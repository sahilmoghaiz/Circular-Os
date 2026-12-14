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

# ---------------------------------------------------------------------------
# Step 10c: safety settings
# ---------------------------------------------------------------------------

# 1) Block ALL public access on every bucket (the classic cause of cloud data leaks).
resource "aws_s3_bucket_public_access_block" "stage" {
  for_each = local.stages
  bucket   = aws_s3_bucket.stage[each.key].id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# 2) Encrypt everything at rest with AWS-managed keys (AES-256). Free.
resource "aws_s3_bucket_server_side_encryption_configuration" "stage" {
  for_each = local.stages
  bucket   = aws_s3_bucket.stage[each.key].id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# 3) Versioning on the RAW bucket only: raw data must never be lost or silently overwritten.
resource "aws_s3_bucket_versioning" "raw" {
  bucket = aws_s3_bucket.stage["raw"].id

  versioning_configuration {
    status = "Enabled"
  }
}

# 4) Keep the bill near zero: delete superseded versions after 30 days and
#    clean up abandoned half-finished uploads after 7 days.
resource "aws_s3_bucket_lifecycle_configuration" "raw" {
  bucket     = aws_s3_bucket.stage["raw"].id
  depends_on = [aws_s3_bucket_versioning.raw]

  rule {
    id     = "expire-old-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 30
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}
