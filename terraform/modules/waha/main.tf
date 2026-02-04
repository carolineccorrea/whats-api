resource "google_cloud_run_service" "waha" {
  name     = var.service_name
  location = var.region
  project  = var.project_id

  template {
    spec {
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

      container_concurrency = var.container_concurrency
      timeout_seconds       = var.timeout_seconds
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale" = var.min_instances
        "autoscaling.knative.dev/maxScale" = var.max_instances
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [
      template[0].metadata[0].annotations["run.googleapis.com/client-name"],
      template[0].metadata[0].annotations["run.googleapis.com/client-version"],
    ]
  }
}

resource "google_cloud_run_service_iam_member" "public" {
  count    = var.allow_unauthenticated ? 1 : 0
  service  = google_cloud_run_service.waha.name
  location = google_cloud_run_service.waha.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}
