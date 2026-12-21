output "instance_public_ip" {
  description = "Public IPv4 address of the existing demo instance"
  value       = aws_instance.task_tracker.public_ip
}

output "application_url" {
  description = "Application URL after deploying the app"
  value       = "http://${aws_instance.task_tracker.public_ip}"
}
