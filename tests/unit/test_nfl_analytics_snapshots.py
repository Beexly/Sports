"""Unit tests for Wave 3 NFL analytics JSON snapshots and builder helpers."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.ops.build_nfl_analytics_snapshots import (
    DVP_ROLES,
    american_to_prob,
    norm_name,
    norm_team,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_DIR = REPO_ROOT / "apps/web/lib/nfl-analytics"
SNAPSHOT_FILES = [
    "td-report-snapshot.json",
    "props-hit-rates-snapshot.json",
    "ownership-snapshot.json",
    "net-dvp-snapshot.json",
    "snap-counts-snapshot.json",
    "starting-lineups-snapshot.json",
]


def _load(name: str) -> dict:
    path = SNAPSHOT_DIR / name
    raw = path.read_bytes()
    assert b"\r\n" not in raw, f"{name} must use LF line endings"
    raw.decode("ascii")  # pure 7-bit ASCII check
    return json.loads(raw.decode("ascii"))


def test_helper_normalizers() -> None:
    """Verify team, name, and American odds conversion helpers."""
    assert norm_team("LA") == "LAR"
    assert norm_team("WSH") == "WAS"
    assert norm_team("kc") == "KC"
    assert norm_name("Patrick Mahomes II") == "patrick mahomes"
    assert norm_name("A.J. Brown") == "a j brown"
    assert abs((american_to_prob(-110) or 0) - 0.5238) < 0.001
    assert abs((american_to_prob(150) or 0) - 0.4) < 0.001
    assert american_to_prob(None) is None


def test_all_snapshots_exist_ascii_and_compact() -> None:
    """Verify all 6 snapshots exist, are pure ASCII, and stay under 1MB total."""
    total_bytes = 0
    for fname in SNAPSHOT_FILES:
        path = SNAPSHOT_DIR / fname
        assert path.exists(), f"Missing snapshot {fname}"
        total_bytes += path.stat().st_size
        _load(fname)
    assert total_bytes < 1_000_000, f"Snapshot bundle too large: {total_bytes} bytes"


def test_td_report_snapshot_integrity() -> None:
    """Verify real 2026 PBP red-zone fields and honest odds status in TD Report."""
    data = _load("td-report-snapshot.json")
    rows = data["rows"]
    assert len(rows) >= 100
    td_names = {r["name"] for r in rows}
    assert "Josh Palmer" not in td_names
    assert any(r["rzCarries"] > 0 for r in rows)
    assert any(r["rzTargets"] > 0 for r in rows)
    assert any(r["inside5"] > 0 for r in rows)
    for row in rows:
        assert 0.0 < row["anytimeTdProb"] < 1.0
        assert 0.0 < row["firstTdProb"] < 1.0
        assert 0.0 < row["twoPlusTdProb"] < 1.0
        assert 1 <= row["defTdRankSeason"] <= 32
        assert 50 <= row["confidence"] <= 90
        if row["priceStatus"] != "QUOTED":
            assert row["anytimeBookOdds"] is None
            assert row["anytimeEdgePct"] is None


def test_props_hit_rates_snapshot_integrity() -> None:
    """Verify L5/L10/Season hit rates and bounded EV/confidence on Props +EV."""
    data = _load("props-hit-rates-snapshot.json")
    rows = data["rows"]
    assert len(rows) >= 100
    prop_types = {r["propType"] for r in rows}
    assert {"Pass Yds", "Rush Yds", "Rec Yds", "Receptions", "Anytime TD"}.issubset(prop_types)
    for row in rows:
        assert 0 <= row["l5Hits"] <= row["l5Games"] <= 5
        assert 0 <= row["l10Hits"] <= row["l10Games"] <= 10
        assert 0 <= row["seasonHits"] <= row["seasonGames"]
        assert row["recommendedSide"] in {"OVER", "UNDER"}
        assert 50 <= row["confidence"] <= 90
        assert row["evPct"] <= 12.0


def test_ownership_snapshot_integrity() -> None:
    """Verify Classic and Showdown slates and null pre-kickoff actual ownership."""
    data = _load("ownership-snapshot.json")
    game_types = {s["gameType"] for s in data["slates"]}
    assert game_types == {"Classic", "Showdown"}
    assert len(data["rows"]) >= 150
    for row in data["rows"]:
        assert row["actualOwnPct"] is None
        assert row["projOwnPct"] > 0
        assert row["salary"] > 0
        assert row["leverageScore"] > 0


def test_net_dvp_snapshot_all_32_teams_by_7_roles() -> None:
    """Verify 32 NFL teams x 7 granular depth roles = 224 rows with complete 1-32 ranks."""
    data = _load("net-dvp-snapshot.json")
    assert data["positions"] == DVP_ROLES
    rows = data["rows"]
    assert len(rows) == 32 * 7
    for role in DVP_ROLES:
        role_rows = [r for r in rows if r["posDepth"] == role]
        assert len(role_rows) == 32
        assert sorted(r["netRank"] for r in role_rows) == list(range(1, 33))
        assert sorted(r["rawRank"] for r in role_rows) == list(range(1, 33))


def test_snap_counts_and_starting_lineups_integrity() -> None:
    """Verify Snap Counts windows and Starting Lineups game cards."""
    snaps = _load("snap-counts-snapshot.json")
    assert snaps["windows"] == ["Season", "L4", "Last Week"]
    assert len(snaps["rows"]) >= 100
    for row in snaps["rows"]:
        assert row["depthRank"] in {1, 2, 3}
        season_w = row["windows"]["Season"]
        assert season_w is not None
        assert 0.0 <= season_w["snapPct"] <= 100.0
        assert season_w["teamSnaps"] >= season_w["snaps"]

    lineups = _load("starting-lineups-snapshot.json")
    assert len(lineups["games"]) == 14
    for game in lineups["games"]:
        assert len(game["away"]["starters"]) >= 4
        assert len(game["home"]["starters"]) >= 4
        away_imp = game["away"]["impliedTotal"]
        home_imp = game["home"]["impliedTotal"]
        if away_imp is not None and home_imp is not None and away_imp > home_imp:
            assert "-" in game["away"]["lineBadge"]


def test_week13_jax_chi_injuries_and_stale_under_firewall() -> None:
    """Verify full ESPN league injuries exclude JAX/CHI outs and fix Cameron / Lawrence."""
    props = _load("props-hit-rates-snapshot.json")
    rows = props["rows"]
    names = {r["name"] for r in rows}
    for out_name in ("Parker Washington", "Brenton Strange", "Bhayshul Tuten", "Colston Loveland"):
        assert out_name not in names, f"{out_name} should be excluded as Out"

    cam_rec = next(
        (r for r in rows if r["name"] == "Josh Cameron" and r["propType"] == "Receptions"),
        None,
    )
    assert cam_rec is not None
    assert not (cam_rec["recommendedSide"] == "UNDER" and cam_rec["evPct"] > 0.0)
    assert cam_rec.get("roleShiftBadge") == "ROLE_EXPANDED"

    tlaw = next(
        (r for r in rows if r["name"] == "Trevor Lawrence" and r["propType"] == "Pass Yds"),
        None,
    )
    assert tlaw is not None
    assert tlaw.get("roleShiftBadge") == "WEAPONS_DEPLETED"
    assert tlaw["evPct"] <= 0.0
    assert tlaw["confidence"] <= 54

    lineups = _load("starting-lineups-snapshot.json")
    jax_chi = next(g for g in lineups["games"] if g["matchup"] == "JAX @ CHI")
    away_out = {op["player"] for op in jax_chi["away"].get("outPlayers", [])}
    home_out = {op["player"] for op in jax_chi["home"].get("outPlayers", [])}
    assert {"Parker Washington", "Brenton Strange", "Bhayshul Tuten"}.issubset(away_out)
    assert "Colston Loveland" in home_out
    assert jax_chi["away"].get("xIntelNotes")
    assert jax_chi["home"].get("xIntelNotes")

    cw_pass = next(
        (r for r in rows if r["name"] == "Caleb Williams" and r["propType"] == "Pass Yds"),
        None,
    )
    assert cw_pass is not None
    assert cw_pass.get("roleShiftBadge") == "WEATHER_WIND_SHOCK"
    assert cw_pass["evPct"] <= 0.0
    assert cw_pass["confidence"] <= 54
    assert "Xavier Legette" not in names
    assert "Kenny Gainwell" not in names


def test_props_builder_unit_trend_usage_and_no_double_counting() -> None:
    """Unit-test UNDER trend sign, snap share f_usage, and Stale-Under Firewall directly."""
    import polars as pl
    from scripts.ops.build_nfl_analytics_snapshots import build_props_hit_rates

    ps_rows = []
    snap_rows = []
    for wk in (7, 8, 9, 10, 11, 12):
        rec_c = 1 if wk < 12 else 5
        yds_c = 10 if wk < 12 else 58
        ps_rows.append(
            {
                "season_type": "REG",
                "position": "WR",
                "week": wk,
                "team": "JAX",
                "player_id": "P-CAM",
                "player_display_name": "Josh Cameron",
                "receiving_yards": yds_c,
                "receptions": rec_c,
                "targets": rec_c + 1,
                "rushing_yards": 0,
                "carries": 0,
                "passing_yards": 0,
                "attempts": 0,
                "passing_tds": 0,
                "rushing_tds": 0,
                "receiving_tds": 0,
            }
        )
        snap_rows.append(
            {
                "game_type": "REG",
                "position": "WR",
                "week": wk,
                "team": "JAX",
                "player": "Josh Cameron",
                "offense_snaps": 25 if wk < 12 else 45,
                "offense_pct": 0.35 if wk < 12 else 0.68,
            }
        )
        # Parker Washington missed Week 12 (was_out_last_week=True -> no double-counting)
        if wk < 12:
            ps_rows.append(
                {
                    "season_type": "REG",
                    "position": "WR",
                    "week": wk,
                    "team": "JAX",
                    "player_id": "P-WASH",
                    "player_display_name": "Parker Washington",
                    "receiving_yards": 80,
                    "receptions": 6,
                    "targets": 9,
                    "rushing_yards": 0,
                    "carries": 0,
                    "passing_yards": 0,
                    "attempts": 0,
                    "passing_tds": 0,
                    "rushing_tds": 0,
                    "receiving_tds": 0,
                }
            )
            snap_rows.append(
                {
                    "game_type": "REG",
                    "position": "WR",
                    "week": wk,
                    "team": "JAX",
                    "player": "Parker Washington",
                    "offense_snaps": 55,
                    "offense_pct": 0.80,
                }
            )

    # Synthetic high UNDER line to force UNDER path and verify trend/snap usage/firewall
    games = {
        "JAX@CHI": {
            "prop_bets": [
                {
                    "typeName": "Total Receptions (incl. overtime)",
                    "athleteName": "Josh Cameron",
                    "current": {"target": {"value": 8.5}},
                    "open": {"target": {"value": 8.5}},
                    "lastUpdated": "2026-12-04T00:00Z",
                }
            ]
        }
    }
    team_ctx = {"JAX": {"opp": "CHI", "matchup": "JAX@CHI", "impliedTotal": 22.5, "env": "OUT"}}
    stage0 = {
        "excluded_players": [
            {"name": "Parker Washington", "team": "JAX", "position": "WR", "status": "Out"}
        ],
        "espn_live_injuries": [],
        "espn_role_notes": [
            {
                "full_name": "Josh Cameron",
                "team": "JAX",
                "position": "WR",
                "status": "Active",
                "short_comment": "Cameron will have a larger role on offense Sunday.",
            }
        ],
    }
    out = build_props_hit_rates(
        pl.DataFrame(ps_rows),
        games,
        team_ctx,
        {("CHI", "WR"): {"season": 16}},
        [],
        {"season": 2026, "week": 13},
        snaps=pl.DataFrame(snap_rows),
        stage0=stage0,
    )
    row = out["rows"][0]
    expected_usage = round(0.5 * 0.68 + 0.5 * ((0.35 * 3 + 0.68) / 4.0), 3)
    assert abs(row["factorBreakdown"]["usage"] - expected_usage) <= 0.01
    assert 2.0 <= row["modelProjection"] < 5.0  # Meaningful projection without double-counting
    assert row["recommendedSide"] == "UNDER"
    assert row["evPct"] <= 0.0
    assert row["confidence"] <= 54
    assert row["factorBreakdown"]["trend"] < 0.50
    assert row["roleShiftBadge"] == "ROLE_EXPANDED"
