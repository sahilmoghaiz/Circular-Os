# SES: sends the "your listing was rejected" emails (task 11).
#
# SES starts in SANDBOX mode: it can only send FROM and TO verified addresses.
# Each address below gets an AWS verification email; the owner clicks the link once.
# The addresses themselves come from terraform.tfvars, which is git-ignored (never committed).

locals {
  ses_identities = toset(concat([var.sender_email], var.notification_emails))
}

resource "aws_sesv2_email_identity" "address" {
  for_each       = local.ses_identities
  email_identity = each.value
}
