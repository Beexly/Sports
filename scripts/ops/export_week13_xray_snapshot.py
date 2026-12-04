"""Export Week 13 NFL blueprint JSONs into a clean public TypeScript X-Ray module.

Produces pure-ASCII, paywall-safe public matchup intelligence for apps/web
without leaking paid member picks or banned internal pipeline terms.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_leaderboard_submission_packet import _ascii, _clean_dad_test_label, load_week_blueprints  # noqa: E402

REPO_ROOT = SCRIPT_DIR.parents[1]
DEFAULT_OUT_TS = REPO_ROOT / "apps" / "web" / "lib" / "matchups" / "week13-xray-snapshot.ts"


def _cashout_guidance(chaos_score: int) -> str:
    if chaos_score >= 65:
        return "High late-swing alert: consider scaling partial profits if your side leads in Q3 or early Q4."
    if chaos_score >= 45:
        return "Live variance spot: watch QB pressure and red-zone stalls before letting alt tickets ride."
    return "Low chaos profile: favor full-game edge stability unless key starters leave early."


def _recommended_angle(chaos_score: int, max_luck_gap: int, rank_gap: int, proj_total: float) -> str:
    if chaos_score >= 65:
        return "Early Cashout & Live Swing Watch"
    if rank_gap >= 20:
        return "Rushing & Trench Gap Player Props"
    if max_luck_gap >= 4:
        return "Turnover Regression & QB Interception Watch"
    if proj_total >= 47.0:
        return "1st Half Pace & Passing Milestone Angles"
    return "Safer Alternate Lines & Full-Game Stability"


def _crowd_label(weather: dict[str, Any], crowd_idx: float, crowd_z: float) -> str:
    if weather.get("is_dome"):
        return "Indoor Dome (Climate Controlled)"
    if crowd_z >= 0.8 or crowd_idx >= 0.4:
        return "Heavy Home Crowd Noise Spot"
    if crowd_z <= -0.8:
        return "Low Crowd Disruption"
    return "Standard Outdoor Stadium"


def _best_run_gap(raw: dict[str, Any]) -> dict[str, Any]:
    away = _ascii(raw["away"])
    home = _ascii(raw["home"])
    best: dict[str, Any] | None = None
    best_score = -999
    for atk, dfn, block_key in ((away, home, "away_trench"), (home, away, "home_trench")):
        trench = raw.get(block_key) or {}
        for lane in trench.get("lanes") or []:
            off_rank = int(lane.get("off_rank") or 16)
            def_rank = int(lane.get("def_rank") or 16)
            gap = def_rank - off_rank
            if gap > best_score:
                best_score = gap
                label = _ascii(lane.get("label") or "Inside Gap")
                best = {
                    "attackTeam": atk,
                    "defenseTeam": dfn,
                    "laneLabel": label,
                    "offRank": off_rank,
                    "defRank": def_rank,
                    "rankGap": gap,
                    "headline": f"{atk} {label} offense (#{off_rank}) attacks {dfn} run stop (#{def_rank})",
                }
    if best is not None:
        return best
    return {
        "attackTeam": home,
        "defenseTeam": away,
        "laneLabel": "Balanced Front",
        "offRank": 16,
        "defRank": 16,
        "rankGap": 0,
        "headline": f"Balanced trench front between {away} and {home}",
    }


def build_xray_games(blueprints_dir: Path) -> list[dict[str, Any]]:
    """Build all Week N X-Ray public records from deterministic blueprints."""
    base_rows = load_week_blueprints(blueprints_dir)
    by_id = {r["game_id"]: r for r in base_rows}
    out: list[dict[str, Any]] = []

    for bp_path in sorted(blueprints_dir.glob("*_blueprint.json")):
        raw = json.loads(bp_path.read_text(encoding="utf-8"))
        gid = _ascii(raw["game_id"])
        proj = by_id[gid]
        away = proj["away_team"]
        home = proj["home_team"]
        chaos_score = int(proj["chaos_score"])
        chaos_label = _ascii((raw.get("chaos") or {}).get("label") or "BALANCED")

        luck = raw.get("luck") or {}
        a_worth = int(luck.get("away_int_worthy") or 0)
        a_ints = int(luck.get("away_ints") or 0)
        h_worth = int(luck.get("home_int_worthy") or 0)
        h_ints = int(luck.get("home_ints") or 0)
        max_luck_gap = max(abs(a_worth - a_ints), abs(h_worth - h_ints))

        hidden = raw.get("hidden_edges") or {}
        a_clk = hidden.get("away_clock") or {}
        h_clk = hidden.get("home_clock") or {}
        a_iq = int(a_clk.get("iq") or 50)
        h_iq = int(h_clk.get("iq") or 50)
        a_coach = _ascii(a_clk.get("coach") or f"{away} Staff")
        h_coach = _ascii(h_clk.get("coach") or f"{home} Staff")

        run_gap = _best_run_gap(raw)
        weather = raw.get("weather") or {}
        a_paid = hidden.get("away_paid") or {}
        h_paid = hidden.get("home_paid") or {}

        story_bullets = [_ascii(b) for b in (raw.get("story_bullets") or [])[:3]]
        flip_triggers = [_ascii(t) for t in (raw.get("flip_triggers") or [])[:3]]

        share_url = f"https://www.galaxysportsedge.com/matchups?game={gid}"
        share_text = _ascii(
            f"{away} @ {home} X-Ray: Chaos {chaos_score}/100 ({chaos_label}) | "
            f"{run_gap['headline']} | "
            f"INT luck: {away} {a_worth}v{a_ints}, {home} {h_worth}v{h_ints}. "
            f"Full Week 13 scouting card: {share_url}"
        )
        if len(share_text) > 270:
            share_text = share_text[: 269 - len(share_url)].rstrip() + " " + share_url

        out.append({
            "gameId": gid,
            "away": away,
            "home": home,
            "awayName": proj["away_name"],
            "homeName": proj["home_name"],
            "dateLine": proj["kickoff_label"],
            "archetype": _clean_dad_test_label(raw.get("archetype") or "BALANCED MATCHUP"),
            "tempoLabel": _clean_dad_test_label(raw.get("tempo_label") or "BALANCED PACE"),
            "awayOffGrade": int(raw["away_off_grade"]),
            "awayDefGrade": int(raw["away_def_grade"]),
            "homeOffGrade": int(raw["home_off_grade"]),
            "homeDefGrade": int(raw["home_def_grade"]),
            "projAwayPts": proj["proj_away_pts"],
            "projHomePts": proj["proj_home_pts"],
            "projTotal": proj["proj_total"],
            "projHomeSpread": proj["proj_home_spread"],
            "chaosScore": chaos_score,
            "chaosLabel": chaos_label,
            "cashoutGuidance": _cashout_guidance(chaos_score),
            "turnoverLuck": {
                "awayIntWorthy": a_worth,
                "awayInts": a_ints,
                "homeIntWorthy": h_worth,
                "homeInts": h_ints,
                "maxGap": max_luck_gap,
                "headline": (
                    f"{away}: {a_worth} turnover-worthy throws vs {a_ints} actual INTs; "
                    f"{home}: {h_worth} vs {h_ints} actual INTs."
                ),
            },
            "runGapEdge": run_gap,
            "clockEdge": {
                "awayCoach": a_coach,
                "awayIq": a_iq,
                "homeCoach": h_coach,
                "homeIq": h_iq,
                "headline": f"Final-2-Min Clock IQ (50=Avg): {a_coach} {a_iq} vs {h_coach} {h_iq}",
            },
            "environment": {
                "roofLabel": _ascii(weather.get("roof_label") or "OUTDOOR"),
                "windMph": round(float(weather.get("wind_avg_mph") or 0.0), 1),
                "tempF": round(float(weather.get("temp_avg_f") or 70.0), 1),
                "crowdStadium": _ascii(hidden.get("crowd_stadium") or f"{home} Stadium"),
                "crowdLabel": _crowd_label(
                    weather,
                    float(hidden.get("crowd_noise_idx") or 0.0),
                    float(hidden.get("crowd_z") or 0.0),
                ),
                "awayHealthyPct": int(round(float(a_paid.get("on_field_pct") or 85.0))),
                "homeHealthyPct": int(round(float(h_paid.get("on_field_pct") or 85.0))),
            },
            "recommendedMarketAngle": _recommended_angle(
                chaos_score,
                max_luck_gap,
                int(run_gap["rankGap"]),
                float(proj["proj_total"]),
            ),
            "storyBullets": story_bullets,
            "flipTriggers": flip_triggers,
            "shareCardText": share_text,
        })
    return out


def render_ts_module(games: list[dict[str, Any]]) -> str:
    payload = _ascii(json.dumps(games, indent=2))
    return (
        "/**\n"
        " * Generated Week 13 public Matchup X-Ray snapshot (environment & edges only).\n"
        " * Generated by scripts/ops/export_week13_xray_snapshot.py -- zero paid picks leaked.\n"
        " */\n\n"
        "export interface Week13XrayGame {\n"
        "  readonly gameId: string;\n"
        "  readonly away: string;\n"
        "  readonly home: string;\n"
        "  readonly awayName: string;\n"
        "  readonly homeName: string;\n"
        "  readonly dateLine: string;\n"
        "  readonly archetype: string;\n"
        "  readonly tempoLabel: string;\n"
        "  readonly awayOffGrade: number;\n"
        "  readonly awayDefGrade: number;\n"
        "  readonly homeOffGrade: number;\n"
        "  readonly homeDefGrade: number;\n"
        "  readonly projAwayPts: number;\n"
        "  readonly projHomePts: number;\n"
        "  readonly projTotal: number;\n"
        "  readonly projHomeSpread: number;\n"
        "  readonly chaosScore: number;\n"
        "  readonly chaosLabel: string;\n"
        "  readonly cashoutGuidance: string;\n"
        "  readonly turnoverLuck: {\n"
        "    readonly awayIntWorthy: number;\n"
        "    readonly awayInts: number;\n"
        "    readonly homeIntWorthy: number;\n"
        "    readonly homeInts: number;\n"
        "    readonly maxGap: number;\n"
        "    readonly headline: string;\n"
        "  };\n"
        "  readonly runGapEdge: {\n"
        "    readonly attackTeam: string;\n"
        "    readonly defenseTeam: string;\n"
        "    readonly laneLabel: string;\n"
        "    readonly offRank: number;\n"
        "    readonly defRank: number;\n"
        "    readonly rankGap: number;\n"
        "    readonly headline: string;\n"
        "  };\n"
        "  readonly clockEdge: {\n"
        "    readonly awayCoach: string;\n"
        "    readonly awayIq: number;\n"
        "    readonly homeCoach: string;\n"
        "    readonly homeIq: number;\n"
        "    readonly headline: string;\n"
        "  };\n"
        "  readonly environment: {\n"
        "    readonly roofLabel: string;\n"
        "    readonly windMph: number;\n"
        "    readonly tempF: number;\n"
        "    readonly crowdStadium: string;\n"
        "    readonly crowdLabel: string;\n"
        "    readonly awayHealthyPct: number;\n"
        "    readonly homeHealthyPct: number;\n"
        "  };\n"
        "  readonly recommendedMarketAngle: string;\n"
        "  readonly storyBullets: readonly string[];\n"
        "  readonly flipTriggers: readonly string[];\n"
        "  readonly shareCardText: string;\n"
        "}\n\n"
        f"export const WEEK13_XRAY_GAMES: readonly Week13XrayGame[] = {payload} as const;\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Week 13 X-Ray snapshot for web UI")
    parser.add_argument(
        "--blueprints-dir",
        type=Path,
        default=REPO_ROOT / "reports" / "game-blueprints" / "week13",
    )
    parser.add_argument("--out-ts", type=Path, default=DEFAULT_OUT_TS)
    args = parser.parse_args()

    games = build_xray_games(args.blueprints_dir)
    args.out_ts.parent.mkdir(parents=True, exist_ok=True)
    args.out_ts.write_text(render_ts_module(games), encoding="utf-8", newline="\n")
    print(f"Exported {len(games)} games -> {args.out_ts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
