module "api_prod" {
  source = "../../modules/api"

  project_id   = var.project_id
  region       = var.region
  service_name = "wpp-api-prod"
  image        = "us-central1-docker.pkg.dev/${var.project_id}/wpp-api/api:prod"

  cpu    = "1000m"
  memory = "512Mi"

  min_instances = "1"
  max_instances = "20"

  env_vars = {
    WAHA_BASE_URL  = module.waha_prod.service_url
    WAHA_API_KEY   = var.waha_api_key
    MONGODB_URI    = var.mongodb_uri_prod
    JWT_SECRET_KEY = var.jwt_secret_key
    ENVIRONMENT    = "prod"
    WEBHOOK_URL    = "${module.api_prod.service_url}/api/webhook"
  }

  allow_unauthenticated = true
}
