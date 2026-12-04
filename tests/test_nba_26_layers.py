#!/usr/bin/env python3
"""
Unit & contract tests for NBA Sovereign 26-Layer Context Builder (w2-s04).
Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.reasoning.nba_26_layer_context_builder import (  # noqa: E402
    ALL_26_NBA_LAYERS,
    BookmakerContaminationError,
    NBA_ARENA_METADATA,
    SchemaContractValidationError,
    TemporalLeakageError,
    assert_zero_bookmaker_contamination_pre_stage5,
    build_nba_26_layer_context_packet,
    compute_b2b_and_density_flags,
    compute_haversine_miles,
    sinkhorn_vacated_usage_transport,
    validate_context_packet_schema,
    validate_layer_output_schema,
)

LAYER_SCHEMA_PATH = REPO_ROOT / "schemas" / "v1" / "layer_output.schema.json"
PACKET_SCHEMA_PATH = REPO_ROOT / "schemas" / "v1" / "context_packet.schema.json"
SAMPLE_PACKET_PATH = REPO_ROOT / "data" / "nba" / "nba_26_layer_sample_packet.json"
BUILDER_PATH = REPO_ROOT / "intelligence" / "nba" / "reasoning" / "nba_26_layer_context_builder.py"


def test_full_26_layer_jsonschema_compliance() -> None:
    pkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        game_id="401910077",
        pure_coach_first=False,
        market_weight=0.05,
        validate=True,
    )
    assert len(pkt["layers"]) == 26
    assert list(pkt["layers"].keys()) == ALL_26_NBA_LAYERS
    assert pkt["completeness"] == {
        "populated_layers": 26,
        "total_layers": 26,
        "is_complete": True,
    }

    for lid in ALL_26_NBA_LAYERS:
        validate_layer_output_schema(pkt["layers"][lid])

    try:
        import jsonschema
    except ImportError:
        jsonschema = None
    if jsonschema is not None:
        layer_schema = json.loads(LAYER_SCHEMA_PATH.read_text(encoding="utf-8"))
        packet_schema = json.loads(PACKET_SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(packet_schema).validate(pkt)
        layer_val = jsonschema.Draft202012Validator(layer_schema)
        for lid in ALL_26_NBA_LAYERS:
            layer_val.validate(pkt["layers"][lid])


def test_saved_sample_packet_matches_schemas_and_tonight_slate() -> None:
    assert SAMPLE_PACKET_PATH.is_file(), f"Missing sample packet: {SAMPLE_PACKET_PATH}"
    pkt = json.loads(SAMPLE_PACKET_PATH.read_text(encoding="utf-8"))
    validate_context_packet_schema(pkt)
    assert pkt["away_team"] == "DEN"
    assert pkt["home_team"] == "PHI"
    assert len(pkt["layers"]) == 26
    assert len(pkt["corpus_citations"]) >= 1


def test_temporal_leakage_error_on_as_of_ge_tipoff() -> None:
    with pytest.raises(TemporalLeakageError):
        build_nba_26_layer_context_packet(
            away_team="DEN",
            home_team="PHI",
            tipoff_utc="2026-12-03T00:00:00Z",
            as_of="2026-12-03T00:00:00Z",
        )

    with pytest.raises(TemporalLeakageError):
        build_nba_26_layer_context_packet(
            away_team="DEN",
            home_team="PHI",
            tipoff_utc="2026-12-03T00:00:00Z",
            as_of="2026-12-03T00:05:00Z",
        )

    with pytest.raises(TemporalLeakageError):
        build_nba_26_layer_context_packet(
            away_team="DEN",
            home_team="PHI",
            tipoff_utc="2026-12-03T00:00:00Z",
            as_of="2026-12-02T20:00:00Z",
            game_ctx={"observed_at": "2026-12-02T21:00:00Z"},
        )


def test_bookmaker_contamination_blocked_pre_stage5() -> None:
    for bad_key in ("posted_total", "spread_line", "market_line", "pinnacle_odds", "dk_line", "american_odds"):
        with pytest.raises(BookmakerContaminationError):
            build_nba_26_layer_context_packet(
                away_team="MEM",
                home_team="DET",
                tipoff_utc="2026-12-03T00:00:00Z",
                as_of="2026-12-02T20:00:00Z",
                game_ctx={bad_key: 220.5},
            )

    pkt = build_nba_26_layer_context_packet(
        away_team="MEM",
        home_team="DET",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        pure_coach_first=True,
    )
    pkt["layers"]["L13_nba_scheme_geometry_and_playtypes"]["signals"]["posted_total"] = 215.5
    with pytest.raises(BookmakerContaminationError):
        assert_zero_bookmaker_contamination_pre_stage5(pkt["layers"]["L13_nba_scheme_geometry_and_playtypes"])
    with pytest.raises(BookmakerContaminationError):
        validate_context_packet_schema(pkt)


def test_l26_weight_cap_and_pure_coach_first_mode() -> None:
    pkt_pure = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        pure_coach_first=True,
        market_weight=0.25,
    )
    l26_pure = pkt_pure["layers"]["L26_nba_market_price_check_last"]["signals"]
    assert l26_pure["pure_coach_first"] is True
    assert l26_pure["market_weight"] == 0.0
    assert l26_pure["market_weight_cap"] == 0.08
    assert "honest_empty" in l26_pure

    pkt_mkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        pure_coach_first=False,
        market_weight=0.25,
        stage5_market_snapshot={
            "posted": True,
            "home_ml_american": -220,
            "away_ml_american": 185,
        },
    )
    l26_mkt = pkt_mkt["layers"]["L26_nba_market_price_check_last"]["signals"]
    assert l26_mkt["pure_coach_first"] is False
    assert l26_mkt["market_weight"] == 0.08
    assert l26_mkt["market_weight"] <= 0.08
    assert l26_mkt["pinnacle_487_posted"] is True
    assert abs((l26_mkt["pinnacle_ml_fair_home"] + l26_mkt["pinnacle_ml_fair_away"]) - 1.0) < 1e-4

    pkt_unposted = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        pure_coach_first=False,
        market_weight=0.05,
        stage5_market_snapshot={"posted": False},
    )
    l26_unp = pkt_unposted["layers"]["L26_nba_market_price_check_last"]["signals"]
    assert l26_unp["pinnacle_487_posted"] is False
    assert l26_unp["honest_empty"] == "market: pinnacle_487 unposted at build time"


def test_honest_empty_unassigned_referee_and_sleep_nutrition() -> None:
    pkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        game_ctx={"referee_override": {"crew_assigned": False}},
    )
    l07 = pkt["layers"]["L07_nba_three_referee_crew_eb"]["signals"]
    assert l07["crew_assigned"] is False
    assert l07["honest_empty"] == "referee: unassigned at build time"
    assert l07["side_bet_ref_bias_applied"] is False

    l09 = pkt["layers"]["L09_nba_stage0_injuries_and_crc_sheaf"]["signals"]
    assert isinstance(l09["honest_empty"], dict)
    assert "player_sleep" in l09["honest_empty"]
    assert "player_nutrition" in l09["honest_empty"]


def test_zero_sha256_hash_fabricated_referee_deltas_and_real_sibling_wiring() -> None:
    """
    Regression test for Blind Refuter findings:
    1) _lookup_referee_crew has zero sha256 hash fabrication and uses real Duma EB
       module (`nba_referee_and_scorekeeper_eb`).
    2) Real sibling modules (`nba_coach_mind`, `nba_spatial_lrapm_and_sinkhorn`,
       `nba_80_rules_and_learned_weights`) are wired with zero phantom module names.
    3) continuity_2yr enforces strict `tipoff_utc <` and `available_at_utc <=` causality.
    """
    src = BUILDER_PATH.read_text(encoding="utf-8")
    assert "nba_referee_eb_engine" not in src
    assert "nba_coach_mind_engine" not in src
    assert "nba_referee_and_scorekeeper_eb" in src
    assert "nba_coach_mind" in src
    assert "nba_spatial_lrapm_and_sinkhorn" in src
    assert "nba_80_rules_and_learned_weights" in src

    tree = ast.parse(src, filename=str(BUILDER_PATH))
    lookup_fn = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_lookup_referee_crew"
    )
    lookup_src = ast.get_source_segment(src, lookup_fn) or ""
    assert "sha256" not in lookup_src, "Referee lookup must never hash strings into fake EB deltas"

    # Also verify continuity_2yr query enforces BOTH tipoff_utc < and available_at_utc <=
    assert "tipoff_utc < TIMESTAMPTZ" in src
    cont_idx = src.index("cont_rows = con.execute")
    cont_block = src[cont_idx : cont_idx + 450]
    assert "tipoff_utc < TIMESTAMPTZ" in cont_block
    assert "available_at_utc <= TIMESTAMPTZ" in cont_block

    pkt = json.loads(SAMPLE_PACKET_PATH.read_text(encoding="utf-8"))
    l06 = pkt["layers"]["L06_nba_altitude_travel_and_dcap"]["signals"]
    assert l06["arena_scorekeeper_home_ast_mult_pg"] > l06["arena_scorekeeper_home_ast_mult_c"]

    l07 = pkt["layers"]["L07_nba_three_referee_crew_eb"]["signals"]
    assert l07["crew_assigned"] is True
    assert l07["duma_eb_status"] == "ASSIGNED_CREW_PRIOR_SHRINK_BASELINE"
    assert l07["n_ref_history_games_total"] == 0
    # When ref history is 0, honest Duma EB shrinks deltas strictly to neutral 0.0 / 1.0
    assert l07["fta_per_48_mult"] == 1.0
    assert l07["pf_per_48_mult"] == 1.0
    assert l07["pace_delta_poss_per_48"] == 0.0
    assert l07["whistle_z"] == 0.0
    assert l07["crew_eb_var"] == pytest.approx(0.9256, abs=1e-4)
    assert l07["trap_blocker_12_enforced"] is True

    l11 = pkt["layers"]["L11_nba_coach_mind_rotations_and_timeouts"]["signals"]
    assert l11["home_starter_minutes_pg"] > 140.0
    assert l11["weimer_hot_sub_cooling_pct_change"] == pytest.approx(-0.161, abs=1e-4)
    assert l11["chu_swartz_foul2_hazard_rate"] > 0.0

    l20 = pkt["layers"]["L20_nba_sinkhorn_vacated_usage_and_aging"]["signals"]
    assert l20["home_sinkhorn_vacated_transport"]["engine"] == "nba_spatial_lrapm_and_sinkhorn:reallocate_vacated_volume_sinkhorn"
    assert l20["home_sinkhorn_vacated_transport"]["conservation_abs_err"] == 0.0
    assert l20["home_sinkhorn_vacated_transport"]["out_players_count"] > 0

    l21 = pkt["layers"]["L21_nba_playmaking_assist_network_and_tov"]["signals"]
    assert l21["home_n_directed_edges"] > 0
    assert l21["home_total_xa_0_2s_weighted"] > 0.0

    l22 = pkt["layers"]["L22_nba_shot_quality_corner3_and_garch_vol"]["signals"]
    assert l22["home_garch11_vol"][0]["fit_method"] == "nba_80_rules.fit_rate_normalized_garch11"
    assert l22["home_garch11_vol"][0]["garch11_cond_vol_pts36"] > 0.0

    l25 = pkt["layers"]["L25_nba_80_rules_interactions_and_treecomp"]["signals"]
    assert l25["rules_80_evaluated"] == 80


def test_continuity_2yr_causal_isolation_across_as_of_dates() -> None:
    pkt_early = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-11-16T00:00:00Z",
        as_of="2026-11-15T20:00:00Z",
        pure_coach_first=True,
    )
    pkt_late = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        pure_coach_first=True,
    )
    assert pkt_early["layers"]["L05_nba_standings_cup_and_tanking"]["signals"]["home_record"] != pkt_late["layers"]["L05_nba_standings_cup_and_tanking"]["signals"]["home_record"]
    assert pkt_early["layers"]["L18_nba_lineup_synergy_and_continuity"]["signals"]["home_continuity_2yr"] != pkt_late["layers"]["L18_nba_lineup_synergy_and_continuity"]["signals"]["home_continuity_2yr"]


def test_trap_blocker_9_b2b_precedence_over_3_in_4_and_hard_zero_revenge() -> None:
    prior_games = [
        {"game_date": "2026-12-01", "away_team": "PHI", "home_team": "BOS"},
        {"game_date": "2026-11-29", "away_team": "BOS", "home_team": "PHI"},
    ]
    res = compute_b2b_and_density_flags(prior_games, "2026-12-02", "PHI", "PHI", "DEN")
    assert res["is_b2b"] is True
    assert res["b2b_subtype"] == "R-H"
    assert res["raw_3_in_4"] is True
    assert res["is_3_in_4"] is False
    assert res["trap_blocker_9_b2b_3in4_non_stacking_enforced"] is True

    prior_3in4_only = [
        {"game_date": "2026-11-30", "away_team": "PHI", "home_team": "DET"},
        {"game_date": "2026-11-29", "away_team": "PHI", "home_team": "TOR"},
    ]
    res2 = compute_b2b_and_density_flags(prior_3in4_only, "2026-12-02", "PHI", "PHI", "DEN")
    assert res2["is_b2b"] is False
    assert res2["is_3_in_4"] is True

    pkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        game_ctx={"home_prior_games": prior_games},
    )
    l01 = pkt["layers"]["L01_nba_schedule_and_tipoff"]["signals"]
    assert l01["home_is_b2b"] is True
    assert l01["home_b2b_subtype"] == "R-H"
    assert l01["home_is_3_in_4"] is False
    assert l01["player_revenge_prior"] == 0.0
    assert l01["social_sentiment_prior"] == 0.0
    assert l01["narrative_priors_hard_zeroed"] is True


def test_canonical_nba_domain_invariants_across_layers() -> None:
    assert len(NBA_ARENA_METADATA) == 30
    assert NBA_ARENA_METADATA["DEN"]["elevation_ft"] == 5280
    assert NBA_ARENA_METADATA["UTA"]["elevation_ft"] == 4226
    assert compute_haversine_miles(39.7487, -105.0077, 39.9012, -75.1720) > 1500.0

    pkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
    )
    assert pkt["layers"]["L04_nba_paired_hfa_and_series_rematch"]["signals"]["kvam_sokol_shrunk_single_venue_hfa_pts"] == pytest.approx(1.6359, abs=1e-4)
    assert pkt["layers"]["L04_nba_paired_hfa_and_series_rematch"]["signals"]["overclaim_5_guard_active"] is True
    assert pkt["layers"]["L08_nba_fatigue_minutes_and_schedule_spot"]["signals"]["nessis_2017_conversion_fatigue_weight"] == 1.0
    assert pkt["layers"]["L08_nba_fatigue_minutes_and_schedule_spot"]["signals"]["nessis_2017_volume_fatigue_weight"] == 0.3
    assert pkt["layers"]["L16_nba_coach_player_trust_and_closing5"]["signals"]["bunker_pub8_label_validated"] is True
    assert pkt["layers"]["L17_nba_player_vs_scheme_shot_zones"]["signals"]["raw_opp_3pt_pct_banned"] is True
    assert pkt["layers"]["L18_nba_lineup_synergy_and_continuity"]["signals"]["min_poss_nonlinear_synergy"] == 30
    assert pkt["layers"]["L23_nba_clutch_foul_up3_and_ot_tail"]["signals"]["foul_up3_t_s_veto_sec"] == 3.0
    assert pkt["layers"]["L23_nba_clutch_foul_up3_and_ot_tail"]["signals"]["oroft_cutoff"] == pytest.approx(0.583, abs=1e-4)

    sink = sinkhorn_vacated_usage_transport(
        22.5,
        [
            {"name": "Player A", "mpg": 34.0, "usage_pct": 25.0, "ts_pct": 0.59, "ast_per_36": 7.5},
            {"name": "Player B", "mpg": 28.0, "usage_pct": 18.0, "ts_pct": 0.56, "ast_per_36": 3.0},
        ],
    )
    assert sink["conservation_error_pct"] < 0.01
    assert sink["skinner_sandholtz_ts_drag_slope"] < 0.0


def test_pure_7bit_ascii_all_owned_files() -> None:
    for path in (BUILDER_PATH, Path(__file__).resolve(), SAMPLE_PACKET_PATH):
        raw = path.read_bytes()
        non_ascii = [(idx, b) for idx, b in enumerate(raw) if b >= 128]
        assert not non_ascii, f"Non-ASCII byte(s) in {path}: {non_ascii[:5]}"


def test_nba_26_layers_validates_without_jsonschema_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    import copy
    import intelligence.nba.reasoning.nba_26_layer_context_builder as mod

    monkeypatch.setitem(sys.modules, "jsonschema", None)
    monkeypatch.setattr(mod, "jsonschema", None)
    mod._SCHEMA_VALIDATOR_CACHE.clear()
    try:
        pkt = build_nba_26_layer_context_packet(
            away_team="DEN",
            home_team="PHI",
            tipoff_utc="2026-12-03T00:00:00Z",
            as_of="2026-12-02T20:00:00Z",
            game_id="401910077",
            pure_coach_first=False,
            market_weight=0.05,
            validate=True,
        )
        assert len(pkt["layers"]) == 26

        bad_missing = copy.deepcopy(pkt)
        del bad_missing["packet_id"]
        with pytest.raises(SchemaContractValidationError):
            validate_context_packet_schema(bad_missing)

        bad_extra = copy.deepcopy(pkt)
        bad_extra["unexpected_field"] = 1
        with pytest.raises(SchemaContractValidationError):
            validate_context_packet_schema(bad_extra)

        bad_leak = copy.deepcopy(pkt)
        bad_leak["as_of"] = "2026-12-03T00:00:00Z"
        with pytest.raises(TemporalLeakageError):
            validate_context_packet_schema(bad_leak)
    finally:
        mod._SCHEMA_VALIDATOR_CACHE.clear()


def test_six_fixed_layer_keys_l07_l12_l16_l17_l18_l20_and_l25_l26() -> None:
    from intelligence.nba.reasoning.nba_26_layer_context_builder import _lookup_referee_crew

    # L07: today_slate_summary fallback keys (crew_fta_per_48_mult, etc.)
    ref_doc = {
        "today_slate_summary": [
            {
                "away_team": "DEN",
                "home_team": "PHI",
                "crew_status": "ASSIGNED_CREW_EB_EMPIRICAL",
                "crew_chief": "Scott Foster",
                "referee": "Tony Brothers",
                "umpire": "Ed Malloy",
                "crew_fta_per_48_mult": 1.045,
                "crew_pf_per_48_mult": 1.032,
                "crew_pace_drag": 0.45,
                "crew_whistle_z": 0.88,
                "crew_eb_var": 0.71,
                "n_ref_history_games_total": 42,
            }
        ]
    }
    l07_res = _lookup_referee_crew("DEN", "PHI", "2026-12-02", {}, ref_doc)
    assert l07_res["crew_assigned"] is True
    assert l07_res["fta_per_48_mult"] == pytest.approx(1.045, abs=1e-6)
    assert l07_res["pf_per_48_mult"] == pytest.approx(1.032, abs=1e-6)
    assert l07_res["pace_drag"] == pytest.approx(0.45, abs=1e-6)
    assert l07_res["whistle_z"] == pytest.approx(0.88, abs=1e-6)
    assert l07_res["n_ref_history_games_total"] == 42

    pkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        pure_coach_first=False,
        market_weight=0.05,
        stage5_market_snapshot={
            "posted": True,
            "side_a": "away",
            "home_ml_american": -220,
            "away_ml_american": 185,
        },
    )

    # L12: NESSIS uses beta_d/beta_o from real players instead of 0.0 -> != 0.61 neutral
    l12 = pkt["layers"]["L12_nba_rim_protection_and_glass_geometry"]["signals"]
    assert l12["nessis_2023_rim_team_drb_prob"] != pytest.approx(0.61, abs=1e-4)

    # L16: Coach foul_hook_profile wired
    l16 = pkt["layers"]["L16_nba_coach_player_trust_and_closing5"]["signals"]
    assert "home_low_foul_star_hook_rate" in l16
    assert "away_low_foul_star_hook_rate" in l16
    assert isinstance(l16["home_over_sits_low_foul_stars"], bool)

    # L17: Two-sided Rao-Blackwellized 3PT defense with real base_3pa
    l17 = pkt["layers"]["L17_nba_player_vs_scheme_shot_zones"]["signals"]
    assert l17["rao_blackwell_home_expected_3p_pct"] > 0.0
    assert l17["rao_blackwell_away_expected_3p_pct"] > 0.0
    assert l17["rao_blackwell_away_expected_3pt_pts"] > 0.0

    # L18: evaluate_lrapm_lineup receives eb_orapm / eb_drapm_saved -> non-zero lineup net rating
    l18 = pkt["layers"]["L18_nba_lineup_synergy_and_continuity"]["signals"]
    assert l18["home_lrapm_lineup_net_rating"] != 0.0
    assert l18["away_lrapm_lineup_net_rating"] != 0.0

    # L20: Sinkhorn receives USG in pct points (> 5.0) and TsPct
    l20 = pkt["layers"]["L20_nba_sinkhorn_vacated_usage_and_aging"]["signals"]
    assert l20["home_sinkhorn_vacated_transport"]["vacated_usg_share"] > 5.0
    assert l20["away_sinkhorn_vacated_transport"]["vacated_usg_share"] > 5.0

    # L25: Two-sided 80-rules evaluation
    l25 = pkt["layers"]["L25_nba_80_rules_interactions_and_treecomp"]["signals"]
    assert l25["two_sided_l25_wired"] is True
    assert "home_rules_80_triggered_count" in l25
    assert "away_rules_80_triggered_count" in l25
    assert "home_vacated_usage_delta" in l25
    assert "away_vacated_usage_delta" in l25

    # L26: side_a market consensus anchor
    l26 = pkt["layers"]["L26_nba_market_price_check_last"]["signals"]
    assert l26["side_a"] == "away"
    assert l26["market_consensus_anchor_side_a"] == pytest.approx(l26["pinnacle_ml_fair_away"], abs=1e-6)
    assert l26["pinnacle_ml_fair_home"] > l26["pinnacle_ml_fair_away"]


def test_paired_hfa_formula_neutral_court_and_slate_date_bitemporal() -> None:
    from intelligence.nba.stars_at_the_gate_and_paired_hfa import (
        build_kvam_sokol_anchor_and_live_paired_hfa,
        compute_empirical_bayes_nba_hfa,
        compute_paired_hfa,
    )
    from intelligence.nba.referees.nba_referee_and_scorekeeper_eb import (
        fit_causal_arena_scorekeeper_bias,
        fit_duma_lake_foul_baseline,
    )

    # Paired HFA 0.5 * (M_home - M_away) and 0.0 on neutral court
    assert compute_paired_hfa(8.0, 2.0, neutral_site=False) == pytest.approx(3.0, abs=1e-6)
    assert compute_paired_hfa(8.0, 2.0, neutral_site=True) == 0.0

    eb_neutral = compute_empirical_bayes_nba_hfa(
        [5.0, 8.0, -2.0, 10.0, 4.0],
        [3.0, 1.0, 6.0, -4.0, 2.0],
        neutral_site=True,
    )
    assert eb_neutral["paired_margin_team_strength_free_hfa_pts"] == 0.0
    assert eb_neutral["shrinkage_corrected_kvam_sokol_single_venue_hfa_pts"] == 0.0

    pkt_neutral = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        game_ctx={"neutral_site": True},
    )
    l04_n = pkt_neutral["layers"]["L04_nba_paired_hfa_and_series_rematch"]["signals"]
    assert l04_n["neutral_site"] is True
    assert l04_n["kvam_sokol_shrunk_single_venue_hfa_pts"] == 0.0
    assert l04_n["home_team_empirical_bayes_hfa_pts"] == 0.0

    # Strict < slate_date bitemporal cutoff on DuckDB queries
    hfa_early = build_kvam_sokol_anchor_and_live_paired_hfa(slate_date="2025-02-01")
    hfa_late = build_kvam_sokol_anchor_and_live_paired_hfa(slate_date="2026-12-02")
    assert hfa_early["modern_paired_reestimation"]["pair_sample_n"] < hfa_late["modern_paired_reestimation"]["pair_sample_n"]

    base_early = fit_duma_lake_foul_baseline("2026-11-15", slate_date="2026-11-15")
    base_late = fit_duma_lake_foul_baseline("2026-12-02", slate_date="2026-12-02")
    assert base_early["max_game_date"] < "2026-11-15"
    assert base_late["max_game_date"] < "2026-12-02"
    assert base_early["n_games"] < base_late["n_games"]

    sk_early = fit_causal_arena_scorekeeper_bias("2026-11-15", slate_date="2026-11-15")
    assert sk_early["max_game_date"] < "2026-11-15"


def test_l04_dynamic_paired_hfa_and_l25_oob_sink_fix() -> None:
    pkt_early = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2025-02-02T00:00:00Z",
        as_of="2025-02-01T20:00:00Z",
    )
    pkt_late = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
    )
    l04_early = pkt_early["layers"]["L04_nba_paired_hfa_and_series_rematch"]["signals"]
    l04_late = pkt_late["layers"]["L04_nba_paired_hfa_and_series_rematch"]["signals"]
    assert l04_early["paired_hfa_recomputed_dynamically"] is True
    assert l04_late["paired_hfa_recomputed_dynamically"] is True
    assert l04_early["paired_hfa_causal_slate_cutoff"] == "2025-02-01"
    assert l04_late["paired_hfa_causal_slate_cutoff"] == "2026-12-02"
    assert l04_early["pair_sample_n"] < l04_late["pair_sample_n"]

    l12_late = pkt_late["layers"]["L12_nba_rim_protection_and_glass_geometry"]["signals"]
    l25_late = pkt_late["layers"]["L25_nba_80_rules_interactions_and_treecomp"]["signals"]
    if l12_late["oob_rebound_sink_rate"] > 0.0:
        assert l25_late["includes_team_oob_reb_sink"] is False

