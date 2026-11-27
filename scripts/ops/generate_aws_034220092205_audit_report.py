"""Generate deterministic ranked savings & hardening audit receipt for AWS project 034220092205."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

AUDIT_DATE = "2026-11-26"
PROJECT_ID = "034220092205"
PROFILE = "gse"
SELECTED_REGION = "us-east-2"
SCP_POLICY_ID = "p-tc2pk760"


def compute_ranked_findings() -> list[dict[str, Any]]:
    """Return deterministic P0-P3 savings and hardening findings."""
    neon_cold_odds_gb = 2.30
    neon_cold_corpus_gb = 4.51
    total_neon_cold_gb = round(neon_cold_odds_gb + neon_cold_corpus_gb, 2)
    zstd_compression_ratio = 0.20  # conservative 5:1 Parquet Zstd compression vs heap+index
    s3_use2_usd_per_gb_month = 0.023
    estimated_parquet_gb = round(total_neon_cold_gb * zstd_compression_ratio, 3)
    estimated_s3_monthly_usd = round(estimated_parquet_gb * s3_use2_usd_per_gb_month, 4)

    return [
        {
            "rank": 1,
            "priority": "P0",
            "category": "IAM Least-Privilege",
            "resource": "lambda/gse-web-app + iam/role/PowerUserRole",
            "current_state": "Lambda gse-web-app executes with PowerUserAccess, untagged, last used 2026-11-21T11:20:58Z",
            "recommended_action": (
                "Create scoped gse-web-app-exec-role (AWSLambdaBasicExecutionRole + us-east-2 Bedrock "
                "InvokeModel* on us.anthropic.* and us.amazon.nova* + gse-table RW), tag Project=GSE, "
                "switch Lambda role, then detach PowerUserAccess."
            ),
            "est_monthly_savings_usd": 0.0,
            "security_impact": "Critical blast-radius reduction (removes project-wide PowerUserAccess from web Lambda).",
        },
        {
            "rank": 2,
            "priority": "P0",
            "category": "IAM Unused Role Cleanup",
            "resource": "iam/role/PowerUser-lambda-1",
            "current_state": "Attached PowerUserAccess, untagged, RoleLastUsed={}",
            "recommended_action": "Delete orphaned PowerUser-lambda-1 role after owner sign-off; audit AWSEC2RoleforDefaultAWSServiceAccess.",
            "est_monthly_savings_usd": 0.0,
            "security_impact": "Eliminates dormant PowerUserAccess execution role.",
        },
        {
            "rank": 3,
            "priority": "P0",
            "category": "Auth & OIDC Hardening",
            "resource": "iam/account-summary (AccountMFAEnabled=0, Providers=0)",
            "current_state": "Root MFA off; 0 OIDC identity providers configured",
            "recommended_action": (
                "Enable MFA on root login in AWS Settings and provision GitHub OIDC provider for "
                "Beexly/Sports main using infra/aws/us-east-2/github-oidc-sports-main-trust.json."
            ),
            "est_monthly_savings_usd": 0.0,
            "security_impact": "Zero static IAM keys and MFA-protected root billing/spend controls.",
        },
        {
            "rank": 4,
            "priority": "P1",
            "category": "Neon Cold-Tiering -> S3/R2",
            "resource": f"public.odds pre-Oct ({neon_cold_odds_gb} GB) + lit.corpus_chunk ({neon_cold_corpus_gb} GB)",
            "current_state": f"{total_neon_cold_gb} GB hot storage in Neon primary compute heap",
            "recommended_action": (
                f"Export verified Zstd Parquet (~{estimated_parquet_gb} GB) to S3 us-east-2 (~${estimated_s3_monthly_usd}/mo "
                "credit-covered) or R2 gse-proof-exports ($0 egress) via archive_neon_cold_tables_to_parquet.py; "
                "avoid 30d Glacier transitions on small churned files."
            ),
            "est_monthly_savings_usd": 15.0,
            "security_impact": "Lowers Neon storage/IOPS pressure and delays paid Neon storage overage tiers.",
        },
        {
            "rank": 5,
            "priority": "P1",
            "category": "Bedrock Token & Batch Cost",
            "resource": "bedrock (us-east-2, 88 foundation models, logging off, 0 provisioned)",
            "current_state": "On-demand Converse live; opus-4-7/4-8/5* at 0.0 TPM",
            "recommended_action": (
                "Use Converse prompt caching (up to 90% input token discount), map claude-opus-4-8 -> "
                "us.anthropic.claude-opus-4-6-v1, route >=100-record offline extraction via Bedrock Batch "
                "(50% discount), and keep full invocation logging disabled to avoid log bloat."
            ),
            "est_monthly_savings_usd": 25.0,
            "security_impact": "Quota-safe failover + 50-90% token savings funded by $199.93 credit buffer.",
        },
        {
            "rank": 6,
            "priority": "P2",
            "category": "S3 & Vector Store Continuity",
            "resource": "s3 (0 buckets, BPA 4/4 ON) + s3vectors (0 vector buckets)",
            "current_state": "No S3 buckets yet; Pinecone 748/748 backed up locally pre-cliff",
            "recommended_action": (
                "Keep Account S3 Block Public Access ON (4/4); when creating archive/batch bucket in us-east-2 "
                "enable SSE-S3 AES256, Project=GSE tags, abort-multipart 7d; evaluate S3 Vectors (~$0.06/GB-mo) post-Pinecone."
            ),
            "est_monthly_savings_usd": 0.0,
            "security_impact": "Maintains zero-public-bucket posture and prevents Pinecone paid tier jumps.",
        },
        {
            "rank": 7,
            "priority": "P2",
            "category": "CloudWatch, DynamoDB & VPC Hygiene",
            "resource": "logs(/aws/lambda/gse-web-app, 14d, 1201B), dynamodb(gse-table, 0 items), sg-089ff4f4e811b7bc8",
            "current_state": "0 EC2, 0 EIPs, 0 NAT, 0 RDS, 0 us-east-1 log groups; 1 unused launch-wizard-1 SG",
            "recommended_action": "Keep 14d CloudWatch retention, keep gse-table PAY_PER_REQUEST, delete unused launch-wizard-1 SG after check.",
            "est_monthly_savings_usd": 0.0,
            "security_impact": "Confirms zero idle compute/NAT/EIP burn and minimal attack surface.",
        },
        {
            "rank": 8,
            "priority": "P3",
            "category": "501(c)(3) Entity Separation",
            "resource": "GSI nonprofit workloads vs GSE project 034220092205",
            "current_state": "Single for-profit project verified; GSI separate",
            "recommended_action": "Never host GSI 501(c)(3) resources inside project 034220092205 via tags alone; preserve TechSoup eligibility.",
            "est_monthly_savings_usd": 0.0,
            "security_impact": "Preserves IRS private-inurement boundary and nonprofit credit eligibility.",
        },
    ]


def build_audit_payload() -> dict[str, Any]:
    findings = compute_ranked_findings()
    total_est_monthly_savings_usd = round(
        sum(float(f["est_monthly_savings_usd"]) for f in findings), 2
    )
    return {
        "audit_date": AUDIT_DATE,
        "project_id": PROJECT_ID,
        "profile": PROFILE,
        "selected_region": SELECTED_REGION,
        "scp_policy_id": SCP_POLICY_ID,
        "billing": {
            "account_plan_type": "PAID",
            "account_plan_status": "ACTIVE",
            "remaining_credits_usd": 199.93,
            "mtd_usage_before_credits_usd": 0.0691,
            "mtd_net_cash_usd": 0.0,
            "budgets": [
                {"name": "GSE-monthly-budget", "limit_usd": 20.0, "actual_usd": 0.069},
                {"name": "gse-zero-spend-excl-credits", "limit_usd": 1.0, "actual_usd": 0.069},
            ],
            "cost_anomaly_monitor": "gse-all-services-monitor",
            "active_anomalies": 0,
        },
        "inventory": {
            "lambda_us_east_2": [{"name": "gse-web-app", "runtime": "nodejs22.x", "arch": "arm64", "mem_mb": 128, "role": "PowerUserRole"}],
            "iam_users": 0,
            "iam_roles": 16,
            "iam_oidc_providers": 0,
            "root_mfa_enabled": False,
            "s3_buckets": 0,
            "s3_account_public_access_block": True,
            "s3_vector_buckets_us_east_2": 0,
            "cloudwatch_log_groups_us_east_2": [{"name": "/aws/lambda/gse-web-app", "retention_days": 14, "stored_bytes": 1201}],
            "cloudwatch_log_groups_us_east_1": [],
            "dynamodb_tables_us_east_2": [{"name": "gse-table", "billing": "PAY_PER_REQUEST", "items": 0, "bytes": 0}],
            "bedrock_active_foundation_models_us_east_2": 88,
            "bedrock_batch_jobs": 0,
            "bedrock_provisioned_throughputs": 0,
            "ec2_instances": 0,
            "elastic_ips": 0,
            "nat_gateways": 0,
            "rds_instances": 0,
        },
        "total_estimated_monthly_savings_usd": total_est_monthly_savings_usd,
        "ranked_findings": findings,
    }


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    payload = build_audit_payload()
    out_json = root / "data" / "ops" / "aws_034220092205_audit_2026_11_26.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_json} (findings={len(payload['ranked_findings'])}, est_savings=${payload['total_estimated_monthly_savings_usd']}/mo)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
