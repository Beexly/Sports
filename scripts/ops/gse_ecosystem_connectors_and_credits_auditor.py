#!/usr/bin/env python3
"""Automated 360-degree GSE Ecosystem, Skills, Connectors, Clouds, DBs, Partners & Startup Funds Auditor.

Read-only, zero-secret-leak audit covering:
  1. Skill registries across .agents, .gemini/config/skills, .gemini/config/plugins,
     main-repo .claude/skills, worktree .claude/skills, and .hermes.
  2. Local CLI toolchain inventory (installed vs missing).
  3. MCP server schema directories, active session connectors, and Windows PreToolUse hook blockers
     (read-only scan; never modifies host/plugin configs).
  4. Environment variable key hygiene (SET / EMPTY / MISSING key names only; NEVER prints values).
  5. Cloud, database, observability, payment & Vercel production telemetry ledger.
  6. Bootstrapped non-dilutive startup funds, credits, grants & partner/storefront reconciliation
     enforcing Founder Hard Rules: zero loans, zero equity dilution, clock-protection rules,
     and DOBE $300 fee-trap guard.

Pure 7-bit ASCII. Never touches brain/mind.jsonl or data/published/active_sniper_card.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO_ROOT = Path(r"C:\Users\Garrett\Sports")
FUNDING_INVENTORY_PATH = REPO_ROOT / "data" / "ops" / "funding_inventory_2026_11_06.json"
ENTERPRISE_STATUS_PATH = REPO_ROOT / "data" / "ops" / "enterprise_credit_and_autonomy_status_2026.json"

MASTER_JSON_OUT = REPO_ROOT / "data" / "ops" / "startup_credits_partners_and_connectors_master_2026.json"
MASTER_MD_OUT = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-11-25"
    / "MASTER-ECOSYSTEM-SKILLS-CONNECTORS-CLOUDS-PARTNERS-AND-STARTUP-FUNDS-AUDIT-2026-11-25.md"
)
BRAIN_FEED_OUT = (
    REPO_ROOT / "brain" / "feeds" / "2026-11-25" / "ecosystem_connectors_credits_and_skills_audit.jsonl"
)

SKILL_REGISTRIES_DEFAULT: tuple[tuple[str, Path], ...] = (
    ("agents_skills", Path(r"C:\Users\Garrett\.agents\skills")),
    ("gemini_skills", Path(r"C:\Users\Garrett\.gemini\config\skills")),
    ("gemini_plugins", Path(r"C:\Users\Garrett\.gemini\config\plugins")),
    ("main_claude_skills", MAIN_REPO_ROOT / ".claude" / "skills"),
    ("worktree_claude_skills", REPO_ROOT / ".claude" / "skills"),
    ("hermes_root", Path(r"C:\Users\Garrett\.hermes")),
)

CLI_TOOLCHAIN: tuple[str, ...] = (
    "aws",
    "gcloud",
    "vercel",
    "gh",
    "stripe",
    "docker",
    "katana",
    "uv",
    "hermes",
    "node",
    "python",
    "pnpm",
    "cloudflared",
    "tailscale",
    "qodo",
    "wrangler",
    "railway",
    "supabase",
    "ollama",
    "nvidia-smi",
    "psql",
    "duckdb",
    "bun",
    "flyctl",
    "modal",
    "ngrok",
    "coderabbit",
    "openalex",
    "kaggle",
)

ACTIVE_SESSION_MCP_SERVERS: tuple[str, ...] = (
    "arize-skills_ax",
    "context7_context7",
    "data-agent-kit-plugin_dak-alloydb",
    "data-agent-kit-plugin_dak-bigquery",
    "data-agent-kit-plugin_dak-bigtable",
    "data-agent-kit-plugin_dak-bigtable-data",
    "data-agent-kit-plugin_dak-cloudsql",
    "data-agent-kit-plugin_dak-data-agent-kit",
    "data-agent-kit-plugin_dak-firestore",
    "data-agent-kit-plugin_dak-gcs",
    "data-agent-kit-plugin_dak-kc",
    "data-agent-kit-plugin_dak-notebook",
    "data-agent-kit-plugin_dak-spanner",
    "data-agent-kit-plugin_dak-spark",
    "dropbox_dropbox",
    "figma_figma",
    "google-cloud-developer_developer-knowledge",
    "keenable_keenable",
    "keenable-select_keenable-select",
    "leapwork-play_play",
    "monday_mcp",
    "netlify_netlify",
    "notion_notion",
    "openalex_mcp",
    "parallel_parallel-search",
    "railway_mcp",
    "sentry_sentry",
    "stripe_stripe",
    "supabase_mcp",
    "wispr-flow_wispr-flow",
    "wordpress_mcp",
    "zoho-bigin_api",
)

HIGH_VALUE_DORMANT_MCP_DIRS: tuple[str, ...] = (
    "cloudflare_cloudflare",
    "vercel-plugin_vercel",
    "mongodb-atlas_mongodb-atlas",
    "kaggle-mcp",
    "alphaxiv",
    "omniroute",
    "postman_postman",
    "zapier_zapier",
    "virustotal_virustotal",
    "semrush_mcp",
    "pandadoc_pandadoc",
    "cloudrun",
)

TRACKED_ENV_KEYS: tuple[str, ...] = (
    "DATABASE_URL",
    "DIRECT_URL",
    "NEXT_PUBLIC_POSTHOG_KEY",
    "SENTRY_DSN",
    "NEXT_PUBLIC_SENTRY_DSN",
    "SENTRY_AUTH_TOKEN",
    "STRIPE_SECRET_KEY",
    "STRIPE_WEBHOOK_SECRET",
    "WHOP_API_KEY",
    "WHOP_WEBHOOK_SECRET",
    "WHOP_COMPANY_ID",
    "RESEND_API_KEY",
    "CLOUDFLARE_R2_BUCKET",
    "CLOUDFLARE_API_TOKEN",
    "THE_ODDS_API_KEY",
    "GEMINI_API_KEY",
    "ANTHROPIC_API_KEY",
    "OPENROUTER_API_KEY",
    "TOGETHER_API_KEY",
    "ELEVENLABS_API_KEY",
    "FISH_AUDIO_API_KEY",
    "NVIDIA_API_KEY",
    "HF_TOKEN",
    "ARIZE_API_KEY",
    "OPENALEX_API_KEY",
    "KAGGLE_API_TOKEN",
    "SPORTRXIV_API_TOKEN",
    "CRON_SECRET",
    "CALIBRATION_ADJUSTMENTS_ENABLED",
)

SECRET_LEAK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("stripe_key", re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("github_pat", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("xai_key", re.compile(r"\bxai-[A-Za-z0-9]{20,}")),
    ("google_api_key", re.compile(r"\bAIzaSy[A-Za-z0-9_-]{20,}")),
    ("together_key_literal", re.compile(r"\btgp_v1_[A-Za-z0-9_-]{12,}")),
    ("postgres_uri_creds", re.compile(r"postgres(?:ql)?://[^<\s:/]+:[^<\s@]+@")),
    ("whop_secret", re.compile(r"\bwhsec_[A-Za-z0-9]{16,}")),
    ("resend_key", re.compile(r"\bre_[A-Za-z0-9_]{20,}")),
    ("posthog_key", re.compile(r"\bphc_[A-Za-z0-9]{20,}")),
    ("openalex_api_key_param", re.compile(r"\bapi_key=[A-Za-z0-9_-]{16,}")),
    ("kaggle_token", re.compile(r"\bKGAT_[A-Za-z0-9]{16,}")),
    ("jwt_bearer_literal", re.compile(r"\beyJ0eXAiOiJKV1Qi[A-Za-z0-9._-]{20,}")),
)

SUPPLEMENTAL_2026_PROGRAMS: tuple[dict[str, Any], ...] = (
    {
        "id": "supp-2026-nv-aws-activate",
        "name": "AWS Activate via NVIDIA Inception Org ID Escalation",
        "provider": "Amazon / NVIDIA Inception",
        "bucket": "DRAFTED_READY",
        "amount_usd": 100000.0,
        "status_date": "2026-11-25",
        "eligibility_note": "Bootstrapped eligible via active NVIDIA Inception membership Org ID (up to $100k vs $1k self-serve tier).",
        "notes": "Requires founder check of Inception Portal for partner Org ID; supersedes dead self-serve route ($199.94 legacy credit active through 2027-05-10).",
    },
    {
        "id": "supp-2026-nv-dgx-cloud",
        "name": "NVIDIA DGX Cloud Startup Credits (Inception)",
        "provider": "NVIDIA",
        "bucket": "DRAFTED_READY",
        "amount_usd": 100000.0,
        "status_date": "2026-11-25",
        "eligibility_note": "Bootstrapped eligible via NVIDIA Inception Portal.",
        "notes": "Up to $100,000 DGX Cloud compute credits + preferred GPU instance pricing.",
    },
    {
        "id": "supp-2026-nv-datadog",
        "name": "Datadog for Startups (NVIDIA Inception Partner Track)",
        "provider": "Datadog / NVIDIA Inception",
        "bucket": "DRAFTED_READY",
        "amount_usd": 100000.0,
        "status_date": "2026-11-25",
        "eligibility_note": "Bootstrapped eligible via NVIDIA Inception partner referral.",
        "notes": "Apply using NVIDIA Inception Org ID (up to $100k 12-month observability credits).",
    },
    {
        "id": "supp-2026-gcp-ai-350k",
        "name": "Google for Startups Cloud Program - AI Startup Tier Upgrade",
        "provider": "Google Cloud",
        "bucket": "SUBMITTED",
        "amount_usd": 350000.0,
        "status_date": "2026-11-20",
        "eligibility_note": "Resubmitted Nov 20, 2026 under Case 00318218 (AI track up to $350k over 2 years if institutional/AI-verified; standard bootstrapped tier $2k).",
        "notes": "Billing account 0189D2-25EC7A-569654 currently holds $118.33 live credits.",
    },
    {
        "id": "supp-2026-railway-startup",
        "name": "Railway Startup Program (Non-Dilutive Cloud Credits)",
        "provider": "Railway",
        "bucket": "DRAFTED_READY",
        "amount_usd": 0.0,
        "status_date": "2026-11-25",
        "eligibility_note": "Bootstrapped eligible; railway_mcp already connected in session.",
        "notes": "Hosted worker/Python service offloading complement to Vercel.",
    },
    {
        "id": "supp-2026-upstash-credits",
        "name": "Upstash Startup Credits (Serverless Redis / QStash)",
        "provider": "Upstash",
        "bucket": "DRAFTED_READY",
        "amount_usd": 0.0,
        "status_date": "2026-11-25",
        "eligibility_note": "Bootstrapped eligible (Vercel KV / REDIS_URL already provisioned in Production).",
        "notes": "Offset Redis / rate-limit / queue spend during live traffic growth.",
    },
    {
        "id": "supp-2026-resend-startup",
        "name": "Resend Startup Program (Transactional Email)",
        "provider": "Resend",
        "bucket": "DRAFTED_READY",
        "amount_usd": 0.0,
        "status_date": "2026-11-25",
        "eligibility_note": "Bootstrapped eligible; RESEND_API_KEY missing in Vercel Production and .env.local.",
        "notes": "Pair startup credit request when provisioning live RESEND_API_KEY.",
    },
    {
        "id": "supp-2026-cerebras-vc-gated",
        "name": "Cerebras Startup Inference Credits (VC-Gated Verification)",
        "provider": "Cerebras",
        "bucket": "VC_GATED_INELIGIBLE_BOOTSTRAPPED",
        "amount_usd": 0.0,
        "status_date": "2026-11-25",
        "eligibility_note": "VC-gated / accelerator-backed; use free developer tier only, zero equity chase.",
        "notes": "Marked VC_GATED_INELIGIBLE_BOOTSTRAPPED per Founder No-Equity Order.",
    },
    {
        "id": "supp-2026-runpod-100gb-global-volume",
        "name": "Runpod 100 GB Free Global Volume Storage (Pods + Serverless Multi-Region Mount)",
        "provider": "Runpod",
        "bucket": "APPROVED_LIVE",
        "amount_usd": 0.0,
        "free_storage_gb": 100,
        "status_date": "2026-11-26",
        "eligibility_note": "Automatic account-wide benefit ($0/mo for first 100 GB combined across all global network volumes).",
        "notes": "Upload model weights, LoRAs, and tokenizers once and mount across Pods or Serverless GPU workers in any region with free GPU availability.",
    },
    {
        "id": "supp-2026-openalex-daily-api-and-mcp",
        "name": "OpenAlex Official CLI + Streamable HTTP MCP Connector + $1/Day Free Research Budget",
        "provider": "OurResearch / OpenAlex",
        "bucket": "APPROVED_LIVE",
        "amount_usd": 0.0,
        "daily_free_budget_usd": 1.0,
        "annualized_free_allowance_usd": 365.0,
        "status_date": "2026-11-26",
        "eligibility_note": "Active authenticated OPENALEX_API_KEY ($1.00/day = 10,000 daily credits at 30 req/s; $0.00 singleton work/entity lookups; ~100 PDFs or TEI-XML/day; CC0 metadata).",
        "notes": "Wired across openalex-official CLI (v0.3.2 parallel checkpointed downloader), .mcp.json Streamable HTTP MCP (https://mcp.openalex.org/mcp, 17 tools), and resolve-first harvester.",
    },
    {
        "id": "supp-2026-snowflake-400-cortex-and-warehouse",
        "name": "Snowflake $400 Compute, Cortex AI Gateway & Horizon Catalog Credits (suwqeou-ug17964)",
        "provider": "Snowflake",
        "bucket": "APPROVED_LIVE",
        "amount_usd": 400.0,
        "status_date": "2026-11-26",
        "expires_date": "2026-12-26",
        "account_identifier": "suwqeou-ug17964",
        "eligibility_note": "Live ACCOUNTADMIN account https://app.snowflake.com/suwqeou/ug17964 ($400.00 of $400.00 remaining; 30-day window ending 2026-12-26; zero equity/debt).",
        "notes": "Wired via passwordless RSA-2048 KEYPAIR_JWT (scripts/ops/gse_snowflake_keypair_and_cortex_bridge.py) + 60s auto-suspending GSE_SOVEREIGN_WH + GSE_TRIAL_400_CAP Resource Monitor + Cortex REST Inference.",
    },
)

KNOWN_LOAN_IDS: frozenset[str] = frozenset({"prog-114", "prog-115", "prog-118", "prog-119", "prog-120"})
KNOWN_EQUITY_PARKED_IDS: frozenset[str] = frozenset({"prog-038", "prog-039", "prog-040"})
CLOCK_PROTECTED_IDS: frozenset[str] = frozenset({"prog-061", "prog-062"})
FEE_TRAP_DO_NOT_PAY_IDS: frozenset[str] = frozenset({"prog-117"})


def assert_zero_secrets_in_text(text: str) -> None:
    """Fail-closed guard ensuring no secret credential strings appear in output text."""
    for label, pat in SECRET_LEAK_PATTERNS:
        if pat.search(text):
            raise ValueError(f"SECRET_LEAK_DETECTED:{label}")


def scan_skill_registries(
    registries: Sequence[tuple[str, Path]] = SKILL_REGISTRIES_DEFAULT,
) -> dict[str, Any]:
    """Inventory all SKILL.md manifests across local registries and detect duplicates/drift."""
    per_registry: dict[str, dict[str, Any]] = {}
    name_to_roots: dict[str, list[str]] = {}
    total_files = 0
    claude_sets: dict[str, set[str]] = {}

    for label, root in registries:
        if not root.is_dir():
            per_registry[label] = {"root": str(root), "exists": False, "count": 0, "sample": []}
            if "claude" in label:
                claude_sets[label] = set()
            continue
        skill_files = sorted(root.rglob("SKILL.md"))
        names = [sf.parent.name for sf in skill_files]
        total_files += len(skill_files)
        for nm in names:
            name_to_roots.setdefault(nm, []).append(label)
        if "claude" in label:
            claude_sets[label] = set(names)
        per_registry[label] = {
            "root": str(root),
            "exists": True,
            "count": len(skill_files),
            "unique_names": len(set(names)),
        }

    duplicates = {
        nm: sorted(roots)
        for nm, roots in sorted(name_to_roots.items())
        if len(roots) > 1
    }
    main_claude = claude_sets.get("main_claude_skills", set())
    wt_claude = claude_sets.get("worktree_claude_skills", set())

    return {
        "total_skill_manifests": total_files,
        "unique_skill_names": len(name_to_roots),
        "duplicate_skill_name_count": len(duplicates),
        "top_duplicated_skills": dict(list(duplicates.items())[:20]),
        "per_registry": per_registry,
        "claude_skills_drift": {
            "main_count": len(main_claude),
            "worktree_count": len(wt_claude),
            "only_in_worktree": sorted(wt_claude - main_claude),
            "only_in_main": sorted(main_claude - wt_claude),
        },
    }


def scan_cli_toolchain(clis: Sequence[str] = CLI_TOOLCHAIN) -> dict[str, Any]:
    """Check local PATH availability for core cloud, data, and dev CLIs."""
    installed: list[str] = []
    missing: list[str] = []
    for cli in clis:
        if shutil.which(cli):
            installed.append(cli)
        else:
            missing.append(cli)
    return {
        "total_checked": len(clis),
        "installed_count": len(installed),
        "missing_count": len(missing),
        "installed": installed,
        "missing": missing,
    }


def scan_mcp_and_hooks(
    mcp_schema_root: Path = Path(r"C:\Users\Garrett\.gemini\antigravity-cli\mcp"),
    plugins_root: Path = Path(r"C:\Users\Garrett\.gemini\config\plugins"),
) -> dict[str, Any]:
    """Read-only inventory of MCP schema directories and Windows-incompatible PreToolUse hooks."""
    schema_dirs = (
        sorted(p.name for p in mcp_schema_root.iterdir() if p.is_dir())
        if mcp_schema_root.is_dir()
        else []
    )
    active_set = set(ACTIVE_SESSION_MCP_SERVERS)
    dormant_dirs = [d for d in schema_dirs if d not in active_set]

    hook_files: list[Path] = []
    if plugins_root.is_dir():
        hook_files.extend(sorted(plugins_root.glob("*/hooks.json")))
        hook_files.extend(sorted(plugins_root.glob("*/*/hooks.json")))

    hook_blockers: list[dict[str, str]] = []
    clean_hooks: list[str] = []
    for hf in hook_files:
        txt = hf.read_text(encoding="utf-8", errors="ignore")
        if "_in=$(" in txt or "soc-gate" in txt:
            hook_blockers.append(
                {
                    "file": str(hf),
                    "blocker_id": "CRITICAL_WINDOWS_MCP_HOOK_BLOCKER",
                    "hook_name": "jsonhook__soc-gate_PreToolUse_0_0",
                    "failure_mode": "POSIX `_in=$(cat)` fails under Windows cmd.exe (exit 255), blocking all 21 active MCP servers.",
                    "remediation_note": "Read-only finding: founder must patch or disable soc/hooks.json in plugin config (do not bypass autonomously).",
                }
            )
        else:
            clean_hooks.append(str(hf))

    return {
        "schema_dirs_total": len(schema_dirs),
        "active_session_servers_count": len(ACTIVE_SESSION_MCP_SERVERS),
        "active_session_servers": list(ACTIVE_SESSION_MCP_SERVERS),
        "dormant_schema_dirs_count": len(dormant_dirs),
        "high_value_dormant_mcp_dirs": [d for d in HIGH_VALUE_DORMANT_MCP_DIRS if d in schema_dirs],
        "hook_files_scanned": len(hook_files),
        "hook_blockers": hook_blockers,
        "clean_hook_files": clean_hooks,
    }


def _parse_env_keys_only(path: Path) -> dict[str, str]:
    """Return ONLY SET/EMPTY mapping for keys present in an env file (NEVER read or store values)."""
    if not path.is_file():
        return {}
    states: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        states[key] = "SET" if len(val) > 0 else "EMPTY"
    return states


def scan_env_key_hygiene(
    main_root: Path = MAIN_REPO_ROOT,
    wt_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Audit env key presence across main repo & worktree without touching or logging any secret value."""
    env_files = {
        "main_env_local": main_root / ".env.local",
        "main_env_prod_local": main_root / ".env.production.local",
        "wt_env_local": wt_root / ".env.local",
        "wt_env_prod_local": wt_root / ".env.production.local",
    }
    parsed = {name: _parse_env_keys_only(p) for name, p in env_files.items()}

    matrix: dict[str, dict[str, str]] = {}
    for key in TRACKED_ENV_KEYS:
        matrix[key] = {
            fname: parsed[fname].get(key, "MISSING")
            for fname in env_files
        }

    return {
        "files_checked": {name: {"path": str(p), "exists": p.is_file(), "key_count": len(parsed[name])} for name, p in env_files.items()},
        "key_status_matrix": matrix,
        "verified_vercel_production_findings_2026_11_25": {
            "project": "pick-pilot-s-projects/sports-web",
            "account": "beexly",
            "total_env_entries_observed": 168,
            "critical_findings": [
                {
                    "key": "TOGETHER_API_KEY",
                    "severity": "HIGH_SECURITY",
                    "finding": "Stored unencrypted (plaintext visible in `vercel env ls`) in Preview and Production.",
                    "action": "Rotate Together AI key and re-add encrypted in Vercel Production & Preview.",
                },
                {
                    "key": "NEXT_PUBLIC_POSTHOG_KEY",
                    "severity": "HIGH_GRANT_UTILIZATION",
                    "finding": "MISSING in Vercel Production despite $50,000 PostHog grant APPROVED_LIVE and key SET in main .env.local.",
                    "action": "Add NEXT_PUBLIC_POSTHOG_KEY cleanly to Vercel Production and wire instrumentation before Amplitude/Mixpanel clocks.",
                },
                {
                    "key": "RESEND_API_KEY, CLOUDFLARE_R2_BUCKET, CLOUDFLARE_API_TOKEN, ELEVENLABS_API_KEY",
                    "severity": "MEDIUM_MISSING_PROD",
                    "finding": "All 4 missing from Vercel Production (note: ELEVENLABS_GRANT_APPROVED & NEXT_PUBLIC_ELEVENLABS_GRANT_BADGE_ENABLED are set in Prod).",
                    "action": "Provision only when R2/Resend/ElevenLabs lanes go live.",
                },
                {
                    "key": "DEV_FAKE_ADMIN & DEMO_PICKS_ENABLED",
                    "severity": "AUDIT_CHECK",
                    "finding": "Encrypted entries exist in Vercel Production/Preview (189d ago); verify both resolve strictly to 'false' in Production.",
                    "action": "Confirm disabled or remove from Production environment.",
                },
                {
                    "key": "DATABASE_URL (local vs Prod drift)",
                    "severity": "MEDIUM_LOCAL_SYNC",
                    "finding": "Vercel Production Neon URL refreshed 7d ago; local C:/Users/Garrett/Sports/.env.local fails auth for user neondb_owner.",
                    "action": "Run `vercel env pull` when DB admin access is needed locally; never print URI.",
                },
            ],
        },
    }


def probe_live_clouds_readonly() -> dict[str, Any]:
    """Run strictly read-only AWS STS/S3/budget and gcloud project checks when live CLIs are enabled."""
    out: dict[str, Any] = {"live_probe_executed": True}

    aws_bin = shutil.which("aws")
    if aws_bin:
        try:
            r_id = subprocess.run([aws_bin, "sts", "get-caller-identity", "--output", "json"], capture_output=True, text=True, timeout=15)
            out["aws_sts"] = json.loads(r_id.stdout) if r_id.returncode == 0 else {"error": r_id.stderr.strip()[:200]}
        except Exception as exc:
            out["aws_sts"] = {"error": str(exc)[:200]}
        try:
            r_s3 = subprocess.run([aws_bin, "s3", "ls"], capture_output=True, text=True, timeout=15)
            out["aws_s3_bucket_count"] = len([ln for ln in r_s3.stdout.splitlines() if ln.strip()]) if r_s3.returncode == 0 else -1
        except Exception:
            out["aws_s3_bucket_count"] = -1

    gcloud_bin = shutil.which("gcloud")
    if gcloud_bin:
        try:
            r_gcp = subprocess.run([gcloud_bin, "config", "get-value", "project"], capture_output=True, text=True, timeout=15)
            out["gcp_active_project"] = r_gcp.stdout.strip() if r_gcp.returncode == 0 else "ERROR"
        except Exception as exc:
            out["gcp_active_project"] = f"ERROR:{exc}"

    return out


def build_clouds_databases_and_partners_snapshot(
    live_probe: Mapping[str, Any],
) -> dict[str, Any]:
    """Consolidate cloud, DB, observability, payment & partner/storefront status."""
    return {
        "live_probe": dict(live_probe),
        "clouds": {
            "aws": {
                "account_id": "034220092205",
                "identity": "AccountFullAccessRole",
                "credits_remaining_usd": 199.94,
                "credits_expiry": "2027-05-10",
                "monthly_budget": "GSE-monthly-budget ($20.00 limit, $0.069 actual spend = 0.35%)",
                "s3_buckets": 0,
                "org_scp_restriction": "Org SCP o-1x2tqxhman denies lambda:ListFunctions (hold-my-coffee sandbox org policy).",
            },
            "gcp": {
                "active_project": "galaxysportsedge",
                "project_number": "401722503155",
                "billing_account": "0189D2-25EC7A-569654",
                "credits_remaining_usd": 118.33,
                "startups_case": "Case 00318218 resubmitted 2026-11-20",
                "google_skills_pro_cancel_deadline": "2026-12-14",
            },
            "vercel": {
                "team": "pick-pilot-s-projects",
                "project": "sports-web",
                "auth_user": "beexly",
                "production_url": "https://www.galaxysportsedge.com",
                "env_entries_total": 168,
            },
            "cloudflare": {
                "workers_present": 8,
                "cli_wrangler_installed": bool(shutil.which("wrangler")),
                "cf_beacon_prod": True,
                "r2_prod_configured": False,
                "startups_tier3_usd": 10000.0,
                "status": "BLOCKED on Google 2-Step verification tap",
            },
            "railway": {"mcp_active": True, "cli_installed": bool(shutil.which("railway"))},
            "netlify": {"mcp_active": True},
            "openalex": {
                "mcp_endpoint": "https://mcp.openalex.org/mcp",
                "cli_installed": bool(shutil.which("openalex")),
                "daily_free_tier_usd": 1.0,
                "license": "CC0-1.0",
            },
        },
        "databases_and_stores": {
            "neon_pg17": {
                "host": "ep-summer-moon-apv5ccys-pooler.c-7.us-east-1.aws.neon.tech",
                "db": "neondb",
                "vercel_prod_status": "CONFIGURED (rotated 7d ago)",
                "local_env_status": "STALE_PASSWORD (password authentication failed for neondb_owner; refresh via vercel env pull)",
            },
            "vercel_kv_redis": {"status": "CONFIGURED_IN_VERCEL_PROD"},
            "pinecone": {"standard_trial_usd": 300.0, "expires": "2026-11-27", "startups_app": "SUBMITTED"},
            "mongodb_atlas": {"worker_store": "apps/web/lib/data-sources/mongo-atlas-store.ts", "startups_app": "SUBMITTED"},
            "supabase_bigquery_gcs_alloydb": {"mcp_connectors_present": True, "blocked_on_windows_hook": True},
        },
        "observability_and_comms": {
            "posthog": {"grant_usd": 50000.0, "project_id": "516325", "prod_env_wired": False},
            "sentry": {"org": "galaxy-sports-edge", "grant_usd": 5000.0, "expires": "~2027-11-03", "prod_env_wired": True},
            "arize_ax": {"mcp_active": True, "local_api_key": "MISSING"},
            "telegram": {"prod_env_wired": True, "handle_var": "GSN_TELEGRAM_BOT_HANDLE"},
            "resend": {"prod_env_wired": False, "local_env_wired": False},
        },
        "partners_and_storefronts": [
            {"name": "Own Storefront (/packages + /fantasy/dfs)", "status": "LIVE", "channel": "Stripe + Paywall"},
            {"name": "Whop Storefront (biz_jzvuDvevsatKWi)", "status": "LIVE", "channel": "3 recurring ($39/$79/$149) + 9 packs; 30%/40% affiliates"},
            {"name": "CapperTek", "status": "LIVE", "channel": "1-Day $39 / 7-Day $49, 0% commission"},
            {"name": "Impact.com Publisher (8111208)", "status": "ACTIVE", "channel": "Affiliate network"},
            {"name": "OddsJam Affiliate", "status": "ACTIVE", "channel": "50% lifetime rev-share (ref=zwniodg)"},
            {"name": "Dabble Affiliate", "status": "CREATED", "channel": "GalaxySportsEdge partner"},
            {"name": "Betr Partner", "status": "SUBMITTED", "channel": "Application pending"},
            {"name": "PrizePicks Partner", "status": "SUBMITTED", "channel": "Application pending"},
        ],
    }


def validate_financing_rules(programs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Verify Founder Hard Rules: zero loans, zero equity dilution, clock protection, DOBE fee guard."""
    violations: list[str] = []
    for p in programs:
        pid = str(p.get("id") or "")
        bucket = str(p.get("bucket") or p.get("status") or "UNKNOWN")
        name_notes = f"{p.get('name', '')} {p.get('notes', '')}".lower()
        if pid in KNOWN_LOAN_IDS and bucket not in ("DEAD", "CLOSED_NO_LOANS"):
            violations.append(f"LOAN_VIOLATION:{pid}:{bucket}")
        if pid in KNOWN_EQUITY_PARKED_IDS and bucket not in ("PARKED_NO_EQUITY", "DEAD"):
            violations.append(f"EQUITY_VIOLATION:{pid}:{bucket}")
        if pid in CLOCK_PROTECTED_IDS and bucket not in ("HOLD_CLOCK_PROTECTION", "DRAFTED_READY"):
            violations.append(f"CLOCK_PROTECTION_VIOLATION:{pid}:{bucket}")
        if pid in CLOCK_PROTECTED_IDS and bucket == "APPROVED_LIVE":
            violations.append(f"CLOCK_TRIGGERED_EARLY:{pid}")
        if pid in FEE_TRAP_DO_NOT_PAY_IDS and bucket != "DEAD" and "do not pay" not in name_notes:
            violations.append(f"FEE_TRAP_VIOLATION:{pid}:{bucket}")

    return {
        "rules_checked": ["zero_loans", "zero_equity_dilution", "clock_protection", "fee_trap_guard"],
        "all_rules_respected": len(violations) == 0,
        "violations": violations,
    }


def build_startup_funds_ledger(as_of_date: dt.date) -> dict[str, Any]:
    """Load baseline 2026-11-06 funding inventory, merge 2026-11-25 live status, and build urgency queue."""
    raw_inv = json.loads(FUNDING_INVENTORY_PATH.read_text(encoding="utf-8"))
    ent_status = json.loads(ENTERPRISE_STATUS_PATH.read_text(encoding="utf-8"))

    programs: list[dict[str, Any]] = []
    for item in raw_inv.get("programs", []):
        entry = dict(item)
        entry["bucket"] = str(entry.get("bucket") or entry.get("status") or "UNKNOWN")
        pid = entry.get("id")
        if pid in CLOCK_PROTECTED_IDS:
            entry["bucket"] = "HOLD_CLOCK_PROTECTION"
        if pid == "prog-046":
            entry["notes"] = (
                "Legacy AWS account 034220092205 holds $199.94 live credits (exp 2027-05-10); "
                "self-serve Activate parked, escalate via NVIDIA Inception Org ID."
            )
        if pid == "prog-042":
            entry["bucket"] = "SUBMITTED"
            entry["notes"] = "Submitted Nov 2026 rolling review; ELEVENLABS_GRANT_APPROVED & footer badge flag added in Vercel Prod."
        programs.append(entry)

    existing_ids = {p.get("id") for p in programs}
    for supp in SUPPLEMENTAL_2026_PROGRAMS:
        if supp["id"] not in existing_ids:
            programs.append(dict(supp))

    bucket_counts = Counter(p["bucket"] for p in programs)
    bucket_usd: dict[str, float] = {}
    for p in programs:
        b = p["bucket"]
        bucket_usd[b] = round(bucket_usd.get(b, 0.0) + float(p.get("amount_usd") or 0.0), 2)

    aws_live_credits = float(((ent_status.get("stage1_credit_lanes") or {}).get("motif_nov20_closeout") or {}).get("aws_credits_usd", 199.94))
    approved_face_usd = round(bucket_usd.get("APPROVED_LIVE", 0.0) + aws_live_credits, 2)

    rule_check = validate_financing_rules(programs)

    milestones = [
        ("2026-11-26", "Scaleway Startup Program", "SUBMITTED", "21-day decision window (EUR 1k-36k tiered)"),
        ("2026-11-27", "Pinecone Standard Trial ($300)", "EXPIRING_CREDIT", "21-day $300 trial credit expires; verify Pinecone for Startups decision"),
        ("2026-11-28", "Coach K Legacy Grant ($1,000)", "DECISION_WATCH", "Winner announced 7:30 PM EST"),
        ("2026-11-30", "Fish Audio s2.1-pro-free TTS", "EXPIRING_FREE_LANE", "Free gse-nova-s21 TTS tier expires"),
        ("2026-11-30", "Shophand Round 2 ($5,000) & Freed Fellowship ($3,000)", "HARD_DEADLINE", "Shophand needs founder social follows; Freed needs $19 fee decision"),
        ("2026-11-30", "EDDIE Awards 2027 ($10,000)", "SUBMITTED_CUTOFF", "Techpreneur entry cutoff (judged Jan 2027)"),
        ("2026-12-01", "Latitude Prompt Eval (19,997 credits)", "QUOTA_RESET", "Monthly free quota resets"),
        ("2026-12-05", "NVIDIA Inception DLI Course Codes (14 remaining)", "EXPIRING_PERK", "14 remaining NVIDIA DLI course codes expire"),
        ("2026-12-07", "Anthropic AI for Science ($50k) & Ext Researcher ($1k)", "DECISION_WATCH", "Monthly review window"),
        ("2026-12-14", "Google Skills Pro Subscription Cancel Guard", "COST_GUARD", "Cancel before renewal charge on 2026-12-14"),
        ("2026-12-21", "Metaculus Market Pulse 26Q4 ($58,500 pool)", "HARD_DEADLINE", "Blocked on setting account password via Secure Vault"),
        ("2027-01-06", "NFL Big Data Bowl 2027 Open Track ($45,000)", "SUBMISSION_DEADLINE", "Draft scaffolded in research/nfl_big_data_bowl_2027/"),
    ]
    urgent_actions_queue = []
    for d_str, title, kind, detail in milestones:
        d_val = dt.date.fromisoformat(d_str)
        urgent_actions_queue.append(
            {
                "date": d_str,
                "days_until": (d_val - as_of_date).days,
                "program": title,
                "kind": kind,
                "detail": detail,
            }
        )
    urgent_actions_queue.sort(key=lambda r: (r["days_until"], r["program"]))

    gsi_chain_usd = sum(
        float(p.get("amount_usd") or 0.0)
        for p in programs
        if "gsi 501(c)(3) chain" in str(p.get("notes", "")).lower()
    )

    return {
        "as_of_date": as_of_date.isoformat(),
        "entity": raw_inv.get("entity"),
        "founder_financing_rules_validation": rule_check,
        "total_programs": len(programs),
        "bucket_counts": dict(sorted(bucket_counts.items())),
        "bucket_stated_usd": {k: bucket_usd[k] for k in sorted(bucket_usd)},
        "approved_live_including_aws_usd": approved_face_usd,
        "gsi_501c3_chain_stated_usd": round(gsi_chain_usd, 2),
        "urgent_actions_queue": urgent_actions_queue,
        "zero_cost_high_leverage_unblocks": [
            {"priority": 1, "action": "Wire NEXT_PUBLIC_POSTHOG_KEY to Vercel Prod (unlocks live $50,000 credit usage)", "usd_impact": 50000.0},
            {"priority": 2, "action": "Rotate & re-encrypt TOGETHER_API_KEY in Vercel Preview/Production", "usd_impact": 0.0},
            {"priority": 3, "action": "Patch/disable soc/hooks.json Windows POSIX _in=$(cat) bug so all 21 MCP servers operate on Windows", "usd_impact": 0.0},
            {"priority": 4, "action": "Complete Google 2-Step tap for Cloudflare for Startups Tier 3", "usd_impact": 10000.0},
            {"priority": 5, "action": "Use NVIDIA Inception Org ID for AWS Activate ($100k) + Datadog ($100k) + DGX Cloud ($100k)", "usd_impact": 300000.0},
            {"priority": 6, "action": "Complete federal EIN -> SAM.gov UEI (unlocks NSF SBIR $305k + NIDILRR $100k + Mercury)", "usd_impact": 405000.0},
            {"priority": 7, "action": "Execute GSI 501(c)(3) chain (EIN -> Form 1023 -> Determination -> TechSoup FIRST)", "usd_impact": round(gsi_chain_usd, 2)},
        ],
        "programs": programs,
    }


def render_markdown_report(audit: Mapping[str, Any]) -> str:
    """Render concise 7-bit ASCII Markdown summary of the full ecosystem & funds audit."""
    skills = audit["skills"]
    clis = audit["cli_toolchain"]
    mcp = audit["mcp_and_hooks"]
    funds = audit["startup_funds"]
    clouds = audit["clouds_databases_partners"]
    env_h = audit["env_hygiene"]

    lines: list[str] = [
        f"# Master 360-Degree Ecosystem, Skills, Connectors, Clouds, Partners & Startup Funds Audit ({audit['as_of_date']})",
        "",
        f"- **Generated (UTC):** `{audit['generated_at_utc']}`",
        f"- **Entity:** `{(funds.get('entity') or {}).get('legal_name', 'GALAXY SPORTS NETWORK LLC')}` (`100% bootstrapped`, `$0 raised`, `0% dilution`)",
        f"- **Financing Rules Check:** `{funds['founder_financing_rules_validation']}`",
        "",
        "## 1. Critical Findings Requiring Founder Action (Immediate)",
        "",
        "1. **Windows MCP Hook Blocker (BLOCKS ALL 21 MCP SERVERS):**",
        f"   - Hook file `C:\\Users\\Garrett\\.gemini\\config\\plugins\\soc\\hooks.json` (`jsonhook__soc-gate_PreToolUse_0_0`) runs POSIX `_in=$(cat)` under Windows `cmd.exe`, failing with exit 255 (`'_in' is not recognized`) on every `call_mcp_tool` invocation.",
        "2. **Vercel Production Security & Missing Grant Keys (`pick-pilot-s-projects/sports-web`, 168 env vars):**",
        "   - `TOGETHER_API_KEY` is stored UNENCRYPTED in Preview and Production -> rotate & re-encrypt.",
        "   - `NEXT_PUBLIC_POSTHOG_KEY` is MISSING in Vercel Production despite `$50,000` PostHog grant live & key present locally.",
        "   - `RESEND_API_KEY`, `CLOUDFLARE_R2_BUCKET`, `CLOUDFLARE_API_TOKEN`, `ELEVENLABS_API_KEY` are MISSING in Vercel Production.",
        "   - Local `C:\\Users\\Garrett\\Sports\\.env.local` has a stale Neon `neondb_owner` password vs Vercel Production -> refresh via `vercel env pull` when needed.",
        f"3. **Skills Registry Overlap & Drift:** `{skills['total_skill_manifests']}` total `SKILL.md` manifests (`{skills['unique_skill_names']}` unique, `{skills['duplicate_skill_name_count']}` duplicated names across registries). `.claude/skills` differs between main repo (`{skills['claude_skills_drift']['main_count']}`) and worktree (`{skills['claude_skills_drift']['worktree_count']}`): extra `{skills['claude_skills_drift']['only_in_worktree']}`.",
        "",
        "## 2. Imminent Credit Deadlines, Expirations & Cost Guards",
        "",
        "| Date | Days | Program / Gate | Type | Action / Detail |",
        "|---|---:|---|---|---|",
    ]
    for row in funds["urgent_actions_queue"]:
        lines.append(f"| {row['date']} | {row['days_until']} | {row['program']} | {row['kind']} | {row['detail']} |")

    lines.extend([
        "",
        "## 3. Startup Funds, Credits & Grants Portfolio Summary",
        "",
        f"- **Total Inventoried Programs:** `{funds['total_programs']}`",
        f"- **Approved & Live Face Value (incl. AWS $199.94 live credit):** `${funds['approved_live_including_aws_usd']:,.2f}`",
        f"- **GSI 501(c)(3) TechSoup Chain Face Value:** `${funds['gsi_501c3_chain_stated_usd']:,.2f}`",
        "",
        "| Bucket | Count | Stated USD |",
        "|---|---:|---:|",
    ])
    for b, cnt in funds["bucket_counts"].items():
        usd = funds["bucket_stated_usd"].get(b, 0.0)
        lines.append(f"| `{b}` | {cnt} | ${usd:,.2f} |")

    lines.extend([
        "",
        "## 4. Skills, CLIs & MCP Connectors Inventory",
        "",
        f"- **Installed CLIs ({clis['installed_count']}/{clis['total_checked']}):** `{', '.join(clis['installed'])}`",
        f"- **Missing CLIs ({clis['missing_count']}):** `{', '.join(clis['missing'])}`",
        f"- **Active Session MCP Servers:** `{mcp['active_session_servers_count']}` | **Total Schema Dirs:** `{mcp['schema_dirs_total']}` | **Dormant High-Value:** `{', '.join(mcp['high_value_dormant_mcp_dirs'])}`",
        "",
        "| Skill Registry | Exists | SKILL.md Count | Unique Names |",
        "|---|---|---:|---:|",
    ])
    for rname, rinfo in skills["per_registry"].items():
        lines.append(f"| `{rname}` | {rinfo['exists']} | {rinfo['count']} | {rinfo.get('unique_names', 0)} |")

    lines.extend([
        "",
        "## 5. Clouds, Databases & Partner Storefronts Snapshot",
        "",
        f"- **AWS (`034220092205`):** `$199.94` credits (exp `2027-05-10`), monthly budget `$0.069 / $20.00`, `0` S3 buckets, SCP blocks `lambda:ListFunctions`.",
        f"- **GCP (`galaxysportsedge` / `401722503155`):** `$118.33` credits active, Case `00318218` resubmitted Nov 20, cancel `Google Skills Pro` by `2026-12-14`.",
        "- **Neon PG17:** `ep-summer-moon-apv5ccys-pooler.c-7.us-east-1.aws.neon.tech` (`neondb`), Prod updated in Vercel; local `.env.local` needs refresh.",
        f"- **Env Key Hygiene Audit Scope:** `{len(env_h['key_status_matrix'])}` tracked keys across 4 `.env*` files (zero secret values logged).",
        "",
        "| Partner / Storefront | Status | Commercial Terms / Notes |",
        "|---|---|---|",
    ])
    for p in clouds["partners_and_storefronts"]:
        lines.append(f"| {p['name']} | `{p['status']}` | {p['channel']} |")

    lines.append("")
    return "\n".join(lines)


def run_audit(as_of: str = "2026-11-25", skip_live_cli: bool = False, write: bool = False) -> dict[str, Any]:
    """Execute full ecosystem audit, run zero-secret checks, and optionally write canonical files."""
    as_of_date = dt.date.fromisoformat(as_of)
    skills = scan_skill_registries()
    clis = scan_cli_toolchain()
    mcp = scan_mcp_and_hooks()
    env_h = scan_env_key_hygiene()
    live_probe = {"live_probe_executed": False, "reason": "skip_live_cli"} if skip_live_cli else probe_live_clouds_readonly()
    clouds_db = build_clouds_databases_and_partners_snapshot(live_probe)
    funds = build_startup_funds_ledger(as_of_date)

    audit: dict[str, Any] = {
        "schema_version": "2026-11-25.ecosystem_master.v1",
        "as_of_date": as_of_date.isoformat(),
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "skills": skills,
        "cli_toolchain": clis,
        "mcp_and_hooks": mcp,
        "env_hygiene": env_h,
        "clouds_databases_partners": clouds_db,
        "startup_funds": funds,
    }

    json_text = json.dumps(audit, indent=2, ensure_ascii=True)
    md_text = render_markdown_report(audit)
    feed_records = [
        {
            "record_type": "gse_ecosystem_connectors_credits_summary",
            "as_of_date": as_of_date.isoformat(),
            "generated_at_utc": audit["generated_at_utc"],
            "total_skill_manifests": skills["total_skill_manifests"],
            "cli_installed": clis["installed_count"],
            "cli_total": clis["total_checked"],
            "mcp_active": mcp["active_session_servers_count"],
            "mcp_hook_blockers": len(mcp["hook_blockers"]),
            "total_programs": funds["total_programs"],
            "approved_live_usd": funds["approved_live_including_aws_usd"],
            "gsi_chain_usd": funds["gsi_501c3_chain_stated_usd"],
            "rules_valid": funds["founder_financing_rules_validation"]["all_rules_respected"],
        },
        {
            "record_type": "gse_urgent_deadlines_and_security_actions",
            "as_of_date": as_of_date.isoformat(),
            "urgent_actions_queue": funds["urgent_actions_queue"],
            "zero_cost_high_leverage_unblocks": funds["zero_cost_high_leverage_unblocks"],
            "vercel_prod_findings": env_h["verified_vercel_production_findings_2026_11_25"]["critical_findings"],
        },
    ]
    feed_text = "\n".join(json.dumps(rec, ensure_ascii=True) for rec in feed_records) + "\n"

    assert_zero_secrets_in_text(json_text)
    assert_zero_secrets_in_text(md_text)
    assert_zero_secrets_in_text(feed_text)

    if write:
        MASTER_JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
        MASTER_MD_OUT.parent.mkdir(parents=True, exist_ok=True)
        BRAIN_FEED_OUT.parent.mkdir(parents=True, exist_ok=True)
        MASTER_JSON_OUT.write_text(json_text, encoding="ascii")
        MASTER_MD_OUT.write_text(md_text, encoding="ascii")
        BRAIN_FEED_OUT.write_text(feed_text, encoding="ascii")

    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description="GSE 360 Ecosystem, Connectors, Clouds & Startup Funds Auditor")
    parser.add_argument("--as-of", default="2026-11-25")
    parser.add_argument("--skip-live-cli", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    res = run_audit(as_of=args.as_of, skip_live_cli=args.skip_live_cli, write=args.write)
    print(
        json.dumps(
            {
                "as_of_date": res["as_of_date"],
                "total_skills": res["skills"]["total_skill_manifests"],
                "clis": f"{res['cli_toolchain']['installed_count']}/{res['cli_toolchain']['total_checked']}",
                "mcp_hook_blockers": len(res["mcp_and_hooks"]["hook_blockers"]),
                "total_programs": res["startup_funds"]["total_programs"],
                "approved_live_usd": res["startup_funds"]["approved_live_including_aws_usd"],
                "rules_ok": res["startup_funds"]["founder_financing_rules_validation"]["all_rules_respected"],
                "wrote_outputs": bool(args.write),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
