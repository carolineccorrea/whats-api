output "api_prod_url" {
  description = "URL of the API prod service"
  value       = module.api_prod.service_url
}

output "waha_prod_url" {
  description = "URL of the WAHA prod service"
  value       = module.waha_prod.service_url
}
