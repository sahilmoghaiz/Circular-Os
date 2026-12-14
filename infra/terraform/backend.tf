# Remote state (step 10f): Terraform keeps its memory file in S3 instead of on one laptop.
#
# A backend block cannot use variables, so the values are written out here.
# The bucket is created in s3.tf (aws_s3_bucket.tfstate), which must exist BEFORE this is used.
terraform {
  backend "s3" {
    bucket  = "circularos-851188704481-tfstate"
    key     = "circularos/terraform.tfstate"
    region  = "eu-west-3"
    profile = "circularos"
    encrypt = true

    # S3's own lock file stops two runs from changing the state at the same time.
    use_lockfile = true
  }
}
