#!/usr/bin/env bash
# GSE Sovereign Gemini Agent Platform + 128-Tool Cloud Run MCP Spoke Bootstrap
# Project: galaxysportsedge | Region: us-central1 | GEAR Credits ($110.47 + $70.70/mo)
#
# SAFETY CONTRACT (NON-NEGOTIABLE):
#   - Defaults strictly to DRY-RUN print mode (zero live GCP mutations).
#   - Requires explicit `--apply-with-human-approval` after founder confirmation of IAM, UAP V2, and network bindings.
#   - Never mutates LIVE_BOARD, PUBLISH_LEDGER, PUBLIC_PICKS, or PERFORMANCE_STATS.

set -euo pipefail

APPLY_MODE="false"
if [[ "${1:-}" == "--apply-with-human-approval" ]]; then
  APPLY_MODE="true"
fi

export PROJECT_ID="${PROJECT_ID:-galaxysportsedge}"
export MCP_PROJECT_ID="${MCP_PROJECT_ID:-$PROJECT_ID}"
export REGION="${REGION:-us-central1}"
export VPC_NAME="${VPC_NAME:-gse-agent-vpc}"
# >= /26 PRIVATE subnet avoiding reserved 10.0.0.0/24..10.0.2.0/24 ranges
export PSCI_SUBNET_NAME="${PSCI_SUBNET_NAME:-gse-psci-us-central1}"
export PSCI_SUBNET_RANGE="${PSCI_SUBNET_RANGE:-10.20.1.0/26}"
export ATTACHMENT_NAME="${ATTACHMENT_NAME:-gse-agw-psci-attachment}"
export STATIC_IP_NAME="${STATIC_IP_NAME:-gse-agw-nat-ip}"
export ROUTER_NAME="${ROUTER_NAME:-gse-agw-router}"
export NAT_NAME="${NAT_NAME:-gse-agw-nat}"
export DNS_ZONE_NAME="${DNS_ZONE_NAME:-gse-internal-zone}"
export PEERING_DOMAIN="${PEERING_DOMAIN:-internal.galaxysportsedge.com.}"
export TRUST_CONFIG_ID="${TRUST_CONFIG_ID:-gse-private-ca-trust}"
export TEMPLATE_ID="${TEMPLATE_ID:-gse-act-all-traffic-v1}"
export GATEWAY_ID="${GATEWAY_ID:-gse-central-agw-v1}"
export MA_TEMPLATE_NAME="${MA_TEMPLATE_NAME:-gse-fail-closed-armor-v1}"
export MCP_SERVICE_NAME="${MCP_SERVICE_NAME:-gse-intelligence-mcp}"
export MCP_INTERNAL_FQDN="${MCP_INTERNAL_FQDN:-mcp.internal.galaxysportsedge.com}"

run_cmd() {
  if [[ "${APPLY_MODE}" == "true" ]]; then
    echo "[APPLY] $*"
    eval "$@"
  else
    echo "[DRY-RUN] $*"
  fi
}

echo "=== GSE Gemini Agent Platform Bootstrap (mode=$( [[ "${APPLY_MODE}" == "true" ]] && echo APPLY || echo DRY_RUN )) ==="

# 1. Enable Gemini Agent Platform, Registry, Identity, Network Services, IAP, and Model Armor APIs
run_cmd "gcloud services enable aiplatform.googleapis.com agentregistry.googleapis.com agentidentity.googleapis.com agentidentitycredentials.googleapis.com networkservices.googleapis.com networksecurity.googleapis.com iap.googleapis.com modelarmor.googleapis.com compute.googleapis.com dns.googleapis.com certificatemanager.googleapis.com servicenetworking.googleapis.com cloudtrace.googleapis.com --project='${PROJECT_ID}' --quiet"

# 2. Provision Custom VPC, /26 PRIVATE PSC-I Subnet (with PGA), Network Attachment, and Scoped Cloud NAT (ENDPOINT_TYPE_VM,ENDPOINT_TYPE_SWG)
run_cmd "gcloud compute networks create '${VPC_NAME}' --subnet-mode=custom --project='${PROJECT_ID}' --quiet"
run_cmd "gcloud compute networks subnets create '${PSCI_SUBNET_NAME}' --network='${VPC_NAME}' --region='${REGION}' --range='${PSCI_SUBNET_RANGE}' --stack-type=IPV4_ONLY --enable-private-ip-google-access --project='${PROJECT_ID}' --quiet"
run_cmd "gcloud compute network-attachments create '${ATTACHMENT_NAME}' --region='${REGION}' --subnets='${PSCI_SUBNET_NAME}' --connection-preference=ACCEPT_AUTOMATIC --project='${PROJECT_ID}' --quiet"
run_cmd "gcloud compute addresses create '${STATIC_IP_NAME}' --region='${REGION}' --project='${PROJECT_ID}' --quiet"
run_cmd "gcloud compute routers create '${ROUTER_NAME}' --network='${VPC_NAME}' --region='${REGION}' --project='${PROJECT_ID}' --quiet"
run_cmd "gcloud compute routers nats create '${NAT_NAME}' --router='${ROUTER_NAME}' --region='${REGION}' --nat-external-ip-pool='${STATIC_IP_NAME}' --nat-custom-subnet-ip-ranges='${PSCI_SUBNET_NAME}' --enable-logging --endpoint-types=ENDPOINT_TYPE_VM,ENDPOINT_TYPE_SWG --project='${PROJECT_ID}' --quiet"
run_cmd "gcloud dns managed-zones create '${DNS_ZONE_NAME}' --dns-name='${PEERING_DOMAIN}' --visibility=private --networks='${VPC_NAME}' --project='${PROJECT_ID}' --quiet"

# 3. Create Fail-Closed Model Armor Template in us-central1 (ignorePartialInvocationFailures defaults to false) + Global Floor Settings
run_cmd "gcloud model-armor templates create '${MA_TEMPLATE_NAME}' --project='${PROJECT_ID}' --location='us-central1' --pi-and-jailbreak-filter-settings-enforcement=enabled --pi-and-jailbreak-filter-settings-confidence-level=medium-and-above --malicious-uri-filter-settings-enforcement=enabled --rai-settings-filters='filterType=DANGEROUS,confidenceLevel=MEDIUM_AND_ABOVE' --basic-config-filter-enforcement=enabled --template-metadata-log-operations --template-metadata-log-sanitize-operations"

# 4. Register Consolidated 'googleapis' Service (HTTP_JSON for aiplatform REST, GRPC for binary mTLS telemetry/spanner)
run_cmd "gcloud agent-registry services create 'googleapis' --project='${PROJECT_ID}' --location='${REGION}' --display-name='Google Cloud APIs' --description='Consolidated Google Cloud APIs catalog for GSE Agent Gateway egress' --endpoint-spec-type=no-spec --interfaces='url=https://agentregistry.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://aiplatform.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://aiplatform.mtls.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://${REGION}-aiplatform.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://${REGION}-aiplatform.mtls.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://aiplatform.${REGION}.rep.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://us-aiplatform.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://us-aiplatform.mtls.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://aiplatform.us.rep.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://cloudresourcemanager.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://cloudresourcemanager.mtls.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://iamcredentials.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://iamcredentials.mtls.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://storage.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://telemetry.mtls.googleapis.com,protocolBinding=GRPC' --interfaces='url=https://monitoring.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://trace.mtls.googleapis.com,protocolBinding=GRPC' --interfaces='url=https://cloudtrace.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://logging.googleapis.com,protocolBinding=HTTP_JSON' --interfaces='url=https://telemetry.googleapis.com,protocolBinding=HTTP_JSON'"

# 5. Register 128-Tool Cloud Run MCP Spoke (protocolBinding=JSONRPC, path ending in /mcp, dynamic no-spec discovery to stay < 10 KB limit)
run_cmd "gcloud compute network-endpoint-groups create 'gse-mcp-serverless-neg' --project='${MCP_PROJECT_ID}' --region='${REGION}' --network-endpoint-type='serverless' --cloud-run-service='${MCP_SERVICE_NAME}'"
run_cmd "gcloud agent-registry services create '${MCP_SERVICE_NAME}' --project='${PROJECT_ID}' --location='${REGION}' --display-name='GSE 128-Tool Sovereign Intelligence MCP' --mcp-server-spec-type=no-spec --interfaces='protocolBinding=JSONRPC,url=https://${MCP_INTERNAL_FQDN}/mcp' --quiet"

echo "=== Bootstrap plan verified. Pass --apply-with-human-approval only after explicit founder sign-off. ==="
