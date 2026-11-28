#!/usr/bin/env python3
"""Offline unit tests for dk_draftables, dk_ownership, pinnacle_snapshot_loop, and manufacture CI/joins."""
from __future__ import annotations

import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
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
    summary = pinnacle_snapshot_loop.compute_movement_base_rate(con, min_snapshots=6)
    assert summary["series_ge_min_snapshots"] == 3
    assert summary["moved_ge_1_prob_pt"] == 2
    assert summary["moved_ge_3_prob_pt"] == 1
    assert summary["window_span_median_sec"] == 300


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
    res = manufacture.fit(db, ["nba"], "moneyline", pm=local_pm)
    assert res["n"] == 10
    assert res["unit"] == "prob pts"
    assert res["ci95"][0] <= res["slope"] <= res["ci95"][1]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
