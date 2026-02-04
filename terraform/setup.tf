# ==========================================
# Terraform Setup - Artifact Registry
# ==========================================

terraform {
  required_version = ">= 1.0"
  
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = "ia-project-462816"
  region  = "us-central1"
}

# Data source para verificar se repositório existe
data "google_artifact_registry_repository" "docker" {
  count             = 0  # Desabilitado por enquanto
  location          = "us-central1"
  repository_id     = "wpp-api"
}

# Artifact Registry Repository - Só cria se não existir
resource "google_artifact_registry_repository" "docker" {
  location      = "us-central1"
  repository_id = "wpp-api"
  description   = "Docker images for WPP API and WAHA services"
  format        = "DOCKER"
  
  lifecycle {
    ignore_changes = [all]
    prevent_destroy = true
  }
}

output "artifact_registry_url" {
  value = "us-central1-docker.pkg.dev/ia-project-462816/wpp-api"
}
