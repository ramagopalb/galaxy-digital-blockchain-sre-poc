# Blockchain Node Kubernetes Deployment
# Terraform module for deploying blockchain validator nodes on K8s

terraform {
  required_version = ">= 1.5.0"
}

variable "namespace" {
  description = "Kubernetes namespace for blockchain nodes"
  type        = string
  default     = "blockchain-infra"
}

variable "node_type" {
  description = "Type of blockchain node (ethereum, bitcoin, solana)"
  type        = string
  default     = "ethereum"
}

variable "replicas" {
  description = "Number of node replicas"
  type        = number
  default     = 2
}

variable "cpu_request" {
  description = "CPU request per node"
  type        = string
  default     = "2000m"
}

variable "memory_request" {
  description = "Memory request per node"
  type        = string
  default     = "8Gi"
}

variable "storage_size" {
  description = "Persistent volume size"
  type        = string
  default     = "500Gi"
}

variable "monitoring_enabled" {
  description = "Enable Prometheus monitoring"
  type        = bool
  default     = true
}

# Outputs
output "namespace" {
  value       = var.namespace
  description = "Kubernetes namespace"
}

output "node_type" {
  value       = var.node_type
  description = "Blockchain node type"
}

output "monitoring_enabled" {
  value       = var.monitoring_enabled
  description = "Whether monitoring is enabled"
}
