#!/usr/bin/env python3
"""Build real 2026 NFL Layer 4/5 situational enrichment audit from nflverse schedules.

Zero-cost, market-relative validation over local `data/nflverse/schedules_2026.csv`
using `intelligence.situational.layer4_5_situational_features`.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.situational.layer4_5_situational_features import (  # noqa: E402
    enrich_schedule_dataframe,
)

DEFAULT_SCHEDULE_CSV = ROOT / "data" / "nflverse" / "schedules_2026.csv"
DEFAULT_OUT_JSON = (
    ROOT / "docs" / "predictions" / "research" / "2026-12-07" / "nfl_2026_layer4_5_situational_audit.json"
)


def _summarize_bucket(df: pd.DataFrame, mask: pd.Series) -> Dict[str, Any]:
    sub = df.loc[mask].copy()
    scheduled_n = int(len(sub))
    comp = sub.loc[sub["result"].notna()].copy()
    completed_n = int(len(comp))

    spread_comp = comp.loc[comp["spread_line"].notna()]
    home_covers = int((spread_comp["result"] > spread_comp["spread_line"]).sum())
    away_covers = int((spread_comp["result"] < spread_comp["spread_line"]).sum())
    spread_pushes = int((spread_comp["result"] == spread_comp["spread_line"]).sum())
    spread_decided = home_covers + away_covers
    home_cover_rate = round(home_covers / spread_decided, 4) if spread_decided > 0 else None

    total_comp = comp.loc[comp["total"].notna() & comp["total_line"].notna()]
    overs = int((total_comp["total"] > total_comp["total_line"]).sum())
    unders = int((total_comp["total"] < total_comp["total_line"]).sum())
    total_pushes = int((total_comp["total"] == total_comp["total_line"]).sum())
    total_decided = overs + unders
    over_rate = round(overs / total_decided, 4) if total_decided > 0 else None

    return {
        "scheduled_games": scheduled_n,
        "completed_games": completed_n,
        "home_covers": home_covers,
        "away_covers": away_covers,
        "spread_pushes": spread_pushes,
        "home_cover_rate_ex_push": home_cover_rate,
        "overs": overs,
        "unders": unders,
        "total_pushes": total_pushes,
        "over_rate_ex_push": over_rate,
    }


def build_layer4_5_audit(
    schedule_csv: Path = DEFAULT_SCHEDULE_CSV,
    season: int = 2026,
    out_json: Path = DEFAULT_OUT_JSON,
    write_output: bool = True,
) -> Dict[str, Any]:
    raw_df = pd.read_csv(schedule_csv)
    season_df = raw_df.loc[raw_df["season"] == int(season)].copy().reset_index(drop=True)
    if season_df.empty:
        raise ValueError(f"No rows found for season={season} in {schedule_csv}")

    enriched = enrich_schedule_dataframe(season_df)
    if enriched["travel_miles"].isna().any():
        bad = enriched.loc[enriched["travel_miles"].isna(), ["game_id", "away_team", "home_team"]].to_dict("records")
        raise ValueError(f"NaN travel_miles detected for season={season}: {bad}")

    reg_df = enriched.loc[enriched["game_type"] == "REG"].copy().reset_index(drop=True)
    eval_df = reg_df if not reg_df.empty else enriched

    buckets = {
        "all_regular_season_games": _summarize_bucket(eval_df, pd.Series(True, index=eval_df.index)),
        "early_body_clock_penalty": _summarize_bucket(eval_df, eval_df["early_body_clock_penalty"].fillna(False)),
        "is_high_altitude_venue": _summarize_bucket(eval_df, eval_df["is_high_altitude_venue"].fillna(False)),
        "away_short_week": _summarize_bucket(eval_df, eval_df["away_short_week"].fillna(False)),
        "home_short_week": _summarize_bucket(eval_df, eval_df["home_short_week"].fillna(False)),
        "away_off_bye": _summarize_bucket(eval_df, eval_df["away_off_bye"].fillna(False)),
        "home_off_bye": _summarize_bucket(eval_df, eval_df["home_off_bye"].fillna(False)),
        "rest_advantage_away_ge_3": _summarize_bucket(eval_df, eval_df["rest_advantage_away"] >= 3),
        "rest_advantage_home_ge_3": _summarize_bucket(eval_df, eval_df["rest_advantage_home"] >= 3),
        "is_divisional": _summarize_bucket(eval_df, eval_df["is_divisional"].fillna(False)),
        "eastward_travel": _summarize_bucket(eval_df, eval_df["travel_direction"] == "EASTWARD"),
        "westward_travel": _summarize_bucket(eval_df, eval_df["travel_direction"] == "WESTWARD"),
    }

    report: Dict[str, Any] = {
        "schema": "gse.layer4_5_situational_audit.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "season": int(season),
        "source_file": schedule_csv.name,
        "total_season_games": int(len(enriched)),
        "regular_season_games": int(len(eval_df)),
        "completed_regular_season_games": int(eval_df["result"].notna().sum()),
        "nan_travel_miles_count": int(enriched["travel_miles"].isna().sum()),
        "distinct_stadium_teams_mapped": int(
            len(set(enriched["away_team"].tolist()) | set(enriched["home_team"].tolist()))
        ),
        "buckets": buckets,
    }

    if write_output:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return report


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build 2026 Layer 4/5 NFL situational audit")
    parser.add_argument("--schedule-csv", type=Path, default=DEFAULT_SCHEDULE_CSV)
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    rep = build_layer4_5_audit(
        schedule_csv=args.schedule_csv,
        season=args.season,
        out_json=args.out_json,
        write_output=not args.dry_run,
    )
    print(
        f"[layer4_5_audit] season={rep['season']} games={rep['regular_season_games']} "
        f"completed={rep['completed_regular_season_games']} nan_travel={rep['nan_travel_miles_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
