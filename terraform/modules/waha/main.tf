# Cloud Run v2 para o WAHA
# NOTA: GCS FUSE removido pois bloqueia o WAHA ao gerar pre-keys no startup
# (concurrent streaming write limit do GCS FUSE é atingido com ~200 pre-keys)
# Persistência de sessão = re-scan QR após restart do container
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

}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.allow_unauthenticated ? 1 : 0
  name     = google_cloud_run_v2_service.waha.name
  location = google_cloud_run_v2_service.waha.location
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "allUsers"
}
