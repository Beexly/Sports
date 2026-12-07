#!/usr/bin/env bash
# infra/gcp/cron-migration/deploy-5-cron-jobs.sh
# Provision the 5 active GSE GitHub Actions crons onto credited GCP project
# `galaxysportsedge` (us-central1) via Cloud Run Jobs + Cloud Scheduler.
# Defaults to --dry-run so operators verify commands safely before --apply.

set -euo pipefail

APPLY_MODE="false"
if [ "${1:-}" = "--apply" ]; then
  APPLY_MODE="true"
elif [ "${1:-}" != "" ] && [ "${1:-}" != "--dry-run" ]; then
  echo "Usage: $0 [--dry-run|--apply]" >&2
  exit 2
fi

PROJECT_ID="${GCP_PROJECT_ID:-galaxysportsedge}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_ACCOUNT="${GCP_SCHEDULER_SA:-gse-cron-runner@${PROJECT_ID}.iam.gserviceaccount.com}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MANIFEST_PATH="${SCRIPT_DIR}/jobs-manifest.json"

if [ ! -f "$MANIFEST_PATH" ]; then
  echo "ERROR: Missing manifest at $MANIFEST_PATH" >&2
  exit 1
fi

run_or_echo() {
  if [ "$APPLY_MODE" = "true" ]; then
    "$@"
  else
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  fi
}

echo "[INFO] Project=${PROJECT_ID} Region=${REGION} Mode=$([ "$APPLY_MODE" = "true" ] && echo APPLY || echo DRY_RUN)"

run_or_echo gcloud services enable \
  run.googleapis.com \
  cloudscheduler.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  --project "$PROJECT_ID"

while IFS=$'\t' read -r job_id cr_job memory cpu timeout retries image cmd_spec sched_name cron_expr; do
  run_uri="https://${REGION}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${PROJECT_ID}/jobs/${cr_job}:run"
  secret_args=()
  if [ "$job_id" != "self-site-security-audit" ]; then
    secret_args=(--set-secrets "DATABASE_URL=DATABASE_URL:latest")
  fi
  run_or_echo gcloud run jobs deploy "$cr_job" \
    --project "$PROJECT_ID" \
    --region "$REGION" \
    --image "$image" \
    --memory "$memory" \
    --cpu "$cpu" \
    --task-timeout "$timeout" \
    --max-retries "$retries" \
    "${secret_args[@]}" \
    --args "$cmd_spec"

  if [ "$APPLY_MODE" = "true" ] && gcloud scheduler jobs describe "$sched_name" --project "$PROJECT_ID" --location "$REGION" >/dev/null 2>&1; then
    run_or_echo gcloud scheduler jobs update http "$sched_name" \
      --project "$PROJECT_ID" \
      --location "$REGION" \
      --schedule "$cron_expr" \
      --time-zone "Etc/UTC" \
      --uri "$run_uri" \
      --http-method POST \
      --oauth-service-account-email "$SERVICE_ACCOUNT"
  else
    run_or_echo gcloud scheduler jobs create http "$sched_name" \
      --project "$PROJECT_ID" \
      --location "$REGION" \
      --schedule "$cron_expr" \
      --time-zone "Etc/UTC" \
      --uri "$run_uri" \
      --http-method POST \
      --oauth-service-account-email "$SERVICE_ACCOUNT"
  fi
done < <(
  python3 - "$MANIFEST_PATH" <<'PYEOF'
import json
import sys

doc = json.load(open(sys.argv[1], encoding="utf-8"))
image = doc["image"]
for job in doc["jobs"]:
    base_cmd = job["command"]
    for sch in job["schedules"]:
        cmd = sch.get("command_override") or base_cmd
        cr_job = (
            f"{job['cloud_run_job']}-settle"
            if sch.get("command_override")
            else job["cloud_run_job"]
        )
        cmd_spec = "^@^" + "@".join(cmd)
        print("\t".join([
            job["id"],
            cr_job,
            job["memory"],
            job["cpu"],
            job["task_timeout"],
            str(job["max_retries"]),
            image,
            cmd_spec,
            sch["name"],
            sch["cron"],
        ]))
PYEOF
)

echo "[DONE] 5-cron GCP migration plan processed cleanly."
