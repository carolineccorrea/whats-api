variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
  default     = "us-central1"
}

variable "waha_api_key" {
  description = "WAHA API Key"
  type        = string
  sensitive   = true
}

variable "waha_dashboard_username" {
  description = "WAHA Dashboard Username"
  type        = string
  default     = "admin"
}

variable "waha_dashboard_password" {
  description = "WAHA Dashboard Password"
  type        = string
  sensitive   = true
}

variable "waha_swagger_username" {
  description = "WAHA Swagger Username"
  type        = string
  default     = "admin"
}

variable "waha_swagger_password" {
  description = "WAHA Swagger Password"
  type        = string
  sensitive   = true
}

variable "jwt_secret_key" {
  description = "JWT Secret Key"
  type        = string
  sensitive   = true
}

variable "mongodb_uri_dev" {
  description = "MongoDB URI for DEV"
  type        = string
  sensitive   = true
}

variable "mongodb_uri_prod" {
  description = "MongoDB URI for PROD"
  type        = string
  sensitive   = true
}

variable "waha_base_url_dev" {
  description = "WAHA Base URL for DEV (optional, will use default if empty)"
  type        = string
  default     = ""
}

variable "waha_base_url_prod" {
  description = "WAHA Base URL for PROD (optional, will use default if empty)"
  type        = string
  default     = ""
}

variable "webhook_url_dev" {
  description = "Webhook URL for WAHA DEV (FastAPI endpoint)"
  type        = string
  default     = ""
}

variable "webhook_url_prod" {
  description = "Webhook URL for WAHA PROD (FastAPI endpoint)"
  type        = string
  default     = ""
}
