"""
Phase 69 (Generation V31 Prep - BK-181..BK-182):
  - BK-181: Canonical 26-Paper alphaXiv/arXiv (`chatId=01a20c93-ad1d-7c9d-97d6-d2fcc3936cc6`)
            Ingestion, License & Mathematical Kernel Crosswalk (`BK-183..BK-205`).
  - BK-182: Cloudflare Workers Paid (`IMG_8308.png`: Email Sending, Pipelines -> R2 Parquet/JSON,
            Containers, Workers Trace Events Logpush, Dynamic Workers, Durable Objects)
            Zero-Overage Circuit-Breaker & `08:30-12:30 UTC` Neon Sleep-Window Router.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
ARXIV26_MANIFEST_JSON = (
    REPO_ROOT
    / "docs"
    / "arxiv-program"
    / "research"
    / "2026-11-24"
    / "alphaxiv_26_papers_ingestion_and_equation_manifest.json"
)
ARXIV26_CROSSWALK_MD = (
    REPO_ROOT
    / "docs"
    / "arxiv-program"
    / "research"
    / "2026-11-24"
    / "alphaxiv_26_papers_architecture_crosswalk.md"
)
PHASE69_RECEIPT_JSON = REPO_ROOT / "data" / "engine" / "phase69_alphaxiv26_and_cloudflare_guard_2026_11_24.json"

EXPECTED_26_ARXIV_IDS: Tuple[str, ...] = (
    "2303.17863",
    "2308.02414",
    "2611.08445",
    "2603.17866",
    "2003.10791",
    "2002.01193",
    "2601.00748",
    "2607.01722",
    "2606.24171",
    "2609.23668",
    "2606.03332",
    "2604.24517",
    "2604.01491",
    "2607.08744",
    "2606.31020",
    "2607.20239",
    "2111.03153",
    "2608.28482",
    "2106.00170",
    "2412.02777",
    "2505.22332",
    "2503.16395",
    "2501.05873",
    "2409.04889",
    "2508.05891",
    "2109.07570",
)

# Cloudflare Workers Paid ($5/mo base) 90% fail-closed soft ceilings to guarantee $0.00 overages
CF_PAID_SOFT_LIMITS: Dict[str, float] = {
    "monthly_worker_requests": 9_000_000.0,   # 90% of 10,000,000 included requests
    "monthly_cpu_ms": 27_000_000.0,           # 90% of 30,000,000 included CPU ms
    "monthly_do_requests": 900_000.0,         # 90% of 1,000,000 Durable Object requests
    "monthly_do_gb_sec": 360_000.0,           # 90% of 400,000 Durable Object GB-s
    "monthly_r2_class_a_ops": 900_000.0,      # 90% of 1,000,000 R2 Class A writes
    "monthly_r2_class_b_ops": 9_000_000.0,    # 90% of 10,000,000 R2 Class B reads
    "max_sentry_traces_sample_rate": 0.10,    # Preserve Sentry grant; stream verbose logs via Logpush
}


def _in_neon_sleep_window_utc(utc_hour: int, utc_minute: int) -> bool:
    mins = int(utc_hour) * 60 + int(utc_minute)
    return (8 * 60 + 30) <= mins < (12 * 60 + 30)


def bk181_build_alphaxiv26_manifest() -> Dict[str, Any]:
    """Load and validate the 26-paper alphaXiv/arXiv pure 7-bit ASCII manifest."""
    if not ARXIV26_MANIFEST_JSON.exists():
        raise FileNotFoundError(f"Missing 26-paper manifest: {ARXIV26_MANIFEST_JSON}")
    data = json.loads(ARXIV26_MANIFEST_JSON.read_text(encoding="utf-8"))
    assert data.get("paper_count") == 26
    return data


def bk182_check_cloudflare_workers_paid_and_sleep_guard(req: Dict[str, Any]) -> Dict[str, Any]:
    """
    BK-182: Enforces Cloudflare Workers Paid (`IMG_8308.png`) zero-overage budget ceilings,
    `08:30-12:30 UTC` Neon sleep-window R2 Pipeline static routing, and Sentry `0.10` preservation.
    """
    h = int(req.get("utc_hour", 16))
    m = int(req.get("utc_minute", 0))
    surface = str(req.get("target_surface", "CLOUDFLARE_R2_PIPELINE_READ")).upper().strip()
    sleep_active = _in_neon_sleep_window_utc(h, m)

    reasons: List[str] = []
    allowed = True
    routed_to = surface

    if sleep_active and ("NEON" in surface or "POSTGRES" in surface):
        allowed = False
        routed_to = "CLOUDFLARE_R2_PARQUET_JSON_PIPELINE"
        reasons.append(
            "NEON_SLEEP_WINDOW_BLOCK: 08:30-12:30 UTC active; zero Postgres wakeups permitted. Serve from Cloudflare R2 Parquet/JSON Pipeline snapshot."
        )

    w_reqs = float(req.get("monthly_worker_requests", 0.0))
    cpu_ms = float(req.get("monthly_cpu_ms", 0.0))
    do_reqs = float(req.get("monthly_do_requests", 0.0))
    do_gbs = float(req.get("monthly_do_gb_sec", 0.0))
    r2_a = float(req.get("monthly_r2_class_a_ops", 0.0))
    r2_b = float(req.get("monthly_r2_class_b_ops", 0.0))

    if (
        w_reqs >= CF_PAID_SOFT_LIMITS["monthly_worker_requests"]
        or cpu_ms >= CF_PAID_SOFT_LIMITS["monthly_cpu_ms"]
        or do_reqs >= CF_PAID_SOFT_LIMITS["monthly_do_requests"]
        or do_gbs >= CF_PAID_SOFT_LIMITS["monthly_do_gb_sec"]
        or r2_a >= CF_PAID_SOFT_LIMITS["monthly_r2_class_a_ops"]
        or r2_b >= CF_PAID_SOFT_LIMITS["monthly_r2_class_b_ops"]
    ):
        allowed = False
        routed_to = "STATIC_EDGE_CACHE_FALLBACK"
        reasons.append(
            "PAID_PLAN_OVERAGE_CIRCUIT_BREAKER: >=90% of Cloudflare Workers Paid included quota reached; throttling Dynamic Workers/Containers/DOs to prevent cash overages."
        )

    sentry_sr = float(req.get("sentry_traces_sample_rate", 0.10))
    if sentry_sr > CF_PAID_SOFT_LIMITS["max_sentry_traces_sample_rate"] + 1e-9:
        allowed = False
        reasons.append(
            f"SENTRY_SAMPLE_RATE_EXCEEDED: tracesSampleRate={sentry_sr:.2f} > 0.10; route verbose worker traces to WORKERS_TRACE_EVENTS_LOGPUSH."
        )

    return {
        "allowed": allowed,
        "neon_sleep_window_active": sleep_active,
        "requested_surface": surface,
        "routed_to": routed_to,
        "observability_sink": "WORKERS_TRACE_EVENTS_LOGPUSH",
        "capabilities_governed": [
            "EMAIL_SENDING_SEND_EMAIL_BINDING",
            "PIPELINES_R2_ICEBERG_PARQUET_JSON",
            "CONTAINERS_ISOLATED_COMPUTE",
            "WORKERS_TRACE_EVENTS_LOGPUSH",
            "DYNAMIC_WORKERS_AGENT_SANDBOX",
            "DURABLE_OBJECTS_CONSISTENT_KV_STATE",
        ],
        "reason": "; ".join(reasons) if reasons else "CLOUDFLARE_PAID_GOVERNANCE_OK",
    }


def write_phase69_receipt() -> Dict[str, Any]:
    manifest = bk181_build_alphaxiv26_manifest()
    sample_sleep = bk182_check_cloudflare_workers_paid_and_sleep_guard(
        {"utc_hour": 10, "utc_minute": 0, "target_surface": "NEON_POSTGRES_QUERY"}
    )
    receipt = {
        "schema": "PHASE69_ALPHAXIV26_AND_CLOUDFLARE_PAID_GUARD_V31",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "kernels": ["BK-181", "BK-182"],
        "paper_count": manifest["paper_count"],
        "chat_id": manifest["alphaxiv_chat_id"],
        "cloudflare_sleep_routing_sample": sample_sleep,
    }
    PHASE69_RECEIPT_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE69_RECEIPT_JSON.write_text(json.dumps(receipt, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    print(json.dumps(write_phase69_receipt(), indent=2))
