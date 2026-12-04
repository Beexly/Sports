"""Unit tests for the Phase P6 end-to-end clean-room platform cycle."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from gse_platform_p0 import (
    CanonicalPlayerInput,
    DfsRuleSpec,
    ExternalPlayerRecord,
    OptimizerConfig,
    PipelineCycleConfig,
    PropCandidateInput,
    RosterPlayer,
    SettledPickRecord,
    assess_distribution_shift,
    bootstrap_duckdb_warehouse,
    run_end_to_end_platform_cycle,
)

_FORBIDDEN_PUBLIC_JARGON = (
    "sinkhorn",
    "cholesky",
    "hmnn",
    "dropconnect",
    "gelbrich",
    "cvar",
    "koopman",
    "jev",
    "romano",
    "tau_hat",
)


def _sample_roster() -> tuple[list[CanonicalPlayerInput], list[ExternalPlayerRecord]]:
    roster = [
        CanonicalPlayerInput("p1", "Josh Allen", "QB", team="BUF", gsis_id="00-0034857"),
        CanonicalPlayerInput("p2", "Khalil Shakir", "WR", team="BUF", gsis_id="00-0037235"),
        CanonicalPlayerInput("p3", "James Cook", "RB", team="BUF", gsis_id="00-0037248"),
        CanonicalPlayerInput("p4", "Dalton Kincaid", "TE", team="BUF", gsis_id="00-0038994"),
        CanonicalPlayerInput("p5", "Patrick Mahomes", "QB", team="KC", gsis_id="00-0033873"),
        CanonicalPlayerInput("p6", "Xavier Worthy", "WR", team="KC", gsis_id="00-0039890"),
        CanonicalPlayerInput("p7", "Travis Kelce", "TE", team="KC", gsis_id="00-0030506"),
        CanonicalPlayerInput("p8", "Isiah Pacheco", "RB", team="KC", gsis_id="00-0037197"),
        CanonicalPlayerInput("p9", "Ja'Marr Chase", "WR", team="CIN", gsis_id="00-0036900"),
        CanonicalPlayerInput("p10", "Tee Higgins", "WR", team="CIN", gsis_id="00-0036410"),
        CanonicalPlayerInput("p11", "Joe Burrow", "QB", team="CIN", gsis_id="00-0036442"),
        CanonicalPlayerInput("p12", "Chase Brown", "RB", team="CIN", gsis_id="00-0039150"),
    ]
    external = [
        ExternalPlayerRecord(f"ext_{idx}", p.full_name, p.pos, p.team)
        for idx, p in enumerate(roster, start=1)
    ]
    return roster, external


def _sample_dfs_pool() -> list[RosterPlayer]:
    return [
        RosterPlayer("p1", "Josh Allen", "QB", "BUF", "KC", "KC_BUF", 7600, 23.8),
        RosterPlayer("p5", "Patrick Mahomes", "QB", "KC", "BUF", "KC_BUF", 7300, 22.1),
        RosterPlayer("p11", "Joe Burrow", "QB", "CIN", "BAL", "BAL_CIN", 6900, 20.9),
        RosterPlayer("p3", "James Cook", "RB", "BUF", "KC", "KC_BUF", 6800, 17.5),
        RosterPlayer("p8", "Isiah Pacheco", "RB", "KC", "BUF", "KC_BUF", 6300, 15.8),
        RosterPlayer("p12", "Chase Brown", "RB", "CIN", "BAL", "BAL_CIN", 6100, 15.1),
        RosterPlayer("p13", "Derrick Henry", "RB", "BAL", "CIN", "BAL_CIN", 7200, 18.4),
        RosterPlayer("p2", "Khalil Shakir", "WR", "BUF", "KC", "KC_BUF", 6200, 15.2),
        RosterPlayer("p6", "Xavier Worthy", "WR", "KC", "BUF", "KC_BUF", 5900, 14.3),
        RosterPlayer("p9", "Ja'Marr Chase", "WR", "CIN", "BAL", "BAL_CIN", 7800, 20.8),
        RosterPlayer("p10", "Tee Higgins", "WR", "CIN", "BAL", "BAL_CIN", 6600, 16.4),
        RosterPlayer("p14", "Zay Flowers", "WR", "BAL", "CIN", "BAL_CIN", 6400, 15.5),
        RosterPlayer("p15", "Rashod Bateman", "WR", "BAL", "CIN", "BAL_CIN", 4700, 11.2),
        RosterPlayer("p20", "Khalif Raymond", "WR", "BUF", "KC", "KC_BUF", 3900, 8.9),
        RosterPlayer("p21", "Noah Gray", "TE", "KC", "BUF", "KC_BUF", 3600, 7.8),
        RosterPlayer("p22", "Samaje Perine", "RB", "KC", "BUF", "KC_BUF", 4100, 8.4),
        RosterPlayer("p23", "Ty Johnson", "RB", "BUF", "KC", "KC_BUF", 4000, 8.2),
        RosterPlayer("p4", "Dalton Kincaid", "TE", "BUF", "KC", "KC_BUF", 4900, 11.9),
        RosterPlayer("p7", "Travis Kelce", "TE", "KC", "BUF", "KC_BUF", 5600, 13.7),
        RosterPlayer("p16", "Mark Andrews", "TE", "BAL", "CIN", "BAL_CIN", 4500, 10.6),
        RosterPlayer("p17", "Bills", "DST", "BUF", "KC", "KC_BUF", 2900, 7.6),
        RosterPlayer("p18", "Chiefs", "DST", "KC", "BUF", "KC_BUF", 2800, 7.2),
        RosterPlayer("p19", "Ravens", "DST", "BAL", "CIN", "BAL_CIN", 3000, 7.9),
        RosterPlayer("p24", "Bengals", "DST", "CIN", "BAL", "BAL_CIN", 2600, 6.4),
    ]


def _sample_props() -> list[PropCandidateInput]:
    nws_cold_wind = {
        "properties": {
            "periods": [
                {
                    "temperature": {"value": 4.0, "unitCode": "wmoUnit:degC"},
                    "windSpeed": "12 to 18 mph",
                    "probabilityOfPrecipitation": {"value": 45},
                    "shortForecast": "Breezy Rain Showers",
                }
            ]
        }
    }
    return [
        PropCandidateInput(
            market_id="mkt_clear_1",
            game_id="KC_BUF",
            player_id="p2",
            player_name="Khalil Shakir",
            book="draftkings",
            market_type="receiving_yards",
            market_label="Receiving Yards",
            side="over",
            line=58.5,
            over_odds=-110,
            under_odds=-110,
            game_total=51.5,
            defensive_rank=28,
            l5_over_hit_rate=0.80,
            season_over_hit_rate=0.69,
            season_avg=66.4,
            l5_avg=72.0,
            raw_model_prob=0.69,
            prob_samples=(48.0, 54.0, 60.0, 64.0, 68.0, 72.0, 76.0, 82.0, 86.0, 91.0, 95.0, 99.0),
            prob_std=0.015,
            rho_initial=0.0001,
            rho_disturbance=0.0001,
            nws_payload=nws_cold_wind,
            captured_at="2026-12-04T11:30:00Z",
        ),
        PropCandidateInput(
            market_id="mkt_shift_2",
            game_id="BAL_CIN",
            player_id="p9",
            player_name="Ja'Marr Chase",
            book="draftkings",
            market_type="receiving_yards",
            market_label="Receiving Yards",
            side="under",
            line=88.5,
            over_odds=-115,
            under_odds=-105,
            game_total=49.0,
            defensive_rank=18,
            l5_over_hit_rate=0.60,
            season_over_hit_rate=0.58,
            season_avg=85.0,
            l5_avg=87.0,
            raw_model_prob=0.56,
            prob_samples=(
                62.0, 70.0, 78.0, 84.0, 88.0, 92.0, 96.0, 102.0, 108.0, 114.0, 120.0, 128.0
            ),
            prob_std=0.08,
            rho_initial=0.004,
            rho_disturbance=0.004,
            is_indoor_dome=True,
            captured_at="2026-12-04T11:30:00Z",
        ),
    ]


def test_p6_shift_gate_clears_tight_and_quarantines_high_shift() -> None:
    clear_gate = assess_distribution_shift(
        nominal_win_prob=0.69,
        prob_std=0.015,
        market_devig_prob=0.50,
        rho_initial=0.0001,
        rho_disturbance=0.0001,
    )
    assert clear_gate.status == "CLEAR"
    assert clear_gate.worst_case_prob_lower >= clear_gate.required_prob

    shifted_gate = assess_distribution_shift(
        nominal_win_prob=0.56,
        prob_std=0.08,
        market_devig_prob=0.50,
        rho_initial=0.004,
        rho_disturbance=0.004,
    )
    assert shifted_gate.status == "QUARANTINED_SHIFT"
    assert shifted_gate.worst_case_prob_lower < shifted_gate.required_prob


def test_p6_end_to_end_cycle_persists_duckdb_parquet_and_deterministic_seal(tmp_path: Path) -> None:
    roster, external = _sample_roster()
    pool = _sample_dfs_pool()
    props = _sample_props()
    rules = [
        DfsRuleSpec("qb-stack", {"min_receivers": 1, "positions": ["WR", "TE"]}),
        DfsRuleSpec("avoid-defense-vs-qb", {}),
    ]
    settled = [
        SettledPickRecord(
            "s_win", "p2", "receiving_yards", "over", 0.62, 1, 0.91, "2026-11-30T23:55:00Z"
        ),
        SettledPickRecord(
            "s_loss", "p9", "receiving_yards", "under", 0.54, 0, -1.0, "2026-12-01T04:10:00Z"
        ),
        SettledPickRecord("s_pending", "p6", "receiving_yards", "over", 0.58, None, 0.0, None),
    ]

    parquet_dir = tmp_path / "parquet"
    cfg = PipelineCycleConfig(
        slate_id="nfl_2026_w13_sun",
        slate_date="2026-12-06",
        generated_at="2026-12-04T17:00:00Z",
        num_lineups=6,
        optimizer_config=OptimizerConfig(slate_mode="classic", max_global_exposure=0.80, seed=7),
        export_parquet_dir=parquet_dir,
    )

    conn_a = bootstrap_duckdb_warehouse(":memory:")
    conn_b = bootstrap_duckdb_warehouse(":memory:")
    try:
        out_a = run_end_to_end_platform_cycle(
            conn=conn_a,
            config=cfg,
            primary_roster=roster,
            external_records=external,
            external_source_name="espn_athlete_id",
            prop_candidates=props,
            dfs_pool=pool,
            dfs_rules=rules,
            settled_records=settled,
        )
        cfg_b = PipelineCycleConfig(
            slate_id=cfg.slate_id,
            slate_date=cfg.slate_date,
            generated_at=cfg.generated_at,
            num_lineups=cfg.num_lineups,
            optimizer_config=cfg.optimizer_config,
        )
        out_b = run_end_to_end_platform_cycle(
            conn=conn_b,
            config=cfg_b,
            primary_roster=roster,
            external_records=external,
            external_source_name="espn_athlete_id",
            prop_candidates=props,
            dfs_pool=pool,
            dfs_rules=rules,
            settled_records=settled,
        )

        assert int(str(out_a.feed_registry_summary["feed_count"])) >= 5
        assert out_a.feed_registry_summary["paid_feeds_integrated"] == 0
        assert out_a.xref_report.meets_p1_gate is True
        assert out_a.cleared_market_ids == ("mkt_clear_1",)
        assert out_a.quarantined_market_ids == ("mkt_shift_2",)
        assert len(out_a.lineups) == 6
        assert out_a.dk_csv.splitlines()[0] == "QB,RB,RB,WR,WR,WR,TE,FLEX,DST"
        assert out_a.accuracy_report is not None
        assert out_a.accuracy_report.settled_count == 2
        assert out_a.accuracy_report.excluded_unsettled_count == 1
        assert out_a.ledger_content_hash == out_b.ledger_content_hash

        for card in out_a.evaluated_props:
            assert re.search(r"\(Rating: \d{1,3}/100\)", card.card_text)
            lower_text = card.card_text.lower()
            for term in _FORBIDDEN_PUBLIC_JARGON:
                assert term not in lower_text

        seal_row = conn_a.execute(
            "SELECT payload_json FROM ledger_seal WHERE seal_id = ?",
            [out_a.ledger_seal_id],
        ).fetchone()
        assert seal_row is not None
        sealed_obj = json.loads(seal_row[0])
        assert [item["market_id"] for item in sealed_obj["cleared_picks"]] == ["mkt_clear_1"]
        assert sealed_obj["quarantined_count"] == 1

        assert conn_a.execute("SELECT COUNT(*) FROM dim_player").fetchone() == (12,)
        assert conn_a.execute("SELECT COUNT(*) FROM player_id_xref").fetchone() == (12,)
        assert conn_a.execute("SELECT COUNT(*) FROM prop_market").fetchone() == (2,)
        assert conn_a.execute("SELECT COUNT(*) FROM prop_rating").fetchone() == (2,)
        assert conn_a.execute("SELECT COUNT(*) FROM fact_weather").fetchone() == (2,)
        assert conn_a.execute("SELECT COUNT(*) FROM lineup").fetchone() == (6,)
        assert conn_a.execute("SELECT COUNT(*) FROM calibration_check").fetchone() == (2,)

        assert (parquet_dir / "ledger_seal.parquet").exists()
        assert (parquet_dir / "prop_rating.parquet").exists()
    finally:
        conn_a.close()
        conn_b.close()


def test_p6_validation_rejects_mismatched_style_and_invalid_shift_bounds() -> None:
    with pytest.raises(ValueError, match="mismatches"):
        PipelineCycleConfig(
            slate_id="s1",
            slate_date="2026-12-06",
            generated_at="2026-12-04T17:00:00Z",
            dfs_style="showdown",
            optimizer_config=OptimizerConfig(slate_mode="classic"),
        )

    with pytest.raises(ValueError, match="delta"):
        assess_distribution_shift(
            nominal_win_prob=0.6,
            prob_std=0.02,
            market_devig_prob=0.5,
            rho_initial=0.001,
            rho_disturbance=0.001,
            delta=1.0,
        )


def test_p6_empty_settled_and_duplicate_market_rejection() -> None:
    roster, external = _sample_roster()
    props = _sample_props()
    conn = bootstrap_duckdb_warehouse(":memory:")
    try:
        cfg = PipelineCycleConfig(
            slate_id="s_no_settled",
            slate_date="2026-12-06",
            generated_at="2026-12-04T17:00:00Z",
        )
        out = run_end_to_end_platform_cycle(
            conn=conn,
            config=cfg,
            primary_roster=roster,
            external_records=external,
            external_source_name="espn_athlete_id",
            prop_candidates=props[:1],
            dfs_pool=(),
            dfs_rules=(
                DfsRuleSpec("qb-stack", {"min_receivers": 1, "positions": ["WR", "TE"]}),
            ),
            settled_records=(),
        )
        assert out.accuracy_report is None
        assert out.lineups == ()
        assert out.dk_csv == ""

        with pytest.raises(ValueError, match="Duplicate market_id"):
            run_end_to_end_platform_cycle(
                conn=conn,
                config=cfg,
                primary_roster=roster,
                external_records=external,
                external_source_name="espn_athlete_id",
                prop_candidates=[props[0], props[0]],
                dfs_pool=(),
            )

        with pytest.raises(ValueError, match="Duplicate seal_id"):
            run_end_to_end_platform_cycle(
                conn=conn,
                config=cfg,
                primary_roster=roster,
                external_records=external,
                external_source_name="espn_athlete_id",
                prop_candidates=props[:1],
                dfs_pool=(),
                settled_records=[
                    SettledPickRecord(
                        "dup_s", "p2", "receiving_yards", "over", 0.6, 1, 0.9,
                        "2026-12-01T01:00:00Z",
                    ),
                    SettledPickRecord(
                        "dup_s", "p2", "receiving_yards", "over", 0.6, 0, -1.0,
                        "2026-12-01T02:00:00Z",
                    ),
                ],
            )

        with pytest.raises(ValueError, match="Ledger seal conflict"):
            run_end_to_end_platform_cycle(
                conn=conn,
                config=cfg,
                primary_roster=roster,
                external_records=external,
                external_source_name="espn_athlete_id",
                prop_candidates=props,
                dfs_pool=(),
            )

        with pytest.raises(ValueError, match="kelly_multiplier"):
            PipelineCycleConfig(
                slate_id="bad_k",
                slate_date="2026-12-06",
                generated_at="2026-12-04T17:00:00Z",
                kelly_multiplier=0.5,
            )
    finally:
        conn.close()
