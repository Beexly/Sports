#!/usr/bin/env python3
"""Offline unit tests for dk_draftables, dk_ownership, pinnacle_snapshot_loop, and manufacture CI/joins."""
from __future__ import annotations

import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO_ROOT = ROOT.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dfs  # noqa: E402
import dk_draftables  # noqa: E402
import dk_ownership  # noqa: E402
import manufacture  # noqa: E402
import pinnacle_snapshot_loop  # noqa: E402


def test_dk_draftables_filters_out_disabled_and_maps_dst():
    payload = {
        "teamList": {
            "100": {"htid": 10, "ht": "CIN", "atid": 20, "at": "NO"},
        },
        "playerList": [
            {"pid": 1, "fn": "Joe", "ln": "Burrow", "pn": "QB", "tid": 10, "s": 7700, "ppg": "27.1", "i": ""},
            {"pid": 1, "fn": "Joe", "ln": "Burrow", "pn": "QB", "tid": 10, "s": 7700, "ppg": "27.1", "i": ""},
            {"pid": 2, "fn": "Injured", "ln": "Back", "pn": "RB", "tid": 10, "s": 6000, "ppg": "15.0", "i": "IR"},
            {"pid": 3, "fn": "Out", "ln": "Wideout", "pn": "WR", "tid": 20, "s": 5500, "ppg": "14.0", "i": "O"},
            {
                "pid": 4,
                "fn": "Disabled",
                "ln": "Player",
                "pn": "TE",
                "tid": 20,
                "s": 4000,
                "ppg": "9.0",
                "i": "",
                "IsDisabledFromDrafting": True,
            },
            {
                "pid": 20,
                "fn": "Saints",
                "ln": "",
                "pn": "DEF",
                "tid": 20,
                "htid": 10,
                "atid": 20,
                "htabbr": "CIN",
                "atabbr": "NO",
                "s": 2100,
                "ppg": "5.3",
                "i": "",
            },
        ],
    }
    norm = dk_draftables.normalize_available_players(payload)
    assert norm["count"] == 2
    assert norm["skippedOutOrIr"] == 3
    by_id = {d["playerDkId"]: d for d in norm["draftables"]}
    assert by_id[1]["player"]["teamAbbreviation"] == "CIN"
    assert by_id[20]["player"]["position"] == "DST"
    assert by_id[20]["player"]["teamAbbreviation"] == "NO"


def test_dfs_build_reserves_dst_slot_under_tight_cap():
    pool = [
        {"id": 1, "name": "QB1", "pos": "QB", "team": "CIN", "salary": 8500, "proj": 26.0},
        {"id": 2, "name": "RB1", "pos": "RB", "team": "ATL", "salary": 8500, "proj": 23.0},
        {"id": 3, "name": "RB2", "pos": "RB", "team": "SF", "salary": 8500, "proj": 22.0},
        {"id": 4, "name": "WR1", "pos": "WR", "team": "SEA", "salary": 8500, "proj": 25.0},
        {"id": 5, "name": "WR2", "pos": "WR", "team": "NE", "salary": 7500, "proj": 18.0},
        {"id": 6, "name": "WR3", "pos": "WR", "team": "HOU", "salary": 4000, "proj": 11.0},
        {"id": 7, "name": "TE1", "pos": "TE", "team": "NYG", "salary": 6500, "proj": 16.0},
        {"id": 8, "name": "TE2", "pos": "TE", "team": "JAX", "salary": 2800, "proj": 7.0},
        {"id": 9, "name": "RB3", "pos": "RB", "team": "NO", "salary": 3200, "proj": 8.5},
        {"id": 10, "name": "DST1", "pos": "DST", "team": "NO", "salary": 2100, "proj": 5.5},
    ]
    dfs.estimate_ownership(pool)
    slots = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "DST"]
    lineup, spend = dfs.build(pool, slots, 50000, "gpp", max_per_team=3)
    assert len(lineup) == 8
    assert [s for s, _ in lineup] == slots
    assert spend <= 50000


def test_dk_ownership_parses_pct_drafted_and_reconstructs_entries():
    csv_with_col = (
        "Rank,EntryId,EntryName,Points,Lineup,Player,Roster Position,%Drafted,FPTS\n"
        "1,101,u1,198.4,QB Joe Burrow RB Bijan Robinson DST Saints,Joe Burrow,QB,24.50%,29.8\n"
        "2,102,u2,181.0,QB Lamar Jackson RB Bijan Robinson DST Saints,Bijan Robinson,RB,38.00%,22.1\n"
    )
    parsed = dk_ownership.parse_standings_csv(csv_with_col)
    assert parsed["Joe Burrow"]["ownership_pct"] == 24.5
    assert parsed["Bijan Robinson"]["fpts"] == 22.1

    csv_entries_only = (
        "Rank,EntryId,Lineup\n"
        "1,101,QB Joe Burrow RB Bijan Robinson WR Mike Evans DST Saints\n"
        "2,102,QB Lamar Jackson RB Bijan Robinson WR Jaxon Smith-Njigba DST Saints\n"
    )
    reconstructed = dk_ownership.parse_standings_csv(csv_entries_only)
    assert reconstructed["Bijan Robinson"]["ownership_pct"] == 100.0
    assert reconstructed["Joe Burrow"]["ownership_pct"] == 50.0

    eval_res = dk_ownership.evaluate_against_proxy(
        parsed,
        [
            {"id": 1, "name": "Joe Burrow", "pos": "QB", "team": "CIN", "salary": 7700, "proj": 27.1},
            {"id": 2, "name": "Bijan Robinson", "pos": "RB", "team": "ATL", "salary": 7700, "proj": 20.7},
        ],
    )
    assert eval_res["matched_players"] == 2
    assert eval_res["mae_ownership_pct"] is not None


def test_pinnacle_snapshot_loop_movement_base_rate_offline():
    con = sqlite3.connect(":memory:")
    con.execute(
        "CREATE TABLE pin_hist (ts INTEGER, sport TEXT, event TEXT, period TEXT, market TEXT, side TEXT, line REAL, price INTEGER, fair REAL)"
    )
    for step in range(6):
        ts = 1795900000 + step * 60
        # Series A: flat at 0.500
        con.execute("INSERT INTO pin_hist VALUES (?,?,?,?,?,?,?,?,?)", (ts, "nba", "e1", "event", "total", "over", 224.5, -110, 0.500))
        # Series B: moves +1.5 prob pts (0.500 -> 0.515)
        con.execute(
            "INSERT INTO pin_hist VALUES (?,?,?,?,?,?,?,?,?)",
            (ts, "nba", "e2", "event", "moneyline", "home", None, -110, 0.500 + (0.015 if step == 5 else 0.0)),
        )
        # Series C: moves +3.5 prob pts (0.500 -> 0.535)
        con.execute(
            "INSERT INTO pin_hist VALUES (?,?,?,?,?,?,?,?,?)",
            (ts, "nfl", "e3", "event", "spread", "home", -3.0, -110, 0.500 + (0.035 if step >= 3 else 0.0)),
        )
    # Series D: only 4 snapshots (<6), must be excluded from qualifying denominator
    for step in range(4):
        con.execute(
            "INSERT INTO pin_hist VALUES (?,?,?,?,?,?,?,?,?)",
            (1795900000 + step * 60, "nhl", "e4", "event", "moneyline", "away", None, 120, 0.45 + 0.05 * step),
        )
    # Series E: 6 duplicate rows at the SAME timestamp must NOT qualify as 6 snapshots!
    for alt_idx in range(6):
        con.execute(
            "INSERT INTO pin_hist VALUES (?,?,?,?,?,?,?,?,?)",
            (1795900000, "nba", "e_dup_ts", "event", "total", "over", 220.5 + alt_idx, -110, 0.50 + 0.02 * alt_idx),
        )
    summary = pinnacle_snapshot_loop.compute_movement_base_rate(con, min_snapshots=6)
    assert summary["series_ge_min_snapshots"] == 3
    assert summary["moved_ge_1_prob_pt"] == 2
    assert summary["moved_ge_3_prob_pt"] == 1
    assert summary["window_span_median_sec"] == 300

    # Also test snapshot_once() directly: skips isAlternate and separates home/away team_total
    orig_matchups = pinnacle_snapshot_loop.P.matchups
    orig_get = pinnacle_snapshot_loop.P.get
    try:
        pinnacle_snapshot_loop.P.matchups = lambda sp: [{"id": 777}] if sp == "nba" else []
        pinnacle_snapshot_loop.P.get = lambda _path: [
            {
                "type": "total",
                "period": 0,
                "isAlternate": False,
                "prices": [
                    {"designation": "over", "points": 225.5, "price": -110},
                    {"designation": "under", "points": 225.5, "price": -110},
                ],
            },
            {
                "type": "total",
                "period": 0,
                "isAlternate": True,
                "prices": [
                    {"designation": "over", "points": 240.5, "price": 320},
                    {"designation": "under", "points": 240.5, "price": -450},
                ],
            },
            {
                "type": "team_total",
                "period": 0,
                "isAlternate": False,
                "team": "home",
                "prices": [
                    {"designation": "over", "points": 114.5, "price": -108},
                    {"designation": "under", "points": 114.5, "price": -112},
                ],
            },
            {
                "type": "team_total",
                "period": 0,
                "isAlternate": False,
                "team": "away",
                "prices": [
                    {"designation": "over", "points": 111.0, "price": -115},
                    {"designation": "under", "points": 111.0, "price": -105},
                ],
            },
        ]
        snap_con = pinnacle_snapshot_loop.init_db(":memory:")
        inserted = pinnacle_snapshot_loop.snapshot_once(snap_con, ["nba"])
        assert inserted == 6  # 2 main total + 2 teamtotal_home + 2 teamtotal_away (0 alternates)
        markets = {
            r[0]: r[1]
            for r in snap_con.execute(
                "SELECT market || ':' || side, line FROM pin_hist"
            ).fetchall()
        }
        assert markets["total:over"] == 225.5
        assert markets["teamtotal_home:over"] == 114.5
        assert markets["teamtotal_away:over"] == 111.0
    finally:
        pinnacle_snapshot_loop.P.matchups = orig_matchups
        pinnacle_snapshot_loop.P.get = orig_get


def test_manufacture_team_keys_and_moneyline_skew_ci_offline():
    pm = {
        ("ncaaf", "kent state at eastern michigan"): 901,
        ("nhl", "canadiens at golden knights"): 902,
    }
    assert manufacture.lookup_pid(pm, "ncaaf", "Kent State at E. Michigan") == 901
    assert manufacture.lookup_pid(pm, "nhl", "Canadiens at Vegas Golden Knights") == 902

    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE splits (book_id TEXT, event TEXT, market TEXT, side TEXT, line REAL, odds INTEGER, money_pct REAL, ticket_pct REAL, sport TEXT, date TEXT)"
    )
    db.execute(
        "CREATE TABLE pin_periods (ts INTEGER, sport TEXT, event TEXT, period TEXT, market TEXT, side TEXT, line REAL, price INTEGER, fair REAL)"
    )
    local_pm = {}
    for idx in range(10):
        ev = f"TeamA{idx} at TeamB{idx}"
        pid = 1000 + idx
        for k in manufacture._team_keys(f"TeamA{idx}"):
            for h in manufacture._team_keys(f"TeamB{idx}"):
                local_pm[("nba", f"{k} at {h}")] = pid
        gap = (idx - 5) * 4.0
        db.execute("INSERT INTO pin_periods VALUES (?,?,?,?,?,?,?,?,?)", (1, "nba", pid, "event", "moneyline", "home", None, -110, 0.50))
        db.execute(
            "INSERT INTO splits VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("68", ev, "moneyline", "home", 0.0, -120 if gap > 0 else -105, 50 + gap / 2, 50 - gap / 2, "nba", "20261128"),
        )
        # Insert sharp book_id='15' outlier rows that would invert the slope if WHERE s.book_id != '15' were reverted!
        db.execute(
            "INSERT INTO splits VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("15", ev, "moneyline", "home", 0.0, 450 if gap > 0 else -900, 99.0 if gap > 0 else 1.0, 1.0 if gap > 0 else 99.0, "nba", "20261128"),
        )
    soft_rows = manufacture.rows(db, ["nba"], "moneyline")
    assert len(soft_rows) == 10
    assert all(r["books"] == 1 for r in soft_rows)
    res = manufacture.fit(db, ["nba"], "moneyline", pm=local_pm)
    assert res["n"] == 10
    assert res["slope"] > 0.0  # Soft-book odds (-120 vs -105) have positive implied-minus-fair slope; book_id='15' (+450 vs -900) would flip it negative!
    assert res["unit"] == "prob pts"
    assert res["ci95"][0] <= res["slope"] <= res["ci95"][1]

    # Verify pinnacle.py by_align maps alignment='away' -> away and alignment='home' -> home regardless of participants[] order
    import pinnacle as P_mod

    orig_pget = P_mod.get
    try:
        P_mod.get = lambda path, timeout=25: [
            {
                "id": 4242,
                "type": "matchup",
                "hasMarkets": True,
                "league": {"name": "NBA"},
                "startTime": "2026-11-28T00:00:00Z",
                "isLive": False,
                "participants": [
                    {"name": "Boston Celtics", "alignment": "away"},
                    {"name": "New York Knicks", "alignment": "home"},
                ],
            }
        ]
        m_aligned = P_mod.matchups("nba")
        assert len(m_aligned) == 1
        assert m_aligned[0]["away"] == "Boston Celtics"
        assert m_aligned[0]["home"] == "New York Knicks"
    finally:
        P_mod.get = orig_pget


def test_dk_ownership_preserves_middle_initial_k_and_supports_cookie_file_flag():
    import json
    import pinnacle_periods

    names = dk_ownership.parse_lineup_names(
        "QB Patrick K. Mahomes RB Kenneth Walker III K Brandon Aubrey DST Saints"
    )
    assert names == ["Patrick K. Mahomes", "Kenneth Walker III", "Brandon Aubrey", "Saints"]

    parser = dk_ownership.build_arg_parser()
    parsed = parser.parse_args(["--contest-id", "198107824", "--cookie-file", "cookies.txt"])
    assert parsed.contest_id == "198107824"
    assert parsed.cookie_file == "cookies.txt"

    csv_path = REPO_ROOT / "docs/dfs/research/2026-10-01/full-tables/cmain7-tnf-ownership-proj-vs-actual.csv"
    parsed_csv = dk_ownership.parse_standings_csv(csv_path.read_text(encoding="utf-8"))
    labels_doc = json.loads((ROOT / "ownership_labels.json").read_text(encoding="utf-8"))
    assert len(parsed_csv) == labels_doc["players_count"] == 6
    assert {r["player"]: r["ownership_pct"] for r in labels_doc["labels"]} == {
        k: v["ownership_pct"] for k, v in parsed_csv.items()
    }
    assert all(r["provenance_tag"] == "CONTEST_ACTUAL_BENCHMARK" for r in labels_doc["labels"])
    assert labels_doc["multi_source_contest_actuals_count"] == 37
    assert labels_doc["unique_contest_actual_players_count"] == 33
    assert len(labels_doc["multi_source_contest_actuals"]) == 37
    assert all(
        r["provenance_tag"] == "CONTEST_ACTUAL_BENCHMARK"
        and r["contest_format"] == "SHOWDOWN_CPT_FLEX"
        for r in labels_doc["multi_source_contest_actuals"]
    )
    res_cap = labels_doc["research_consensus_capture"]
    assert res_cap["slate_player_rows_count"] == 282
    assert res_cap["preserved_rows_count"] == 282
    assert len(res_cap["all_slate_player_rows"]) == 282
    assert res_cap["unique_players_count"] == 61
    assert res_cap["classic_9slot_rows_count"] == 162
    assert res_cap["showdown_cpt_flex_rows_count"] == 120
    assert res_cap["classic_9slot_rows_count"] + res_cap["showdown_cpt_flex_rows_count"] == 282
    assert res_cap["provenance_tag"] == "RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE"

    w12_slate = labels_doc["w12_rank_curve_calibrated_slate"]
    assert w12_slate["active_draftables_count"] == 399
    assert w12_slate["persisted_calibrated_players_count"] == 399
    assert len(w12_slate["all_calibrated_players"]) == 399
    assert w12_slate["provenance_tag"] == "RANK_CURVE_CALIBRATED_SLATE"
    assert w12_slate["contest_format"] == "CLASSIC_9SLOT"
    assert w12_slate["calibrated_against_contest_format"] == "CLASSIC_9SLOT"
    assert w12_slate["showdown_cpt_flex_excluded_from_fit"] is True
    assert w12_slate["classic_9slot_calibration_evaluation"]["boundary_clamped"] is False
    assert 0.25 < w12_slate["fitted_within_slate_alpha"] < 1.45
    assert 15.0 <= w12_slate["max_calibrated_ownership_pct"] <= 42.0
    assert w12_slate["classic_9slot_calibration_evaluation"]["matched_classic_players"] >= 20

    assert pinnacle_periods.norm_type("team_total") == "teamtotal"
    assert pinnacle_periods.norm_type("total") == "total"
    import tempfile

    orig_pm = pinnacle_periods.P.matchups
    orig_pg = pinnacle_periods.P.get
    try:
        pinnacle_periods.P.matchups = lambda sp: [{"id": 888}]
        pinnacle_periods.P.get = lambda path: [
            {
                "type": "team_total",
                "period": 0,
                "isAlternate": False,
                "team": "home",
                "prices": [
                    {"designation": "over", "points": 115.5, "price": -110},
                    {"designation": "over", "points": 116.5, "price": 105},
                    {"designation": "under", "points": 115.5, "price": -110},
                ],
            },
            {
                "type": "team_total",
                "period": 0,
                "isAlternate": False,
                "team": "away",
                "prices": [
                    {"designation": "over", "points": 109.5, "price": -110},
                    {"designation": "under", "points": 109.5, "price": -110},
                ],
            },
        ]
        with tempfile.TemporaryDirectory() as td_pp:
            out_csv = str(pathlib.Path(td_pp) / "pp.csv")
            db_pp = str(pathlib.Path(td_pp) / "pp.db")
            pinnacle_periods.run(["nba"], out_csv, db_path=db_pp)
            con_pp = sqlite3.connect(db_pp)
            pp_rows = dict(
                con_pp.execute("SELECT market || ':' || side, line FROM pin_periods").fetchall()
            )
            con_pp.close()
            assert pp_rows["teamtotal_home:over"] == 115.5
            assert pp_rows["teamtotal_away:over"] == 109.5
    finally:
        pinnacle_periods.P.matchups = orig_pm
        pinnacle_periods.P.get = orig_pg


def test_period_train_close_ts_and_dfs_metrics_hashseed_determinism():
    import json
    import random
    import dfs_metrics
    import kalshi_periods

    assert kalshi_periods.resolve_close_ts({"close_time": "2026-11-27T20:00:00Z"}) == 1795809600
    pt_file = ROOT / "period_train.jsonl"
    pt_summary = json.loads((ROOT / "period_train_summary.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in pt_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 6491
    assert len(rows) == pt_summary["total_rows"]
    assert all(isinstance(r.get("close_ts"), int) and r["close_ts"] > 0 for r in rows)

    pool_a = [
        {"id": 1, "name": "QB1", "pos": "QB", "team": "CIN", "salary": 7500, "proj": 24.0},
        {"id": 2, "name": "RB1", "pos": "RB", "team": "ATL", "salary": 7000, "proj": 19.0},
        {"id": 3, "name": "RB2", "pos": "RB", "team": "SF", "salary": 6800, "proj": 18.5},
        {"id": 4, "name": "WR1", "pos": "WR", "team": "SEA", "salary": 7200, "proj": 21.0},
        {"id": 5, "name": "WR2", "pos": "WR", "team": "CIN", "salary": 6000, "proj": 16.0},
        {"id": 6, "name": "TE1", "pos": "TE", "team": "MIN", "salary": 5000, "proj": 13.0},
        {"id": 7, "name": "RB3", "pos": "RB", "team": "NO", "salary": 4800, "proj": 12.0},
        {"id": 8, "name": "DST1", "pos": "DST", "team": "MIN", "salary": 2800, "proj": 7.0},
    ]
    pool_b = list(reversed([dict(r) for r in pool_a]))
    dfs.estimate_ownership(pool_a)
    dfs.estimate_ownership(pool_b)
    # Reorder back to identical row order while teams set insertion order differed
    pool_b_ordered = sorted(pool_b, key=lambda x: x["id"])
    slots = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "DST"]
    p1 = dfs_metrics.build_portfolio(pool_a, slots, 50000, 2, 200, "gpp", 3, 7, random.Random(11))
    p2 = dfs_metrics.build_portfolio(pool_b_ordered, slots, 50000, 2, 200, "gpp", 3, 7, random.Random(11))
    assert [round(x["ceiling"], 4) for x in p1] == [round(x["ceiling"], 4) for x in p2]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)

