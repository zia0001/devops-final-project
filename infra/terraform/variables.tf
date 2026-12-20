variable "aws_region" {
  description = "AWS region for the demo instance"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name tag and security group prefix"
  type        = string
  default     = "task-tracker-demo"
}

variable "instance_type" {
  description = "EC2 instance type; monitoring may need more memory than a micro instance"
  type        = string
  default     = "t3.micro"
}

variable "key_name" {
  description = "Name of an existing EC2 key pair in this AWS region"
  type        = string
}

variable "admin_cidr" {
  description = "Administrator public IPv4 CIDR for SSH and the Kubernetes NodePort"
  type        = string

  validation {
    condition     = can(cidrnetmask(var.admin_cidr))
    error_message = "admin_cidr must be a valid IPv4 CIDR, such as 203.0.113.10/32."
  }
}
