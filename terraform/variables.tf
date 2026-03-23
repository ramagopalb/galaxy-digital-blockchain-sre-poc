# Additional variables for blockchain node deployment

variable "environment" {
  description = "Deployment environment (dev, staging, production)"
  type        = string
  default     = "dev"
}

variable "pagerduty_routing_key" {
  description = "PagerDuty routing key for alerts"
  type        = string
  default     = ""
  sensitive   = true
}

variable "grafana_url" {
  description = "Grafana instance URL for dashboard provisioning"
  type        = string
  default     = "http://grafana.monitoring:3000"
}

variable "tags" {
  description = "Common tags for resources"
  type        = map(string)
  default = {
    project     = "blockchain-sre-poc"
    managed_by  = "terraform"
    team        = "sre"
  }
}
