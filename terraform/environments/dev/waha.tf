module "waha_dev" {
  source = "../../modules/waha"

  project_id   = var.project_id
  region       = var.region
  service_name = "waha-dev"
  image        = "us-central1-docker.pkg.dev/${var.project_id}/wpp-api/waha:dev"

  # NOWEB é mais leve, não precisa de tanto recurso
  cpu    = "1000m"
  memory = "1Gi"

  # CRÍTICO: WAHA precisa de instância única — sessões são in-memory
  # Múltiplas instâncias causam perda de sessão entre requests
  min_instances = "1"
  max_instances = "1"

  waha_api_key            = var.waha_api_key
  waha_dashboard_password = var.waha_dashboard_password
  waha_swagger_password   = var.waha_swagger_password
  mongodb_uri             = var.mongodb_uri_dev
  # webhook_url deve sempre ser explícito no tfvars para evitar ciclo com api_dev
  webhook_url             = var.webhook_url_dev

  allow_unauthenticated = true
}
