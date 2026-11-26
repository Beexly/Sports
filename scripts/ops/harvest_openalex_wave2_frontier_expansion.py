#!/usr/bin/env python3
"""
GSE OpenAlex Wave 2 Frontier Expansion Harvester (36 Brand-New Domains + 10 Seeds + Entity Graph).

Builds on Wave 1 (2,160 works across 24 domains) by sweeping 36 brand-new
mathematical, econometric, market-microstructure, biomechanics, causal, and
sports-analytics frontier domains + 10 landmark citation seeds + top OpenAlex
sources/institutions/topics.

MIND-FIRST & DIRECT-TO-MIND/ENGINE compliance:
  - Emits ONLY net-new deduplicated works (vs Wave 1) to trainer-ready JSONL:
    `brain/feeds/2026-11-26/openalex_wave2_36domain_frontier_mind_2026_11_26.jsonl`
    (NEVER touches `brain/mind.jsonl`).
  - Emits compact structured master index into:
    `docs/arxiv-program/research/2026-11-26/OPENALEX_WAVE2_FRONTIER_EXPANSION_2026_11_26.json`
  - Emits concise Living-SLR Wave 2 report into:
    `docs/arxiv-program/research/2026-11-26/OPENALEX_WAVE2_FRONTIER_REPORT_2026_11_26.md`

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
    expand_openalex_citations,
    search_openalex_entities,
    search_openalex_works,
)

WAVE1_CORPUS_PATH = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "OPENALEX_LIVING_SLR_CORPUS_2026_11_26.json"
)
DEFAULT_WAVE2_FEED_OUT = (
    REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "openalex_wave2_36domain_frontier_mind_2026_11_26.jsonl"
)
DEFAULT_WAVE2_CORPUS_OUT = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "OPENALEX_WAVE2_FRONTIER_EXPANSION_2026_11_26.json"
)
DEFAULT_WAVE2_REPORT_OUT = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "OPENALEX_WAVE2_FRONTIER_REPORT_2026_11_26.md"
)

WAVE2_36_FRONTIER_DOMAINS: tuple[dict[str, str], ...] = (
    {"domain": "martingale_optimal_transport_and_dro", "query": "Wasserstein distributionally robust optimization"},
    {"domain": "bayesian_nonparametrics_dirichlet_gp", "query": "Dirichlet process Gaussian process"},
    {"domain": "stochastic_differential_equations_jump_diffusion", "query": "jump diffusion Ornstein Uhlenbeck"},
    {"domain": "information_geometry_fisher_rao_bregman", "query": "Fisher Rao Bregman divergence information geometry"},
    {"domain": "spectral_graph_hodgerank_effective_resistance", "query": "HodgeRank statistical ranking graph"},
    {"domain": "random_matrix_theory_marchenko_pastur_shrinkage", "query": "Marchenko Pastur covariance shrinkage"},
    {"domain": "extreme_value_theory_peaks_over_threshold_tail", "query": "generalized Pareto extreme value tail index"},
    {"domain": "causal_discovery_do_calculus_synthetic_control", "query": "synthetic control structural causal model"},
    {"domain": "empirical_bayes_tweedie_james_stein_deconvolution", "query": "Tweedie formula empirical Bayes deconvolution"},
    {"domain": "online_convex_optimization_hedge_blackwell", "query": "Blackwell approachability online regret minimization"},
    {"domain": "topological_data_analysis_persistent_homology", "query": "persistent homology topological data analysis"},
    {"domain": "functional_data_analysis_curve_registration", "query": "functional data analysis curve registration"},
    {"domain": "order_book_kyle_lambda_adverse_selection", "query": "Kyle lambda price impact adverse selection"},
    {"domain": "shin_insider_trading_favorite_longshot_devig", "query": "favorite longshot bias betting odds Shin"},
    {"domain": "parlay_exotic_correlation_frechet_hoeffding", "query": "Frechet Hoeffding bounds copula dependence"},
    {"domain": "black_litterman_hierarchical_risk_parity", "query": "Black Litterman hierarchical risk parity"},
    {"domain": "beta_dirichlet_spline_probability_calibration", "query": "Dirichlet calibration temperature scaling probability"},
    {"domain": "tree_search_mcts_process_reward_verifiers", "query": "Monte Carlo tree search process reward model"},
    {"domain": "bayesian_experimental_design_value_of_information", "query": "Bayesian experimental design expected information gain"},
    {"domain": "credal_sets_imprecise_probability_evidential", "query": "credal sets imprecise probability uncertainty"},
    {"domain": "covariate_label_shift_saerens_mmd_drift", "query": "label shift maximum mean discrepancy"},
    {"domain": "spatiotemporal_gnn_multi_agent_trajectory", "query": "spatiotemporal graph neural network trajectory"},
    {"domain": "symbolic_regression_sindy_equation_discovery", "query": "sparse identification nonlinear dynamics SINDy"},
    {"domain": "american_football_route_coverage_pass_rush", "query": "American football pass rush route coverage"},
    {"domain": "football_play_calling_minimax_mixed_strategy", "query": "American football play calling mixed strategy"},
    {"domain": "sports_fatigue_circadian_jet_lag_altitude", "query": "circadian jet lag athlete performance"},
    {"domain": "projectile_aerodynamics_wind_magnus_football", "query": "football aerodynamics Magnus trajectory wind"},
    {"domain": "referee_officiating_home_crowd_bias_sports", "query": "referee bias home advantage crowd noise"},
    {"domain": "sports_psychology_hot_hand_choking_pressure", "query": "hot hand choking pressure sports"},
    {"domain": "athlete_hrv_sleep_neuromuscular_recovery", "query": "heart rate variability athlete recovery workload"},
    {"domain": "3d_human_pose_biomechanics_inverse_dynamics", "query": "3D human pose biomechanics inverse dynamics"},
    {"domain": "cross_sport_expected_goals_epv_rapm_statcast", "query": "expected goals possession value sports analytics"},
    {"domain": "sports_injury_return_to_play_acl_hamstring", "query": "hamstring ACL return to play athlete"},
    {"domain": "daily_fantasy_sports_gpp_lineup_optimization", "query": "daily fantasy sports lineup optimization"},
    {"domain": "news_nlp_event_study_betting_market_reaction", "query": "betting market efficiency sports odds reaction"},
    {"domain": "markov_chain_sports_drive_simulation_clock", "query": "Markov chain football drive simulation"},
)

WAVE2_10_LANDMARK_SEED_QUERIES: tuple[dict[str, str], ...] = (
    {"label": "Jiang et al. HodgeRank Pairwise Ranking", "fallback_id": "W2146241755", "query": "Statistical ranking and combinatorial Hodge theory"},
    {"label": "Black & Litterman Global Portfolio Optimization", "fallback_id": "W2028839784", "query": "Global Portfolio Optimization Black Litterman"},
    {"label": "Shin Insider Trading Odds Bias", "fallback_id": "W2154994098", "query": "Measuring the Incidence of Insider Trading in a Market for State-Contingent Claims"},
    {"label": "Kyle Continuous Auctions Insider Trading", "fallback_id": "W2162727932", "query": "Continuous Auctions and Insider Trading Kyle"},
    {"label": "Efron Tweedie Formula Selection Bias", "fallback_id": "W2142623206", "query": "Tweedie Formula Selection Bias Larger Estimates"},
    {"label": "Gneiting & Raftery Strictly Proper Scoring Rules", "fallback_id": "W2130903752", "query": "Strictly Proper Scoring Rules Prediction Estimation Gneiting Raftery"},
    {"label": "Angelopoulos & Bates Conformal Prediction Gentle Intro", "fallback_id": "W4361012985", "query": "Conformal Prediction A Gentle Introduction Angelopoulos"},
    {"label": "Aas et al. Pair-Copula Constructions", "fallback_id": "W1992105816", "query": "Pair-copula constructions of multiple dependence Aas"},
    {"label": "Lakshminarayanan Simple Scalable Uncertainty Ensembles", "fallback_id": "W2560321925", "query": "Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles"},
    {"label": "Pearl Causal Diagrams Empirical Research", "fallback_id": "W2118345979", "query": "Causal diagrams for empirical research Pearl"},
)


def load_existing_short_ids(corpus_path: Path = WAVE1_CORPUS_PATH) -> set[str]:
    if not corpus_path.is_file():
        return set()
    try:
        data = json.loads(corpus_path.read_text(encoding="ascii"))
        return {
            str(w.get("short_id") or "").strip()
            for w in (data.get("works") or [])
            if isinstance(w, dict) and str(w.get("short_id") or "").strip()
        }
    except Exception:
        return set()


def _merge_net_new(
    registry: dict[str, dict[str, Any]],
    existing_ids: set[str],
    work: dict[str, Any],
    *,
    domain: str,
    channel: str,
) -> None:
    sid = str(work.get("short_id") or "").strip()
    if not sid or sid in existing_ids or bool(work.get("is_retracted", False)):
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


def run_wave2_openalex_expansion(
    *,
    domains: tuple[dict[str, str], ...] = WAVE2_36_FRONTIER_DOMAINS,
    seed_specs: tuple[dict[str, str], ...] = WAVE2_10_LANDMARK_SEED_QUERIES,
    per_domain_top_cited: int = 75,
    per_domain_recent: int = 35,
    snowball_limit: int = 12,
    pause_sec: float = 0.05,
    dry_run: bool = False,
    write_outputs: bool = True,
    wave1_corpus_path: Path = WAVE1_CORPUS_PATH,
    feed_out: Path = DEFAULT_WAVE2_FEED_OUT,
    corpus_out: Path = DEFAULT_WAVE2_CORPUS_OUT,
    report_out: Path = DEFAULT_WAVE2_REPORT_OUT,
) -> dict[str, Any]:
    """Sweep 36 new domains + 10 landmark seeds + entity graph and emit net-new Wave 2 artifacts."""
    load_gse_env(REPO_ROOT)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    existing_ids = load_existing_short_ids(wave1_corpus_path)
    registry: dict[str, dict[str, Any]] = {}
    domain_stats: list[dict[str, Any]] = []
    snowball_stats: list[dict[str, Any]] = []
    entity_graph: dict[str, Any] = {"sources": [], "institutions": [], "topics": []}
    api_calls = 0

    if not dry_run:
        for dom_cfg in domains:
            dom = dom_cfg["domain"]
            q = dom_cfg["query"]
            before = len(registry)

            foundational = search_openalex_works(
                q, sort="cited_by_count:desc", per_page=per_domain_top_cited, timeout=18.0
            )
            api_calls += 1
            for w in foundational.get("items") or []:
                _merge_net_new(registry, existing_ids, w, domain=dom, channel="top_cited")
            if pause_sec > 0:
                time.sleep(pause_sec)

            recent = search_openalex_works(
                q,
                filter_expr="publication_year:>2022",
                sort="relevance_score:desc",
                per_page=per_domain_recent,
                timeout=18.0,
            )
            api_calls += 1
            for w in recent.get("items") or []:
                _merge_net_new(registry, existing_ids, w, domain=dom, channel="recent_2023_plus")
            if pause_sec > 0:
                time.sleep(pause_sec)

            domain_stats.append(
                {
                    "domain": dom,
                    "query": q,
                    "openalex_total_hits": int(foundational.get("total_count") or 0),
                    "foundational_fetched": len(foundational.get("items") or []),
                    "recent_fetched": len(recent.get("items") or []),
                    "net_new_vs_wave1": len(registry) - before,
                }
            )

        for seed in seed_specs:
            before = len(registry)
            lookup = search_openalex_works(seed["query"], sort="cited_by_count:desc", per_page=1, timeout=12.0)
            api_calls += 1
            resolved_id = (
                (lookup.get("items") or [{}])[0].get("short_id")
                if lookup.get("items")
                else ""
            ) or seed["fallback_id"]
            if lookup.get("items"):
                _merge_net_new(
                    registry, existing_ids, lookup["items"][0], domain="wave2_landmark_seed", channel=f"seed:{resolved_id}"
                )

            citing_res = expand_openalex_citations(resolved_id, direction="citing", limit=snowball_limit, timeout=15.0)
            api_calls += 1
            for w in citing_res.get("items") or []:
                _merge_net_new(
                    registry, existing_ids, w, domain="wave2_snowball_citing", channel=f"cites:{resolved_id}"
                )

            related_res = expand_openalex_citations(
                resolved_id, direction="related", limit=min(10, snowball_limit), timeout=15.0
            )
            api_calls += 2
            for w in related_res.get("items") or []:
                _merge_net_new(
                    registry, existing_ids, w, domain="wave2_snowball_related", channel=f"related:{resolved_id}"
                )

            snowball_stats.append(
                {
                    "label": seed["label"],
                    "resolved_work_id": resolved_id,
                    "citing_added": len(citing_res.get("items") or []),
                    "related_added": len(related_res.get("items") or []),
                    "net_new_vs_wave1": len(registry) - before,
                }
            )
            if pause_sec > 0:
                time.sleep(pause_sec)

        entity_graph["sources"] = search_openalex_entities("sources", "sports analytics statistics", per_page=10).get("items", [])
        entity_graph["institutions"] = search_openalex_entities("institutions", "Carnegie Mellon statistics sports", per_page=10).get("items", [])
        entity_graph["topics"] = search_openalex_entities("topics", "probability calibration forecasting", per_page=10).get("items", [])
        api_calls += 3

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
    abs_count = sum(1 for w in works_sorted if w.get("abstract_excerpt"))
    recent_count = sum(1 for w in works_sorted if int(w.get("publication_year") or 0) >= 2023)
    combined_total = len(existing_ids) + len(works_sorted)

    corpus_payload: dict[str, Any] = {
        "schema": "gse_openalex_wave2_frontier_expansion_v1",
        "generated_at_utc": generated_at,
        "license_metadata": "CC0-1.0",
        "strict_retracted_excluded": True,
        "wave1_existing_count": len(existing_ids),
        "wave2_net_new_unique_count": len(works_sorted),
        "combined_60_domain_unique_total": combined_total,
        "wave2_open_access_count": oa_count,
        "wave2_with_abstract_count": abs_count,
        "wave2_recent_2023_plus_count": recent_count,
        "domains_swept_count": len(domains),
        "citation_seeds_count": len(seed_specs),
        "api_calls_executed": api_calls,
        "domain_breakdown": domain_stats,
        "citation_snowball_breakdown": snowball_stats,
        "entity_graph": entity_graph,
        "works": works_sorted,
    }
    canon_bytes = json.dumps(corpus_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    corpus_payload["corpus_sha256"] = hashlib.sha256(canon_bytes).hexdigest()

    if write_outputs:
        feed_out.parent.mkdir(parents=True, exist_ok=True)
        feed_lines: list[str] = []
        for w in works_sorted:
            rec = {
                "schema": "gse.trainer_feed_openalex_work.v2",
                "wave": "wave2_36_frontier",
                "ingested_at_utc": generated_at,
                "source": "openalex_wave2_frontier",
                **w,
            }
            rec["content_sha256"] = hashlib.sha256(
                json.dumps(rec, sort_keys=True, ensure_ascii=True).encode("ascii")
            ).hexdigest()
            feed_lines.append(json.dumps(rec, sort_keys=True, ensure_ascii=True))
        feed_out.write_text("\n".join(feed_lines) + ("\n" if feed_lines else ""), encoding="ascii")

        corpus_out.parent.mkdir(parents=True, exist_ok=True)
        corpus_out.write_text(json.dumps(corpus_payload, separators=(",", ":"), ensure_ascii=True) + "\n", encoding="ascii")

        try:
            feed_rel = feed_out.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            feed_rel = str(feed_out)
        md_lines = [
            "# OpenAlex Wave 2 Frontier Expansion Report (36 New Domains, Combined 60 Domains)",
            "",
            f"- **Generated (UTC):** `{generated_at}`",
            f"- **Wave 1 Existing Corpus:** `{len(existing_ids)}` unique works (24 domains)",
            f"- **Wave 2 Net-New Unique Works:** `{len(works_sorted)}` (`{oa_count}` OA, `{abs_count}` abstracts, `{recent_count}` 2023-2026)",
            f"- **Combined OpenAlex Mind Corpus Total:** **`{combined_total}`** unique deduplicated works across 60 domains",
            f"- **API Calls Executed:** `{api_calls}` | **Corpus SHA-256:** `{corpus_payload['corpus_sha256']}`",
            f"- **Trainer-Ready Feed:** `{feed_rel}`",
            "",
            "## 36 Wave-2 Frontier Domains",
            "",
            "| Domain | OpenAlex Total Hits | Foundational | 2023+ Recent | Net-New vs Wave 1 |",
            "|---|---:|---:|---:|---:|",
        ]
        for ds in domain_stats:
            md_lines.append(
                f"| `{ds['domain']}` | {ds['openalex_total_hits']:,} | {ds['foundational_fetched']} | {ds['recent_fetched']} | {ds['net_new_vs_wave1']} |"
            )
        md_lines.extend(
            [
                "",
                "## 10 Landmark Citation Seeds",
                "",
                "| Seed | Resolved ID | Citing | Related | Net-New |",
                "|---|---|---:|---:|---:|",
            ]
        )
        for ss in snowball_stats:
            md_lines.append(
                f"| {ss['label']} | `{ss['resolved_work_id']}` | {ss['citing_added']} | {ss['related_added']} | {ss['net_new_vs_wave1']} |"
            )
        md_lines.extend(
            [
                "",
                "## Top 15 Wave-2 Discoveries by Citations",
                "",
                "| ID | Year | Citations | Domains | Title |",
                "|---|---:|---:|---|---|",
            ]
        )
        for w in works_sorted[:15]:
            md_lines.append(
                f"| `{w['short_id']}` | {w.get('publication_year')} | {w['cited_by_count']:,} | `{', '.join(w.get('domains') or [])}` | {w['title']} |"
            )
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text("\n".join(md_lines) + "\n", encoding="ascii")

    return {
        "ok": True,
        "generated_at_utc": generated_at,
        "wave1_existing_count": len(existing_ids),
        "wave2_net_new_unique_count": len(works_sorted),
        "combined_60_domain_unique_total": combined_total,
        "wave2_open_access_count": oa_count,
        "wave2_with_abstract_count": abs_count,
        "wave2_recent_2023_plus_count": recent_count,
        "api_calls_executed": api_calls,
        "corpus_sha256": corpus_payload["corpus_sha256"],
        "feed_out": str(feed_out),
        "corpus_out": str(corpus_out),
        "report_out": str(report_out),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Execute OpenAlex Wave 2 36-Domain Frontier Expansion")
    parser.add_argument("--top-cited", type=int, default=75)
    parser.add_argument("--recent", type=int, default=35)
    parser.add_argument("--snowball", type=int, default=12)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    summary = run_wave2_openalex_expansion(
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
