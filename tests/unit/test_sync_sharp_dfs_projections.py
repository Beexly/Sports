"""Unit tests for scripts/ops/sync_sharp_dfs_projections.py."""
from __future__ import annotations

import copy
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = _REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sync_sharp_dfs_projections import (  # noqa: E402
    _apply_sync_to_pool_doc,
    _build_player_stat_index,
    compute_dk_ppr_from_sharp_props,
    compute_dst_dual_projections,
    devigged_expected_stat,
    sync_pool_projections,
)
from sync_sharp_dfs_projections import (  # noqa: E402
    main as sync_main,
)


def test_devigged_expected_stat_symmetry() -> None:
    assert devigged_expected_stat(250.5, 0.50, 60.0) == pytest.approx(250.5, abs=0.05)
    assert devigged_expected_stat(250.5, 0.62, 60.0) > 250.5
    assert devigged_expected_stat(250.5, 0.38, 60.0) < 250.5


def test_qb_dk_ppr_scoring_no_pass_td_double_count() -> None:
    res = compute_dk_ppr_from_sharp_props(
        "QB",
        {
            "pass_yds": 265.0,  # nosec B105
            "pass_tds": 1.9,  # nosec B105
            "interceptions": 0.7,
            "rush_yds": 24.0,
        },
    )
    # Base: 265*0.04 + 1.9*4 - 0.7 + 24*0.1 + QB rush TD 0.12*6 = 20.62 + bonus
    assert 20.6 < res["sharp_proj"] < 23.0
    assert res["bonus_pts"] > 0.0


def test_wr_rb_dk_ppr_scoring_with_anytime_td_and_receptions() -> None:
    res = compute_dk_ppr_from_sharp_props(
        "WR",
        {
            "rec_yds": 82.0,
            "receptions": 6.4,
            "anytime_td": 0.45,
        },
    )
    # Base: 8.2 + 6.4 + 2.7 = 17.3 + 100-yd bonus expectation
    assert res["sharp_proj"] > 17.5
    assert "rec_yds" in res["matched_stats"]
    assert "receptions" in res["matched_stats"]


def test_dst_dual_projections_no_dome_wx_leak_and_monotonic() -> None:
    dome = compute_dst_dual_projections(
        17.5, spread=-3.5, is_indoor=True, wind_mph=28.0, precip_prob=90.0
    )
    outdoor_calm = compute_dst_dual_projections(
        17.5, spread=-3.5, is_indoor=False, wind_mph=5.0, precip_prob=0.0
    )
    outdoor_wind = compute_dst_dual_projections(
        17.5, spread=-3.5, is_indoor=False, wind_mph=24.0, precip_prob=75.0
    )
    high_opp = compute_dst_dual_projections(
        29.5, spread=7.0, is_indoor=False, wind_mph=5.0, precip_prob=0.0
    )

    assert dome["dst_vegas_pure"] == dome["dst_wx_adj"]
    assert outdoor_calm["dst_vegas_pure"] == outdoor_wind["dst_vegas_pure"]
    assert outdoor_wind["dst_wx_adj"] > outdoor_wind["dst_vegas_pure"]
    assert outdoor_calm["dst_vegas_pure"] > high_opp["dst_vegas_pure"]


def test_inactive_player_zeroed_and_divergence_flagged_without_mutating_pool() -> None:
    pool_doc = {
        "games": [
            {
                "homeTeam": "ARI",
                "awayTeam": "PHI",
                "homeImpliedPts": 16.5,
                "awayImpliedPts": 21.0,
                "spread": 4.5,
                "isIndoor": True,
            }
        ],
        "players": [
            {
                "name": "Joe Milton III",
                "pos": "QB",
                "team": "PHI",
                "opp": "ARI",
                "salary": 5500,
                "status": "S",
                "proj": 21.0,
                "impliedPts": 21.0,
                "slateIds": [157399],
            },
            {
                "name": "Jordan Addison",
                "pos": "WR",
                "team": "MIN",
                "opp": "CAR",
                "salary": 4600,
                "status": "S",
                "proj": 7.0,
                "impliedPts": 25.8,
                "slateIds": [157399],
            },
            {
                "name": "Cardinals",
                "pos": "DST",
                "team": "ARI",
                "opp": "PHI",
                "salary": 2800,
                "status": "S",
                "oppImpliedPts": 21.0,
                "slateIds": [157399],
            },
        ],
    }
    snapshot = copy.deepcopy(pool_doc)
    sharp_props = [
        {"player_norm": "jordan addison", "stat": "rec_yds", "line": 68.5, "p_fair_over": 0.52},
        {"player_norm": "jordan addison", "stat": "receptions", "line": 5.0, "p_fair_over": 0.54},
        {"player_norm": "jordan addison", "stat": "anytime_td", "line": 0.5, "p_fair_over": 0.36},
    ]
    report = sync_pool_projections(
        pool_doc,
        sharp_props,
        ud_lines=[],
        inactive_names={"joe milton"},
        slate_id=157399,
    )
    # Input document stays untouched
    assert pool_doc == snapshot

    by_name = {r["name"]: r for r in report["players"]}
    assert by_name["Joe Milton III"]["sharp_proj"] == 0.0
    assert by_name["Joe Milton III"]["inactive_flag"] is True
    assert by_name["Joe Milton III"]["divergence_flag"] is True
    assert by_name["Jordan Addison"]["sharp_proj"] > 13.0
    assert by_name["Jordan Addison"]["divergence_flag"] is True
    assert "dst_vegas_pure" in by_name["Cardinals"]
    assert "dst_wx_adj" in by_name["Cardinals"]


def test_partial_prop_collapse_keeps_pool_and_supports_qb_k_poisson_td() -> None:
    pool_doc = {
        "games": [
            {
                "homeTeam": "SF",
                "awayTeam": "MIN",
                "spread": -3.5,
                "homeImpliedPts": 24.5,
                "awayImpliedPts": 21.0,
                "kickoffUtc": "2026-12-07T21:25:00Z",
                "isIndoor": False,
            },
            {
                "homeTeam": "BUF",
                "awayTeam": "NE",
                "spread": -6.5,
                "homeImpliedPts": 26.0,
                "awayImpliedPts": 19.5,
                "kickoffUtc": "2026-12-06T18:00:00Z",
                "isIndoor": False,
            },
        ],
        "players": [
            {
                "name": "Christian McCaffrey",
                "pos": "RB",
                "team": "SF",
                "opp": "MIN",
                "salary": 8800,
                "status": "S",
                "proj": 21.4,
                "floor": 11.0,
                "median": 21.0,
                "p85": 28.0,
                "p95": 33.0,
                "ceiling": 39.0,
            },
            {
                "name": "Brock Purdy",
                "pos": "QB",
                "team": "SF",
                "opp": "MIN",
                "salary": 6400,
                "status": "S",
                "proj": 18.8,
            },
            {
                "name": "George Kittle",
                "pos": "TE",
                "team": "SF",
                "opp": "MIN",
                "salary": 5900,
                "status": "S",
                "proj": 12.6,
            },
            {
                "name": "J.J. McCarthy",
                "pos": "QB",
                "team": "MIN",
                "opp": "SF",
                "salary": 5600,
                "status": "S",
                "proj": 16.5,
            },
            {
                "name": "Jake Moody",
                "pos": "K",
                "team": "SF",
                "opp": "MIN",
                "salary": 4500,
                "status": "S",
                "proj": 7.2,
            },
            {
                "name": "Josh Allen",
                "pos": "QB",
                "team": "BUF",
                "opp": "NE",
                "salary": 7600,
                "status": "S",
                "proj": 23.1,
            },
            {
                "name": "Bye Team",
                "pos": "DST",
                "team": "NE",
                "opp": "BYE",
                "salary": 2500,
                "status": "BYE",
                "proj": 0.0,
                "oppImpliedPts": 0.0,
            },
        ],
    }
    sharp_props = [
        {
            "player_norm": "christian mccaffrey",
            "stat": "anytime_td",
            "line": 0.5,
            "p_fair_over": 0.5,
        },
        {"player_norm": "brock purdy", "stat": "interceptions", "line": 0.5, "p_fair_over": 0.48},
        {"player_norm": "george kittle", "stat": "anytime_td", "line": 0.5, "p_fair_over": 0.38},
        {"player_norm": "jj mccarthy", "stat": "rush_yds", "line": 14.5, "p_fair_over": 0.50},
        {"player_norm": "jake moody", "stat": "kicking_points", "line": 7.5, "p_fair_over": 0.54},
    ]
    now = datetime(2026, 12, 6, 20, 0, 0, tzinfo=UTC)
    report = sync_pool_projections(
        pool_doc, sharp_props, ud_lines=[], inactive_names=set(), now_utc=now
    )
    by_name = {r["name"]: r for r in report["players"]}
    for nm, orig in (
        ("Christian McCaffrey", 21.4),
        ("Brock Purdy", 18.8),
        ("George Kittle", 12.6),
        ("J.J. McCarthy", 16.5),
    ):
        assert by_name[nm]["sharp_source"] == "partial_props_kept_pool"
        assert by_name[nm]["sharp_proj"] == orig

    assert by_name["Jake Moody"]["sharp_proj"] > 7.5
    assert by_name["Josh Allen"]["sharp_source"] == "locked_or_bye"
    assert by_name["Bye Team"]["sharp_source"] == "locked_or_bye"

    qb_combo = compute_dk_ppr_from_sharp_props(
        "QB",
        {"pass_rush_yds": 275.0, "rush_yds": 25.0, "pass_tds": 2.0},  # nosec B105
    )
    assert qb_combo["sharp_proj"] > 19.0

    k_fg = compute_dk_ppr_from_sharp_props("K", {"fg_made": 2.1}, implied_pts=21.0)
    assert k_fg["sharp_proj"] > 8.0

    merged, _ = _build_player_stat_index(
        [{"player_norm": "cmc", "stat": "anytime_td", "line": 0.5, "p_fair_over": 0.65}],
        [],
    )
    assert merged["cmc"]["anytime_td"] > 0.9


def test_apply_sync_quantiles_inactive_zero_collapse_guard_and_cli() -> None:
    pool_doc = {
        "players": [
            {
                "name": "Christian McCaffrey",
                "pos": "RB",
                "team": "SF",
                "salary": 8800,
                "status": "S",
                "proj": 20.0,
                "floor": 10.0,
                "median": 20.0,
                "p85": 26.0,
                "p95": 30.0,
                "ceiling": 36.0,
            },
            {
                "name": "Scratched Star",
                "pos": "WR",
                "team": "SF",
                "salary": 6500,
                "status": "O",
                "proj": 15.0,
                "floor": 8.0,
                "median": 14.0,
                "p85": 20.0,
                "p95": 24.0,
                "ceiling": 28.0,
            },
        ]
    }
    good_report = {
        "players": [
            {
                "name": "Christian McCaffrey",
                "team": "SF",
                "sharp_proj": 24.0,
                "sharp_source": "pinnacle",
                "inactive_flag": False,
            },
            {
                "name": "Scratched Star",
                "team": "SF",
                "sharp_proj": 0.0,
                "sharp_source": "inactive_out",
                "inactive_flag": True,
            },
        ]
    }
    updated = _apply_sync_to_pool_doc(pool_doc, good_report)
    cmc = updated["players"][0]
    assert cmc["proj"] == 24.0
    assert cmc["median"] == 24.0
    assert cmc["ceiling"] == 43.2
    out_pl = updated["players"][1]
    assert out_pl["status"] == "O"
    assert out_pl["ceiling"] == 0.0

    bad_report = {
        "players": [
            {
                "name": "Christian McCaffrey",
                "team": "SF",
                "sharp_proj": 1.2,
                "sharp_source": "pinnacle",
                "inactive_flag": False,
            }
        ]
    }
    with pytest.raises(RuntimeError, match="Guardrail triggered"):
        _apply_sync_to_pool_doc(pool_doc, bad_report)

    with pytest.raises(SystemExit):
        sync_main(["--dry-run", "--write-pool"])


def test_partial_rush_rec_yds_split_uses_known_component() -> None:
    rb_known_rec = compute_dk_ppr_from_sharp_props(
        "RB", {"rush_rec_yds": 120.0, "rec_yds": 35.0}
    )
    rb_known_rush = compute_dk_ppr_from_sharp_props(
        "RB", {"rush_rec_yds": 120.0, "rush_yds": 85.0}
    )
    assert rb_known_rec["sharp_proj"] > 17.0
    assert rb_known_rush["sharp_proj"] > 17.0


def test_espn_partial_coverage_never_returns_ok_and_blocks_writeback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import json

    import httpx
    import sync_sharp_dfs_projections as sync_mod

    class _Resp:
        def __init__(self, status_code: int, payload: object) -> None:
            self.status_code = status_code
            self._payload = payload

        def json(self) -> object:
            return self._payload

    def _fake_get(url: str, *args: object, **kwargs: object) -> _Resp:
        if "scoreboard" in url:
            return _Resp(200, {"events": [{"id": "e1"}, {"id": "e2"}]})
        if "event=e1" in url:
            return _Resp(
                200,
                {
                    "injuries": [
                        {
                            "injuries": [
                                {"status": "Out", "athlete": {"displayName": "Tee Higgins"}}
                            ]
                        }
                    ]
                },
            )
        if "event=e2" in url:
            return _Resp(503, {})
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(httpx, "get", _fake_get)
    status, inactives = sync_mod.fetch_espn_live_inactives()
    assert status == "PARTIAL_ESPN_COVERAGE"
    assert "tee higgins" in inactives
    assert sync_mod.is_live_inactive_writeback_authorized(status) is False
    assert sync_mod.is_live_inactive_writeback_authorized("OK") is True

    pool_doc = {
        "games": [],
        "players": [
            {
                "name": "Tee Higgins",
                "pos": "WR",
                "team": "CIN",
                "opp": "CLE",
                "salary": 7200,
                "status": "Q",
                "proj": 15.0,
            }
        ],
    }
    pool_path = tmp_path / "pool.json"
    out_path = tmp_path / "report.json"
    pool_path.write_text(json.dumps(pool_doc), encoding="utf-8")

    monkeypatch.setattr(sync_mod, "fetch_pinnacle_arcadia_props", lambda *a, **k: ("OK", []))
    monkeypatch.setattr(sync_mod, "fetch_underdog_v2_lines", lambda *a, **k: ("OK", []))

    with pytest.raises(RuntimeError, match="PARTIAL_ESPN_COVERAGE"):
        sync_main(["--pool", str(pool_path), "--write-pool"])
    assert json.loads(pool_path.read_text(encoding="utf-8")) == pool_doc

    rc = sync_main(["--pool", str(pool_path), "--out", str(out_path)])
    assert rc == 0
    written_report = json.loads(out_path.read_text(encoding="utf-8"))
    assert written_report["feeds"]["espn_status"] == "PARTIAL_ESPN_COVERAGE"
    assert written_report["feeds"]["espn_writeback_authorized"] is False


def test_game_scoped_prop_matching_blocks_future_week_and_wrong_matchup() -> None:
    pool_doc = {
        "games": [
            {
                "homeTeam": "NYG",
                "awayTeam": "SF",
                "kickoffUtc": "2026-12-06T18:00:00Z",
                "isIndoor": False,
            }
        ],
        "players": [
            {
                "name": "Christian McCaffrey",
                "pos": "RB",
                "team": "SF",
                "opp": "NYG",
                "salary": 8800,
                "status": "S",
                "proj": 21.0,
                "impliedPts": 26.0,
            }
        ],
    }
    sharp_props = [
        {
            "player_norm": "christian mccaffrey",
            "stat": "rush_yds",
            "line": 92.5,
            "p_fair_over": 0.54,
            "matchup": "San Francisco 49ers @ New York Giants",
            "start_time": "2026-12-06T18:00:00Z",
        },
        {
            "player_norm": "christian mccaffrey",
            "stat": "rush_yds",
            "line": 22.5,
            "p_fair_over": 0.50,
            "matchup": "San Francisco 49ers @ Los Angeles Rams",
            "start_time": "2026-12-13T21:25:00Z",
        },
    ]
    ud_lines = [
        {
            "player_norm": "christian mccaffrey",
            "stat": "rec_yds",
            "line": 42.5,
            "is_flat_1x": True,
            "matchup": "SF @ NYG",
            "scheduled_at": "2026-12-06T18:00:00Z",
        },
        {
            "player_norm": "christian mccaffrey",
            "stat": "rec_yds",
            "line": 5.5,
            "is_flat_1x": True,
            "matchup": "SF @ LA",
            "scheduled_at": "2026-12-13T21:25:00Z",
        },
    ]
    now = datetime(2026, 12, 6, 15, 0, 0, tzinfo=UTC)
    report = sync_pool_projections(
        pool_doc, sharp_props, ud_lines, inactive_names=set(), now_utc=now
    )
    cmc = report["players"][0]
    assert cmc["sharp_source"] == "pinnacle"
    # Week 13 (92.5 rush + 42.5 rec) produces > 22 pts; Week 14 (22.5 + 5.5) would be ~5 pts.
    assert cmc["sharp_proj"] > 20.0

    # Without pool context, earlier timestamp wins and later-week prop does not overwrite.
    merged, _ = _build_player_stat_index(sharp_props, ud_lines)
    assert merged["christian mccaffrey"]["rush_yds"] > 80.0
    assert merged["christian mccaffrey"]["rec_yds"] == 42.5


def test_non_finite_and_negative_market_values_rejected() -> None:
    import math

    merged, sources = _build_player_stat_index(
        [
            {
                "player_norm": "bad pin nan",
                "stat": "pass_yds",
                "line": float("nan"),
                "p_fair_over": 0.5,
            },
            {
                "player_norm": "bad pin prob",
                "stat": "pass_yds",
                "line": 250.5,
                "p_fair_over": float("inf"),
            },
            {"player_norm": "bad pin neg", "stat": "rush_yds", "line": -10.0, "p_fair_over": 0.5},
            {"player_norm": "good qb", "stat": "pass_yds", "line": 245.5, "p_fair_over": 0.52},
        ],
        [
            {
                "player_norm": "bad ud nan",
                "stat": "rush_yds",
                "line": float("nan"),
                "is_flat_1x": True,
            },
            {
                "player_norm": "bad ud inf",
                "stat": "rush_yds",
                "line": float("inf"),
                "is_flat_1x": True,
            },
            {"player_norm": "bad ud neg", "stat": "rec_yds", "line": -5.0, "is_flat_1x": True},
            {"player_norm": "bad ud bool", "stat": "rec_yds", "line": True, "is_flat_1x": True},
            {"player_norm": "good rb", "stat": "rush_yds", "line": 74.5, "is_flat_1x": True},
        ],
    )
    assert "bad pin nan" not in merged
    assert "bad pin prob" not in merged
    assert "bad pin neg" not in merged
    assert "bad ud nan" not in merged
    assert "bad ud inf" not in merged
    assert "bad ud neg" not in merged
    assert "bad ud bool" not in merged
    assert sources["good qb"] == "pinnacle"
    assert sources["good rb"] == "underdog_fallback"
    assert math.isfinite(merged["good qb"]["pass_yds"])

    pool_doc = {
        "games": [],
        "players": [
            {
                "name": "Bad Line WR",
                "pos": "WR",
                "team": "BUF",
                "opp": "NE",
                "salary": 6000,
                "status": "S",
                "proj": 12.5,
            }
        ],
    }
    report = sync_pool_projections(
        pool_doc,
        [],
        [
            {
                "player_norm": "bad line wr",
                "stat": "rec_yds",
                "line": float("nan"),
                "is_flat_1x": True,
            }
        ],
        inactive_names=set(),
    )
    assert report["players"][0]["sharp_source"] == "pool_only"
    assert report["players"][0]["sharp_proj"] == 12.5

    with pytest.raises(ValueError, match="Non-finite"):
        compute_dk_ppr_from_sharp_props("WR", {"rec_yds": float("nan")})


def test_low_projection_guard_skips_locked_or_bye_and_catches_computed() -> None:
    pool_doc = {
        "players": [
            {
                "name": "Bye Week Star",
                "pos": "WR",
                "team": "BYE",
                "salary": 7200,
                "status": "BYE",
                "proj": 0.0,
            },
            {
                "name": "Locked Low Backup",
                "pos": "RB",
                "team": "KC",
                "salary": 5800,
                "status": "TNF",
                "proj": 1.4,
            },
        ]
    }
    report = {
        "players": [
            {
                "name": "Bye Week Star",
                "team": "BYE",
                "sharp_proj": 0.0,
                "sharp_source": "locked_or_bye",
                "inactive_flag": False,
            },
            {
                "name": "Locked Low Backup",
                "team": "KC",
                "sharp_proj": 1.4,
                "sharp_source": "locked_or_bye",
                "inactive_flag": False,
            },
        ]
    }
    updated = _apply_sync_to_pool_doc(pool_doc, report)
    assert updated["players"][0]["proj"] == 0.0
    assert updated["players"][1]["proj"] == 1.4

    computed_bad = {
        "players": [
            {
                "name": "Locked Low Backup",
                "team": "KC",
                "sharp_proj": 1.4,
                "sharp_source": "underdog_fallback",
                "inactive_flag": False,
            }
        ]
    }
    with pytest.raises(RuntimeError, match="Guardrail triggered"):
        _apply_sync_to_pool_doc(pool_doc, computed_bad)


def test_live_scratch_preserved_as_transient_field_without_overwriting_status() -> None:
    pool_doc = {
        "games": [
            {"homeTeam": "NYG", "awayTeam": "SF", "kickoffUtc": "2026-12-06T21:00:00Z"}
        ],
        "players": [
            {
                "name": "Brandon Aiyuk",
                "pos": "WR",
                "team": "SF",
                "opp": "NYG",
                "salary": 6800,
                "status": "Q",
                "proj": 14.5,
                "floor": 7.0,
                "median": 14.0,
                "p85": 20.0,
                "p95": 24.0,
                "ceiling": 28.0,
            }
        ],
    }
    now = datetime(2026, 12, 6, 18, 0, 0, tzinfo=UTC)
    report = sync_pool_projections(
        pool_doc, [], [], inactive_names={"brandon aiyuk"}, now_utc=now
    )
    assert report["players"][0]["inactive_flag"] is True
    assert report["players"][0]["live_scratch"] is True

    updated = _apply_sync_to_pool_doc(pool_doc, report)
    pl_out = updated["players"][0]
    assert pl_out["status"] == "Q"
    assert pl_out["liveScratch"] is True
    assert pl_out["proj"] == 0.0
    assert pl_out["ceiling"] == 0.0

    # When cleared in a subsequent run, transient liveScratch is removed.
    cleared_report = sync_pool_projections(pool_doc, [], [], inactive_names=set(), now_utc=now)
    reverted = _apply_sync_to_pool_doc(updated, cleared_report)
    assert "liveScratch" not in reverted["players"][0]


def test_cli_rejects_out_path_resolving_to_pool_path(tmp_path: Path) -> None:
    import json

    pool_file = tmp_path / "pool.json"
    original = json.dumps({"players": [], "games": []})
    pool_file.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="Refusing unsafe overwrite"):
        sync_main(["--pool", str(pool_file), "--out", str(pool_file)])

    rel_alias = tmp_path / "." / "pool.json"
    with pytest.raises(ValueError, match="Refusing unsafe overwrite"):
        sync_main(["--pool", str(pool_file), "--out", str(rel_alias)])

    assert pool_file.read_text(encoding="utf-8") == original


def test_dst_nonpositive_opp_pts_fallback_and_explicit_outdoor_flag() -> None:
    """Zero/negative oppImpliedPts falls back cleanly; isIndoor=False stays outdoor."""
    assert (
        compute_dst_dual_projections(0.0)["dst_vegas_pure"]
        == compute_dst_dual_projections(20.0)["dst_vegas_pure"]
    )

    pool_doc = {
        "games": [
            {
                "homeTeam": "ARI",
                "awayTeam": "LAR",
                "spread": 3.5,
                "homeImpliedPts": 22.0,
                "awayImpliedPts": 25.5,
                "kickoffUtc": "2026-12-06T21:25:00Z",
                "isIndoor": False,
            }
        ],
        "players": [
            {
                "name": "Cardinals",
                "pos": "DST",
                "team": "ARI",
                "opp": "LAR",
                "salary": 2600,
                "status": "S",
                "proj": 5.5,
                "oppImpliedPts": 0.0,
            }
        ],
    }
    report = sync_pool_projections(
        pool_doc,
        sharp_props=[],
        ud_lines=[],
        inactive_names=set(),
        weather_by_home_team={"ARI": {"wind_mph": 20.0, "precip_prob": 60.0}},
        now_utc=datetime(2026, 12, 6, 18, 0, 0, tzinfo=UTC),
    )
    row = report["players"][0]
    assert row["dst_vegas_pure"] == compute_dst_dual_projections(25.5, spread=3.5)["dst_vegas_pure"]
    assert row["dst_wx_adj"] > row["dst_vegas_pure"]

