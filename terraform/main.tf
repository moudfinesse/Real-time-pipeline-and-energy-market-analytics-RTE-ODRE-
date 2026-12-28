terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0"
    }
  }
}

variable "project_id" {
  type    = string
  default = "real-time-pipeline-and-energy"
}

variable "location" {
  type    = string
  default = "EU"
}

provider "google" {
  project = var.project_id
}

resource "google_project_service" "apis" {
  for_each           = toset(["storage.googleapis.com", "bigquery.googleapis.com"])
  service            = each.value
  disable_on_destroy = false
}

resource "google_storage_bucket" "raw" {
  name                        = "${var.project_id}-raw"
  location                    = var.location
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  depends_on = [google_project_service.apis]
}

resource "google_bigquery_dataset" "raw" {
  dataset_id = "energy_raw"
  location   = var.location

  depends_on = [google_project_service.apis]
}

output "bucket_name" {
  value = google_storage_bucket.raw.name
}

output "dataset_id" {
  value = google_bigquery_dataset.raw.dataset_id
}