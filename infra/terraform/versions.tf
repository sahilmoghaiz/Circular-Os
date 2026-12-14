# Terraform settings: which Terraform and which AWS plugin ("provider") versions we use.
# Pinning versions means the project builds the same way next month as it does today.
terraform {
  required_version = ">= 1.6"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

# The AWS provider: which account (profile) and which region everything is created in.
provider "aws" {
  region  = var.region
  profile = var.aws_profile

  # Every resource we create gets these labels, so it is easy to find (and bill) later.
  default_tags {
    tags = {
      Project   = "circularos"
      ManagedBy = "terraform"
    }
  }
}
