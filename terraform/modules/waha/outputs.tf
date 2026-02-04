output "service_url" {
  description = "URL of the deployed WAHA service"
  value       = google_cloud_run_service.waha.status[0].url
}

output "service_name" {
  description = "Name of the WAHA service"
  value       = google_cloud_run_service.waha.name
}

output "service_id" {
  description = "ID of the WAHA service"
  value       = google_cloud_run_service.waha.id
}
