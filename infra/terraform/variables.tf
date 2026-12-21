variable "aws_region" {
  description = "AWS region for the demo instance"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "Instance type of the existing demo EC2 instance"
  type        = string
  default     = "m7i-flex.large"
}

variable "key_name" {
  description = "Name of an existing EC2 key pair in this AWS region"
  type        = string
}

variable "admin_cidr" {
  description = "Administrator public IPv4 CIDR allowed to use SSH"
  type        = string

  validation {
    condition     = can(cidrnetmask(var.admin_cidr))
    error_message = "admin_cidr must be a valid IPv4 CIDR, such as 203.0.113.10/32."
  }
}
