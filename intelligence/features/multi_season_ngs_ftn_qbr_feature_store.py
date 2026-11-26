"""Strictly causal multi-season + NGS/FTN/PFR AdvStats/Snap-Velocity/DVP feature store.

Every rolling metric, opponent Defense-vs-Position (DVP) adjustment, PFR defensive
efficiency, FTN charting tendency, and snap-velocity calculation enforces strict
temporal causality (`week < W` within a season, and overall `(season, week) <=
as-of cutoff`). Zero future data leakage.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team
from intelligence.features.spatial_tracking_graph_physics import compute_receiver_separation_graph_features

_STAT_LAG_COLS: tuple[str, ...] = (
    "receiving_yards",
    "receptions",
    "targets",
    "rushing_yards",
    "carries",
    "passing_yards",
    "completions",
    "attempts",
    "offense_pct",
    "target_share",
    "air_yards_share",
    "avg_separation",
    "avg_cushion",
    "avg_yac_above_expectation",
    "percent_share_of_intended_air_yards",
    "rush_yards_over_expected_per_att",
    "percent_attempts_gte_eight_defenders",
    "rushing_yards_before_contact_avg",
    "avg_time_to_throw",
    "avg_intended_air_yards",
    "completion_percentage_above_expectation",
    # Causal nflverse ff_opportunity expected volume & regression diffs
    "rec_yards_gained_exp",
    "rec_yards_gained_diff",
    "receptions_exp",
    "receptions_diff",
    "rush_yards_gained_exp",
    "rush_yards_gained_diff",
    "pass_yards_gained_exp",
    "pass_yards_gained_diff",
    "pass_completions_exp",
    "total_touchdown_exp",
    "total_fantasy_points_exp",
    "total_fantasy_points_diff",
)

_FF_OPP_COLS: tuple[str, ...] = (
    "rec_yards_gained_exp",
    "rec_yards_gained_diff",
    "receptions_exp",
    "receptions_diff",
    "rush_yards_gained_exp",
    "rush_yards_gained_diff",
    "pass_yards_gained_exp",
    "pass_yards_gained_diff",
    "pass_completions_exp",
    "total_touchdown_exp",
    "total_fantasy_points_exp",
    "total_fantasy_points_diff",
)


def load_multi_season_ats_priors(
    repo_root: Path,
    min_season: int = 2019,
    max_season: int = 2025,
) -> dict[str, Any]:
    """Compute historical regular-season ATS home-cover priors split by dome vs outdoor."""
    sched_p = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    df = pd.read_csv(sched_p, low_memory=False)
    mask = (
        (df["game_type"] == "REG")
        & (pd.to_numeric(df["season"], errors="coerce") >= int(min_season))
        & (pd.to_numeric(df["season"], errors="coerce") <= int(max_season))
        & df["home_score"].notna()
        & df["away_score"].notna()
        & df["spread_line"].notna()
    )
    sub = df.loc[mask].copy()
    sub["is_dome"] = sub["roof"].fillna("").astype(str).str.lower().isin({"dome", "closed"}).astype(int)
    sp = pd.to_numeric(sub["spread_line"], errors="coerce")
    mvs = (pd.to_numeric(sub["home_score"], errors="coerce") - pd.to_numeric(sub["away_score"], errors="coerce")) - sp
    sub["mvs"] = mvs
    sub = sub.loc[sub["mvs"].abs() > 1e-6].copy()

    out_sub = sub[sub["is_dome"] == 0]
    dome_sub = sub[sub["is_dome"] == 1]
    return {
        "min_season": int(min_season),
        "max_season": int(max_season),
        "outdoor_home_cover_rate": round(float((out_sub["mvs"] > 0).mean()), 6) if len(out_sub) else 0.4884,
        "outdoor_n": int(len(out_sub)),
        "dome_home_cover_rate": round(float((dome_sub["mvs"] > 0).mean()), 6) if len(dome_sub) else 0.4852,
        "dome_n": int(len(dome_sub)),
    }


def load_2025_team_epa_priors(repo_root: Path) -> dict[str, dict[str, float]]:
    """Compute per-team 2025 offensive and defensive EPA/play Bayesian priors."""
    st_p = repo_root / "data" / "nflverse" / "stats_team_week_2025.parquet"
    if not st_p.is_file():
        return {"off_epa": {}, "def_epa": {}}
    st = pd.read_parquet(st_p)
    st["team_n"] = st["team"].map(norm_team)
    st["opp_n"] = st["opponent_team"].map(norm_team)
    st["tot_epa"] = pd.to_numeric(st.get("passing_epa"), errors="coerce").fillna(0.0) + pd.to_numeric(
        st.get("rushing_epa"), errors="coerce"
    ).fillna(0.0)
    off_map = {str(k): float(v / 63.0) for k, v in st.groupby("team_n")["tot_epa"].mean().items()}
    def_map = {str(k): float(v / 63.0) for k, v in st.groupby("opp_n")["tot_epa"].mean().items()}
    return {"off_epa": off_map, "def_epa": def_map}


def load_causal_team_adv_def_by_week(
    repo_root: Path,
    season: int = 2026,
    max_week: int = 10,
) -> dict[tuple[int, str], dict[str, float]]:
    """Load per-(week, team) PFR defensive aggregates strictly through `max_week`."""
    live_p = repo_root / "data" / "nflverse" / "pbp" / "nflreadpy_live" / "pfr_def_2026_live.parquet"
    if int(season) == 2025:
        ad_p = repo_root / "data" / "nflverse" / "advstats_week_def_2025.parquet"
    else:
        ad_p = live_p if live_p.is_file() else (repo_root / "data" / "nflverse" / "advstats_week_def_2026_w1_w10.parquet")
    if not ad_p.is_file():
        return {}
    ad = pd.read_parquet(ad_p)
    ad = ad[(ad["season"] == int(season)) & (ad["week"] <= int(max_week))].copy()
    ad["team_n"] = ad["team"].map(norm_team)
    grp = ad.groupby(["week", "team_n"], as_index=False).agg(
        def_yds=("def_yards_allowed", "sum"),
        def_tgts=("def_targets", "sum"),
        def_cmps=("def_completions_allowed", "sum"),
        def_press=("def_pressures", "sum"),
        def_mt=("def_missed_tackles", "sum"),
        def_tkl=("def_tackles_combined", "sum"),
    )
    out: dict[tuple[int, str], dict[str, float]] = {}
    for r in grp.itertuples(index=False):
        out[(int(r.week), str(r.team_n))] = {
            "def_yds": float(r.def_yds or 0.0),
            "def_tgts": float(r.def_tgts or 0.0),
            "def_cmps": float(r.def_cmps or 0.0),
            "def_press": float(r.def_press or 0.0),
            "def_mt": float(r.def_mt or 0.0),
            "def_tkl": float(r.def_tkl or 0.0),
        }
    return out


def _aggregate_pbp_week11_player_rows(repo_root: Path, existing_ps26: pd.DataFrame) -> pd.DataFrame:
    """Build Week 11 player_week rows from `pbp_2026_w1_w11.parquet` matched via player_id."""
    pbp_p = next(
        (
            p
            for p in (
                repo_root / "data" / "nflverse" / "pbp_2026_w1_w11.parquet",
                repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet",
                repo_root / "data" / "nflverse" / "cache_v6_full_deep" / "nflverse_releases" / "play_by_play_2026.parquet",
            )
            if p.is_file()
        ),
        None,
    )
    if pbp_p is None:
        return pd.DataFrame()
    cols = [
        "game_id", "week", "home_team", "away_team", "posteam", "defteam",
        "passer_player_id", "passer_player_name", "passing_yards", "pass_attempt", "complete_pass",
        "rusher_player_id", "rusher_player_name", "rushing_yards", "rush_attempt",
        "receiver_player_id", "receiver_player_name", "receiving_yards",
    ]
    pbp = pd.read_parquet(pbp_p, columns=cols)
    w11 = pbp[pbp["week"] == 11].copy()
    if w11.empty:
        return pd.DataFrame()

    # Map player_id -> (player_display_name, position) from prior 2026 weeks and players_master
    id_meta: dict[str, tuple[str, str]] = {}
    for r in existing_ps26[["player_id", "player_display_name", "position"]].dropna().drop_duplicates("player_id").itertuples(index=False):
        id_meta[str(r.player_id)] = (str(r.player_display_name), str(r.position))
    pm_p = repo_root / "data" / "nflverse" / "players_master.parquet"
    if pm_p.is_file():
        pm = pd.read_parquet(pm_p, columns=["gsis_id", "display_name", "position"])
        for r in pm.dropna(subset=["gsis_id", "display_name", "position"]).itertuples(index=False):
            id_meta.setdefault(str(r.gsis_id), (str(r.display_name), str(r.position)))

    agg_map: dict[tuple[str, str, str, str], dict[str, float]] = {}

    def _slot(pid: str, pname: str, tm: str, opp: str) -> dict[str, float]:
        k = (pid, pname, norm_team(tm), norm_team(opp))
        if k not in agg_map:
            agg_map[k] = {
                "completions": 0.0, "attempts": 0.0, "passing_yards": 0.0,
                "carries": 0.0, "rushing_yards": 0.0,
                "targets": 0.0, "receptions": 0.0, "receiving_yards": 0.0,
                "game_id": "",
            }
        return agg_map[k]

    p_pass = w11[w11["passer_player_id"].notna()]
    for r in p_pass.groupby(["passer_player_id", "passer_player_name", "posteam", "defteam", "game_id"], as_index=False).agg(
        completions=("complete_pass", "sum"), attempts=("pass_attempt", "sum"), passing_yards=("passing_yards", "sum")
    ).itertuples(index=False):
        sl = _slot(str(r.passer_player_id), str(r.passer_player_name), str(r.posteam), str(r.defteam))
        sl["completions"] += float(r.completions or 0.0)
        sl["attempts"] += float(r.attempts or 0.0)
        sl["passing_yards"] += float(r.passing_yards or 0.0)
        sl["game_id"] = str(r.game_id)

    p_rush = w11[w11["rusher_player_id"].notna()]
    for r in p_rush.groupby(["rusher_player_id", "rusher_player_name", "posteam", "defteam", "game_id"], as_index=False).agg(
        carries=("rush_attempt", "sum"), rushing_yards=("rushing_yards", "sum")
    ).itertuples(index=False):
        sl = _slot(str(r.rusher_player_id), str(r.rusher_player_name), str(r.posteam), str(r.defteam))
        sl["carries"] += float(r.carries or 0.0)
        sl["rushing_yards"] += float(r.rushing_yards or 0.0)
        sl["game_id"] = str(r.game_id)

    p_rec = w11[w11["receiver_player_id"].notna()]
    for r in p_rec.groupby(["receiver_player_id", "receiver_player_name", "posteam", "defteam", "game_id"], as_index=False).agg(
        targets=("pass_attempt", "sum"), receptions=("complete_pass", "sum"), receiving_yards=("receiving_yards", "sum")
    ).itertuples(index=False):
        sl = _slot(str(r.receiver_player_id), str(r.receiver_player_name), str(r.posteam), str(r.defteam))
        sl["targets"] += float(r.targets or 0.0)
        sl["receptions"] += float(r.receptions or 0.0)
        sl["receiving_yards"] += float(r.receiving_yards or 0.0)
        sl["game_id"] = str(r.game_id)

    rows = []
    for (pid, pshort, tm_n, opp_n, ), vals in agg_map.items():
        disp, pos = id_meta.get(pid, (pshort, "WR" if vals["targets"] > vals["carries"] else ("QB" if vals["attempts"] > 0 else "RB")))
        if pos not in {"WR", "TE", "RB", "QB"}:
            continue
        rows.append({
            "player_id": pid,
            "player_name": pshort,
            "player_display_name": disp,
            "position": pos,
            "season": 2026,
            "week": 11,
            "season_type": "REG",
            "game_id": vals["game_id"],
            "team": tm_n,
            "opponent_team": opp_n,
            "completions": vals["completions"],
            "attempts": vals["attempts"],
            "passing_yards": vals["passing_yards"],
            "carries": vals["carries"],
            "rushing_yards": vals["rushing_yards"],
            "targets": vals["targets"],
            "receptions": vals["receptions"],
            "receiving_yards": vals["receiving_yards"],
            "target_share": np.nan,
            "air_yards_share": np.nan,
        })
    return pd.DataFrame(rows)


def _load_raw_merged_tables(repo_root: Path, max_season: int = 2026, max_week: int = 10) -> pd.DataFrame:
    """Load and join 2025-2026 player-week stats, snaps, NGS, AdvStats, FTN, ff_opportunity, and schedules."""
    live_dir = repo_root / "data" / "nflverse" / "pbp" / "nflreadpy_live"
    parts: list[pd.DataFrame] = []
    p25 = repo_root / "data" / "nflverse" / "stats_player_week_2025.parquet"
    if p25.is_file() and int(max_season) >= 2025:
        parts.append(pd.read_parquet(p25))
    live_ps26 = live_dir / "player_stats_2026_live.parquet"
    if int(max_season) >= 2026:
        if live_ps26.is_file():
            ps26_df = pd.read_parquet(live_ps26)
            parts.append(ps26_df[ps26_df["week"] <= int(max_week)])
        else:
            p26 = repo_root / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet"
            ps26_df = pd.read_parquet(p26) if p26.is_file() else pd.DataFrame()
            if not ps26_df.empty:
                parts.append(ps26_df[ps26_df["week"] <= min(10, int(max_week))])
                if int(max_week) >= 11:
                    w11_df = _aggregate_pbp_week11_player_rows(repo_root, ps26_df)
                    if not w11_df.empty:
                        parts.append(w11_df)

    if not parts:
        return pd.DataFrame()
    ps = pd.concat(parts, ignore_index=True)
    asof_mask = (ps["season"] < int(max_season)) | ((ps["season"] == int(max_season)) & (ps["week"] <= int(max_week)))
    ps = ps.loc[asof_mask & (ps["season_type"] == "REG") & (ps["position"].isin(["WR", "TE", "RB", "QB"]))].copy()
    ps["nk"] = ps["player_display_name"].map(norm_player)
    ps["team_n"] = ps["team"].map(norm_team)
    ps["opp_n"] = ps["opponent_team"].map(norm_team)

    # Causal merge with nflverse ff_opportunity expected yards/receptions/TDs (strictly filtered <= max_week)
    opp_parts: list[pd.DataFrame] = []
    for fname, szn in (("ff_opportunity_2025.parquet", 2025), ("ff_opportunity_2026.parquet", 2026)):
        op_p = live_dir / fname
        if op_p.is_file() and szn <= int(max_season):
            odf = pd.read_parquet(op_p)
            odf = odf[odf["season"] == szn].copy()
            odf["week"] = pd.to_numeric(odf["week"], errors="coerce")
            if szn == int(max_season):
                odf = odf[odf["week"] <= int(max_week)]
            opp_parts.append(odf)
    if opp_parts:
        opp_all = pd.concat(opp_parts, ignore_index=True)
        keep_opp = [c for c in _FF_OPP_COLS if c in opp_all.columns]
        if keep_opp:
            opp_all["week"] = pd.to_numeric(opp_all["week"], errors="coerce").astype("Int64")
            opp_by_id = (
                opp_all.dropna(subset=["player_id", "week"])
                .groupby(["season", "week", "player_id"], as_index=False)[keep_opp]
                .mean(numeric_only=True)
            )
            ps = ps.merge(opp_by_id, on=["season", "week", "player_id"], how="left")
            if "full_name" in opp_all.columns and "posteam" in opp_all.columns:
                opp_all["nk"] = opp_all["full_name"].map(norm_player)
                opp_all["team_n"] = opp_all["posteam"].map(norm_team)
                opp_by_nk = (
                    opp_all.dropna(subset=["week"])
                    .groupby(["season", "week", "nk", "team_n"], as_index=False)[keep_opp]
                    .mean(numeric_only=True)
                )
                ps = ps.merge(opp_by_nk, on=["season", "week", "nk", "team_n"], how="left", suffixes=("", "_nk"))
                for c in keep_opp:
                    fb = f"{c}_nk"
                    if fb in ps.columns:
                        ps[c] = ps[c].combine_first(ps[fb])
                        ps = ps.drop(columns=[fb])
    for c in _FF_OPP_COLS:
        if c not in ps.columns:
            ps[c] = np.nan

    # Snap counts (prefer live 2026 W1-W11 cache when available)
    sn_parts = []
    sn26_p = (live_dir / "snap_counts_2026_live.parquet") if (live_dir / "snap_counts_2026_live.parquet").is_file() else (repo_root / "data" / "nflverse" / "snap_counts_2026_w1_w10.parquet")
    for sp, szn in ((repo_root / "data" / "nflverse" / "snap_counts_2025.parquet", 2025), (sn26_p, 2026)):
        if sp.is_file() and szn <= int(max_season):
            sdf = pd.read_parquet(sp)
            if szn == int(max_season):
                sdf = sdf[sdf["week"] <= int(max_week)]
            sn_parts.append(sdf)
    if sn_parts:
        sn = pd.concat(sn_parts, ignore_index=True)
        sn["nk"] = sn["player"].map(norm_player)
        sn["team_n"] = sn["team"].map(norm_team)
        sn_map = sn.groupby(["season", "week", "nk", "team_n"], as_index=False)["offense_pct"].max()
        ps = ps.merge(sn_map, on=["season", "week", "nk", "team_n"], how="left")
    else:
        ps["offense_pct"] = np.nan

    # NGS Receiving, Rushing, Passing (2025 from archive + 2026 from live W1-W11 cache when available)
    for fname, live_fname, key_cols, val_cols in (
        (
            "ngs_receiving_2025_2026_w1_w10.parquet",
            "ngs_receiving_2026_live.parquet",
            ["season", "week", "nk"],
            ["avg_cushion", "avg_separation", "percent_share_of_intended_air_yards", "avg_yac_above_expectation"],
        ),
        (
            "ngs_rushing_2025_2026_w1_w10.parquet",
            "ngs_rushing_2026_live.parquet",
            ["season", "week", "nk"],
            ["efficiency", "percent_attempts_gte_eight_defenders", "rush_yards_over_expected_per_att", "avg_time_to_los"],
        ),
        (
            "ngs_passing_2025_2026_w1_w10.parquet",
            "ngs_passing_2026_live.parquet",
            ["season", "week", "nk"],
            ["avg_time_to_throw", "avg_intended_air_yards", "completion_percentage_above_expectation"],
        ),
    ):
        np_path = repo_root / "data" / "nflverse" / fname
        lp_path = live_dir / live_fname
        n_frames: list[pd.DataFrame] = []
        if lp_path.is_file():
            if np_path.is_file():
                arch = pd.read_parquet(np_path)
                n_frames.append(arch[arch["season"] < 2026])
            if int(max_season) >= 2026:
                l_df = pd.read_parquet(lp_path)
                n_frames.append(l_df[l_df["season"] == 2026])
        elif np_path.is_file():
            n_frames.append(pd.read_parquet(np_path))
        if n_frames:
            ndf = pd.concat(n_frames, ignore_index=True)
            ndf = ndf[(ndf["week"] > 0) & ((ndf["season"] < int(max_season)) | ((ndf["season"] == int(max_season)) & (ndf["week"] <= int(max_week))))].copy()
            ndf["nk"] = ndf["player_display_name"].map(norm_player)
            ndf_wk = ndf.groupby(key_cols, as_index=False)[val_cols].mean()
            ps = ps.merge(ndf_wk, on=key_cols, how="left")

    # PFR AdvStats Rush (prefer live 2026 W1-W11 cache when available)
    ar_parts = []
    ar26_p = (live_dir / "pfr_rush_2026_live.parquet") if (live_dir / "pfr_rush_2026_live.parquet").is_file() else (repo_root / "data" / "nflverse" / "advstats_week_rush_2026_w1_w10.parquet")
    for arp, szn in ((repo_root / "data" / "nflverse" / "advstats_week_rush_2025.parquet", 2025), (ar26_p, 2026)):
        if arp.is_file() and szn <= int(max_season):
            ard = pd.read_parquet(arp)
            if szn == int(max_season):
                ard = ard[ard["week"] <= int(max_week)]
            ar_parts.append(ard)
    if ar_parts:
        ar = pd.concat(ar_parts, ignore_index=True)
        ar["nk"] = ar["pfr_player_name"].map(norm_player)
        ar_wk = ar.groupby(["season", "week", "nk"], as_index=False)[
            ["rushing_yards_before_contact_avg", "rushing_yards_after_contact_avg", "rushing_broken_tackles"]
        ].mean()
        ps = ps.merge(ar_wk, on=["season", "week", "nk"], how="left")

    # Schedule lines & weather
    sched_p = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    if sched_p.is_file():
        sched = pd.read_csv(sched_p, low_memory=False)
        sched = sched[(sched["season"].isin([2025, 2026])) & (sched["game_type"] == "REG")].copy()
        sched["home_n"] = sched["home_team"].map(norm_team)
        sched["away_n"] = sched["away_team"].map(norm_team)
        sched["is_dome"] = sched["roof"].fillna("").astype(str).str.lower().isin({"dome", "closed"}).astype(float)
        sched["wind_c"] = np.where(sched["is_dome"] == 1, 0.0, pd.to_numeric(sched["wind"], errors="coerce").fillna(6.0))
        ts_rows = []
        for r in sched.itertuples(index=False):
            tot = float(r.total_line) if pd.notna(r.total_line) else 45.0
            sp = float(r.spread_line) if pd.notna(r.spread_line) else 0.0
            ts_rows.append({"season": int(r.season), "week": int(r.week), "team_n": r.home_n, "opp_n": r.away_n, "implied_pts": 0.5 * (tot + sp), "team_spread": sp, "total_line": tot, "is_dome": r.is_dome, "wind_c": r.wind_c})
            ts_rows.append({"season": int(r.season), "week": int(r.week), "team_n": r.away_n, "opp_n": r.home_n, "implied_pts": 0.5 * (tot - sp), "team_spread": -sp, "total_line": tot, "is_dome": r.is_dome, "wind_c": r.wind_c})
        tm_sched = pd.DataFrame(ts_rows).drop_duplicates(subset=["season", "week", "team_n", "opp_n"])
        ps = ps.merge(tm_sched, on=["season", "week", "team_n", "opp_n"], how="left")

    # Optional lagged FTN charting features (prefer live W1-W11 cache when available)
    ftn_parts = []
    ftn26_p = (live_dir / "ftn_charting_2026_live.parquet") if (live_dir / "ftn_charting_2026_live.parquet").is_file() else (repo_root / "data" / "nflverse" / "ftn_charting_2026_w1_w10.parquet")
    for fp, szn in ((repo_root / "data" / "nflverse" / "ftn_charting_2025.parquet", 2025), (ftn26_p, 2026)):
        if fp.is_file() and szn <= int(max_season):
            fdf = pd.read_parquet(
                fp,
                columns=["nflverse_game_id", "season", "week", "n_defense_box", "is_motion", "is_play_action", "n_blitzers"],
            )
            if szn == int(max_season):
                fdf = fdf[fdf["week"] <= int(max_week)]
            ftn_parts.append(fdf)
    if ftn_parts:
        ftn = pd.concat(ftn_parts, ignore_index=True)
        ftn["blitz_flag"] = (pd.to_numeric(ftn["n_blitzers"], errors="coerce").fillna(0) >= 5).astype(float)
        ftn_gm = ftn.groupby(["season", "week", "nflverse_game_id"], as_index=False).agg(
            ftn_game_box=("n_defense_box", "mean"),
            ftn_game_motion=("is_motion", "mean"),
            ftn_game_pa=("is_play_action", "mean"),
            ftn_game_blitz=("blitz_flag", "mean"),
        ).rename(columns={"nflverse_game_id": "game_id"})
        ps = ps.merge(ftn_gm, on=["season", "week", "game_id"], how="left")

    return ps.sort_values(["season", "week", "nk"]).reset_index(drop=True)


def build_causal_player_week_frame(
    repo_root: Path,
    max_season: int = 2026,
    max_week: int = 10,
) -> pd.DataFrame:
    """Build strictly lagged `(season, player, week)` feature frame with zero future leakage."""
    df = _load_raw_merged_tables(repo_root, max_season=max_season, max_week=max_week)
    if df.empty:
        return df

    # Causal lagged Opponent DVP per (season, week, opp_n, position) using strictly week < W
    opp_pos = df.groupby(["season", "week", "opp_n", "position"], as_index=False).agg(
        opp_rec_yds=("receiving_yards", "sum"),
        opp_recs=("receptions", "sum"),
        opp_rush_yds=("rushing_yards", "sum"),
        opp_carries=("carries", "sum"),
        opp_pass_yds=("passing_yards", "sum"),
        opp_comps=("completions", "sum"),
    ).sort_values(["season", "opp_n", "position", "week"])
    opp_stat_cols = ["opp_rec_yds", "opp_recs", "opp_rush_yds", "opp_carries", "opp_pass_yds", "opp_comps"]
    opp_sh = opp_pos.groupby(["season", "opp_n", "position"], sort=False)[opp_stat_cols].shift(1)
    opp_lags = (
        opp_sh.groupby([opp_pos["season"], opp_pos["opp_n"], opp_pos["position"]], sort=False)
        .expanding()
        .mean()
        .reset_index(level=[0, 1, 2], drop=True)
        .sort_index()
        .add_prefix("lag_")
    )
    opp_pos = pd.concat([opp_pos, opp_lags], axis=1)
    lg_pos = opp_pos.groupby(["season", "week", "position"])[
        ["lag_opp_rec_yds", "lag_opp_recs", "lag_opp_rush_yds", "lag_opp_carries", "lag_opp_pass_yds", "lag_opp_comps"]
    ].transform("mean")
    for c, nm in (
        ("opp_rec_yds", "dvp_rec"),
        ("opp_recs", "dvp_recs"),
        ("opp_rush_yds", "dvp_rush"),
        ("opp_carries", "dvp_carries"),
        ("opp_pass_yds", "dvp_pass"),
        ("opp_comps", "dvp_comps"),
    ):
        opp_pos[nm] = (opp_pos[f"lag_{c}"] / lg_pos[f"lag_{c}"].clip(lower=1.0)).fillna(1.0)

    df = df.merge(
        opp_pos[["season", "week", "opp_n", "position", "dvp_rec", "dvp_recs", "dvp_rush", "dvp_carries", "dvp_pass", "dvp_comps"]],
        on=["season", "week", "opp_n", "position"],
        how="left",
    )

    # Causal lagged Opponent PFR Defensive stats strictly from week < W
    live_dir = repo_root / "data" / "nflverse" / "pbp" / "nflreadpy_live"
    ad26_p = (live_dir / "pfr_def_2026_live.parquet") if (live_dir / "pfr_def_2026_live.parquet").is_file() else (repo_root / "data" / "nflverse" / "advstats_week_def_2026_w1_w10.parquet")
    ad_parts = []
    for adp, szn in ((repo_root / "data" / "nflverse" / "advstats_week_def_2025.parquet", 2025), (ad26_p, 2026)):
        if adp.is_file() and szn <= int(max_season):
            adf = pd.read_parquet(adp)
            if szn == int(max_season):
                adf = adf[adf["week"] <= int(max_week)]
            ad_parts.append(adf)
    if ad_parts:
        ad = pd.concat(ad_parts, ignore_index=True)
        ad["team_n"] = ad["team"].map(norm_team)
        ad_tm_wk = ad.groupby(["season", "week", "team_n"], as_index=False).agg(
            def_yds=("def_yards_allowed", "sum"),
            def_tgts=("def_targets", "sum"),
            def_cmps=("def_completions_allowed", "sum"),
            def_press=("def_pressures", "sum"),
            def_mt=("def_missed_tackles", "sum"),
            def_tkl=("def_tackles_combined", "sum"),
        ).sort_values(["season", "team_n", "week"]).reset_index(drop=True)
        ad_tm_wk["gp_d"] = ad_tm_wk.groupby(["season", "team_n"], sort=False).cumcount()
        ad_stat_cols = ["def_yds", "def_tgts", "def_cmps", "def_press", "def_mt", "def_tkl"]
        ad_sh = ad_tm_wk.groupby(["season", "team_n"], sort=False)[ad_stat_cols].shift(1)
        ad_cums = ad_sh.groupby([ad_tm_wk["season"], ad_tm_wk["team_n"]], sort=False).cumsum().add_prefix("cum_")
        ad_tm_wk = pd.concat([ad_tm_wk, ad_cums], axis=1)
        ad_tm_wk["opp_ypt"] = ((ad_tm_wk["cum_def_yds"] + 350.0) / (ad_tm_wk["cum_def_tgts"] + 50.0)).fillna(7.0)
        ad_tm_wk["opp_cmp"] = ((ad_tm_wk["cum_def_cmps"] + 32.0) / (ad_tm_wk["cum_def_tgts"] + 50.0)).fillna(0.64)
        ad_tm_wk["opp_press_pg"] = ((ad_tm_wk["cum_def_press"] + 36.0) / (ad_tm_wk["gp_d"] + 3.0)).fillna(12.0)
        ad_tm_wk["opp_mt"] = ((ad_tm_wk["cum_def_mt"] + 5.0) / (ad_tm_wk["cum_def_tkl"] + 50.0)).fillna(0.10)
        df = df.merge(
            ad_tm_wk[["season", "week", "team_n", "opp_ypt", "opp_cmp", "opp_press_pg", "opp_mt"]].rename(columns={"team_n": "opp_n"}),
            on=["season", "week", "opp_n"],
            how="left",
        )
    else:
        df["opp_ypt"] = 7.0
        df["opp_cmp"] = 0.64
        df["opp_press_pg"] = 12.0
        df["opp_mt"] = 0.10

    df["opp_ypt"] = df["opp_ypt"].fillna(7.0)
    df["opp_cmp"] = df["opp_cmp"].fillna(0.64)
    df["opp_press_pg"] = df["opp_press_pg"].fillna(12.0)
    df["opp_mt"] = df["opp_mt"].fillna(0.10)

    # Strictly shifted per-player expanding/rolling metrics within season (zero week-W leakage)
    df = df.sort_values(["season", "nk", "week"]).reset_index(drop=True)
    present_lag_cols = [col for col in _STAT_LAG_COLS if col in df.columns]
    if present_lag_cols:
        sh = df.groupby(["season", "nk"], sort=False)[present_lag_cols].shift(1)
        g_sh = sh.groupby([df["season"], df["nk"]], sort=False)
        szn_df = g_sh.expanding().mean().reset_index(level=[0, 1], drop=True).sort_index().add_prefix("szn_")
        l3_df = g_sh.rolling(3, min_periods=1).mean().reset_index(level=[0, 1], drop=True).sort_index().add_prefix("l3_")
        med_df = g_sh.expanding().median().reset_index(level=[0, 1], drop=True).sort_index().add_prefix("med_")
        df = pd.concat([df, szn_df, l3_df, med_df], axis=1)
    df["lag_gp"] = df.groupby(["season", "nk"], sort=False).cumcount()

    # Causal team-level FTN charting tendencies strictly lagged by 1 week
    if "ftn_game_motion" in df.columns:
        tm_ftn = df[["season", "week", "team_n", "ftn_game_box", "ftn_game_motion", "ftn_game_pa", "ftn_game_blitz"]].drop_duplicates(
            subset=["season", "week", "team_n"]
        ).sort_values(["season", "team_n", "week"]).reset_index(drop=True)
        ftn_cols = ["ftn_game_motion", "ftn_game_pa", "ftn_game_box", "ftn_game_blitz"]
        ftn_sh = tm_ftn.groupby(["season", "team_n"], sort=False)[ftn_cols].shift(1)
        ftn_lags = (
            ftn_sh.groupby([tm_ftn["season"], tm_ftn["team_n"]], sort=False)
            .expanding()
            .mean()
            .reset_index(level=[0, 1], drop=True)
            .sort_index()
            .rename(
                columns={
                    "ftn_game_motion": "lag_tm_motion",
                    "ftn_game_pa": "lag_tm_pa",
                    "ftn_game_box": "lag_opp_box",
                    "ftn_game_blitz": "lag_opp_blitz",
                }
            )
        )
        tm_ftn = pd.concat([tm_ftn, ftn_lags], axis=1)
        df = df.merge(tm_ftn[["season", "week", "team_n", "lag_tm_motion", "lag_tm_pa"]], on=["season", "week", "team_n"], how="left")
        df = df.merge(
            tm_ftn[["season", "week", "team_n", "lag_opp_box", "lag_opp_blitz"]].rename(columns={"team_n": "opp_n"}),
            on=["season", "week", "opp_n"],
            how="left",
        )

    extra_cols = {
        "snap_vel": (df["l3_offense_pct"] - df["szn_offense_pct"]).fillna(0.0),
        "separation_control_index": pd.Series(
            [
                compute_receiver_separation_graph_features(s_sep, s_cush, s_ttt, s_box, s_yac)["separation_control_index"]
                for s_sep, s_cush, s_ttt, s_box, s_yac in zip(
                    df.get("szn_avg_separation", pd.Series(np.nan, index=df.index)),
                    df.get("szn_avg_cushion", pd.Series(np.nan, index=df.index)),
                    df.get("szn_avg_time_to_throw", pd.Series(np.nan, index=df.index)),
                    df.get("lag_opp_box", pd.Series(np.nan, index=df.index)),
                    df.get("szn_avg_yac_above_expectation", pd.Series(np.nan, index=df.index)),
                )
            ],
            index=df.index,
        ),
    }
    df = pd.concat([df, pd.DataFrame(extra_cols, index=df.index)], axis=1)
    return df.reset_index(drop=True)


def build_asof_player_and_defense_snapshots(
    repo_root: Path,
    season: int = 2026,
    as_of_week: int = 10,
) -> dict[str, Any]:
    """Build as-of snapshots of players, opponent DVP, and PFR defense strictly through `as_of_week`."""
    raw = _load_raw_merged_tables(repo_root, max_season=season, max_week=as_of_week)
    df_szn = raw[raw["season"] == int(season)].copy()
    if df_szn.empty:
        return {"season": int(season), "as_of_week": int(as_of_week), "players": {}, "dvp": {}, "adv_def": {}, "ftn": {}}

    # Opponent positional DVP through as_of_week
    opp_wk = df_szn.groupby(["opp_n", "position", "week"], as_index=False).agg(
        rec_yds=("receiving_yards", "sum"),
        recs=("receptions", "sum"),
        rush_yds=("rushing_yards", "sum"),
        carries=("carries", "sum"),
        pass_yds=("passing_yards", "sum"),
        comps=("completions", "sum"),
    )
    opp_avg = opp_wk.groupby(["opp_n", "position"], as_index=False).mean(numeric_only=True)
    lg_avg = opp_avg.groupby("position").mean(numeric_only=True)
    dvp_map: dict[tuple[str, str], dict[str, float]] = {}
    for r in opp_avg.itertuples(index=False):
        pos = str(r.position)
        dvp_map[(str(r.opp_n), pos)] = {
            "dvp_rec": float(r.rec_yds / max(1.0, float(lg_avg.loc[pos, "rec_yds"]))),
            "dvp_recs": float(r.recs / max(0.5, float(lg_avg.loc[pos, "recs"]))),
            "dvp_rush": float(r.rush_yds / max(1.0, float(lg_avg.loc[pos, "rush_yds"]))),
            "dvp_carries": float(r.carries / max(0.5, float(lg_avg.loc[pos, "carries"]))),
            "dvp_pass": float(r.pass_yds / max(1.0, float(lg_avg.loc[pos, "pass_yds"]))),
            "dvp_comps": float(r.comps / max(0.5, float(lg_avg.loc[pos, "comps"]))),
        }

    # PFR opponent defensive aggregates through min(as_of_week, 10)
    ad_wk_map = load_causal_team_adv_def_by_week(repo_root, season=season, max_week=as_of_week)
    ad_totals: dict[str, dict[str, float]] = {}
    for (wk, tm), vals in ad_wk_map.items():
        if wk > int(as_of_week):
            continue
        slot = ad_totals.setdefault(tm, {"def_yds": 0.0, "def_tgts": 0.0, "def_cmps": 0.0, "def_press": 0.0, "def_mt": 0.0, "def_tkl": 0.0, "gp": 0.0})
        for k in ("def_yds", "def_tgts", "def_cmps", "def_press", "def_mt", "def_tkl"):
            slot[k] += vals[k]
        slot["gp"] += 1.0
    adv_def_map = {
        tm: {
            "opp_ypt": float((v["def_yds"] + 350.0) / (v["def_tgts"] + 50.0)),
            "opp_cmp": float((v["def_cmps"] + 32.0) / (v["def_tgts"] + 50.0)),
            "opp_press_pg": float((v["def_press"] + 36.0) / (v["gp"] + 3.0)),
            "opp_mt": float((v["def_mt"] + 5.0) / (v["def_tkl"] + 50.0)),
        }
        for tm, v in ad_totals.items()
    }

    # Per-player snapshots excluding sub-22% injury-exit weeks when >= 1 healthy week exists
    players_map: dict[str, dict[str, Any]] = {}
    for nk, grp in df_szn.sort_values("week").groupby("nk"):
        gh = grp[grp["offense_pct"].fillna(1.0) >= 0.22]
        if gh.empty:
            gh = grp
        snap: dict[str, Any] = {
            "nk": str(nk),
            "display_name": str(gh["player_display_name"].iloc[-1]),
            "team": str(gh["team_n"].iloc[-1]),
            "pos": str(gh["position"].iloc[-1]),
            "gp": int(len(gh)),
            "max_week_seen": int(gh["week"].max()),
        }
        for col in _STAT_LAG_COLS:
            if col not in gh.columns:
                continue
            vals = gh[col].dropna()
            snap[f"szn_{col}"] = float(vals.mean()) if len(vals) else np.nan
            snap[f"l3_{col}"] = float(vals.tail(3).mean()) if len(vals) else np.nan
            snap[f"med_{col}"] = float(vals.median()) if len(vals) else np.nan
        s_szn = snap.get("szn_offense_pct", np.nan)
        s_l3 = snap.get("l3_offense_pct", np.nan)
        snap["snap_vel"] = float(s_l3 - s_szn) if (pd.notna(s_l3) and pd.notna(s_szn)) else 0.0
        snap["separation_control_index"] = compute_receiver_separation_graph_features(
            snap.get("szn_avg_separation"),
            snap.get("szn_avg_cushion"),
            snap.get("szn_avg_time_to_throw"),
            None,
            snap.get("szn_avg_yac_above_expectation"),
        )["separation_control_index"]
        players_map[str(nk)] = snap

    return {
        "season": int(season),
        "as_of_week": int(as_of_week),
        "players": players_map,
        "dvp": dvp_map,
        "adv_def": adv_def_map,
    }
