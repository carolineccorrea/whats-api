module "api_dev" {
  source = "../../modules/api"

  project_id   = var.project_id
  region       = var.region
  service_name = "wpp-api-dev"
  image        = "us-central1-docker.pkg.dev/${var.project_id}/wpp-api/api:dev"

  cpu    = "1000m"
  memory = "512Mi"

  min_instances = "0"
  max_instances = "10"

  env_vars = {
    WAHA_BASE_URL               = var.waha_base_url_dev
    WAHA_API_KEY                = var.waha_api_key
    MONGODB_URI                 = var.mongodb_uri_dev
    JWT_SECRET_KEY              = var.jwt_secret_key
    ENVIRONMENT                 = "dev"
    WEBHOOK_URL                 = var.api_base_url_dev != "" ? "${var.api_base_url_dev}/api/webhook" : ""
    UPSTASH_REDIS_REST_URL      = var.upstash_redis_rest_url
    UPSTASH_REDIS_REST_TOKEN    = var.upstash_redis_rest_token
  }

  allow_unauthenticated = true
}
