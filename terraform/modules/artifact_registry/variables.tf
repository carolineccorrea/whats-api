variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
  default     = "us-central1"
}

variable "repository_name" {
  description = "Artifact Registry repository name"
  type        = string
  default     = "wpp-api"
}

variable "description" {
  description = "Repository description"
  type        = string
  default     = "Docker images for WPP API and WAHA services"
}

variable "service_account_email" {
  description = "Service account email for IAM permissions"
  type        = string
}
