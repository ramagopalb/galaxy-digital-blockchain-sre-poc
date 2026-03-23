# Terraform outputs for blockchain node deployment

output "environment" {
  value       = var.environment
  description = "Deployment environment"
}

output "tags" {
  value       = var.tags
  description = "Applied resource tags"
}
