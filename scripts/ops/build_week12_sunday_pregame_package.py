#!/usr/bin/env python3
"""
Build the complete Week 12 Sunday & MNF 11-Game Pregame Package, Calibrated Cards,
Split-Conformal Slate Board, and Markdown Summary Report (`2026-11-29`).

Wires together:
  1. Live Sniper Card pipeline (`build_week12_sunday_sniper_card.py`)
  2. Live Unified 5-Layer Stack Cross-Audit (`run_week12_sunday_unified_stack_audit.py`)
  3. All 11 Connected 5-Stage Workflow Dossiers (`connected_workflow_dossier_{aw}_{hm}_week12.json`)
  4. Per-Market Split-Conformal Calibration (`wave5_information_and_monitoring.py`)
  5. Football Zebras Week 12 Referees & Open-Meteo Kickoff Weather (`current_nfl_context_snapshot.json`)
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
_OPS = str(Path(__file__).resolve().parent)
if _OPS not in sys.path:
    sys.path.insert(0, _OPS)

from intelligence.reasoning.wave5_information_and_monitoring import (  # noqa: E402
    conformal_prediction_band,
    fit_split_conformal_calibrator,
)

WEEK12_SUNDAY_MNF_MATCHUPS: list[tuple[str, str]] = [
    ("NO", "CIN"),
    ("NYG", "IND"),
    ("NYJ", "MIA"),
    ("ATL", "MIN"),
    ("TEN", "JAX"),
    ("BAL", "HOU"),
    ("NE", "LAC"),
    ("WAS", "ARI"),
    ("SEA", "SF"),
    ("LV", "CLE"),
    ("CAR", "TB"),
]

PACKAGE_JSON_OUT = REPO_ROOT / "data" / "engine" / "week12_sunday_pregame_cards_11games_2026_11_29.json"
SLATE_BOARD_OUT = REPO_ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w12-sunday.json"
PACKAGE_MD_OUT = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-29" / "WEEK12-SUNDAY-MNF-11GAME-PREGAME-PACKAGE-2026-11-29.md"


def _canon(t: str) -> str:
    u = str(t or "").strip().upper()
    return {"WSH": "WAS", "LA": "LAR", "JAC": "JAX"}.get(u, u)


def _norm_mkt(mkt_str: str) -> str:
    u = str(mkt_str or "").strip().upper()
    if "SPREAD" in u:
        return "SPREAD"
    if "TOTAL" in u:
        return "TOTAL"
    if "MONEY" in u or u == "ML":
        return "MONEYLINE"
    return "MONEYLINE"


def _calibrate_eval_row(
    gl: dict[str, Any],
    *,
    away: str,
    home: str,
    cal_states: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    mkt_norm = _norm_mkt(str(gl.get("market") or ""))
    sel = str(gl.get("selection") or "")
    raw_p = float(gl.get("post_sim_prob", 0.50))
    is_away_ml = (mkt_norm == "MONEYLINE") and sel.upper().startswith(f"{away} ")
    band = conformal_prediction_band(
        raw_p,
        cal_state=cal_states[mkt_norm],
        market=mkt_norm,
        complement_symmetry=is_away_ml,
    )
    cal_p = float(band["calibrated_prob"])
    devig_p = float(gl.get("market_prob_devig", 0.50))
    cal_edge = round(cal_p - devig_p, 4)
    return {
        "market": str(gl.get("market") or mkt_norm),
        "market_bucket": mkt_norm,
        "selection": sel,
        "american_odds": int(gl.get("american_odds", -110)),
        "market_prob_devig": round(devig_p, 4),
        "probability_before_calibration": round(raw_p, 4),
        "calibrated_prob": round(cal_p, 4),
        "calibrated_edge_vs_market": cal_edge,
        "conformal_band": {
            "lower": float(band["lower"]),
            "upper": float(band["upper"]),
            "q_hat": float(band["q_hat"]),
            "coverage_target": float(band["coverage_target"]),
            "n_cal": int(band["n_cal"]),
        },
        "calibration_slope": float(band["calibration_slope"]),
        "calibration_intercept": float(band["calibration_intercept"]),
        "calibration_protocol": str(band["calibration_protocol"]),
        "wilson_lower_90": float(gl.get("wilson_lower_90", band["lower"])),
        "confidence_score": str(gl.get("confidence_score") or f"{int(round(cal_p * 100))}/100"),
        "decision": str(gl.get("decision") or "PASS"),
        "publishAllowed": bool(gl.get("publishAllowed", False)),
        "recommended_kelly_units": float(gl.get("recommended_kelly_units", 0.0)),
        "gate_reason": str(gl.get("gate_reason") or ""),
    }


def main() -> None:
    os.environ["GSE_OPERATOR_APPROVED_SIM_WEEKS"] = "12"

    # 1. Fit split-conformal calibrators per market
    cal_states = {
        m: fit_split_conformal_calibrator(market=m)
        for m in ("MONEYLINE", "SPREAD", "TOTAL")
    }
    for m, st in cal_states.items():
        if st.get("status") != "CALIBRATED_SPLIT_CONFORMAL":
            raise RuntimeError(f"Conformal calibration unavailable for {m}: {st}")

    # 2. Build live Week 12 Sunday Sniper Card & Pack
    import build_week12_sunday_sniper_card as sniper_mod
    sniper_res = sniper_mod.build_week12_sunday_sniper_card(fetch_live=True)
    sniper_card_path = REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
    sniper_card = json.loads(sniper_card_path.read_text(encoding="utf-8"))
    merkle_commit_path = REPO_ROOT / "data" / "engine" / "week12_sunday_merkle_commitment.json"
    merkle_commit = json.loads(merkle_commit_path.read_text(encoding="utf-8")) if merkle_commit_path.is_file() else {}
    resolved_merkle_root = sniper_res.get("merkle_root") or sniper_card.get("merkle_root") or merkle_commit.get("merkle_root")
    sniper_by_matchup = {str(g.get("matchup")): g for g in (sniper_card.get("games") or [])}

    # 3. Run Unified Stack Cross-Audit (and mirror to 2026-11-29 filename)
    import run_week12_sunday_unified_stack_audit as audit_mod
    audit_res = audit_mod.run_audit()
    audit_29_path = REPO_ROOT / "data" / "audits" / "week12_sunday_unified_stack_audit_2026_11_29.json"
    audit_29_path.parent.mkdir(parents=True, exist_ok=True)
    audit_29_path.write_text(json.dumps(audit_res, indent=2) + "\n", encoding="utf-8")
    audit_by_matchup = {str(r.get("matchup")): r for r in (audit_res.get("rows") or [])}

    # 4. Load live snapshot (referees + weather)
    ctx_snap = json.loads((REPO_ROOT / "data" / "live" / "current_nfl_context_snapshot.json").read_text(encoding="utf-8"))
    ctx_games: dict[str, dict[str, Any]] = {}
    for cg in (ctx_snap.get("scoreboard") or {}).get("games") or []:
        mkey = f"{_canon(cg.get('away_team', ''))}@{_canon(cg.get('home_team', ''))}"
        ctx_games[mkey] = cg

    # 5. Assemble all 11 Sunday/MNF Pregame Cards from Connected Dossiers + Conformal Calibration
    cards: list[dict[str, Any]] = []
    slate_board_candidates: list[dict[str, Any]] = []
    md_lines: list[str] = [
        "# Week 12 Sunday & MNF 11-Game Pregame Package & Calibrated Cards (2026-11-29)",
        "",
        f"- **Generated UTC:** `{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}`",
        f"- **Calibration Protocol:** Per-Market Split-Conformal (`fit_split_conformal_calibrator` <=2021 train, 2022-2025 conformal block cal, alpha=0.10 90% coverage)",
        f"- **Sniper Card Merkle Root:** `{resolved_merkle_root}` (`published_plays={len(sniper_card.get('sniper_card') or [])}`)",
        "",
        "## Per-Market Split-Conformal Calibrator Parameters",
        "| Market | Status | Train N | Cal N | Empirical Block Coverage | Slope | Intercept | q_hat (90%) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for m in ("MONEYLINE", "SPREAD", "TOTAL"):
        st = cal_states[m]
        md_lines.append(
            f"| `{m}` | `{st['status']}` | {st['n_train']} | {st['n_cal']} | "
            f"{st['empirical_block_coverage']:.4f} | {st['slope']:.6f} | {st['intercept']:.6f} | {st['q_hat']:.4f} |"
        )
    md_lines.extend([
        "",
        "## 11-Game Sunday & MNF Master Summary Grid",
        "| Matchup | Kickoff (UTC) | Verified QB1s (Away @ Home) | Referee (W12) | Live Weather | 10K-Sim Mean Score | Connected Gate Plays | Sniper Card Cross-Check | Unified Audit |",
        "|---|---|---|---|---|---|---|---|---|",
    ])

    for away, home in WEEK12_SUNDAY_MNF_MATCHUPS:
        matchup = f"{away}@{home}"
        dossier_path = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{away.lower()}_{home.lower()}_week12.json"
        if not dossier_path.is_file():
            raise RuntimeError(f"Missing connected dossier for {matchup}: {dossier_path}")
        d = json.loads(dossier_path.read_text(encoding="utf-8"))

        s0 = d.get("stage0_roster_and_board_allowlist") or {}
        s1b = d.get("stage1b_5367_equations_pre_sim_review") or {}
        s2_top = d.get("stage2_jev_spine_and_10k_simulation") or {}
        s2 = s2_top.get("branch_a_tuten_out_primary") or {}
        s34 = d.get("stage3_4_conserved_post_sim_projections") or {}
        s5 = d.get("stage5_360_conjunction_gate") or {}
        chain = d.get("cryptographic_receipt_chain") or {}

        away_qb1 = str((s0.get("confirmed_qb1") or {}).get(away) or "")
        home_qb1 = str((s0.get("confirmed_qb1") or {}).get(home) or "")
        cg = ctx_games.get(matchup) or {}
        ref = dict(cg.get("referee") or {})
        wx = dict(cg.get("weather") or {})
        is_indoor = bool(cg.get("indoor", False))
        wx_str = "Indoor Dome (70F, calm)" if is_indoor else f"{wx.get('temp_f', 'NA')}F, wind {wx.get('wind_mph', 'NA')} mph, precip {wx.get('precip_in', 0.0)} in"
        ref_str = f"{ref.get('crew_name', 'Unassigned')} ({float(ref.get('points_above_market', 0.0) or 0.0):+.2f} O/U)"

        aw_mean = float((s2.get("away_score") or {}).get("mean", 0.0))
        hm_mean = float((s2.get("home_score") or {}).get("mean", 0.0))
        tot_mean = float((s2.get("total_points") or {}).get("mean", aw_mean + hm_mean))

        calibrated_evals = [
            _calibrate_eval_row(gl, away=away, home=home, cal_states=cal_states)
            for gl in (s5.get("game_line_evaluations") or [])
        ]

        # Calibrate Sniper Card side evaluations onto the unified game card too
        sg = sniper_by_matchup.get(matchup) or {}
        sniper_sides_cal = []
        for se in sg.get("side_evaluations") or []:
            p_raw_s = float(se.get("p_mean", 0.50))
            b_s = conformal_prediction_band(p_raw_s, cal_state=cal_states["SPREAD"], market="SPREAD", complement_symmetry=False)
            sniper_sides_cal.append({
                "selection": se.get("selection"),
                "side": se.get("side"),
                "probability_before_calibration": round(p_raw_s, 4),
                "calibrated_prob": float(b_s["calibrated_prob"]),
                "conformal_band": {"lower": b_s["lower"], "upper": b_s["upper"], "q_hat": b_s["q_hat"], "coverage_target": b_s["coverage_target"]},
                "calibration_slope": b_s["calibration_slope"],
                "calibration_intercept": b_s["calibration_intercept"],
                "calibration_protocol": b_s["calibration_protocol"],
                "decision": se.get("decision"),
            })

        # Top athlete projections from Stage 3/4
        ath_proj = s34.get("athlete_post_sim_projections") or {}
        top_athletes = []
        for aname, ap in list(ath_proj.items())[:10]:
            pos = ap.get("position")
            projs = ap.get("projections") or {}
            stat_key = "pass_yds" if pos == "QB" else ("rush_yds" if pos == "RB" else ("rec_yds" if pos in ("WR", "TE") else ("kicking_points" if pos == "PK" else "tackles_plus_assists")))
            q = projs.get(stat_key)
            if isinstance(q, dict) and "p50" in q:
                top_athletes.append({
                    "player": aname,
                    "team": ap.get("team"),
                    "position": pos,
                    "gp": (ap.get("pbp_2026_baseline") or {}).get("player_gp"),
                    "stat": stat_key,
                    "mean": round(float(q["mean"]), 2),
                    "p50": round(float(q["p50"]), 2),
                    "p25": round(float(q.get("p25", q["p50"])), 2),
                    "p75": round(float(q.get("p75", q["p50"])), 2),
                })

        ua = audit_by_matchup.get(matchup) or {}
        approved_plays = [ev["selection"] for ev in calibrated_evals if ev["publishAllowed"]]
        sniper_choice = sg.get("approved_selection") or "PASS"
        ua_verdict = f"{ua.get('unified_decision', 'NA')} ({ua.get('best_side_evaluated', 'NA')})"

        md_lines.append(
            f"| `{matchup}` | `{d.get('kickoff_utc')}` | {away_qb1} @ {home_qb1} | {ref_str} | {wx_str} | "
            f"`{away} {aw_mean:.1f} - {home} {hm_mean:.1f}` (Tot `{tot_mean:.1f}`) | "
            f"{', '.join(approved_plays) if approved_plays else 'PASS'} | {sniper_choice} | {ua_verdict} |"
        )

        card_obj = {
            "matchup": matchup,
            "away_team": away,
            "home_team": home,
            "kickoff_utc": d.get("kickoff_utc"),
            "venue": cg.get("venue"),
            "indoor": is_indoor,
            "confirmed_qb1": {away: away_qb1, home: home_qb1},
            "referee": ref,
            "weather": wx,
            "stage2_10k_simulation": {
                "total_snaps_simulated": s2.get("total_snaps_simulated"),
                "away_score": s2.get("away_score"),
                "home_score": s2.get("home_score"),
                "total_points": s2.get("total_points"),
                "jev_spine_snaps": ((s2_top.get("jev_full_game_spine") or {}).get("total_snaps_ingested")),
            },
            "reasoning_trail": {
                "master_bundle_sha256": d.get("master_bundle_sha256"),
                "cryptographic_receipt_chain": chain,
                "equations_reviewed": ((s1b.get("equation_corpus_inventory") or {}).get("total_equations_and_scientific_premises_reviewed")),
                "dossier_json": f"data/engine/connected_workflow_dossier_{away.lower()}_{home.lower()}_week12.json",
                "dossier_md": f"docs/predictions/research/2026-11-29/WEEK12-SUNDAY-{away}-AT-{home}-DOSSIER-2026-11-29.md",
            },
            "calibrated_game_lines": calibrated_evals,
            "sniper_card_cross_check": {
                "approved_selection": sniper_choice,
                "environment": sg.get("environment"),
                "calibrated_sides": sniper_sides_cal,
            },
            "unified_stack_audit": ua,
            "top_athlete_projections": top_athletes,
        }
        cards.append(card_obj)

        for ev in calibrated_evals:
            slate_board_candidates.append({
                "matchup": matchup,
                "kickoff_utc": d.get("kickoff_utc"),
                "market": ev["market_bucket"],
                "selection": ev["selection"],
                "american_odds": ev["american_odds"],
                "market_prob_devig": ev["market_prob_devig"],
                "probability_before_calibration": ev["probability_before_calibration"],
                "calibrated_prob": ev["calibrated_prob"],
                "conformal_band": ev["conformal_band"],
                "calibration_slope": ev["calibration_slope"],
                "calibration_intercept": ev["calibration_intercept"],
                "calibration_protocol": ev["calibration_protocol"],
                "calibrated_edge_vs_market": ev["calibrated_edge_vs_market"],
                "confidence_display": ev["confidence_score"],
                "decision": ev["decision"],
                "publishAllowed": ev["publishAllowed"],
                "recommended_kelly_units": ev["recommended_kelly_units"],
                "gate_reason": ev["gate_reason"],
                "master_bundle_sha256": d.get("master_bundle_sha256"),
            })

    # Append per-game full calibrated breakdown tables to markdown
    md_lines.extend(["", "## Detailed Per-Game Pregame Cards, Calibrated Probabilities & Reasoning Trails", ""])
    for card in cards:
        md_lines.extend([
            f"### `{card['matchup']}` -- {card['confirmed_qb1'][card['away_team']]} @ {card['confirmed_qb1'][card['home_team']]}",
            f"- **Kickoff / Venue / Weather:** `{card['kickoff_utc']}` | {card['venue']} | {'Indoor Dome' if card['indoor'] else str(card['weather'].get('temp_f', 'NA')) + 'F, Wind ' + str(card['weather'].get('wind_mph', 'NA')) + ' mph'}",
            f"- **Referee Crew:** `{card['referee'].get('crew_name', 'Unassigned')}` (O/U delta `{float(card['referee'].get('points_above_market', 0.0) or 0.0):+.2f}`, Over `{float(card['referee'].get('over_rate', 0.5) or 0.5)*100:.1f}%`, Home ATS `{float(card['referee'].get('home_cover_rate', 0.5) or 0.5)*100:.1f}%`)",
            f"- **Master Bundle SHA-256:** `{card['reasoning_trail']['master_bundle_sha256']}` | **10K Sim Fair Score:** `{card['away_team']} {card['stage2_10k_simulation']['away_score']['mean']:.2f} - {card['home_team']} {card['stage2_10k_simulation']['home_score']['mean']:.2f}` (`Total P50: {card['stage2_10k_simulation']['total_points']['p50']:.1f}`)",
            f"- **Dossier Links:** `{card['reasoning_trail']['dossier_md']}` | Sniper Cross-Check: `{card['sniper_card_cross_check']['approved_selection']}` | Unified Audit: `{card['unified_stack_audit'].get('unified_decision', 'NA')}`",
            "",
            "| Market | Selection | Odds | Mkt De-Vig | Raw Prob | Calibrated Prob | 90% Conformal Band | Cal Slope / Int | Cal Edge | Conf | Decision |",
            "|---|---|---:|---:|---:|---:|---|---|---|---|---|",
        ])
        for ev in card["calibrated_game_lines"]:
            cb = ev["conformal_band"]
            md_lines.append(
                f"| {ev['market']} | **{ev['selection']}** | `{ev['american_odds']:+d}` | "
                f"`{ev['market_prob_devig']*100:.2f}%` | `{ev['probability_before_calibration']*100:.2f}%` | "
                f"**`{ev['calibrated_prob']*100:.2f}%`** | `[{cb['lower']:.4f}, {cb['upper']:.4f}]` | "
                f"`{ev['calibration_slope']:.3f} / {ev['calibration_intercept']:+.3f}` | "
                f"`{ev['calibrated_edge_vs_market']*100:+.2f}%` | `{ev['confidence_score']}` | **`{ev['decision']}`** |"
            )
        md_lines.append("")

    gen_ts = datetime.now(timezone.utc).isoformat()
    pkg_payload = {
        "schema": "gse_w12_sunday_pregame_cards_11games_v1",
        "generated_at_utc": gen_ts,
        "season": 2026,
        "week": 12,
        "total_games": len(cards),
        "calibrators": cal_states,
        "sniper_card_summary": {
            "merkle_root": resolved_merkle_root,
            "approved_plays_count": len(sniper_card.get("sniper_card") or []),
            "approved_plays": sniper_card.get("sniper_card") or [],
        },
        "unified_audit_summary": {
            "games_audited": audit_res.get("games_audited"),
            "unified_approved_count": audit_res.get("unified_approved_count"),
            "ml_spread_skew_flagged_count": audit_res.get("ml_spread_skew_flagged_count"),
        },
        "cards": cards,
    }
    PACKAGE_JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    PACKAGE_JSON_OUT.write_text(json.dumps(pkg_payload, indent=2) + "\n", encoding="utf-8")

    slate_board_payload = {
        "schema": "gse_slate_board_calibrated_v1",
        "generated_at_utc": gen_ts,
        "season": 2026,
        "week": 12,
        "window": "Week 12 Sunday Main + MNF (11 Games)",
        "calibration_protocol": "split_conformal_per_market",
        "calibrators": cal_states,
        "counts": {
            "games": len(cards),
            "candidates": len(slate_board_candidates),
            "plays": sum(1 for c in slate_board_candidates if c["publishAllowed"]),
            "passes": sum(1 for c in slate_board_candidates if not c["publishAllowed"]),
        },
        "candidates": slate_board_candidates,
    }
    SLATE_BOARD_OUT.parent.mkdir(parents=True, exist_ok=True)
    SLATE_BOARD_OUT.write_text(json.dumps(slate_board_payload, indent=2) + "\n", encoding="utf-8")

    PACKAGE_MD_OUT.parent.mkdir(parents=True, exist_ok=True)
    PACKAGE_MD_OUT.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "W12_SUNDAY_PREGAME_PACKAGE_COMPLETE",
                "total_games": len(cards),
                "total_candidates_calibrated": len(slate_board_candidates),
                "connected_gate_plays": slate_board_payload["counts"]["plays"],
                "sniper_card_plays": len(sniper_card.get("plays") or []),
                "unified_approved": audit_res.get("unified_approved_count"),
                "package_json": str(PACKAGE_JSON_OUT.relative_to(REPO_ROOT)),
                "slate_board": str(SLATE_BOARD_OUT.relative_to(REPO_ROOT)),
                "package_md": str(PACKAGE_MD_OUT.relative_to(REPO_ROOT)),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
