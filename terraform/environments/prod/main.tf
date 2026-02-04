# ==========================================
# Terraform - PROD Environment
# ==========================================

terraform {
  required_version = ">= 1.0"
  
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }

  # Descomente para usar remote state
  # backend "gcs" {
  #   bucket = "seu-bucket-terraform"
  #   prefix = "wpp-api/prod"
  # }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ==========================================
# Artifact Registry (compartilhado)
# ==========================================

resource "google_artifact_registry_repository" "docker" {
  location      = var.region
  repository_id = "cloud-run-source-deploy"
  description   = "Docker repository for Cloud Run services"
  format        = "DOCKER"
}

# ==========================================
# WAHA Service (PROD)
# ==========================================

module "waha_prod" {
  source = "../../modules/cloud_run"

  service_name         = "wpp-api-waha-prod"
  image                = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.docker.repository_id}/wpp-api-waha:latest"
  region               = var.region
  port                 = 3000
  cpu                  = "2"
  memory               = "2Gi"
  timeout_seconds      = 300
  allow_unauthenticated = true
  min_instances        = 1
  max_instances        = 20
  project_id           = var.project_id

  environment_variables = {
    "WAHA_API_KEY"              = var.waha_api_key
    "WAHA_DASHBOARD_USERNAME"   = var.waha_dashboard_username
    "WAHA_DASHBOARD_PASSWORD"   = var.waha_dashboard_password
    "WHATSAPP_SWAGGER_USERNAME" = var.waha_swagger_username
    "WHATSAPP_SWAGGER_PASSWORD" = var.waha_swagger_password
    "WHATSAPP_API_ENABLE_SWAGGER" = "false"
    "WHATSAPP_API_WORKERS"      = "4"
    "WAHA_BROWSER_ARGS"         = "--no-sandbox,--disable-setuid-sandbox,--disable-dev-shm-usage,--disable-gpu,--no-first-run,--no-zygote,--single-process,--disable-extensions"
    "WEBHOOK_URL"               = var.webhook_url_prod != "" ? var.webhook_url_prod : ""
  }

  labels = {
    environment = "prod"
    team        = "platform"
  }

  depends_on = [google_artifact_registry_repository.docker]
}

# ==========================================
# FastAPI Service (PROD)
# ==========================================

module "fastapi_prod" {
  source = "../../modules/cloud_run"

  service_name         = "wpp-api-prod"
  image                = "gcr.io/${var.project_id}/wpp-api-prod:latest"
  region               = var.region
  port                 = 8080
  cpu                  = "2"
  memory               = "1Gi"
  timeout_seconds      = 300
  allow_unauthenticated = true
  min_instances        = 1
  max_instances        = 20
  project_id           = var.project_id

  environment_variables = {
    "JWT_SECRET_KEY"    = var.jwt_secret_key
    "MONGODB_URI"       = var.mongodb_uri_prod
    "MONGODB_DATABASE"  = var.mongodb_database
    "WAHA_BASE_URL"     = module.waha_prod.url
    "WAHA_API_KEY"      = var.waha_api_key
    "BROKER_HOST"       = "0.0.0.0"
    "BROKER_PORT"       = "8080"
    "LOG_LEVEL"         = "INFO"
  }

  labels = {
    environment = "prod"
    team        = "platform"
  }

  depends_on = [module.waha_prod]
}

# ==========================================
# Outputs
# ==========================================

output "waha_prod_url" {
  description = "URL do WAHA PROD"
  value       = module.waha_prod.url
}

output "fastapi_prod_url" {
  description = "URL do FastAPI PROD"
  value       = module.fastapi_prod.url
}

output "artifact_registry" {
  description = "Nome do Artifact Registry"
  value       = google_artifact_registry_repository.docker.repository_id
}
