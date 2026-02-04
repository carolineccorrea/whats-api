module "artifact_registry" {
  source = "../../modules/artifact_registry"

  project_id            = var.project_id
  region                = var.region
  repository_name       = "wpp-api"
  service_account_email = google_service_account.github_actions.email
}

resource "google_service_account" "github_actions" {
  account_id   = "github-actions-prod"
  display_name = "GitHub Actions Service Account (Prod)"
  project      = var.project_id
}

resource "google_project_iam_member" "github_actions_cloud_run" {
  project = var.project_id
  role    = "roles/run.admin"
  member  = "serviceAccount:${google_service_account.github_actions.email}"
}

resource "google_project_iam_member" "github_actions_artifact_registry" {
  project = var.project_id
  role    = "roles/artifactregistry.admin"
  member  = "serviceAccount:${google_service_account.github_actions.email}"
}

resource "google_service_account_key" "github_actions" {
  service_account_id = google_service_account.github_actions.name
  public_key_type    = "TYPE_X509_PEM_FILE"
}
