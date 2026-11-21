#!/usr/bin/env bash
# Bootstraps GSE scale-to-zero GCP primitives (NO GKE, NO always-on VMs, NO Cloud SQL migration).

set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-galaxysportsedge}"
REGION="${GCP_REGION:-us-central1}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SQL_PATH="${SCRIPT_DIR}/../bigquery/schema_and_bqml_baseline.sql"
DRY_RUN="false"

if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN="true"
fi

run_cmd() {
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[DRY-RUN] $*"
  else
    "$@"
  fi
}

echo "[INFO] Configuring project $PROJECT_ID ($REGION, dry_run=$DRY_RUN)..."
run_cmd gcloud config set project "$PROJECT_ID"

run_cmd gcloud services enable \
  pubsub.googleapis.com \
  cloudfunctions.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  bigquery.googleapis.com \
  monitoring.googleapis.com \
  language.googleapis.com

run_cmd gcloud pubsub topics create gse-game-events
run_cmd gcloud pubsub topics create gse-game-events-dlq

run_cmd bq --location=US mk --dataset "${PROJECT_ID}:gse_analytics"
if [[ "$DRY_RUN" == "true" ]]; then
  echo "[DRY-RUN] bq query --use_legacy_sql=false < $SQL_PATH"
else
  bq query --use_legacy_sql=false < "$SQL_PATH"
fi

echo "[AUDIT] Zero idle GKE clusters or Compute Engine VMs check:"
run_cmd gcloud container clusters list --format="table(name,location,status)"
run_cmd gcloud compute instances list --format="table(name,zone,status)"

echo "[DONE] GCP scale-to-zero foundation ready."
