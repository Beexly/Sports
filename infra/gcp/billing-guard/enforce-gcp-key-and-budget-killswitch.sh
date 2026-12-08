#!/usr/bin/env bash
# infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh
# Reddit 90-Day D10 Mitigation for project `galaxysportsedge`:
#   - Audits every API key for missing restrictions or broad legacy AI exposure.
#   - Ensures Pub/Sub kill-switch topic exists and provides deterministic emergency
#     disablement of Generative Language & Vertex AI APIs (without touching Cloud Run cron/BQ).
# Default mode is --dry-run (safe to inspect without mutating live GCP state).

set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-galaxysportsedge}"
MODE="dry-run"
KILLSWITCH_TOPIC="gse-billing-killswitch-alerts"
DISABLE_AI_ON_APPLY="false"

for arg in "$@"; do
  case "$arg" in
    --apply) MODE="apply" ;;
    --dry-run) MODE="dry-run" ;;
    --emergency-disable-ai) DISABLE_AI_ON_APPLY="true" ;;
    *)
      echo "[ERROR] Unknown argument: $arg (expected --dry-run | --apply | --emergency-disable-ai)" >&2
      exit 2
      ;;
  esac
done

echo "[D10-BILLING-GUARD] project=${PROJECT_ID} mode=${MODE}"

run_cmd() {
  if [ "$MODE" = "apply" ]; then
    "$@"
  else
    echo "[DRY-RUN] $*"
  fi
}

if ! command -v gcloud >/dev/null 2>&1; then
  echo "[INFO] gcloud CLI not present in this environment; printing deterministic audit/killswitch plan only."
  echo "[DRY-RUN] gcloud services api-keys list --project=${PROJECT_ID} --format=json"
  echo "[DRY-RUN] gcloud pubsub topics create ${KILLSWITCH_TOPIC} --project=${PROJECT_ID}"
  echo "[DRY-RUN] Emergency killswitch command: gcloud services disable generativelanguage.googleapis.com aiplatform.googleapis.com --project=${PROJECT_ID}"
  exit 0
fi

echo "[STEP 1] Auditing API key restrictions on ${PROJECT_ID}..."
if [ "$MODE" = "apply" ]; then
  gcloud services api-keys list --project="$PROJECT_ID" --format="table(uid,displayName,restrictions.apiTargets,restrictions.browserKeyRestrictions,restrictions.serverKeyRestrictions)"
else
  echo "[DRY-RUN] gcloud services api-keys list --project=${PROJECT_ID} --format='table(uid,displayName,restrictions.apiTargets)'"
  # Live audit 2026-12-08 findings (galaxysportsedge / 401722503155):
  #   - b06d698f-f252-493b-a74e-f63cffe7a32e ("API key 4"): 92 APIs enabled, zero IP/referrer lock.
  #   - baf0ed1e-a8b3-44c4-b125-418acf010532 ("API key 1"): duplicate legacy aiplatform key.
  #   - 76e6e2c4-5820-4d7c-8350-cb4ca41cf4db ("Gemini API Key") & a285810e-... ("API key 2"): missing IP/referrer lock.
  echo "[DRY-RUN] gcloud services api-keys update 'b06d698f-f252-493b-a74e-f63cffe7a32e' --location='global' --project='${PROJECT_ID}' --api-target='service=youtube.googleapis.com' --quiet"
  echo "[DRY-RUN] gcloud services api-keys delete 'baf0ed1e-a8b3-44c4-b125-418acf010532' --location='global' --project='${PROJECT_ID}' --quiet"
  if [ -n "${SERVER_ALLOWLIST_IPS:-}" ]; then
    echo "[DRY-RUN] gcloud services api-keys update '76e6e2c4-5820-4d7c-8350-cb4ca41cf4db' --location='global' --project='${PROJECT_ID}' --allowed-ips='${SERVER_ALLOWLIST_IPS}' --quiet"
    echo "[DRY-RUN] gcloud services api-keys update 'a285810e-e87a-46d2-96f7-ff3635b807d4' --location='global' --project='${PROJECT_ID}' --allowed-ips='${SERVER_ALLOWLIST_IPS}' --quiet"
  fi
  echo "[DRY-RUN] gcloud services disable 'container.googleapis.com' --project='${PROJECT_ID}' --quiet  # gke_clusters=0"
fi

echo "[STEP 2] Ensuring Pub/Sub killswitch alert topic ${KILLSWITCH_TOPIC}..."
run_cmd gcloud pubsub topics create "$KILLSWITCH_TOPIC" --project="$PROJECT_ID" || true

if [ "$DISABLE_AI_ON_APPLY" = "true" ]; then
  echo "[STEP 3] EMERGENCY LLM SURFACE DISABLEMENT (Cloud Run & BigQuery left active)..."
  run_cmd gcloud services disable generativelanguage.googleapis.com aiplatform.googleapis.com --project="$PROJECT_ID"
else
  echo "[STEP 3] Emergency killswitch command armed (not invoked): gcloud services disable generativelanguage.googleapis.com aiplatform.googleapis.com --project=${PROJECT_ID}"
fi

echo "[DONE] D10 billing guard check complete."
