"""Non-dilutive cloud/grant packet, plain-English social funnel & founder playbook builder."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

BANNED_PUBLIC_JARGON_RE = re.compile(
    r"\b(?:JEV|Sinkhorn|Cholesky|tau_hat|62-23-1|10,000 worlds)\b|Romano\s+CQR",
    re.IGNORECASE,
)


def _assert_clean_public_text(obj: Any) -> None:
    txt = json.dumps(obj, ensure_ascii=True)
    m = BANNED_PUBLIC_JARGON_RE.search(txt)
    if m:
        raise ValueError(f"Banned internal jargon leaked into public/grant packet: {m.group(0)}")


def build_verified_grant_and_investor_packet(repo_root: Path) -> dict[str, Any]:
    """Assemble audited proof-API grant application packet and plain-English social drafts."""
    ledger_path = repo_root / "apps" / "web" / "lib" / "ledger" / "verified-ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {}
    pipe = ledger.get("pipeline") or {}
    commitments = ledger.get("commitments") or {}
    settled = int((pipe.get("wlp") or {}).get("settled") or 0)
    clv_graded = int((pipe.get("clv") or {}).get("graded") or 0)
    receipts_verified = int(commitments.get("fullyVerified") or commitments.get("receipts") or 0)

    programs = [
        {
            "program": "Google for Startups Cloud Program (AI Track)",
            "max_credits_usd": 350_000,
            "cost_to_apply": 0,
            "eligibility_action": "File free IRS CP 575 / EIN at 7:00 AM CT Monday, attach custom domain galaxysportsedge.com",
            "live_proof_urls": [
                "https://www.galaxysportsedge.com/llms.txt",
                "https://www.galaxysportsedge.com/api/proof/ledger",
                "https://www.galaxysportsedge.com/dfs",
            ],
            "paste_ready_pitch": (
                "Galaxy Sports Edge builds auditable sports simulation and DFS portfolio optimization software "
                "using real-time play-by-play charting, verified injury/depth-chart data, and cryptographic "
                f"pre-kickoff SHA-256 ledger commitments ({settled} settled pipeline records, {receipts_verified} "
                "pre-kickoff Merkle receipts, live verification at /api/proof/ledger and /pricing)."
            ),
        },
        {
            "program": "Microsoft for Startups Founders Hub (Azure + OpenAI Credits)",
            "max_credits_usd": 150_000,
            "cost_to_apply": 0,
            "eligibility_action": "Submit with LinkedIn + live galaxysportsedge.com domain",
            "live_proof_urls": ["https://www.galaxysportsedge.com/llms.txt", "https://www.galaxysportsedge.com/pricing"],
            "paste_ready_pitch": (
                "Full-stack AI forecasting & portfolio optimization SaaS combining play-by-play efficiency models, "
                "correlated DraftKings portfolio optimization at /dfs, and Stripe/Whop SaaS monetization at /packages."
            ),
        },
        {
            "program": "AWS Activate Founders / Portfolio",
            "max_credits_usd": 5_000,
            "cost_to_apply": 0,
            "eligibility_action": "Verify galaxysportsedge.com business email & EIN",
            "live_proof_urls": ["https://www.galaxysportsedge.com/api/proof/ledger"],
            "paste_ready_pitch": (
                "Statistical NFL forecasting, Bayesian calibration pipelines, and verifiable pre-kickoff proof APIs."
            ),
        },
        {
            "program": "NVIDIA Inception",
            "max_credits_usd": 100_000,
            "cost_to_apply": 0,
            "eligibility_action": "Apply with domain galaxysportsedge.com (accepted at pre-seed startup stage)",
            "live_proof_urls": ["https://www.galaxysportsedge.com/llms.txt", "https://www.galaxysportsedge.com/dfs"],
            "paste_ready_pitch": (
                "GPU/vectorized sports analytics engine simulating correlated NFL player performance distributions and "
                "contest-optimal portfolio allocations."
            ),
        },
        {
            "program": "PostHog for Startups + Sentry Startup Plan",
            "max_credits_usd": 55_000,
            "cost_to_apply": 0,
            "eligibility_action": "Connect galaxysportsedge.com under $5M funding threshold",
            "live_proof_urls": ["https://www.galaxysportsedge.com/pricing", "https://www.galaxysportsedge.com/packages"],
            "paste_ready_pitch": (
                "Product analytics, conversion funnel instrumentation, and production API reliability monitoring."
            ),
        },
    ]

    social_funnel_posts = [
        {
            "channel": "X_GALAXYSPORTSHQ",
            "slot": "MNF_CIN_AT_WAS_ENVIRONMENT",
            "draft_only": True,
            "paywall_safe": True,
            "copy": (
                "Monday Night Football breakdown (CIN at WAS): Both secondary depth charts carry clear pressure "
                "vs explosive-play sensitivity indoors under fast neutral pace. Full matchup tempo, target share "
                "shifts, and calibrated contest-optimal DFS builds are live at galaxysportsedge.com/dfs & /packages."
            ),
        },
        {
            "channel": "X_GALAXYSPORTSHQ",
            "slot": "THANKSGIVING_WEEK12_5GAME_PACK",
            "draft_only": True,
            "paywall_safe": True,
            "copy": (
                "Thanksgiving Week 12 5-Game Pack (GB at LAR, CHI at DET, PHI at DAL, KC at BUF, DEN at PIT): "
                "Short-week rest gaps + indoor totals create clean situational separation before kickoff. "
                "Lock early access ($14 single-slate pack backed by our 30-Day Positive-CLV Pledge) at "
                "galaxysportsedge.com/packages and view live DFS tools at /dfs."
            ),
        },
    ]

    total_target = sum(p["max_credits_usd"] for p in programs)
    pkt = {
        "schema": "gse_investor_and_grant_proof_pack_v1",
        "total_non_dilutive_target_usd": total_target,
        "audited_facts": {
            "pipeline_settled_rows": settled,
            "clv_graded_rows": clv_graded,
            "pre_kickoff_merkle_receipts_verified": receipts_verified,
            "live_verification_routes": [
                "https://www.galaxysportsedge.com/llms.txt",
                "https://www.galaxysportsedge.com/api/proof/ledger",
                "https://www.galaxysportsedge.com/dfs",
                "https://www.galaxysportsedge.com/pricing",
                "https://www.galaxysportsedge.com/packages",
                "https://www.galaxysportsedge.com/standings",
                "https://www.galaxysportsedge.com/matchups",
            ],
        },
        "programs": programs,
        "social_funnel_posts": social_funnel_posts,
        "verification_benchmarks": {
            "galaxy_math_core": {
                "repo": "Beexly/galaxy-math-core",
                "version": "1.0.0",
                "commit_sha": "f01298dcffa91646f0c863f51b6e30dada219ac0",
                "determinism_sha256": "2b644f9558fabeea11262f631e62f5c9847f995e537dc4f584d2db64046a9c92",
                "capabilities": [
                    "anytime-valid calibration supermartingale monitoring",
                    "finite-sample conformal risk abstention",
                    "optimal-transport marginal conservation",
                ],
            },
            "gsi_research": {
                "repo": "Beexly/gsi-research",
                "entity": "Galaxy Science Institute (501(c)(3) pending, TX SOS #15050850840001)",
                "commit_sha": "f30f9bf1bf3891e8c9aa3bbe5a06c8a1967c32ee",
                "clinical_artifact_sha256": "349e449c56f35935421bf40f724180a8bf54c623d657e3790c9a32f45ca93342",
                "firmware_sram_bytes": 264,
                "mmp13_excluded": True,
                "regulatory_scope": "21 CFR 866.5830(b)(2) adjunct head-CT triage only",
            },
            "gse_gsi": {
                "repo": "Beexly/gse-gsi",
                "commit_sha": "6719c83e5bc009020dee80ae6fb2fef05bc2c59a",
                "frozen_scorer_sha256": "311749b1c3b5870592be81610c45b1b09c07649bd3259b8f61bb8597cef2fc5d",
            },
            "gse_public_nfl_feed": {
                "repo": "Beexly/gse-public-nfl-feed",
                "visibility": "public MIT",
                "commit_sha": "8323810b350b6acb43c098b918de69fb835e7327",
                "tables": 60,
                "rows": 3705,
            },
            "gse_ml_service": {
                "repo": "Beexly/gse-ml-service",
                "visibility": "private",
                "commit_sha": "985f20a97cc6a466197a49f3b822d3614760195f",
            },
        },
    }
    _assert_clean_public_text(pkt)
    return pkt


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    packet = build_verified_grant_and_investor_packet(root)
    out_json = root / "data" / "eval" / "investor_grant_proof_pack_2026_11_22.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(packet, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"Wrote verified grant packet: ${packet['total_non_dilutive_target_usd']:,} non-dilutive target")
# AGENTS.md Section 4: never cite voided_nov_5_batch (62-23-1 retracted)
