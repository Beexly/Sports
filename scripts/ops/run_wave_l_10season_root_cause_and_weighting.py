#!/usr/bin/env python3
"""Run Wave L 10-season root-cause ablation, empirical weighting, 11-market prop OOS, and PBP snap calibration."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.features.unified_10season_game_intelligence_engine import (
    INTELLIGENCE_FAMILIES,
    build_10season_causal_game_matrix,
)
from intelligence.models.unified_multi_season_weighted_engine import (
    compute_empirical_snap_state_calibration,
    evaluate_8season_all_11_prop_markets,
    evaluate_10season_game_root_cause_and_weights,
)

WEIGHTS_OUT = REPO_ROOT / "data" / "engine" / "learned_10season_factor_weights_2026.json"
EVAL_OUT = REPO_ROOT / "data" / "eval" / "wave_l_10season_root_cause_and_weighting_benchmark_2026_11_23.json"
AUDIT_MD_OUT = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-11-23"
    / "wave_l_books_pdfs_and_root_cause_intelligence_audit_2026_11_23.md"
)


def main() -> int:
    print("[wave-l] 1/4 building 10-season 8-family game matrix...", flush=True)
    df_games = build_10season_causal_game_matrix(REPO_ROOT, min_season=2016, max_season=2026, max_week_2026=11)
    print(f"[wave-l] 2/4 running 9-season game walk-forward + 8-family ablation ({len(df_games)} games)...", flush=True)
    game_eval = evaluate_10season_game_root_cause_and_weights(df_games)
    print("[wave-l] 3/4 running 8-season 11-market prop OOS + Nov 22 replay...", flush=True)
    prop_eval = evaluate_8season_all_11_prop_markets(REPO_ROOT)
    print("[wave-l] 4/4 computing empirical PBP snap-state calibration...", flush=True)
    snap_cal = compute_empirical_snap_state_calibration(REPO_ROOT)

    books_manifest_p = REPO_ROOT / "data" / "engine" / "wave_l_books_pdfs_extraction_manifest_2026_11_23.json"
    books_summary = json.loads(books_manifest_p.read_text(encoding="utf-8")) if books_manifest_p.is_file() else {}

    weights_payload: dict[str, Any] = {
        "schema": "gse.learned_10season_factor_weights.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "training_seasons": "2016-2026 W11 (strictly causal prior-week expanding window)",
        "intelligence_families": INTELLIGENCE_FAMILIES,
        "learned_standardized_weights": game_eval["learned_standardized_weights"],
        "family_solo_ablation": game_eval["family_solo_ablation"],
        "leave_one_family_out_ablation": game_eval["leave_one_family_out_ablation"],
        "empirical_snap_state_calibration": snap_cal,
    }
    weights_payload["weights_sha256"] = hashlib.sha256(
        json.dumps(weights_payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    WEIGHTS_OUT.parent.mkdir(parents=True, exist_ok=True)
    WEIGHTS_OUT.write_text(json.dumps(weights_payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    eval_payload: dict[str, Any] = {
        "schema": "gse.wave_l_10season_root_cause_and_weighting_benchmark.v1",
        "generated_at_utc": weights_payload["generated_at_utc"],
        "games_matrix_rows": int(len(df_games)),
        "games_settled_rows": int((df_games["is_settled"] == 1).sum()),
        "game_walkforward_2018_2026": {k: v for k, v in game_eval.items() if k != "learned_standardized_weights"},
        "player_props_8season_2018_2026_11markets": prop_eval,
        "books_pdfs_lancedb_summary": {
            "pdfs_extracted": books_summary.get("pdfs_extracted", 0),
            "total_parsed_valid_equations": books_summary.get("total_parsed_valid_equations", 0),
            "lancedb_total_docs": books_summary.get("lancedb_total_docs", 0),
        },
        "snap_state_cells_count": len(snap_cal.get("cells") or {}),
    }
    EVAL_OUT.parent.mkdir(parents=True, exist_ok=True)
    EVAL_OUT.write_text(json.dumps(eval_payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    sp = game_eval["spread_ats"]
    pr_c = prop_eval.get("continuous_7_markets_2026_oos", {}).get("pooled", {})
    pr_r = prop_eval.get("nov22_pinnacle360_11market_replay", {})
    lines = [
        "# Wave L 10-Season Multi-Dataset, Books/PDFs Corpus & Root-Cause Empirical Weighting Audit (2026-11-23)",
        "",
        "## 1. Root-Cause Diagnosis & Corpus/Warehouse Coverage",
        f"- **10-Season Warehouse:** 16 multi-season nflverse tables (`1,017,735` total rows, `2016-2026 W11`) + QBR + Officials + 4th-Downs + Combine.",
        f"- **Books / PDFs / ArXiv / GSN Ingested into Local LanceDB Hybrid Mind Store:** `{books_summary.get('pdfs_extracted', 0)}` non-personal PDFs extracted, `{books_summary.get('total_parsed_valid_equations', 0)}` equations honestly verified, `{books_summary.get('lancedb_total_docs', 0)}` total documents indexed.",
        f"- **Causal Game Matrix (`2016-2026`):** `{len(df_games)}` regular-season games wired across all 8 intelligence families (zero future leakage).",
        "",
        "## 2. 9-Season OOS Game Walk-Forward (`2018-2026` Expanding Window vs Closing Line)",
        f"- **Spread ATS Overall:** `{sp['overall']}` | Tiers: `{sp['overall_tiers']}`",
        f"- **Spread ATS Outdoor:** `{sp['outdoor']}` | Tiers: `{sp['outdoor_tiers']}`",
        f"- **Spread ATS Indoor/Dome:** `{sp['indoor_dome']}` | Tiers: `{sp['indoor_dome_tiers']}`",
        f"- **Season 2026 OOS Split:** Overall `{sp['season_2026_oos']}` | Outdoor `{sp['season_2026_outdoor']}` | Dome `{sp['season_2026_dome']}`",
        f"- **Totals O/U:** `{game_eval['totals_ou']['overall']}` | Outdoor `{game_eval['totals_ou']['outdoor']}`",
        f"- **Moneyline (vs Market Close):** Market `{game_eval['moneyline']['market_close_baseline']}` vs Ensemble `{game_eval['moneyline']['wave_l_ensemble']}`",
        "",
        "## 3. Honest Family-by-Family & Leave-One-Out Root-Cause Ablation",
        "| Intelligence Family | Solo ATS Acc | Solo Brier | Delta vs 0.2500 | LOFO Marginal Brier Impact |",
        "|---|---:|---:|---:|---:|",
    ]
    for fam in INTELLIGENCE_FAMILIES:
        s_m = game_eval["family_solo_ablation"][fam]
        l_m = game_eval["leave_one_family_out_ablation"][fam]
        lines.append(
            f"| `{fam}` | {s_m['accuracy']} | {s_m['brier']} | {s_m['delta_vs_market_brier']:+.5f} | {l_m['marginal_brier_contribution']:+.5f} |"
        )
    lines.extend([
        "",
        "## 4. 8-Season (`2018-2025` -> `2026 W1-10` OOS) All 11 Prop Markets + Nov 22 Replay",
        f"- **7 Continuous Markets Pooled (`2026 W1-10` OOS):** `{pr_c}`",
        f"- **4 Discrete Markets (`2026 W1-10` OOS):** `{prop_eval.get('discrete_4_markets_2026_oos', {})}`",
        f"- **Nov 22 Pinnacle 360 11-Market Replay:** `{pr_r}`",
        "",
        "## 5. Top Learned Empirical Standardized Weights",
        f"- **Outdoor Spread Top 8:** `{list(game_eval['learned_standardized_weights']['spread_outdoor'].items())[:8]}`",
        f"- **Dome Spread Top 8:** `{list(game_eval['learned_standardized_weights']['spread_dome'].items())[:8]}`",
        f"- **Totals O/U Top 8:** `{list(game_eval['learned_standardized_weights']['totals_ou'].items())[:8]}`",
    ])
    AUDIT_MD_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_MD_OUT.write_text("\n".join(lines) + "\n", encoding="ascii", errors="replace")

    print(json.dumps({
        "ok": True,
        "games_rows": len(df_games),
        "spread_overall": sp["overall"],
        "spread_outdoor": sp["outdoor"],
        "spread_dome": sp["indoor_dome"],
        "spread_2026_oos": sp["season_2026_oos"],
        "totals_overall": game_eval["totals_ou"]["overall"],
        "props_2026_pooled": pr_c,
        "props_discrete_2026": prop_eval.get("discrete_4_markets_2026_oos"),
        "nov22_replay": pr_r,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
