from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.canonical_unified_engine import evaluate_game_on_canonical_unified_spine
from intelligence.ncaaf.data_ingestor import _fetch_city_weather, _match_an_game, _parse_action_network_games
from intelligence.ncaaf.sovereign_ncaaf_engine import (
    NCAAF_CANONICAL_CONSTANTS,
    evaluate_ncaaf_slate,
    fit_chronological_college_ratings,
    simulate_ncaaf_game_10k,
)
from intelligence.ncaaf.walkforward_calibration import DEFAULT_CALIBRATION_OUT_PATH


def _load_fbs_bundle() -> dict:
    p = REPO_ROOT / "data" / "ncaaf" / "fbs_games_2026_live.json"
    return json.loads(p.read_text(encoding="utf-8"))


def test_chronological_zero_leakage_college_ratings() -> None:
    bundle = _load_fbs_bundle()
    games = bundle["games"]
    full_w7 = fit_chronological_college_ratings(games, before_week=8)
    stripped = [g for g in games if int(g.get("week") or 0) < 8]
    only_w7 = fit_chronological_college_ratings(stripped, before_week=None)

    assert full_w7["n_games"] == only_w7["n_games"]
    assert full_w7["elo"] == only_w7["elo"]
    assert full_w7["fitted_hfa_pts"] == only_w7["fitted_hfa_pts"]
    assert full_w7["fitted_margin_sigma"] == only_w7["fitted_margin_sigma"]


def test_strict_college_vs_nfl_separation_and_zero_multigrain_bleed() -> None:
    bundle = _load_fbs_bundle()
    ratings = fit_chronological_college_ratings(bundle["games"])

    assert NCAAF_CANONICAL_CONSTANTS["nfl_sigma_excluded"] == 13.45
    assert ratings["fitted_margin_sigma"] >= NCAAF_CANONICAL_CONSTANTS["min_college_sigma"]
    assert ratings["fitted_margin_sigma"] != 13.45
    assert 1.8 <= ratings["fitted_hfa_pts"] < 4.1

    # Explicitly verify colliding abbreviations (MIA=Miami Hurricanes vs NFL Dolphins, HOU=Houston Cougars vs Texans)
    sp_ncaaf = evaluate_game_on_canonical_unified_spine(
        {"sport": "NCAAF", "away_team": "MIA", "home_team": "HOU", "commence_time_utc": "2026-12-05T00:00:00Z"}
    )
    assert sp_ncaaf["multigrain_team_posteriors"]["net_home_prob_nudge"] == 0.0
    assert sp_ncaaf["multigrain_team_posteriors"]["away"]["matched"] is False
    assert sp_ncaaf["multigrain_team_posteriors"]["home"]["matched"] is False
    assert sp_ncaaf["connected_dossier_crosscheck"]["matched"] is False
    assert sp_ncaaf["xsituational_and_settlement_audit"]["xsweep_profiles_loaded"] == {}
    assert sp_ncaaf["equation_21419_audit"]["evaluated"] is False
    assert sp_ncaaf["equation_21419_audit"]["orthogonal_residual_delta_logit"] == 0.0


def test_action_network_matcher_blocks_week_and_qualifier_collisions() -> None:
    sample_an = {
        "games": [
            {
                "id": 309829,
                "status": "scheduled",
                "start_time": "2026-11-29T02:30:00.000Z",
                "away_team_id": 101,
                "home_team_id": 202,
                "teams": [
                    {"id": 202, "abbr": "USU", "full_name": "Utah State Aggies", "display_name": "Utah State"},
                    {"id": 101, "abbr": "TXST", "full_name": "Texas State Bobcats", "display_name": "Texas State"},
                ],
                "markets": {
                    "15": {
                        "event": {
                            "spread": [
                                {"side": "away", "team_id": 101, "value": -7.0, "odds": -108},
                                {"side": "home", "team_id": 202, "value": 7.0, "odds": -102},
                            ]
                        }
                    }
                },
            },
            {
                "id": 999002,
                "status": "scheduled",
                "start_time": "2026-11-28T20:30:00.000Z",
                "away_team_id": 301,
                "home_team_id": 302,
                "teams": [
                    {"id": 302, "abbr": "UGA", "full_name": "Georgia Bulldogs", "display_name": "Georgia"},
                    {"id": 301, "abbr": "GT", "full_name": "Georgia Tech Yellow Jackets", "display_name": "Georgia Tech"},
                ],
                "markets": {
                    "15": {
                        "event": {
                            "spread": [
                                {"side": "away", "team_id": 301, "value": 13.5, "odds": -108},
                                {"side": "home", "team_id": 302, "value": -13.5, "odds": -102},
                            ]
                        }
                    }
                },
            },
        ]
    }
    parsed = _parse_action_network_games(sample_an)
    # 1. TTU @ UTAH on Dec 5 MUST NEVER match TXST @ USU on Nov 29
    bad_week_match = _match_an_game(
        {
            "away_abbr": "TTU",
            "home_abbr": "UTAH",
            "away_name": "Texas Tech Red Raiders",
            "home_name": "Utah Utes",
            "date_utc": "2026-12-05T01:00Z",
        },
        parsed,
    )
    assert bad_week_match is None

    # 2. Even on same date, Utah != Utah State and Texas Tech != Texas State
    bad_qual_match = _match_an_game(
        {
            "away_abbr": "",
            "home_abbr": "",
            "away_name": "Texas Tech Red Raiders",
            "home_name": "Utah Utes",
            "date_utc": "2026-11-29T02:30Z",
        },
        parsed,
    )
    assert bad_qual_match is None

    # 3. Genuine same-day matchup matches cleanly; Florida != Florida Atlantic and Miami != Miami (OH)
    good = _match_an_game(
        {
            "away_abbr": "GT",
            "home_abbr": "UGA",
            "away_name": "Georgia Tech Yellow Jackets",
            "home_name": "Georgia Bulldogs",
            "date_utc": "2026-11-28T20:30Z",
        },
        parsed,
    )
    assert good is not None and good["an_game_id"] == 999002

    fau_match = _match_an_game(
        {
            "away_abbr": "FAU",
            "home_abbr": "UGA",
            "away_name": "Florida Atlantic Owls",
            "home_name": "Georgia Bulldogs",
            "date_utc": "2026-11-28T20:30Z",
        },
        _parse_action_network_games({
            "games": [{
                "id": 777001,
                "status": "scheduled",
                "start_time": "2026-11-28T20:30:00Z",
                "away_team_id": 1,
                "home_team_id": 2,
                "teams": [
                    {"id": 1, "abbr": "FLA", "full_name": "Florida Gators", "display_name": "Florida"},
                    {"id": 2, "abbr": "UGA", "full_name": "Georgia Bulldogs", "display_name": "Georgia"},
                ],
                "markets": {},
            }]
        }),
    )
    assert fau_match is None


def test_simulation_conservation_dispersion_and_walkforward_oos() -> None:
    bundle = _load_fbs_bundle()
    ratings = fit_chronological_college_ratings(bundle["games"])
    team_stats = bundle.get("team_stats_by_id") or {}

    scheduled = [g for g in bundle["games"] if g.get("status") == "STATUS_SCHEDULED" and g.get("live_enrichment")]
    assert len(scheduled) > 0
    sim = simulate_ncaaf_game_10k(scheduled[0], ratings, team_stats, n_sims=4000)
    assert sim["conservation_residual"] == 0.0
    assert len(sim["phase1_internal_sha256"]) == 64
    # Empirical college SD (~15-19 pts) without 2.57x negative-binomial blowup (25.56)
    assert 13.5 <= sim["sim_sd_margin"] <= 20.5
    assert sim["situational_overlay"]["trench_pressure"]["bk528_home_ncaa_sack_deduction"] <= 0.0

    cal = json.loads(DEFAULT_CALIBRATION_OUT_PATH.read_text(encoding="utf-8"))
    bm_a = cal["fbs_season_walkforward"]
    bm_b = cal["market_splits_calibrator"]["benchmark_b"]
    assert bm_a["n_oos_games"] >= 400
    assert bm_a["accuracy"] > 0.60
    assert bm_b["status"] == "VERIFIED_OOS_CLEAN_ESPN_PICKCENTER"
    assert bm_b["event_overlap_count"] == 0
    assert bm_b["n_oos"] >= 80


def test_proper_scoring_calibration_and_strict_tier_b_quarantine_gate() -> None:
    bundle = _load_fbs_bundle()
    cal = json.loads(DEFAULT_CALIBRATION_OUT_PATH.read_text(encoding="utf-8"))
    bm_a = cal["fbs_season_walkforward"]
    bm_b = cal["market_splits_calibrator"]["benchmark_b"]

    for req_a in ("spiegelhalter_z", "siegert_decomposition", "empirical_margin_crps", "manokhin_csp_adaptive_90"):
        assert req_a in bm_a, f"Missing Benchmark A corpus metric: {req_a}"
    for req_b in ("spiegelhalter_z", "siegert_decomposition", "merkle_flores_paired_ci", "shuffled_time_placebo", "readiness_gate"):
        assert req_b in bm_b, f"Missing Benchmark B corpus metric: {req_b}"
    assert bm_b["merkle_flores_paired_ci"]["clustered"] is True

    gate = bm_b["readiness_gate"]
    assert gate["readiness_tier"] == "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
    assert gate["publish_official_picks_allowed"] is False

    from datetime import datetime

    slate = evaluate_ncaaf_slate(bundle, walkforward_cal=cal, now_utc=datetime(2026, 11, 28, 20, 0, 0))
    assert slate["qualified_edges_count"] == 0
    assert slate["qualified_plays"] == []
    all_candidates = [c for g in slate["games"] for c in g.get("candidates", [])]
    assert len(all_candidates) > 0
    for rec in all_candidates:
        assert rec["publishAllowed"] is False
        assert rec["decision"] != "QUALIFIED_EDGE"
        assert rec["kelly_fraction"] == 0.0
        assert len(rec["vetoes"]) >= 1


def test_weather_nws_timezone_wind_range_zero_temp_and_fail_closed(monkeypatch) -> None:
    def _fake_fetch_json(url: str, timeout: int = 8):
        if "geocoding-api.open-meteo.com" in url:
            return {"results": [{"country_code": "US", "admin1": "OH", "latitude": 40.001, "longitude": -83.019, "elevation": 228}]}
        # Simulate stale Open-Meteo horizon (days away from kickoff) -> must NOT return index 0!
        return {"hourly": {"time": ["2026-11-20T00:00"], "temperature_2m": [70.0]}}

    class _FakeResp:
        def __init__(self, payload: dict) -> None:
            self._data = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def _fake_urlopen(req, timeout=8):
        u = getattr(req, "full_url", str(req))
        if "/points/" in u:
            return _FakeResp({"properties": {"forecastHourly": "https://api.weather.gov/gridpoints/ILN/80,80/forecast/hourly"}})
        return _FakeResp({
            "properties": {
                "periods": [
                    {
                        # Local EST (-05:00) == 17:00 UTC! Must pick THIS period (0F, 12 to 18 mph), NOT 17:00-05:00!
                        "startTime": "2026-11-28T12:00:00-05:00",
                        "windSpeed": "12 to 18 mph",
                        "temperature": 0,
                        "probabilityOfPrecipitation": {"value": 65},
                    },
                    {
                        "startTime": "2026-11-28T17:00:00-05:00",
                        "windSpeed": "Calm",
                        "temperature": 38,
                        "probabilityOfPrecipitation": {"value": 0},
                    },
                ]
            }
        })

    monkeypatch.setattr("intelligence.ncaaf.data_ingestor._fetch_json", _fake_fetch_json)
    with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        wx = _fetch_city_weather("Columbus", "OH", "2026-11-28T17:00:00Z")
    assert wx["source"] == "nws_live"
    assert wx["weather_available"] is True
    assert wx["forecast_hour_utc"].endswith("+00:00")
    assert wx["wind_mph"] == 15.0
    assert wx["gust_mph"] == 18.0
    assert wx["temp_f"] == 0.0

    with mock.patch("urllib.request.urlopen", side_effect=RuntimeError("NWS down")):
        wx_fail = _fetch_city_weather("Columbus", "OH", "2026-11-28T17:00:00Z")
    assert wx_fail["source"] == "weather_unavailable_fail_closed"
    assert wx_fail["weather_available"] is False
    assert wx_fail["wind_mph"] == 0.0


def test_geocoding_exact_state_prevents_in_illinois_collision(monkeypatch) -> None:
    def _fake_geo(url: str, timeout: int = 8):
        if "geocoding-api.open-meteo.com" in url:
            if "Bloomington" in url:
                return {
                    "results": [
                        {"country_code": "US", "admin1": "Illinois", "latitude": 40.484, "longitude": -88.993, "elevation": 243},
                        {"country_code": "US", "admin1": "Indiana", "latitude": 39.165, "longitude": -86.526, "elevation": 235},
                    ]
                }
            # Simulate Open-Meteo returning only Athens GR + Athens GA when caller asked for ("Athens", "OH")
            return {
                "results": [
                    {"country_code": "GR", "admin1": "Attica", "latitude": 37.98, "longitude": 23.72, "elevation": 70},
                    {"country_code": "US", "admin1": "Georgia", "latitude": 33.96, "longitude": -83.37, "elevation": 200},
                ]
            }
        return {"hourly": {"time": ["2026-11-28T17:00"], "temperature_2m": [34.0], "wind_speed_10m": [8.0], "wind_gusts_10m": [12.0], "precipitation_probability": [10.0], "precipitation": [0.0]}}

    monkeypatch.setattr("intelligence.ncaaf.data_ingestor._fetch_json", _fake_geo)
    wx = _fetch_city_weather("Bloomington", "IN", "2026-11-28T17:00:00Z")
    assert wx["source"] == "open_meteo_live"
    assert abs(wx["lat"] - 39.165) < 1e-3
    assert abs(wx["lon"] - (-86.526)) < 1e-3

    # Athens, OH MUST resolve via Ohio fallback (39.329, -82.101), NEVER Athens, GA (33.96, -83.37)!
    wx_oh = _fetch_city_weather("Athens", "OH", "2026-11-28T17:00:00Z")
    assert abs(wx_oh["lat"] - 39.329) < 1e-3
    assert abs(wx_oh["lon"] - (-82.101)) < 1e-3


def test_ncaaf_dossier_strict_7bit_ascii() -> None:
    dossier = (
        REPO_ROOT
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-28"
        / "ncaaf-sovereign-model-and-rivalry-saturday-dossier-2026-11-28.md"
    )
    raw = dossier.read_bytes()
    assert all(b <= 127 for b in raw), "Dossier contains non-ASCII bytes violating inv_17"
