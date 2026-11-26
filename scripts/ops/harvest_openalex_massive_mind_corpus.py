#!/usr/bin/env python3
"""
GSE 24-Domain OpenAlex Massive Mind & Living-SLR Corpus Harvester.

Executes a broad, deeply authenticated OpenAlex knowledge-graph sweep across 24
mathematical, statistical calibration, causal inference, physics, biomechanics,
multi-agent/RL, game theory, and NFL/sports tracking domains + landmark
citation snowballing.

MIND-FIRST & DIRECT-TO-MIND/ENGINE compliance:
  - Emits trainer-ready JSONL into `brain/feeds/2026-11-26/openalex_massive_mind_corpus_2026_11_26.jsonl`
    (NEVER writes `brain/mind.jsonl` — single-writer trainer rule).
  - Emits structured Living-SLR master index + landscape analytics into
    `docs/arxiv-program/research/2026-11-26/OPENALEX_LIVING_SLR_CORPUS_2026_11_26.json`.
  - Emits concise human-readable report into
    `docs/arxiv-program/research/2026-11-26/OPENALEX_LIVING_SLR_REPORT_2026_11_26.md`.

Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.gse_env_loader import load_gse_env  # noqa: E402
from scripts.ops.gse_openalex_client import (  # noqa: E402
    analyze_openalex_works,
    expand_openalex_citations,
    find_openalex_keywords,
    search_openalex_entities,
    search_openalex_works,
)

DEFAULT_FEED_OUT = (
    REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "openalex_massive_mind_corpus_2026_11_26.jsonl"
)
DEFAULT_CORPUS_OUT = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "OPENALEX_LIVING_SLR_CORPUS_2026_11_26.json"
)
DEFAULT_REPORT_OUT = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "OPENALEX_LIVING_SLR_REPORT_2026_11_26.md"
)

MIND_CORPUS_24_DOMAINS: tuple[dict[str, str], ...] = (
    {"domain": "venn_abers_and_isotonic_calibration", "query": "Venn-Abers probability calibration isotonic regression"},
    {"domain": "conformal_prediction_and_distribution_free", "query": "conformal prediction finite sample coverage exchangeability"},
    {"domain": "smooth_ece_and_proper_scoring_rules", "query": "smooth expected calibration error Brier proper scoring rule"},
    {"domain": "bradley_terry_davidson_intransitive_ratings", "query": "Bradley-Terry Davidson paired comparison ranking ties"},
    {"domain": "dixon_coles_bivariate_poisson_sports", "query": "Dixon-Coles bivariate Poisson sports goals forecasting"},
    {"domain": "nfl_play_by_play_expected_points_win_prob", "query": "National Football League expected points win probability play-by-play"},
    {"domain": "nfl_fourth_down_coaching_decision_theory", "query": "football fourth down coaching decision risk aversion"},
    {"domain": "player_tracking_spatial_pitch_field_control", "query": "player tracking spatial pitch field control Voronoi football"},
    {"domain": "state_space_kalman_filter_dynamic_team_ratings", "query": "state-space Kalman filter dynamic team strength sports rating"},
    {"domain": "optimal_transport_sinkhorn_wasserstein_matching", "query": "Sinkhorn optimal transport Wasserstein barycenter"},
    {"domain": "copula_dependence_vine_sgp_correlation", "query": "vine copula tail dependence multivariate probability correlation"},
    {"domain": "survival_analysis_soft_tissue_injury_hazard", "query": "survival analysis athlete workload soft tissue injury hazard Cox"},
    {"domain": "ewma_bayesian_hierarchical_workload_allocation", "query": "Bayesian hierarchical shrinkage player performance sports workload"},
    {"domain": "kelly_criterion_cvar_risk_constrained_staking", "query": "Kelly criterion fractional CVaR portfolio growth risk"},
    {"domain": "prediction_markets_clv_market_microstructure", "query": "sports betting market efficiency closing line value arbitrage"},
    {"domain": "selective_classification_abstention_reject_option", "query": "selective classification abstention reject option calibration uncertainty"},
    {"domain": "frisch_waugh_lovell_double_ml_debiased_causal", "query": "double machine learning Frisch-Waugh-Lovell orthogonalized causal inference"},
    {"domain": "multi_agent_reinforcement_learning_nash_qre", "query": "quantal response equilibrium multi-agent game theory counterfactual regret"},
    {"domain": "monte_carlo_variance_reduction_rqmc_sobol", "query": "randomized quasi-Monte Carlo Sobol variance reduction simulation"},
    {"domain": "biomechanics_pose_kinematics_sprint_deceleration", "query": "biomechanics sprint acceleration pose estimation ground reaction force"},
    {"domain": "sequential_changepoint_detection_eprocess_martingale", "query": "Bayesian online changepoint detection e-value anytime valid martingale"},
    {"domain": "bayesian_model_averaging_log_pooling_ensembles", "query": "Bayesian model averaging logarithmic opinion pool density forecast combination"},
    {"domain": "point_process_hawkes_self_exciting_events", "query": "Hawkes process self-exciting temporal intensity estimation"},
    {"domain": "quantile_regression_forests_pinball_heteroskedastic", "query": "quantile regression forests conformalized pinball loss distributional"},
)

LANDMARK_CITATION_SEEDS: tuple[dict[str, str], ...] = (
    {"label": "Vovk & Petej Venn-Abers Predictors", "work_id": "W2232432533"},
    {"label": "Dixon & Coles Football Modelling", "work_id": "W2154994098"},
    {"label": "Cuturi Sinkhorn Distances", "work_id": "W2158131535"},
    {"label": "Burke NFL Fourth Down & Win Prob", "work_id": "W2151369651"},
    {"label": "Yurko nflWAR Play-by-Play", "work_id": "W2905386006"},
    {"label": "Romano Conformalized Quantile Regression", "work_id": "W2963903516"},
)


def _merge_work(
    registry: dict[str, dict[str, Any]],
    work: dict[str, Any],
    *,
    domain: str,
    channel: str,
) -> None:
    sid = str(work.get("short_id") or "").strip()
    if not sid or bool(work.get("is_retracted", False)):
        return
    if sid not in registry:
        entry = dict(work)
        entry["domains"] = [domain]
        entry["discovery_channels"] = [channel]
        registry[sid] = entry
    else:
        if domain not in registry[sid]["domains"]:
            registry[sid]["domains"].append(domain)
        if channel not in registry[sid]["discovery_channels"]:
            registry[sid]["discovery_channels"].append(channel)


def run_massive_openalex_harvest(
    *,
    domains: tuple[dict[str, str], ...] = MIND_CORPUS_24_DOMAINS,
    citation_seeds: tuple[dict[str, str], ...] = LANDMARK_CITATION_SEEDS,
    per_domain_top_cited: int = 75,
    per_domain_recent: int = 35,
    snowball_limit: int = 15,
    pause_sec: float = 0.06,
    dry_run: bool = False,
    write_outputs: bool = True,
    feed_out: Path = DEFAULT_FEED_OUT,
    corpus_out: Path = DEFAULT_CORPUS_OUT,
    report_out: Path = DEFAULT_REPORT_OUT,
) -> dict[str, Any]:
    """Execute full 24-domain + landmark citation-snowball OpenAlex harvest into brain feed + Living SLR."""
    load_gse_env(REPO_ROOT)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    registry: dict[str, dict[str, Any]] = {}
    domain_stats: list[dict[str, Any]] = []
    snowball_stats: list[dict[str, Any]] = []
    api_calls_executed = 0

    if not dry_run:
        for dom_cfg in domains:
            dom = dom_cfg["domain"]
            q = dom_cfg["query"]
            before = len(registry)

            foundational = search_openalex_works(
                q,
                sort="cited_by_count:desc",
                per_page=per_domain_top_cited,
                timeout=18.0,
            )
            api_calls_executed += 1
            for w in foundational.get("items") or []:
                _merge_work(registry, w, domain=dom, channel="top_cited")
            if pause_sec > 0:
                time.sleep(pause_sec)

            recent = search_openalex_works(
                q,
                filter_expr="publication_year:>2022",
                sort="relevance_score:desc",
                per_page=per_domain_recent,
                timeout=18.0,
            )
            api_calls_executed += 1
            for w in recent.get("items") or []:
                _merge_work(registry, w, domain=dom, channel="recent_2023_plus")
            if pause_sec > 0:
                time.sleep(pause_sec)

            domain_stats.append(
                {
                    "domain": dom,
                    "query": q,
                    "openalex_total_hits": int(foundational.get("total_count") or 0),
                    "foundational_fetched": len(foundational.get("items") or []),
                    "recent_fetched": len(recent.get("items") or []),
                    "net_new_unique": len(registry) - before,
                }
            )

        for seed in citation_seeds:
            wid = seed["work_id"]
            before = len(registry)
            citing_res = expand_openalex_citations(wid, direction="citing", limit=snowball_limit, timeout=15.0)
            api_calls_executed += 1
            for w in citing_res.get("items") or []:
                _merge_work(registry, w, domain="citation_snowball_citing", channel=f"cites:{wid}")
            related_res = expand_openalex_citations(wid, direction="related", limit=min(10, snowball_limit), timeout=15.0)
            api_calls_executed += 2
            for w in related_res.get("items") or []:
                _merge_work(registry, w, domain="citation_snowball_related", channel=f"related:{wid}")
            snowball_stats.append(
                {
                    "label": seed["label"],
                    "seed_work_id": wid,
                    "citing_added": len(citing_res.get("items") or []),
                    "related_added": len(related_res.get("items") or []),
                    "net_new_unique": len(registry) - before,
                }
            )
            if pause_sec > 0:
                time.sleep(pause_sec)

        nfl_landscape = analyze_openalex_works("National Football League probability prediction", timeout=15.0)
        cal_keywords = find_openalex_keywords("Venn-Abers conformal probability calibration", per_page=10, timeout=15.0)
        sports_authors = search_openalex_entities("authors", "sports analytics football probability", per_page=10, timeout=15.0)
        api_calls_executed += 7
    else:
        nfl_landscape = {"ok": True, "total_works": 0, "open_access_share": 0.0, "year_trend": [], "top_topics": []}
        cal_keywords = {"ok": True, "keywords": []}
        sports_authors = {"ok": True, "items": []}

    works_sorted = sorted(
        registry.values(),
        key=lambda r: (
            int(r.get("cited_by_count") or 0),
            int(r.get("publication_year") or 0),
            r.get("short_id") or "",
        ),
        reverse=True,
    )
    oa_count = sum(1 for w in works_sorted if w.get("is_oa"))
    abstract_count = sum(1 for w in works_sorted if w.get("abstract_excerpt"))
    recent_2023plus_count = sum(1 for w in works_sorted if int(w.get("publication_year") or 0) >= 2023)

    corpus_payload: dict[str, Any] = {
        "schema": "gse_openalex_living_slr_corpus_v2",
        "generated_at_utc": generated_at,
        "license_metadata": "CC0-1.0",
        "strict_retracted_excluded": True,
        "domains_count": len(domains),
        "citation_seeds_count": len(citation_seeds),
        "api_calls_executed": api_calls_executed,
        "unique_works_total": len(works_sorted),
        "open_access_works_count": oa_count,
        "with_reconstructed_abstract_count": abstract_count,
        "recent_2023_plus_count": recent_2023plus_count,
        "domain_breakdown": domain_stats,
        "citation_snowball_breakdown": snowball_stats,
        "nfl_landscape_analysis": nfl_landscape,
        "calibration_keywords": cal_keywords.get("keywords", []),
        "top_sports_analytics_authors": sports_authors.get("items", []),
        "works": works_sorted,
    }
    canon_bytes = json.dumps(corpus_payload, sort_keys=True, ensure_ascii=True).encode("ascii")
    corpus_payload["corpus_sha256"] = hashlib.sha256(canon_bytes).hexdigest()

    if write_outputs:
        feed_out.parent.mkdir(parents=True, exist_ok=True)
        feed_lines: list[str] = []
        for w in works_sorted:
            rec = {
                "schema": "gse.trainer_feed_openalex_work.v2",
                "ingested_at_utc": generated_at,
                "source": "openalex_living_slr_v2",
                **w,
            }
            rec["content_sha256"] = hashlib.sha256(
                json.dumps(rec, sort_keys=True, ensure_ascii=True).encode("ascii")
            ).hexdigest()
            feed_lines.append(json.dumps(rec, sort_keys=True, ensure_ascii=True))
        feed_out.write_text("\n".join(feed_lines) + ("\n" if feed_lines else ""), encoding="ascii")

        corpus_out.parent.mkdir(parents=True, exist_ok=True)
        corpus_out.write_text(json.dumps(corpus_payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

        try:
            feed_rel = feed_out.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            feed_rel = str(feed_out)
        lines_md = [
            "# OpenAlex Living Systematic Literature Review (SLR) & GSE Mind Corpus (2026-11-26)",
            "",
            f"- **Generated (UTC):** `{generated_at}`",
            "- **License:** `CC0-1.0` (OpenAlex metadata; pulled/retracted works strictly excluded via `is_retracted:false`)",
            f"- **Unique Works Ingested:** `{len(works_sorted)}` (previous Oct 2026 corpus: `299`)",
            f"- **Open Access Works:** `{oa_count}` | **Reconstructed Abstracts:** `{abstract_count}` | **2023-2026 Frontier Works:** `{recent_2023plus_count}`",
            f"- **Domains Swept:** `{len(domains)}` | **Citation Seeds Snowballed:** `{len(citation_seeds)}` | **API Calls:** `{api_calls_executed}`",
            f"- **Trainer-Ready Feed:** `{feed_rel}`",
            f"- **Corpus SHA-256:** `{corpus_payload['corpus_sha256']}`",
            "",
            "## Domain Harvest Breakdown (24 Domains)",
            "",
            "| Domain | OpenAlex Total Hits | Top-Cited Fetched | 2023+ Fetched | Net New Unique |",
            "|---|---:|---:|---:|---:|",
        ]
        for ds in domain_stats:
            lines_md.append(
                f"| `{ds['domain']}` | {ds['openalex_total_hits']:,} | {ds['foundational_fetched']} | {ds['recent_fetched']} | {ds['net_new_unique']} |"
            )
        lines_md.extend(
            [
                "",
                "## Landmark Citation Snowballing",
                "",
                "| Seed Paper | Seed ID | Citing Added | Related Added | Net New Unique |",
                "|---|---|---:|---:|---:|",
            ]
        )
        for ss in snowball_stats:
            lines_md.append(
                f"| {ss['label']} | `{ss['seed_work_id']}` | {ss['citing_added']} | {ss['related_added']} | {ss['net_new_unique']} |"
            )
        lines_md.extend(
            [
                "",
                "## Top 20 Foundational Works by Citation Impact",
                "",
                "| ID | Year | Citations | OA | Domains | Title |",
                "|---|---:|---:|---|---|---|",
            ]
        )
        for w in works_sorted[:20]:
            doms = ", ".join(w.get("domains") or [])
            lines_md.append(
                f"| `{w['short_id']}` | {w.get('publication_year')} | {w['cited_by_count']:,} | {w['is_oa']} | `{doms}` | {w['title']} |"
            )
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text("\n".join(lines_md) + "\n", encoding="ascii")

    return {
        "ok": True,
        "generated_at_utc": generated_at,
        "unique_works_total": len(works_sorted),
        "open_access_works_count": oa_count,
        "with_reconstructed_abstract_count": abstract_count,
        "recent_2023_plus_count": recent_2023plus_count,
        "api_calls_executed": api_calls_executed,
        "corpus_sha256": corpus_payload["corpus_sha256"],
        "feed_out": str(feed_out),
        "corpus_out": str(corpus_out),
        "report_out": str(report_out),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Harvest 24-Domain OpenAlex Mind & Living-SLR Corpus")
    parser.add_argument("--top-cited", type=int, default=75, help="Top-cited works per domain")
    parser.add_argument("--recent", type=int, default=35, help="Recent 2023+ works per domain")
    parser.add_argument("--snowball", type=int, default=15, help="Citing works per landmark seed")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    summary = run_massive_openalex_harvest(
        per_domain_top_cited=max(5, int(args.top_cited)),
        per_domain_recent=max(5, int(args.recent)),
        snowball_limit=max(5, int(args.snowball)),
        dry_run=bool(args.dry_run),
        write_outputs=True,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
