output "api_dev_url" {
  description = "URL of the API dev service"
  value       = module.api_dev.service_url
}

output "waha_dev_url" {
  description = "URL of the WAHA dev service"
  value       = module.waha_dev.service_url
}
