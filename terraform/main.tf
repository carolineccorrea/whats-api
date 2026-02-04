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
  project = var.project_id
  region  = var.region
}

# Artifact Registry Repository (idempotente - não cria se já existir)
resource "google_artifact_registry_repository" "docker_repo" {
  location      = var.region
  repository_id = "cloud-run-source-deploy"
  description   = "Docker repository for Cloud Run services"
  format        = "DOCKER"
}

# WAHA DEV Service
resource "google_cloud_run_service" "waha_dev" {
  name     = "wpp-api-waha-dev"
  location = var.region

  template {
    spec {
      containers {
        image = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.docker_repo.repository_id}/wpp-api-waha-dev:latest"
        
        ports {
          container_port = 3000
        }

        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }

        env {
          name  = "WAHA_API_KEY"
          value = var.waha_api_key
        }
        env {
          name  = "WAHA_DASHBOARD_USERNAME"
          value = var.waha_dashboard_username
        }
        env {
          name  = "WAHA_DASHBOARD_PASSWORD"
          value = var.waha_dashboard_password
        }
        env {
          name  = "WHATSAPP_SWAGGER_USERNAME"
          value = var.waha_swagger_username
        }
        env {
          name  = "WHATSAPP_SWAGGER_PASSWORD"
          value = var.waha_swagger_password
        }
        env {
          name  = "WHATSAPP_API_ENABLE_SWAGGER"
          value = "true"
        }
        env {
          name  = "WHATSAPP_API_WORKERS"
          value = "1"
        }
        env {
          name  = "WAHA_BROWSER_ARGS"
          value = "--no-sandbox,--disable-setuid-sandbox,--disable-dev-shm-usage,--disable-gpu,--no-first-run,--no-zygote,--single-process,--disable-extensions"
        }
        env {
          name  = "WEBHOOK_URL"
          value = coalesce(
            var.webhook_url_dev != "" ? var.webhook_url_dev : null,
            try(google_cloud_run_service.fastapi_dev.status[0].url, "") != "" ? "${google_cloud_run_service.fastapi_dev.status[0].url}/webhook" : ""
          )
        }
      }

      timeout_seconds = 300
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale"                = "10"
        "autoscaling.knative.dev/minScale"                = "0"
        "run.googleapis.com/execution-environment"        = "gen2"
        "run.googleapis.com/cpu-throttling"              = "false"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [template[0].spec[0].containers[0].image]
  }

  depends_on = [google_cloud_run_service.fastapi_dev]
}

# WAHA PROD Service
resource "google_cloud_run_service" "waha_prod" {
  name     = "wpp-api-waha-prod"
  location = var.region

  template {
    spec {
      containers {
        image = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.docker_repo.repository_id}/wpp-api-waha-prod:latest"
        
        ports {
          container_port = 3000
        }

        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }

        env {
          name  = "WAHA_API_KEY"
          value = var.waha_api_key
        }
        env {
          name  = "WAHA_DASHBOARD_USERNAME"
          value = var.waha_dashboard_username
        }
        env {
          name  = "WAHA_DASHBOARD_PASSWORD"
          value = var.waha_dashboard_password
        }
        env {
          name  = "WHATSAPP_SWAGGER_USERNAME"
          value = var.waha_swagger_username
        }
        env {
          name  = "WHATSAPP_SWAGGER_PASSWORD"
          value = var.waha_swagger_password
        }
        env {
          name  = "WHATSAPP_API_ENABLE_SWAGGER"
          value = "true"
        }
        env {
          name  = "WHATSAPP_API_WORKERS"
          value = "1"
        }
        env {
          name  = "WAHA_BROWSER_ARGS"
          value = "--no-sandbox,--disable-setuid-sandbox,--disable-dev-shm-usage,--disable-gpu,--no-first-run,--no-zygote,--single-process,--disable-extensions"
        }
        env {
          name  = "WEBHOOK_URL"
          value = coalesce(
            var.webhook_url_prod != "" ? var.webhook_url_prod : null,
            try(google_cloud_run_service.fastapi_prod.status[0].url, "") != "" ? "${google_cloud_run_service.fastapi_prod.status[0].url}/webhook" : ""
          )
        }
      }

      timeout_seconds = 300
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale"                = "10"
        "autoscaling.knative.dev/minScale"                = "0"
        "run.googleapis.com/execution-environment"        = "gen2"
        "run.googleapis.com/cpu-throttling"              = "false"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [template[0].spec[0].containers[0].image]
  }

  depends_on = [google_cloud_run_service.fastapi_prod]
resource "google_cloud_run_service" "fastapi_dev" {
  name     = "wpp-api-dev"
  location = var.region

  template {
    spec {
      containers {
        image = "gcr.io/${var.project_id}/wpp-api-dev:latest"
        
        ports {
          container_port = 8080
        }

        resources {
          limits = {
            cpu    = "1"
            memory = "512Mi"
          }
        }

        env {
          name  = "JWT_SECRET_KEY"
          value = var.jwt_secret_key
        }
        env {
          name  = "MONGODB_URI"
          value = var.mongodb_uri_dev
        }
        env {
          name  = "WAHA_BASE_URL"
          value = coalesce(
            try(google_cloud_run_service.waha_dev.status[0].url, ""),
            var.waha_base_url_dev != "" ? var.waha_base_url_dev : null,
            "https://wpp-api-waha-dev-904720679240.us-central1.run.app"
          )
        }
        env {
          name  = "WAHA_API_KEY"
          value = var.waha_api_key
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale" = "10"
        "autoscaling.knative.dev/minScale" = "0"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [template[0].spec[0].containers[0].image]
  }

  depends_on = [google_cloud_run_service.waha_dev]
}

# FastAPI PROD Service
resource "google_cloud_run_service" "fastapi_prod" {
  name     = "wpp-api-prod"
  location = var.region

  template {
    spec {
      containers {
        image = "gcr.io/${var.project_id}/wpp-api-prod:latest"
        
        ports {
          container_port = 8080
        }

        resources {
          limits = {
            cpu    = "2"
            memory = "1Gi"
          }
        }

        env {
          name  = "JWT_SECRET_KEY"
          value = var.jwt_secret_key
        }
        env {
          name  = "MONGODB_URI"
          value = var.mongodb_uri_prod
        }
        env {
          name  = "WAHA_BASE_URL"
          value = coalesce(
            try(google_cloud_run_service.waha_prod.status[0].url, ""),
            var.waha_base_url_prod != "" ? var.waha_base_url_prod : null,
            "https://wpp-api-waha-prod-904720679240.us-central1.run.app"
          )
        }
        env {
          name  = "WAHA_API_KEY"
          value = var.waha_api_key
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale" = "10"
        "autoscaling.knative.dev/minScale" = "1"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [template[0].spec[0].containers[0].image]
  }

  depends_on = [google_cloud_run_service.waha_prod]
}

# IAM: Public access for WAHA DEV
resource "google_cloud_run_service_iam_member" "waha_dev_public" {
  service  = google_cloud_run_service.waha_dev.name
  location = google_cloud_run_service.waha_dev.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# IAM: Public access for WAHA PROD
resource "google_cloud_run_service_iam_member" "waha_prod_public" {
  service  = google_cloud_run_service.waha_prod.name
  location = google_cloud_run_service.waha_prod.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# IAM: Public access for FastAPI DEV
resource "google_cloud_run_service_iam_member" "fastapi_dev_public" {
  service  = google_cloud_run_service.fastapi_dev.name
  location = google_cloud_run_service.fastapi_dev.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# IAM: Public access for FastAPI PROD
resource "google_cloud_run_service_iam_member" "fastapi_prod_public" {
  service  = google_cloud_run_service.fastapi_prod.name
  location = google_cloud_run_service.fastapi_prod.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}
