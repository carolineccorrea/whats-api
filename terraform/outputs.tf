output "waha_dev_url" {
  description = "WAHA DEV Service URL"
  value       = try(google_cloud_run_service.waha_dev.status[0].url, "Service not deployed yet")
}

output "waha_prod_url" {
  description = "WAHA PROD Service URL"
  value       = try(google_cloud_run_service.waha_prod.status[0].url, "Service not deployed yet")
}

output "fastapi_dev_url" {
  description = "FastAPI DEV Service URL"
  value       = try(google_cloud_run_service.fastapi_dev.status[0].url, "Service not deployed yet")
}

output "fastapi_prod_url" {
  description = "FastAPI PROD Service URL"
  value       = try(google_cloud_run_service.fastapi_prod.status[0].url, "Service not deployed yet")
}
