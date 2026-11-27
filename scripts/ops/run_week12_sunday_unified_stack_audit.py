"""
Non-Mutating Week 12 Sunday Unified 5-Layer Cross-Audit (`run_week12_sunday_unified_stack_audit.py`).

Reads `data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json` and live ESPN Week 12
moneyline prices (gracefully failing over to spread-only when offline), passes all 11 Sunday/MNF
games through `intelligence.engine.evaluate_unified_stack_play`, and writes an audit report at
`data/audits/week12_sunday_unified_stack_audit_2026_11_27.json` without mutating the Merkle-committed
Sniper card.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple
import urllib.request

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.unified_stack_orchestrator import evaluate_unified_stack_play  # noqa: E402

CARD_PATH = REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
OUT_PATH = REPO_ROOT / "data" / "audits" / "week12_sunday_unified_stack_audit_2026_11_27.json"

ESPN_TO_NFLVERSE = {"LAR": "LA", "WSH": "WAS"}


def _norm_team(tm: str) -> str:
    u = str(tm or "").strip().upper()
    return ESPN_TO_NFLVERSE.get(u, u)


def _fetch_espn_pickcenter_odds(games: List[Dict[str, Any]]) -> Dict[str, Dict[str, Optional[float]]]:
    """Fetch live DraftKings home/away moneyline, spread, and spreadOdds per event from ESPN summary pickcenter."""
    out: Dict[str, Dict[str, Optional[float]]] = {}
    for g in games:
        ev_id = str(g.get("event_id") or "").strip()
        matchup = str(g.get("matchup") or "")
        if not ev_id or not matchup:
            continue
        try:
            url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={ev_id}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 GSE-UnifiedAudit/1.0"})
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
            pc = (doc.get("pickcenter") or [{}])[0]
            h_odds = pc.get("homeTeamOdds") or {}
            a_odds = pc.get("awayTeamOdds") or {}
            ml_h = h_odds.get("moneyLine")
            ml_a = a_odds.get("moneyLine")
            sp_h = h_odds.get("spreadOdds")
            sp_a = a_odds.get("spreadOdds")
            sp_val = pc.get("spread")
            ou_val = pc.get("overUnder")
            out[matchup] = {
                "ml_home": float(ml_h) if isinstance(ml_h, (int, float)) and ml_h != 0 else None,
                "ml_away": float(ml_a) if isinstance(ml_a, (int, float)) and ml_a != 0 else None,
                "spread_home_odds": float(sp_h) if isinstance(sp_h, (int, float)) and sp_h != 0 else -110.0,
                "spread_away_odds": float(sp_a) if isinstance(sp_a, (int, float)) and sp_a != 0 else -110.0,
                "live_home_spread": float(sp_val) if isinstance(sp_val, (int, float)) else None,
                "live_total": float(ou_val) if isinstance(ou_val, (int, float)) else None,
            }
        except Exception:
            continue
    return out


def run_audit() -> Dict[str, Any]:
    doc = json.loads(CARD_PATH.read_text(encoding="utf-8"))
    games_list = doc.get("games") or []
    live_odds = _fetch_espn_pickcenter_odds(games_list)
    rows: List[Dict[str, Any]] = []
    skew_flagged_count = 0
    approved_count = 0

    for g in games_list:
        matchup = str(g["matchup"])
        side_evals = g.get("side_evaluations") or []
        best = max(side_evals, key=lambda s: float(s.get("p_low_90", 0.0))) if side_evals else {}
        cand_side = str(best.get("side") or "AWAY")
        selection = str(best.get("selection") or f"{matchup} PASS")
        p_mean = float(best.get("p_mean", 0.50))
        p_lo = float(best.get("p_low_90", 0.48))
        p_hi = float(best.get("p_high_90", 0.52))
        lo = live_odds.get(matchup) or {}
        posted_home_spread = (
            float(lo["live_home_spread"])
            if lo.get("live_home_spread") is not None
            else -float(g.get("market_home_spread_fav", 0.0))
        )
        total = float(lo["live_total"]) if lo.get("live_total") is not None else float(g.get("market_total", 44.0))
        ml_h = lo.get("ml_home")
        ml_a = lo.get("ml_away")
        sp_h_odds = float(lo.get("spread_home_odds") or -110.0)
        sp_a_odds = float(lo.get("spread_away_odds") or -110.0)
        side_am = sp_h_odds if cand_side == "HOME" else sp_a_odds
        opp_am = sp_a_odds if cand_side == "HOME" else sp_h_odds

        receipt = evaluate_unified_stack_play(
            game_id=str(g["game_id"]),
            matchup=matchup,
            market="SPREAD",
            selection=selection,
            candidate_side=cand_side,
            side_american=side_am,
            opp_american=opp_am,
            p_situational_raw=p_mean,
            p_sit_low_90=p_lo,
            p_sit_high_90=p_hi,
            p_coach_sim=p_mean,
            p_coach_low_90=p_lo,
            p_coach_high_90=p_hi,
            posted_home_spread=posted_home_spread,
            market_total=total,
            ml_home_american=ml_h,
            ml_away_american=ml_a,
            environment=str(g.get("environment", "outdoor")),
        )
        if receipt["layer1_book_baseline"]["ml_spread_skew_flag"]:
            skew_flagged_count += 1
        if receipt["approved"]:
            approved_count += 1

        rows.append({
            "matchup": matchup,
            "environment": g.get("environment"),
            "card_decision": g.get("approved_selection"),
            "unified_decision": receipt["decision"],
            "best_side_evaluated": selection,
            "posted_home_spread": posted_home_spread,
            "ml_home": ml_h,
            "ml_away": ml_a,
            "ml_implied_home_spread": receipt["layer1_book_baseline"]["ml_implied_home_spread"],
            "ml_vs_spread_gap_pts": receipt["layer1_book_baseline"]["ml_vs_spread_gap_pts"],
            "ml_spread_skew_flag": receipt["layer1_book_baseline"]["ml_spread_skew_flag"],
            "coherence_status": receipt["layer3_coach_mind_fusion"]["coherence_status"],
            "firewall_warnings": receipt["layer4_lessons_firewall"]["warnings"],
            "firewall_vetoes": receipt["layer4_lessons_firewall"]["vetoes"],
            "effective_p_low_90": receipt["layer5_stage5_gate"]["effective_p_low_90"],
            "kelly_fraction": receipt["kelly_fraction"],
        })

    audit_doc = {
        "schema": "gse.week12_sunday_unified_stack_audit.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "games_audited": len(rows),
        "live_espn_mls_fetched": sum(1 for v in live_odds.values() if v.get("ml_home") is not None),
        "unified_approved_count": approved_count,
        "ml_spread_skew_flagged_count": skew_flagged_count,
        "rows": rows,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(audit_doc, indent=2) + "\n", encoding="utf-8")
    return audit_doc


if __name__ == "__main__":
    res = run_audit()
    print(json.dumps({
        "games_audited": res["games_audited"],
        "live_espn_mls_fetched": res["live_espn_mls_fetched"],
        "unified_approved_count": res["unified_approved_count"],
        "ml_spread_skew_flagged_count": res["ml_spread_skew_flagged_count"],
        "rows": [
            {
                "matchup": r["matchup"],
                "card": r["card_decision"],
                "unified": r["unified_decision"],
                "ml_gap": r["ml_vs_spread_gap_pts"],
                "coherence": r["coherence_status"],
                "warnings": r["firewall_warnings"],
            }
            for r in res["rows"]
        ],
    }, indent=2))
