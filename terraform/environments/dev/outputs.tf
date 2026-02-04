output "api_dev_url" {
  description = "URL of the API dev service"
  value       = module.api_dev.service_url
}

output "waha_dev_url" {
  description = "URL of the WAHA dev service"
  value       = module.waha_dev.service_url
}

output "artifact_registry_url" {
  description = "Artifact Registry repository URL"
  value       = module.artifact_registry.repository_url
}

output "github_actions_sa_key" {
  description = "GitHub Actions Service Account Key (base64 encoded JSON)"
  value       = base64encode(google_service_account_key.github_actions.private_key)
  sensitive   = true
}
