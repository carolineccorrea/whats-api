output "repository_url" {
  description = "Full Artifact Registry repository URL"
  value       = "${google_artifact_registry_repository.docker.location}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.docker.repository_id}"
}

output "repository_name" {
  description = "Repository name"
  value       = google_artifact_registry_repository.docker.repository_id
}

output "repository_location" {
  description = "Repository location"
  value       = google_artifact_registry_repository.docker.location
}
