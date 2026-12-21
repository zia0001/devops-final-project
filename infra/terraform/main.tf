terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

resource "aws_security_group" "task_tracker" {
  name        = "launch-wizard-2"
  description = "launch-wizard-2 created 2026-12-20T21:12:19.845Z"
  vpc_id      = "vpc-043cd5b5976a5029a"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_instance" "task_tracker" {
  ami                         = "ami-0864a011ed449f3f0"
  instance_type               = var.instance_type
  key_name                    = var.key_name
  subnet_id                   = "subnet-06dcc47a6ca604ba8"
  vpc_security_group_ids      = [aws_security_group.task_tracker.id]
  associate_public_ip_address = true
  ebs_optimized               = true
  monitoring                  = false

  root_block_device {
    volume_size           = 30
    volume_type           = "gp3"
    encrypted             = false
    delete_on_termination = true
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
    instance_metadata_tags      = "disabled"
  }

  tags = {
    Name = "devops-final-project"
  }

  lifecycle {
    prevent_destroy = true
  }
}
