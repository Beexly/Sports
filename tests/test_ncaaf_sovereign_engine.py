from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.ncaaf.data_ingestor import _fetch_city_weather, _match_an_game, _parse_action_network_games
from intelligence.ncaaf.sovereign_ncaaf_engine import (
    NCAAF_CANONICAL_CONSTANTS,
    evaluate_ncaaf_slate,
    fit_chronological_college_ratings,
    simulate_ncaaf_game_10k,
)
from intelligence.ncaaf.walkforward_calibration import (
    DEFAULT_CALIBRATION_OUT_PATH,
    run_ncaaf_walkforward_calibration,
)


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


def test_strict_college_vs_nfl_separation_and_fcs_hfa_pooling() -> None:
    bundle = _load_fbs_bundle()
    ratings = fit_chronological_college_ratings(bundle["games"])

    assert NCAAF_CANONICAL_CONSTANTS["nfl_sigma_excluded"] == 13.45
    assert ratings["fitted_margin_sigma"] >= NCAAF_CANONICAL_CONSTANTS["min_college_sigma"]
    assert ratings["fitted_margin_sigma"] != 13.45
    # Bayesian shrinkage toward 2.6 college prior keeps fitted HFA strictly below clip (4.1)
    assert 1.8 <= ratings["fitted_hfa_pts"] < 4.1


def test_action_network_matcher_handles_top_level_team_ids() -> None:
    sample_an = {
        "games": [
            {
                "id": 999001,
                "status": "scheduled",
                "start_time": "2026-11-28T20:30:00.000Z",
                "away_team_id": 101,
                "home_team_id": 202,
                "teams": [
                    {"id": 202, "abbr": "UGA", "full_name": "Georgia Bulldogs", "display_name": "Georgia"},
                    {"id": 101, "abbr": "GT", "full_name": "Georgia Tech Yellow Jackets", "display_name": "Georgia Tech"},
                ],
                "markets": {
                    "15": {
                        "event": {
                            "spread": [
                                {"side": "away", "team_id": 101, "value": 13.5, "odds": -108},
                                {"side": "home", "team_id": 202, "value": -13.5, "odds": -102},
                            ],
                            "total": [
                                {"side": "over", "value": 54.5, "odds": -105},
                                {"side": "under", "value": 54.5, "odds": -105},
                            ],
                        }
                    },
                    "68": {
                        "event": {
                            "spread": [
                                {"side": "away", "team_id": 101, "value": 13.5, "odds": -110},
                                {"side": "home", "team_id": 202, "value": -13.5, "odds": -110},
                            ]
                        }
                    },
                },
            }
        ]
    }
    parsed = _parse_action_network_games(sample_an)
    assert len(parsed) == 1
    assert parsed[0]["away_abbr"] == "GT"
    assert parsed[0]["home_abbr"] == "UGA"

    matched = _match_an_game(
        {"away_abbr": "GT", "home_abbr": "UGA", "away_name": "Georgia Tech Yellow Jackets", "home_name": "Georgia Bulldogs"},
        parsed,
    )
    assert matched is not None
    assert matched["books_count"] == 2
    assert "15" in matched["spread_by_book"]


def test_simulation_conservation_phase1_seal_and_walkforward_oos() -> None:
    bundle = _load_fbs_bundle()
    ratings = fit_chronological_college_ratings(bundle["games"])
    team_stats = bundle.get("team_stats_by_id") or {}

    scheduled = [g for g in bundle["games"] if g.get("status") == "STATUS_SCHEDULED" and g.get("live_enrichment")]
    assert len(scheduled) > 0
    sim = simulate_ncaaf_game_10k(scheduled[0], ratings, team_stats, n_sims=2000)
    assert sim["conservation_residual"] == 0.0
    assert len(sim["phase1_internal_sha256"]) == 64
    assert sim["situational_overlay"]["trench_pressure"]["bk528_home_ncaa_sack_deduction"] <= 0.0

    cal = json.loads(DEFAULT_CALIBRATION_OUT_PATH.read_text(encoding="utf-8"))
    bm_a = cal["fbs_season_walkforward"]
    bm_b = cal["market_splits_calibrator"]["benchmark_b"]
    assert bm_a["n_oos_games"] >= 400
    assert bm_a["accuracy"] > 0.60
    assert bm_b["n_oos"] >= 150
    assert bm_b["beats_market_fair_brier"] is True
    assert bm_b["model_calibrated_oos"]["brier"] < bm_b["market_fair_oos"]["brier"]

    card = json.loads((REPO_ROOT / "data" / "ncaaf" / "ncaaf_2026_11_28_rivalry_saturday_card.json").read_text(encoding="utf-8"))
    assert card["pre_kickoff_games_evaluated"] >= 1
    for g in card["games"]:
        assert g["phase1_sealed"] is True
        assert g["conservation_residual"] == 0.0
        assert isinstance(g["spine_3engine_verdict"], str) and len(g["spine_3engine_verdict"]) > 0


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


def test_proper_scoring_calibration_and_quarantine_gate_enforced() -> None:
    bundle = _load_fbs_bundle()
    cal = json.loads(DEFAULT_CALIBRATION_OUT_PATH.read_text(encoding="utf-8"))
    bm_a = cal["fbs_season_walkforward"]
    bm_b = cal["market_splits_calibrator"]["benchmark_b"]

    for req_a in ("spiegelhalter_z", "siegert_decomposition", "empirical_margin_crps", "manokhin_csp_adaptive_90"):
        assert req_a in bm_a, f"Missing Benchmark A corpus metric: {req_a}"
    for req_b in ("spiegelhalter_z", "siegert_decomposition", "merkle_flores_paired_ci", "shuffled_time_placebo", "readiness_gate"):
        assert req_b in bm_b, f"Missing Benchmark B corpus metric: {req_b}"

    gate = bm_b["readiness_gate"]
    assert gate["readiness_tier"] == "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
    assert gate["publish_official_picks_allowed"] is False
    assert gate["daily_environment_content_allowed"] is True

    slate = evaluate_ncaaf_slate(bundle, walkforward_cal=cal)
    all_candidates = [c for g in slate["games"] for c in g.get("candidates", [])]
    assert len(all_candidates) > 0
    for rec in all_candidates + list(slate["qualified_plays"]):
        assert "quarantine_gate" in rec
        assert rec["publishAllowed"] is False


def test_weather_nws_fallback_and_fail_closed(monkeypatch) -> None:
    def _fake_fetch_json(url: str, timeout: int = 8):
        if "geocoding-api.open-meteo.com" in url:
            return {"results": [{"country_code": "US", "admin1": "OH", "latitude": 40.001, "longitude": -83.019, "elevation": 228}]}
        return None  # simulate Open-Meteo forecast outage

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
                        "startTime": "2026-11-28T17:00:00+00:00",
                        "windSpeed": "16 mph",
                        "temperature": 31,
                        "probabilityOfPrecipitation": {"value": 65},
                    }
                ]
            }
        })

    monkeypatch.setattr("intelligence.ncaaf.data_ingestor._fetch_json", _fake_fetch_json)
    with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        wx = _fetch_city_weather("Columbus", "OH", "2026-11-28T17:00:00Z")
    assert wx["source"] == "nws_live"
    assert wx["weather_available"] is True
    assert wx["wind_mph"] == 16.0

    with mock.patch("urllib.request.urlopen", side_effect=RuntimeError("NWS down")):
        wx_fail = _fetch_city_weather("Columbus", "OH", "2026-11-28T17:00:00Z")
    assert wx_fail["source"] == "weather_unavailable_fail_closed"
    assert wx_fail["weather_available"] is False
    assert wx_fail["wind_mph"] == 0.0

