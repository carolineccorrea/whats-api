# Bucket GCS para persistir o store NOWEB do WAHA entre reinicializações
resource "google_storage_bucket" "waha_store" {
  name          = "${var.project_id}-${var.service_name}-sessions"
  location      = var.region
  project       = var.project_id
  force_destroy = true

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition { age = 90 }
    action { type = "Delete" }
  }
}

# Permissão para a Service Account padrão do Compute acessar o bucket
data "google_project" "project" {
  project_id = var.project_id
}

resource "google_storage_bucket_iam_member" "waha_store_sa" {
  bucket = google_storage_bucket.waha_store.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${data.google_project.project.number}-compute@developer.gserviceaccount.com"
}

# Cloud Run v2: suporta volume mounts (GCS FUSE)
resource "google_cloud_run_v2_service" "waha" {
  name     = var.service_name
  location = var.region
  project  = var.project_id

  template {
    containers {
      image = var.image

      ports {
        container_port = 3000
      }

      resources {
        limits = {
          cpu    = var.cpu
          memory = var.memory
        }
      }

      env {
        name  = "WAHA_API_KEY"
        value = var.waha_api_key
      }

      env {
        name  = "WAHA_DASHBOARD_PASSWORD"
        value = var.waha_dashboard_password
      }

      env {
        name  = "WAHA_SWAGGER_PASSWORD"
        value = var.waha_swagger_password
      }

      env {
        name  = "MONGODB_URL"
        value = var.mongodb_uri
      }

      env {
        name  = "WHATSAPP_HOOK_URL"
        value = var.webhook_url
      }

      env {
        name  = "WHATSAPP_HOOK_EVENTS"
        value = "*"
      }

      # Volume mount para persistir sessões NOWEB entre restarts
      # CRÍTICO: /app/.sessions é o diretório padrão do WAHA para auth state
      volume_mounts {
        name       = "waha-sessions"
        mount_path = "/app/.sessions"
      }
    }

    # Volume GCS para persistir /app/.sessions entre restarts do container
    volumes {
      name = "waha-sessions"
      gcs {
        bucket    = google_storage_bucket.waha_store.name
        read_only = false
      }
    }

    scaling {
      min_instance_count = tonumber(var.min_instances)
      max_instance_count = tonumber(var.max_instances)
    }

    timeout = "${var.timeout_seconds}s"

    max_instance_request_concurrency = var.container_concurrency
  }

  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }

  depends_on = [google_storage_bucket_iam_member.waha_store_sa]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.allow_unauthenticated ? 1 : 0
  name     = google_cloud_run_v2_service.waha.name
  location = google_cloud_run_v2_service.waha.location
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "allUsers"
}
