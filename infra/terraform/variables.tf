# Settings that can be changed in one place.

variable "region" {
  description = "AWS region for everything in this project (Paris)."
  type        = string
  default     = "eu-west-3"
}

variable "aws_profile" {
  description = "Name of the local AWS CLI profile holding the circularos-terraform keys."
  type        = string
  default     = "circularos"
}

# ---- SES (email) settings: values live in a LOCAL, git-ignored file (terraform.tfvars) ----

variable "sender_email" {
  description = "Address the quarantine emails are sent FROM. Must be verified in SES."
  type        = string
}

variable "notification_emails" {
  description = "Test inboxes that stand in for posters. Each must be verified in SES (sandbox)."
  type        = list(string)
}
