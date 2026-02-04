# ==========================================
# Terraform Module: Cloud Run Service
# Reutilizável para DEV, PROD e outros ambientes
# ==========================================

variable "service_name" {
  description = "Nome do serviço no Cloud Run"
  type        = string
}

variable "image" {
  description = "URL completa da imagem Docker"
  type        = string
}

variable "region" {
  description = "Região do GCP"
  type        = string
  default     = "us-central1"
}

variable "port" {
  description = "Porta que o serviço escuta"
  type        = number
  default     = 8080
}

variable "memory" {
  description = "Memória alocada (ex: 512Mi, 1Gi, 2Gi)"
  type        = string
  default     = "512Mi"
}

variable "cpu" {
  description = "CPU alocada (ex: 1, 2)"
  type        = string
  default     = "1"
}

variable "timeout_seconds" {
  description = "Timeout em segundos"
  type        = number
  default     = 300
}

variable "environment_variables" {
  description = "Variáveis de ambiente"
  type        = map(string)
  default     = {}
}

variable "min_instances" {
  description = "Número mínimo de instâncias"
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Número máximo de instâncias"
  type        = number
  default     = 10
}

variable "allow_unauthenticated" {
  description = "Permitir acesso sem autenticação"
  type        = bool
  default     = false
}

variable "project_id" {
  description = "ID do projeto GCP"
  type        = string
}

variable "labels" {
  description = "Labels para o serviço"
  type        = map(string)
  default     = {}
}

variable "depends_on_services" {
  description = "Serviços dos quais este depende"
  type        = list(any)
  default     = []
}

# ==========================================
# Cloud Run Service
# ==========================================

resource "google_cloud_run_service" "service" {
  name     = var.service_name
  location = var.region
  project  = var.project_id

  template {
    spec {
      containers {
        image = var.image

        ports {
          container_port = var.port
        }

        resources {
          limits = {
            cpu    = var.cpu
            memory = var.memory
          }
        }

        # Mapear variáveis de ambiente
        dynamic "env" {
          for_each = var.environment_variables
          content {
            name  = env.key
            value = env.value
          }
        }
      }

      timeout_seconds = var.timeout_seconds
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale" = tostring(var.max_instances)
        "autoscaling.knative.dev/minScale" = tostring(var.min_instances)
      }

      labels = merge(
        var.labels,
        {
          "managed-by" = "terraform"
          "service"    = var.service_name
        }
      )
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [template[0].spec[0].containers[0].image]
  }

  depends_on = var.depends_on_services
}

# ==========================================
# IAM Policy (opcional)
# ==========================================

resource "google_cloud_run_service_iam_member" "public_access" {
  count    = var.allow_unauthenticated ? 1 : 0
  service  = google_cloud_run_service.service.name
  location = google_cloud_run_service.service.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# ==========================================
# Outputs
# ==========================================

output "url" {
  description = "URL do serviço Cloud Run"
  value       = try(google_cloud_run_service.service.status[0].url, "")
}

output "name" {
  description = "Nome do serviço"
  value       = google_cloud_run_service.service.name
}

output "service" {
  description = "Recurso do serviço Cloud Run"
  value       = google_cloud_run_service.service
}
