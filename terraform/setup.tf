terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Artifact Registry Repository
resource "google_artifact_registry_repository" "docker" {
  location      = var.region
  repository_id = "wpp-api"
  description   = "Docker images for WPP API and WAHA services"
  format        = "DOCKER"
}

output "artifact_registry_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/wpp-api"
}
