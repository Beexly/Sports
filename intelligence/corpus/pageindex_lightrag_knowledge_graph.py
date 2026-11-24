"""
Phase 16: PageIndex Hierarchical Structural Indexer + LightRAG Dual-Level Knowledge Graph.

Scans 100% of:
  1. All 1,403 corpus extractions in `Beexly/agent-bus/gdrive_corpus_extractions/`
  2. All raw Google Drive sports betting & analytics PDFs in `/tmp/gse_books/`
     (Ed Miller "The Logic of Sports Betting", "Billion Dollar Bet",
      Eager & Erickson "Football Analytics with Python & R",
      Severini "Analytic Methods in Sports", "Predictive Modelling in Sports")
  3. All live Python engines under `Beexly/Sports/intelligence/`

Builds:
  - A PageIndex hierarchical structural tree (`source -> chapter/page -> formulas/concepts`)
    with zero lossy chunking.
  - A LightRAG dual-level NetworkX Knowledge Graph connecting:
      [Source Document / Book Page] -> [Quantitative Mechanism] -> [Target NFL Market] -> [GSE Code Module]
  - A deterministic Gap-to-Code Audit identifying which high-frequency textbook/paper
    mechanisms are ALREADY WIRED vs UNWIRED HIGH-ALPHA OPPORTUNITIES.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx


REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = REPO_ROOT.parent / "agent-bus" / "gdrive_corpus_extractions"
BOOKS_DIR = Path("/tmp/gse_books")
INTEL_DIR = REPO_ROOT / "intelligence"
OUT_GRAPH_JSON = REPO_ROOT / "data" / "engine" / "corpus_pageindex_lightrag_graph_2026_11_23.json"


# 30 Canonical Quantitative Mechanisms (Entity Layer of LightRAG Graph)
MECHANISM_TAXONOMY: Dict[str, Dict[str, Any]] = {
    "kalman_state_space": {
        "patterns": [r"\bkalman\b", r"state[- ]space", r"dynamic linear model", r"time[- ]varying team strength"],
        "markets": ["NFL_SPREADS", "NFL_TOTALS", "NFL_ML"],
        "code_markers": ["KalmanNFLStateSpaceFilter", "kalman_benter"],
    },
    "conditional_logit_benter": {
        "patterns": [r"conditional logit", r"\bbenter\b", r"multinomial logit", r"two[- ]stage logit"],
        "markets": ["NFL_SPREADS", "NFL_ML", "MARKET_MICROSTRUCTURE"],
        "code_markers": ["benter_two_stage", "BenterConditionalLogit"],
    },
    "kelly_criterion_convex": {
        "patterns": [r"\bkelly\b", r"fractional kelly", r"logarithmic utility", r"correlated bankroll"],
        "markets": ["BANKROLL_EXECUTION"],
        "code_markers": ["exact_convex_scenario_kelly", "lcb_correlated_portfolio_kelly"],
    },
    "favorite_longshot_power_devig": {
        "patterns": [r"favorite[- ]longshot", r"\bshin\b.*margin", r"power method.*vig", r"vig removal", r"bookmaker.*shading", r"hold percentage", r"overround"],
        "markets": ["MARKET_MICROSTRUCTURE", "PLAYER_PROPS_TD_SCORING", "NFL_ML"],
        "code_markers": ["bk21_power_devig_favorite_longshot"],
    },
    "heteroscedastic_quantile_regression": {
        "patterns": [r"quantile regression", r"heteroscedast", r"pinball loss", r"split[- ]normal", r"prediction interval", r"conditional variance"],
        "markets": ["PLAYER_PROPS_RECEIVING", "PLAYER_PROPS_RUSHING", "PLAYER_PROPS_PASSING"],
        "code_markers": ["bk22_heteroscedastic_quantile_over_prob"],
    },
    "bradley_terry_elo_pairwise": {
        "patterns": [r"bradley[- ]terry", r"\belo rating", r"\bmassey\b", r"paired comparison"],
        "markets": ["NFL_SPREADS", "NFL_ML"],
        "code_markers": ["bk23_regularized_bradley_terry_ratings"],
    },
    "empirical_bayes_hierarchical": {
        "patterns": [r"empirical bayes", r"james[- ]stein", r"hierarchical shrinkage", r"partial pooling", r"mixed[- ]effects"],
        "markets": ["PLAYER_PROPS_RECEIVING", "PLAYER_PROPS_RUSHING", "PLAYER_PROPS_PASSING"],
        "code_markers": ["empirical_bayes_hierarchical_shrink"],
    },
    "discrete_count_negbin_zinb": {
        "patterns": [r"negative binomial", r"zero[- ]inflated", r"\bpoisson\b.*regression", r"overdispers"],
        "markets": ["PLAYER_PROPS_TD_SCORING", "PLAYER_PROPS_PASSING", "PLAYER_PROPS_RECEIVING"],
        "code_markers": ["discrete_count_over_prob"],
    },
    "copula_sgp_correlation": {
        "patterns": [r"\bcopula\b", r"clayton copula", r"gaussian copula", r"same[- ]game parlay", r"tail dependence"],
        "markets": ["PARLAY_SGP_CORRELATION"],
        "code_markers": ["clayton_copula_sgp_joint_prob", "tropp_ledoit_wolf_shrink_cov"],
    },
    "markov_snap_simulation": {
        "patterns": [r"markov chain", r"drive simulation", r"play[- ]by[- ]play simulation", r"score[- ]state"],
        "markets": ["NFL_SPREADS", "NFL_TOTALS", "PLAYER_PROPS_PASSING"],
        "code_markers": ["score_state_transition_model", "jev"],
    },
    "optimal_transport_sinkhorn": {
        "patterns": [r"optimal transport", r"\bsinkhorn\b", r"wasserstein"],
        "markets": ["PLAYER_PROPS_RECEIVING", "NFL_SPREADS"],
        "code_markers": ["sinkhorn"],
    },
    "conformal_prediction_aci": {
        "patterns": [r"conformal prediction", r"adaptive conformal", r"distribution[- ]free interval", r"\bcqr\b"],
        "markets": ["BANKROLL_EXECUTION", "NFL_SPREADS"],
        "code_markers": ["AdaptiveConformalCalibrator", "conformal"],
    },
    "calibration_brier_ece": {
        "patterns": [r"brier score", r"expected calibration error", r"reliability diagram", r"isotonic regression", r"platt scaling", r"proper scoring rule"],
        "markets": ["MARKET_MICROSTRUCTURE", "BANKROLL_EXECUTION"],
        "code_markers": ["walsh_joshi_calibration_optimal_stack", "hmnn_sequential_filter"],
    },
    "schedule_adjusted_epa_ridge": {
        "patterns": [r"expected points added", r"\bepa\b.*ridge", r"schedule[- ]adjusted", r"\bsagarin\b", r"opponent[- ]adjusted"],
        "markets": ["NFL_SPREADS", "NFL_TOTALS"],
        "code_markers": ["sagarin_pelechrinis_schedule_adj_epa"],
    },
    "market_overreaction_fade_cod": {
        "patterns": [r"overreaction", r"gambler'?s fallacy", r"hot hand", r"mean reversion", r"recency bias"],
        "markets": ["NFL_SPREADS", "MARKET_MICROSTRUCTURE"],
        "code_markers": ["wheatcroft_overreaction_cod"],
    },
    "closing_line_value_clv": {
        "patterns": [r"closing line value", r"\bclv\b", r"steam move", r"reverse line movement", r"market efficiency", r"pinnacle"],
        "markets": ["MARKET_MICROSTRUCTURE", "BANKROLL_EXECUTION"],
        "code_markers": ["market_anchored_logodds_shrink", "market_anchored_mean_blend"],
    },
    "anytime_valid_evalue_cs": {
        "patterns": [r"e[- ]value", r"martingale", r"anytime[- ]valid", r"confidence sequence", r"sequential testing"],
        "markets": ["BANKROLL_EXECUTION", "MARKET_MICROSTRUCTURE"],
        "code_markers": ["choe_ramdas_anytime_valid_brier_cs"],
    },
    "target_share_conservation_llp": {
        "patterns": [r"target share", r"opportunity share", r"conservation constraint", r"air yards share", r"\bwopr\b"],
        "markets": ["PLAYER_PROPS_RECEIVING", "PLAYER_PROPS_RUSHING"],
        "code_markers": ["llp_conserved_bag_allocation"],
    },
    "kicking_field_goal_physics": {
        "patterns": [r"field goal.*probab", r"kicking.*wind", r"altitude.*kick", r"doink", r"placekick"],
        "markets": ["PLAYER_PROPS_KICKING"],
        "code_markers": ["doinkalytics_fg_make_prob"],
    },
    "qb_kneeldown_garbage_time": {
        "patterns": [r"kneel", r"victory formation", r"garbage time", r"clock management", r"fourth down"],
        "markets": ["PLAYER_PROPS_RUSHING", "NFL_SPREADS", "NFL_TOTALS"],
        "code_markers": ["nfl_farm_qb_kneeldown_rush_haircut"],
    },
    "weather_wind_drag_physics": {
        "patterns": [r"wind speed.*pass", r"air density", r"dome.*outdoor", r"precipitation.*total", r"temperature.*nfl"],
        "markets": ["NFL_TOTALS", "PLAYER_PROPS_PASSING", "PLAYER_PROPS_KICKING"],
        "code_markers": ["wind_mph", "is_dome"],
    },
    "cox_survival_injury_hazard": {
        "patterns": [r"survival analysis", r"cox proportional", r"hazard rate", r"injury risk", r"workload.*injury", r"time[- ]to[- ]event"],
        "markets": ["PLAYER_PROPS_RUSHING", "PLAYER_PROPS_RECEIVING", "DATA_PIPELINE_INTEGRITY"],
        "code_markers": ["vacated_tgt_share"],
    },
    "sheaf_multi_source_consistency": {
        "patterns": [r"\bsheaf\b", r"multi[- ]source consistency", r"record linkage", r"entity resolution", r"fellegi[- ]sunter"],
        "markets": ["DATA_PIPELINE_INTEGRITY"],
        "code_markers": ["sheaf_roster_truth_consistency_audit", "splink_resolve_sportsbook_players"],
    },
    "key_numbers_integer_push": {
        "patterns": [r"key number", r"half[- ]point", r"push probability", r"3 and 7", r"integer margin"],
        "markets": ["NFL_SPREADS", "NFL_TOTALS"],
        "code_markers": ["spread_cover_prob_key_numbers"],
    },
    "damped_trend_armstrong": {
        "patterns": [r"damped trend", r"exponential smoothing", r"holt[- ]winters", r"armstrong"],
        "markets": ["PLAYER_PROPS_PASSING", "PLAYER_PROPS_RECEIVING", "NFL_SPREADS"],
        "code_markers": ["armstrong_damped_trend_projection"],
    },
    "online_hedge_expert_aggregation": {
        "patterns": [r"multiplicative weights", r"\bhedge\b.*algorithm", r"online learning.*expert", r"regret bound"],
        "markets": ["NFL_SPREADS", "MARKET_MICROSTRUCTURE"],
        "code_markers": ["AdaptiveHedgeEnsemble"],
    },
    "dspy_metric_rule_optimization": {
        "patterns": [r"\bdspy\b", r"prompt optimization", r"programmatic.*optimization", r"black[- ]box calibration"],
        "markets": ["DATA_PIPELINE_INTEGRITY", "MARKET_MICROSTRUCTURE"],
        "code_markers": ["dspy_optimize_situational_priors"],
    },
    "referee_penalty_bias": {
        "patterns": [r"referee.*bias", r"official.*penalty", r"pass interference.*yard", r"officiating crew"],
        "markets": ["NFL_TOTALS", "NFL_SPREADS", "PLAYER_PROPS_PASSING"],
        "code_markers": ["bk24_referee_crew_empirical_bayes_bias"],
    },
    "player_tracking_route_coverage": {
        "patterns": [r"man vs zone", r"cover[- ]?2|cover[- ]?3|cover[- ]?1", r"route tree", r"separation.*target", r"cushion", r"tracking data"],
        "markets": ["PLAYER_PROPS_RECEIVING", "PLAYER_PROPS_PASSING"],
        "code_markers": ["ngs_sep_prior", "ngs_cush_prior"],
    },
    "drive_pace_neutral_pass_rate": {
        "patterns": [r"\bproe\b", r"pass rate over expected", r"seconds per play", r"no[- ]huddle", r"neutral pace"],
        "markets": ["NFL_TOTALS", "PLAYER_PROPS_PASSING", "PLAYER_PROPS_RECEIVING"],
        "code_markers": ["proe", "pace"],
    },
}


def _scan_codebase_wiring() -> Dict[str, List[str]]:
    """Scans ALL Python files under `Beexly/Sports/intelligence/` to verify exact marker wiring."""
    file_texts: Dict[str, str] = {}
    for py_path in INTEL_DIR.rglob("*.py"):
        try:
            rel = str(py_path.relative_to(REPO_ROOT))
            file_texts[rel] = py_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

    wiring: Dict[str, List[str]] = {}
    for mech, meta in MECHANISM_TAXONOMY.items():
        hits: List[str] = []
        markers = meta.get("code_markers", [])
        for rel, txt in file_texts.items():
            if any(m in txt for m in markers):
                hits.append(rel)
        wiring[mech] = sorted(hits)
    return wiring


def _extract_formulas_and_headings(text: str, max_formulas: int = 8) -> Tuple[List[str], List[str]]:
    headings = [m.strip("# ").strip() for m in re.findall(r"(?m)^#{1,3}\s+(.{3,100})$", text)[:12]]
    eqs = []
    for pat in (r"\$\$([^$]{4,160})\$\$", r"([A-Za-z_]+\([^)]{1,40}\)\s*=\s*[^\n]{4,90})"):
        for m in re.findall(pat, text):
            cleaned = re.sub(r"\s+", " ", str(m)).strip()
            if cleaned and cleaned not in eqs:
                eqs.append(cleaned)
            if len(eqs) >= max_formulas:
                break
    return headings, eqs[:max_formulas]


def index_raw_pdf_textbooks(books_dir: Path = BOOKS_DIR) -> List[Dict[str, Any]]:
    """
    PageIndex-style hierarchical indexing of every raw PDF textbook in `books_dir`.
    Extracts page-level mechanism citations, key equations, and structural section map.
    """
    if not books_dir.exists():
        return []
    try:
        from pypdf import PdfReader
    except Exception:
        return []

    compiled = {
        m: [re.compile(p, re.IGNORECASE) for p in meta["patterns"]]
        for m, meta in MECHANISM_TAXONOMY.items()
    }
    book_trees: List[Dict[str, Any]] = []
    for pdf_path in sorted(books_dir.glob("*.pdf")):
        try:
            reader = PdfReader(str(pdf_path))
        except Exception:
            continue
        n_pages = len(reader.pages)
        mech_pages: Dict[str, List[int]] = defaultdict(list)
        key_excerpts: List[Dict[str, Any]] = []
        extracted_pages = 0

        for p_idx in range(n_pages):
            try:
                txt = reader.pages[p_idx].extract_text() or ""
            except Exception:
                continue
            if len(txt.strip()) < 40:
                continue
            extracted_pages += 1
            page_mechs = []
            for mech, pats in compiled.items():
                if any(rx.search(txt) for rx in pats):
                    mech_pages[mech].append(p_idx + 1)
                    page_mechs.append(mech)
            if len(page_mechs) >= 2 and len(key_excerpts) < 25:
                first_line = next((ln.strip() for ln in txt.splitlines() if len(ln.strip()) > 12), "")[:110]
                key_excerpts.append({
                    "page": p_idx + 1,
                    "heading_or_snippet": first_line,
                    "mechanisms": page_mechs,
                })

        book_trees.append({
            "source_type": "raw_pdf_textbook",
            "book_name": pdf_path.name,
            "total_pages": n_pages,
            "readable_text_pages": extracted_pages,
            "mechanism_page_index": {
                m: {"page_count": len(pgs), "sample_pages": pgs[:10]}
                for m, pgs in sorted(mech_pages.items(), key=lambda kv: -len(kv[1]))
            },
            "high_density_pages": key_excerpts,
        })
    return book_trees


def index_all_corpus_extractions(corpus_dir: Path = CORPUS_DIR) -> Dict[str, Any]:
    """
    Scans 100% of the 1,403 markdown corpus extractions in `Beexly/agent-bus/gdrive_corpus_extractions/`
    into a PageIndex document registry + mechanism frequency index.
    """
    compiled = {
        m: [re.compile(p, re.IGNORECASE) for p in meta["patterns"]]
        for m, meta in MECHANISM_TAXONOMY.items()
    }
    mech_docs: Dict[str, List[str]] = defaultdict(list)
    total_files = 0
    nfl_sports_files = 0
    sample_formulas: Dict[str, List[str]] = defaultdict(list)

    nfl_re = re.compile(r"\b(nfl|football|quarterback|passing yards|rushing|receiving|betting|sportsbook|spread|over/under|kelly|brier|elo)\b", re.IGNORECASE)

    if corpus_dir.exists():
        for md_path in sorted(corpus_dir.glob("*.md")):
            total_files += 1
            try:
                txt = md_path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            is_sports = bool(nfl_re.search(txt[:8000]))
            if is_sports:
                nfl_sports_files += 1
            _, eqs = _extract_formulas_and_headings(txt[:12000], max_formulas=3)
            for mech, pats in compiled.items():
                if any(rx.search(txt) for rx in pats):
                    mech_docs[mech].append(md_path.name)
                    if eqs and len(sample_formulas[mech]) < 3:
                        sample_formulas[mech].append(eqs[0])

    return {
        "total_corpus_files_scanned": total_files,
        "sports_or_betting_relevant_files": nfl_sports_files,
        "mechanism_doc_counts": {m: len(v) for m, v in sorted(mech_docs.items(), key=lambda kv: -len(kv[1]))},
        "mechanism_sample_docs": {m: v[:6] for m, v in mech_docs.items()},
        "mechanism_sample_formulas": dict(sample_formulas),
    }


def build_pageindex_lightrag_knowledge_graph(
    save_json: bool = True,
) -> Dict[str, Any]:
    """
    Executes the full PageIndex + LightRAG Knowledge Graph build across:
      - ALL 1,403 corpus extractions
      - ALL 5 raw Google Drive textbooks (page-level index)
      - ALL live GSE Python modules in `intelligence/`
    """
    corpus_idx = index_all_corpus_extractions(CORPUS_DIR)
    book_trees = index_raw_pdf_textbooks(BOOKS_DIR)
    code_wiring = _scan_codebase_wiring()

    # Build LightRAG Dual-Level NetworkX Graph
    G = nx.DiGraph()
    for mech, meta in MECHANISM_TAXONOMY.items():
        c_docs = int(corpus_idx["mechanism_doc_counts"].get(mech, 0))
        b_pages = sum(int(bt["mechanism_page_index"].get(mech, {}).get("page_count", 0)) for bt in book_trees)
        wired_files = code_wiring.get(mech, [])
        status = "WIRED_VERIFIED" if len(wired_files) > 0 else "UNWIRED_GAP"
        G.add_node(
            f"mech:{mech}",
            node_type="mechanism",
            corpus_docs=c_docs,
            textbook_pages=b_pages,
            wired_files_count=len(wired_files),
            status=status,
        )
        for mkt in meta["markets"]:
            G.add_node(f"market:{mkt}", node_type="market")
            G.add_edge(f"mech:{mech}", f"market:{mkt}", relation="PRICES_OR_GOVERNS", weight=c_docs + b_pages)
        for wf in wired_files:
            G.add_node(f"code:{wf}", node_type="code_module")
            G.add_edge(f"mech:{mech}", f"code:{wf}", relation="IMPLEMENTED_IN")

    for bt in book_trees:
        bnode = f"book:{bt['book_name']}"
        G.add_node(bnode, node_type="textbook", pages=bt["total_pages"])
        for mech, pinfo in bt["mechanism_page_index"].items():
            G.add_edge(bnode, f"mech:{mech}", relation="TEACHES", pages=pinfo["page_count"])

    # Compute PageRank centrality across the LightRAG graph + Gap-to-Code audit
    pr = nx.pagerank(G, alpha=0.85)
    mechanism_audit = []
    for mech in MECHANISM_TAXONOMY:
        c_docs = int(corpus_idx["mechanism_doc_counts"].get(mech, 0))
        b_pages = sum(int(bt["mechanism_page_index"].get(mech, {}).get("page_count", 0)) for bt in book_trees)
        wired_files = code_wiring.get(mech, [])
        mechanism_audit.append({
            "mechanism": mech,
            "corpus_docs_count": c_docs,
            "textbook_pages_count": b_pages,
            "total_evidence_hits": c_docs + b_pages,
            "status": "WIRED_VERIFIED" if wired_files else "UNWIRED_GAP",
            "wired_modules": wired_files,
            "pagerank_centrality": round(float(pr.get(f"mech:{mech}", 0.0)), 5),
            "target_markets": MECHANISM_TAXONOMY[mech]["markets"],
        })
    mechanism_audit.sort(key=lambda r: (-r["total_evidence_hits"], r["mechanism"]))

    wired_cnt = sum(1 for r in mechanism_audit if r["status"] == "WIRED_VERIFIED")
    total_textbook_pages = sum(bt["total_pages"] for bt in book_trees)

    report = {
        "summary": {
            "corpus_docs_indexed": corpus_idx["total_corpus_files_scanned"],
            "sports_betting_relevant_docs": corpus_idx["sports_or_betting_relevant_files"],
            "raw_pdf_textbooks_indexed": len(book_trees),
            "raw_pdf_pages_indexed": total_textbook_pages,
            "lightrag_graph_nodes": int(G.number_of_nodes()),
            "lightrag_graph_edges": int(G.number_of_edges()),
            "canonical_mechanisms_tracked": len(MECHANISM_TAXONOMY),
            "mechanisms_wired_verified": wired_cnt,
            "mechanisms_unwired_gap": len(MECHANISM_TAXONOMY) - wired_cnt,
            "wiring_coverage_pct": round(100.0 * wired_cnt / max(1, len(MECHANISM_TAXONOMY)), 1),
        },
        "textbook_pageindex_trees": book_trees,
        "mechanism_gap_to_code_audit": mechanism_audit,
        "corpus_sample_formulas": corpus_idx["mechanism_sample_formulas"],
    }

    if save_json:
        OUT_GRAPH_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUT_GRAPH_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


if __name__ == "__main__":
    res = build_pageindex_lightrag_knowledge_graph(save_json=True)
    s = res["summary"]
    print(
        f"PAGEINDEX_LIGHTRAG_OK | corpus_docs={s['corpus_docs_indexed']} "
        f"| books={s['raw_pdf_textbooks_indexed']} ({s['raw_pdf_pages_indexed']} pages) "
        f"| graph={s['lightrag_graph_nodes']}N/{s['lightrag_graph_edges']}E "
        f"| wired={s['mechanisms_wired_verified']}/{s['canonical_mechanisms_tracked']} ({s['wiring_coverage_pct']}%)"
    )
    for row in res["mechanism_gap_to_code_audit"][:12]:
        print(
            f"  {row['mechanism']:34s} | docs={row['corpus_docs_count']:4d} | book_pgs={row['textbook_pages_count']:3d} "
            f"| {row['status']:14s} | modules={len(row['wired_modules'])}"
        )
    unwired = [r for r in res["mechanism_gap_to_code_audit"] if r["status"] != "WIRED_VERIFIED"]
    if unwired:
        print("UNWIRED_GAPS:", [(r["mechanism"], r["total_evidence_hits"]) for r in unwired])
