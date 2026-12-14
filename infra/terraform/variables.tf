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
