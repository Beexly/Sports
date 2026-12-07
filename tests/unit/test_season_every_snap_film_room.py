import json
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_play_classifier_contextual_flags():
    from scripts.ops.build_season_w1_w13_every_snap_film_room import classify_play_context

    # 1. Hidden DPI yards + neutral score state
    dpi = classify_play_context(
        quarter=2,
        score_diff=-3,
        yardline_100=45,
        play_type="no_play",
        yards_gained=0,
        penalty_yards=24,
        touchdown=0,
        text="(Shotgun) D.Prescott pass incomplete deep left to C.Lamb. PENALTY on SEA-D.Witherspoon, Defensive Pass Interference, 24 yards, enforced at DAL 45 - No Play.",
        drive_start_yd100=75,
        down=2,
    )
    assert dpi["is_neutral"] is True
    assert dpi["is_dpi_hidden"] is True
    assert dpi["dpi_yards"] == 24
    assert dpi["is_penalty_wiped_explosive"] is False

    # 2. Holding wiped explosive >= 15 yds
    wiped = classify_play_context(
        quarter=1,
        score_diff=0,
        yardline_100=68,
        play_type="no_play",
        yards_gained=0,
        penalty_yards=10,
        touchdown=0,
        text="(Shotgun) J.Williams up the middle to SEA 45 for 23 yards. PENALTY on DAL-T.Guyton, Offensive Holding, 10 yards, enforced at DAL 32 - No Play.",
        drive_start_yd100=68,
        down=1,
    )
    assert wiped["is_penalty_wiped_explosive"] is True
    assert wiped["wiped_yards"] == 23

    # 3. Short-field turnover gift + goal-line vulture TD
    vulture = classify_play_context(
        quarter=3,
        score_diff=10,
        yardline_100=2,
        play_type="run",
        yards_gained=2,
        penalty_yards=0,
        touchdown=1,
        text="A.Barner up the middle for 2 yards, TOUCHDOWN.",
        drive_start_yd100=18,
        down=2,
    )
    assert vulture["is_leading_7p"] is True
    assert vulture["is_short_field_gift"] is True
    assert vulture["is_rz_snap"] is True
    assert vulture["is_gl_snap"] is True
    assert vulture["is_vulture_td"] is True

    # 4. Q4 garbage-time mirage + kneeldown
    garb = classify_play_context(
        quarter=4,
        score_diff=-21,
        yardline_100=30,
        play_type="pass",
        yards_gained=18,
        penalty_yards=0,
        touchdown=0,
        text="J.Milroe pass deep middle to J.Smith-Njigba for 18 yards.",
        drive_start_yd100=75,
        down=1,
    )
    assert garb["is_trailing_7p"] is True
    assert garb["is_garbage_q4"] is True
    assert garb["is_kneel"] is False

    kneel = classify_play_context(
        quarter=4,
        score_diff=10,
        yardline_100=38,
        play_type="qb_kneel",
        yards_gained=-1,
        penalty_yards=0,
        touchdown=0,
        text="S.Darnold kneels to DAL 39 for -1 yards.",
        drive_start_yd100=75,
        down=3,
    )
    assert kneel["is_kneel"] is True


def test_team_abbreviation_normalization():
    from scripts.ops.build_season_w1_w13_every_snap_film_room import normalize_team_abbr

    assert normalize_team_abbr("LA") == "LAR"
    assert normalize_team_abbr("LAR") == "LAR"
    assert normalize_team_abbr("WSH") == "WAS"
    assert normalize_team_abbr("JAC") == "JAX"
    assert normalize_team_abbr("DAL") == "DAL"
    assert normalize_team_abbr("SEA") == "SEA"


def test_master_outputs_and_ascii_contract_when_built():
    master_path = REPO_ROOT / "data" / "engine" / "snap_film_room_2026_w1_w13_master.json"
    if not master_path.is_file():
        pytest.fail(f"Master film-room JSON not yet generated: {master_path}")

    master = json.loads(master_path.read_text(encoding="utf-8"))
    assert master["total_completed_games"] == 192
    assert master["games_by_source"]["w1_w10_nflverse"] == 150
    assert master["games_by_source"]["w11_espn"] == 13
    assert master["games_by_source"]["w12_espn"] == 16
    assert master["games_by_source"]["w13_espn_completed"] == 13
    assert len(master["teams"]) == 32
    assert "DAL" in master["teams"] and "SEA" in master["teams"]
    w12_dfs = master.get("week12_dfs_exposure_audit") or []
    assert any(float(r.get("actual_dk_pts") or 0) > 0 for r in w12_dfs), "W12 ESPN boxscore join returned all zeros"

    for rel in [
        "docs/predictions/research/2026-12-07/SEASON-2026-W1-W13-EVERY-SNAP-CONTEXTUAL-FILM-ROOM.md",
        "docs/predictions/research/2026-12-07/WEEK12-WEEK13-DFS-AND-BETTING-FAILURE-AUTOPSY.md",
        "brain/feeds/2026-12-07/snap_film_room_w1_w13_feed_2026_12_07.jsonl",
    ]:
        p = REPO_ROOT / rel
        assert p.is_file() and p.stat().st_size > 200
        raw = p.read_bytes()
        non_ascii = [b for b in raw if b > 127]
        assert non_ascii == [], f"{rel} contains non-7bit-ASCII bytes: {non_ascii[:5]}"


def test_cli_arg_parser_supports_daily_auto_latest_week():
    from scripts.ops.build_season_w1_w13_every_snap_film_room import build_arg_parser

    parser = build_arg_parser()
    ns = parser.parse_args(["--auto-latest-week", "--as-of-date", "2026-12-08"])
    assert ns.auto_latest_week is True
    assert ns.as_of_date == "2026-12-08"
    assert ns.through_week is None

