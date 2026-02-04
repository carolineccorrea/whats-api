# ==========================================
# Terraform - DEV Environment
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
  #   prefix = "wpp-api/dev"
  # }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ==========================================
# Artifact Registry
# ==========================================

resource "google_artifact_registry_repository" "docker" {
  location      = var.region
  repository_id = "cloud-run-source-deploy"
  description   = "Docker repository for Cloud Run services"
  format        = "DOCKER"
}

# ==========================================
# WAHA Service (DEV)
# ==========================================

module "waha_dev" {
  source = "../../modules/cloud_run"

  service_name         = "wpp-api-waha-dev"
  image                = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.docker.repository_id}/wpp-api-waha:latest"
  region               = var.region
  port                 = 3000
  cpu                  = "2"
  memory               = "2Gi"
  timeout_seconds      = 300
  allow_unauthenticated = true
  min_instances        = 0
  max_instances        = 10
  project_id           = var.project_id

  environment_variables = {
    "WAHA_API_KEY"              = var.waha_api_key
    "WAHA_DASHBOARD_USERNAME"   = var.waha_dashboard_username
    "WAHA_DASHBOARD_PASSWORD"   = var.waha_dashboard_password
    "WHATSAPP_SWAGGER_USERNAME" = var.waha_swagger_username
    "WHATSAPP_SWAGGER_PASSWORD" = var.waha_swagger_password
    "WHATSAPP_API_ENABLE_SWAGGER" = "true"
    "WHATSAPP_API_WORKERS"      = "1"
    "WAHA_BROWSER_ARGS"         = "--no-sandbox,--disable-setuid-sandbox,--disable-dev-shm-usage,--disable-gpu,--no-first-run,--no-zygote,--single-process,--disable-extensions"
    "WEBHOOK_URL"               = var.webhook_url_dev != "" ? var.webhook_url_dev : ""
  }

  labels = {
    environment = "dev"
    team        = "platform"
  }

  depends_on = [google_artifact_registry_repository.docker]
}

# ==========================================
# FastAPI Service (DEV)
# ==========================================

module "fastapi_dev" {
  source = "../../modules/cloud_run"

  service_name         = "wpp-api-dev"
  image                = "gcr.io/${var.project_id}/wpp-api-dev:latest"
  region               = var.region
  port                 = 8080
  cpu                  = "1"
  memory               = "512Mi"
  timeout_seconds      = 300
  allow_unauthenticated = true
  min_instances        = 0
  max_instances        = 10
  project_id           = var.project_id

  environment_variables = {
    "JWT_SECRET_KEY"    = var.jwt_secret_key
    "MONGODB_URI"       = var.mongodb_uri_dev
    "MONGODB_DATABASE"  = var.mongodb_database
    "WAHA_BASE_URL"     = module.waha_dev.url
    "WAHA_API_KEY"      = var.waha_api_key
    "BROKER_HOST"       = "0.0.0.0"
    "BROKER_PORT"       = "8080"
  }

  labels = {
    environment = "dev"
    team        = "platform"
  }

  depends_on = [module.waha_dev]
}

# ==========================================
# Outputs
# ==========================================

output "waha_dev_url" {
  description = "URL do WAHA DEV"
  value       = module.waha_dev.url
}

output "fastapi_dev_url" {
  description = "URL do FastAPI DEV"
  value       = module.fastapi_dev.url
}

output "artifact_registry" {
  description = "Nome do Artifact Registry"
  value       = google_artifact_registry_repository.docker.repository_id
}
