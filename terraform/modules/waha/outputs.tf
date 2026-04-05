output "service_url" {
  description = "URL of the deployed WAHA service"
  value       = google_cloud_run_v2_service.waha.uri
}

output "service_name" {
  description = "Name of the WAHA service"
  value       = google_cloud_run_v2_service.waha.name
}

output "service_id" {
  description = "ID of the WAHA service"
  value       = google_cloud_run_v2_service.waha.id
}

output "store_bucket" {
  description = "GCS bucket used for WAHA NOWEB store persistence"
  value       = google_storage_bucket.waha_store.name
}
