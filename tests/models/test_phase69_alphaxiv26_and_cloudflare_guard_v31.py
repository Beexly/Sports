"""
Task 8 (Phase 69, BK-181..BK-182) RED -> GREEN Unit Tests:
  - `bk181_build_alphaxiv26_manifest`: 26/26 exact alphaXiv/arXiv papers ingested, mapped to
    mathematical kernels `BK-183..BK-205`, and persisted as pure 7-bit ASCII under
    `docs/arxiv-program/research/2026-11-24/`.
  - `bk182_check_cloudflare_workers_paid_and_sleep_guard`: enforces Cloudflare Workers Paid
    (`IMG_8308.png`: Email Sending, Pipelines -> R2 Parquet/JSON, Containers, Logpush, Dynamic Workers,
    Durable Objects) zero-overage budget circuit-breakers and `08:30-12:30 UTC` Neon sleep-window routing.
"""

from __future__ import annotations

from pathlib import Path

from intelligence.warehouse.phase69_alphaxiv26_and_cloudflare_workers_guard_v31 import (
    EXPECTED_26_ARXIV_IDS,
    bk181_build_alphaxiv26_manifest,
    bk182_check_cloudflare_workers_paid_and_sleep_guard,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk181_all_26_alphaxiv_papers_ingested_and_pure_ascii():
    manifest = bk181_build_alphaxiv26_manifest()
    assert manifest["paper_count"] == 26
    got_ids = {p["arxiv_id"] for p in manifest["papers"]}
    assert got_ids == set(EXPECTED_26_ARXIV_IDS)
    for p in manifest["papers"]:
        assert len(p["title"]) > 10
        assert len(p["abstract"]) > 80
        assert p["target_kernel_id"].startswith("BK-")
        assert p["learn_and_reason_only"] is True
        assert p["alphaxiv_url"].startswith("https://www.alphaxiv.org/abs/")
        assert p["arxiv_url"].startswith("https://arxiv.org/abs/")

    j_path = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24" / "alphaxiv_26_papers_ingestion_and_equation_manifest.json"
    m_path = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24" / "alphaxiv_26_papers_architecture_crosswalk.md"
    for fp in (j_path, m_path):
        assert fp.exists()
        assert all(b < 128 for b in fp.read_bytes()), f"Non-ASCII byte in {fp}"


def test_bk182_cloudflare_workers_paid_sleep_window_and_overage_guard():
    # 1. Neon DB query during 08:30-12:30 UTC sleep window MUST fail closed and route to R2 Pipeline
    r_sleep = bk182_check_cloudflare_workers_paid_and_sleep_guard(
        {
            "utc_hour": 10,
            "utc_minute": 15,
            "target_surface": "NEON_POSTGRES_QUERY",
            "monthly_worker_requests": 1_200_000,
            "monthly_do_gb_sec": 40_000,
            "sentry_traces_sample_rate": 0.10,
        }
    )
    assert r_sleep["allowed"] is False
    assert r_sleep["routed_to"] == "CLOUDFLARE_R2_PARQUET_JSON_PIPELINE"
    assert "NEON_SLEEP_WINDOW_BLOCK" in r_sleep["reason"]

    # 2. Cloudflare R2 Pipeline / Durable Object read during sleep window within included quota is ALLOWED
    r_r2_ok = bk182_check_cloudflare_workers_paid_and_sleep_guard(
        {
            "utc_hour": 9,
            "utc_minute": 45,
            "target_surface": "CLOUDFLARE_R2_PIPELINE_READ",
            "monthly_worker_requests": 2_500_000,
            "monthly_do_gb_sec": 85_000,
            "sentry_traces_sample_rate": 0.10,
        }
    )
    assert r_r2_ok["allowed"] is True
    assert r_r2_ok["observability_sink"] == "WORKERS_TRACE_EVENTS_LOGPUSH"

    # 3. Overage circuit-breaker trips at >= 90% of included Workers Paid quota or Sentry > 0.10
    r_over = bk182_check_cloudflare_workers_paid_and_sleep_guard(
        {
            "utc_hour": 18,
            "utc_minute": 0,
            "target_surface": "DYNAMIC_WORKER_CONTAINER_SANDBOX",
            "monthly_worker_requests": 9_500_000,
            "monthly_do_gb_sec": 390_000,
            "sentry_traces_sample_rate": 0.50,
        }
    )
    assert r_over["allowed"] is False
    assert "PAID_PLAN_OVERAGE_CIRCUIT_BREAKER" in r_over["reason"]
    assert "SENTRY_SAMPLE_RATE_EXCEEDED" in r_over["reason"]
