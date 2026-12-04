"""Unit tests for clean-room GSE Platform Phases P1 (Spine), P3 (Optimizer), and P5."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from gse_platform_p0 import (  # noqa: E402
    CanonicalPlayerInput,
    DfsRuleSpec,
    ExternalPlayerRecord,
    OptimizerConfig,
    RosterPlayer,
    SettledPickRecord,
    bootstrap_duckdb_warehouse,
    build_plain_english_prop_card,
    compute_composite_prop_rating,
    compute_edge_and_quarter_kelly,
    compute_prop_quantiles,
    compute_settled_accuracy,
    export_lineups_to_dk_csv,
    generate_dfs_lineups,
    ingest_roster_and_xrefs,
    normalize_player_name,
    parse_nws_hourly_forecast,
    resolve_player_xrefs,
    validate_lineup_rules,
)


def _classic_slate_pool() -> list[RosterPlayer]:
    games = [
        ("KC", "BUF", "KC_BUF"),
        ("PHI", "DAL", "PHI_DAL"),
        ("DET", "MIN", "DET_MIN"),
        ("SF", "LAR", "SF_LAR"),
    ]
    pool: list[RosterPlayer] = []
    idx = 0
    for team_a, team_b, gid in games:
        for team, opp in ((team_a, team_b), (team_b, team_a)):
            pool.append(
                RosterPlayer(
                    f"qb_{idx}",
                    f"QB_{team}",
                    "QB",
                    team,
                    opp,
                    gid,
                    6200 + (idx % 3) * 500,
                    19.5 + (idx % 4),
                )
            )
            for s in range(2):
                pool.append(
                    RosterPlayer(
                        f"rb_{idx}_{s}",
                        f"RB_{team}_{s}",
                        "RB",
                        team,
                        opp,
                        gid,
                        4600 + s * 1100 + (idx % 2) * 300,
                        12.0 + s * 3.5 + (idx % 3) * 0.4,
                    )
                )
            for s in range(3):
                pool.append(
                    RosterPlayer(
                        f"wr_{idx}_{s}",
                        f"WR_{team}_{s}",
                        "WR",
                        team,
                        opp,
                        gid,
                        3900 + s * 1300 + (idx % 3) * 200,
                        10.5 + s * 3.2 + (idx % 4) * 0.3,
                    )
                )
            pool.append(
                RosterPlayer(
                    f"te_{idx}",
                    f"TE_{team}",
                    "TE",
                    team,
                    opp,
                    gid,
                    3400 + (idx % 4) * 500,
                    9.8 + (idx % 3) * 1.1,
                )
            )
            pool.append(
                RosterPlayer(
                    f"dst_{idx}",
                    f"DST_{team}",
                    "DST",
                    team,
                    opp,
                    gid,
                    2500 + (idx % 3) * 300,
                    6.8 + (idx % 4) * 0.5,
                )
            )
            idx += 1
    return pool


def test_p1_data_spine_normalization_coverage_and_duckdb_ingest() -> None:
    assert normalize_player_name("Patrick Mahomes II") == "patrick mahomes"
    assert normalize_player_name("Kenneth Walker III.") == "kenneth walker"
    assert normalize_player_name("D.J. Moore Jr.") == "d j moore"

    roster = [
        CanonicalPlayerInput(
            "plr_1",
            "Ja'Marr Chase",
            "WR",
            team="CIN",
            gsis_id="00-0036900",
        ),
        CanonicalPlayerInput("plr_2", "Patrick Mahomes II", "QB", team="KC"),
        CanonicalPlayerInput("plr_3", "Kenneth Walker III", "RB", team="SEA"),
        CanonicalPlayerInput("plr_4", "Travis Kelce", "TE", team="KC"),
    ]
    external = [
        ExternalPlayerRecord("9001", "Ja'Marr Chase", "WR", team="CIN"),
        ExternalPlayerRecord("9002", "Patrick Mahomes", "QB", team="KC"),
        ExternalPlayerRecord("9003", "Kenneth Walker Jr.", "RB", team="SEA"),
        ExternalPlayerRecord("9004", "Travis Kelce", "TE", team="BUF"),
    ]
    xrefs, report = resolve_player_xrefs(roster, external, "espn_athlete_id")
    assert report.total_active == 4
    assert report.matched_count == 4
    assert report.coverage_pct == 100.0
    assert report.meets_p1_gate is True
    assert report.missing_player_ids == ()

    with pytest.raises(ValueError, match="Duplicate external"):
        resolve_player_xrefs(
            roster,
            [
                ExternalPlayerRecord("dup_1", "Ja'Marr Chase", "WR", "CIN"),
                ExternalPlayerRecord("dup_1", "Patrick Mahomes", "QB", "KC"),
            ],
            "sleeper_id",
        )

    conn = bootstrap_duckdb_warehouse(":memory:")
    try:
        p_count, x_count = ingest_roster_and_xrefs(conn, roster, xrefs)
        assert p_count == 4
        assert x_count == 4
        assert conn.execute("SELECT COUNT(*) FROM dim_player").fetchone() == (4,)
        assert conn.execute("SELECT COUNT(*) FROM player_id_xref").fetchone() == (4,)
    finally:
        conn.close()


def test_p3_dfs_optimizer_150_lineups_speed_determinism_and_csv() -> None:
    pool = _classic_slate_pool()
    rules = [
        DfsRuleSpec("qb-stack", {"min_receivers": 1, "positions": ["WR", "TE"]}),
        DfsRuleSpec("avoid-defense-vs-qb", {}),
    ]
    cfg = OptimizerConfig(
        slate_mode="classic",
        salary_cap=50000,
        max_global_exposure=0.55,
        min_unique_players=1,
        seed=42,
        projection_noise_std=0.08,
    )

    t0 = time.perf_counter()
    lineups_a = generate_dfs_lineups(pool, rules, num_lineups=150, config=cfg)
    elapsed = time.perf_counter() - t0
    lineups_b = generate_dfs_lineups(pool, rules, num_lineups=150, config=cfg)

    assert elapsed < 5.0
    assert len(lineups_a) == 150
    assert [tuple(p.player_id for p in lu.players) for lu in lineups_a] == [
        tuple(p.player_id for p in lu.players) for lu in lineups_b
    ]

    for lu in lineups_a:
        assert lu.total_salary <= 50000
        res = validate_lineup_rules(
            lu.players,
            rules,
            salary_cap=50000,
            required_roster_size=9,
        )
        assert res.is_valid is True

    csv_text = export_lineups_to_dk_csv(lineups_a[:2], slate_mode="classic")
    rows = [line for line in csv_text.strip().splitlines() if line]
    assert rows[0] == "QB,RB,RB,WR,WR,WR,TE,FLEX,DST"
    assert len(rows) == 3

    # Showdown 1 CPT + 5 FLEX mode + formula injection sanitization
    sd_pool = [
        RosterPlayer("s1_cpt", "=Josh Allen", "QB", "BUF", "KC", "KC_BUF", 15900, 36.0, True),
        RosterPlayer("s1", "Josh Allen", "QB", "BUF", "KC", "KC_BUF", 10600, 24.0, False),
        RosterPlayer("s2", "Khalil Shakir", "WR", "BUF", "KC", "KC_BUF", 8200, 14.0, False),
        RosterPlayer("s3", "Dalton Kincaid", "TE", "BUF", "KC", "KC_BUF", 6200, 11.2, False),
        RosterPlayer("s4", "Patrick Mahomes", "QB", "KC", "BUF", "KC_BUF", 10200, 21.8, False),
        RosterPlayer("s5", "Xavier Worthy", "WR", "KC", "BUF", "KC_BUF", 5800, 13.0, False),
        RosterPlayer("s6", "Harrison Butker", "K", "KC", "BUF", "KC_BUF", 3600, 8.9, False),
    ]
    sd_cfg = OptimizerConfig(slate_mode="showdown", max_global_exposure=1.0, seed=7)
    sd_lineups = generate_dfs_lineups(sd_pool, num_lineups=1, config=sd_cfg)
    assert len(sd_lineups) == 1
    sd_csv = export_lineups_to_dk_csv(sd_lineups, slate_mode="showdown")
    sd_rows = sd_csv.strip().splitlines()
    assert sd_rows[0] == "CPT,FLEX,FLEX,FLEX,FLEX,FLEX"
    assert sd_rows[1].startswith("'=Josh Allen")


def test_p5_settled_accuracy_weather_and_plain_english_card() -> None:
    records = [
        SettledPickRecord("s1", "p1", "rec_yds", "over", 0.60, 1, 0.91, "2026-12-01T00:00:00Z"),
        SettledPickRecord("s2", "p2", "rec_yds", "over", 0.55, 1, 0.91, "2026-12-01T00:00:00Z"),
        SettledPickRecord("s3", "p3", "rush_yds", "under", 0.58, 0, -1.0, "2026-12-01T00:00:00Z"),
        SettledPickRecord("s4", "p4", "rec_yds", "over", 0.62, None, 0.0, None),
        SettledPickRecord("s5", "p5", "rec_yds", "over", 0.64, 1, 1.0, ""),
    ]
    report = compute_settled_accuracy(records)
    assert report.settled_count == 3
    assert report.excluded_unsettled_count == 2
    assert report.wins == 2
    assert report.losses == 1
    assert 0.0 < report.wilson_low_95 < report.hit_rate < report.wilson_high_95 <= 1.0
    expected_brier = round(((0.40 ** 2) + (0.45 ** 2) + (0.58 ** 2)) / 3.0, 4)
    assert abs(report.brier_score - expected_brier) < 1e-4

    dome = parse_nws_hourly_forecast({}, is_indoor_dome=True)
    assert dome.impact_label == "DOME"

    outdoor = parse_nws_hourly_forecast(
        {
            "properties": {
                "periods": [
                    {
                        "temperature": 38,
                        "windSpeed": "12 to 18 mph",
                        "probabilityOfPrecipitation": {"value": 30},
                        "shortForecast": "Partly Cloudy",
                    }
                ]
            }
        }
    )
    assert outdoor.temperature_f == 38.0
    assert outdoor.wind_mph == 18.0
    assert outdoor.impact_label == "HIGH_WIND_OR_WET"

    breakdown = compute_composite_prop_rating(
        side="over",
        game_total=48.5,
        defensive_rank=26,
        l5_over_hit_rate=0.80,
        season_over_hit_rate=0.67,
        season_avg=76.0,
        l5_avg=84.0,
        line=71.5,
    )
    quants = compute_prop_quantiles([54.0, 68.0, 74.0, 81.0, 96.0])
    edge_res = compute_edge_and_quarter_kelly(
        raw_model_prob=0.60,
        side_odds=-110,
        opposite_odds=-110,
    )
    card = build_plain_english_prop_card(
        player_name="Ja'Marr Chase",
        market_label="receiving yards",
        line=71.5,
        side="over",
        breakdown=breakdown,
        quantiles=quants,
        edge_result=edge_res,
        weather=outdoor,
    )
    lower = card.lower()
    assert "/100" in card
    for banned in ("jev", "sinkhorn", "cholesky", "hmnn", "dropconnect", "copula", "kelly", "clv"):
        assert banned not in lower
