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

# Artifact Registry Repository
resource "google_artifact_registry_repository" "docker" {
  location      = "us-central1"
  repository_id = "wpp-api"
  description   = "Docker images for WPP API and WAHA services"
  format        = "DOCKER"
}

output "artifact_registry_url" {
  value = "us-central1-docker.pkg.dev/ia-project-462816/wpp-api"
}
