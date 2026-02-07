# ==========================================
# Terraform Variables - PROD Environment
# ==========================================

variable "project_id" {
  description = "ID do projeto GCP"
  type        = string
}

variable "region" {
  description = "Região do GCP"
  type        = string
  default     = "us-central1"
}

# ==========================================
# WAHA Configuration
# ==========================================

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

# ==========================================
# FastAPI Configuration
# ==========================================

variable "jwt_secret_key" {
  description = "JWT Secret Key (mín 32 chars)"
  type        = string
  sensitive   = true
}

variable "mongodb_uri_prod" {
  description = "MongoDB URI para PROD"
  type        = string
  sensitive   = true
}

variable "mongodb_database" {
  description = "Nome do banco de dados MongoDB"
  type        = string
  default     = "wpp_database"
}

# ==========================================
# Webhook Configuration
# ==========================================

variable "webhook_url_prod" {
  description = "URL do webhook (FastAPI endpoint)"
  type        = string
  default     = ""
}
# ==========================================
# Redis/Cache Configuration
# ==========================================

variable "upstash_redis_rest_url" {
  description = "Upstash Redis REST API URL"
  type        = string
  sensitive   = true
}

variable "upstash_redis_rest_token" {
  description = "Upstash Redis REST API Token"
  type        = string
  sensitive   = true
}