module "waha_prod" {
  source = "../../modules/waha"

  project_id   = var.project_id
  region       = var.region
  service_name = "waha-prod"
  image        = "us-central1-docker.pkg.dev/${var.project_id}/wpp-api/waha:prod"

  cpu    = "2000m"
  memory = "2Gi"

  min_instances = "1"
  max_instances = "10"

  waha_api_key            = var.waha_api_key
  waha_dashboard_password = var.waha_dashboard_password
  waha_swagger_password   = var.waha_swagger_password
  mongodb_uri             = var.mongodb_uri_prod
  webhook_url             = var.webhook_url_prod != "" ? var.webhook_url_prod : "${module.api_prod.service_url}/api/webhook"

  allow_unauthenticated = true
}
