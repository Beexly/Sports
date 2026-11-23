"""Week 11 weekend forensic ledger + every-grain learning-loop audit: schema, completeness, ASCII, reconciliation."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "predictions" / "research" / "2026-11-23"
DL = Path(r"C:\Users\Garrett\Downloads")
LEDGER = OUT / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
SUMMARY = OUT / "week11_weekend_totals_summary_2026_11_23.csv"
AUDIT = OUT / "week11_every_snap_sim_coaching_metric_audit_2026_11_23.csv"
BOARD = OUT / "week11_full_evaluated_board_including_passes_2026_11_23.csv"
REPORT = OUT / "week11-weekend-complete-grading-root-causes-fixes-and-tests-2026-11-23.md"
JSON_OUT = REPO / "data" / "eval" / "week11_full_grain_learning_audit_2026_11_23.json"
FEED = REPO / "brain" / "feeds" / "2026-11-23" / "trainer_feed_week11_full_grain_postmortem_2026_11_23.jsonl"

DL_PAIRS = [
    (LEDGER, DL / "WEEK11_WEEKEND_ALL_PICKS_PLAYS_PROPS_GRADED_2026_11_23.csv"),
    (SUMMARY, DL / "WEEK11_WEEKEND_TOTALS_SUMMARY_2026_11_23.csv"),
    (AUDIT, DL / "WEEK11_EVERY_SNAP_SIM_COACHING_METRIC_AUDIT_2026_11_23.csv"),
    (BOARD, DL / "WEEK11_FULL_EVALUATED_BOARD_INCLUDING_PASSES_2026_11_23.csv"),
]
DIAG = ["why_it_won_or_lost", "what_is_the_fix", "what_was_tested_to_verify_fix", "lesson_learned", "gap_closed_status"]
AUDIT_DIAG = ["why_delta_occurred", "what_is_the_fix", "what_was_tested_to_verify_fix", "lesson_learned", "gap_closed_status"]
COMPLETED = ["IND@HOU", "MIA@BUF", "NO@CHI", "TEN@DAL", "TB@DET", "ARI@KC", "PIT@PHI", "BAL@CAR", "NYJ@LAC", "LV@DEN", "JAX@NYG", "MIN@SF"]


def rows(p: Path) -> list[dict[str, str]]:
    with p.open(encoding="ascii", newline="") as f:
        return list(csv.DictReader(f))


def test_all_outputs_exist_and_are_pure_ascii():
    for p in (LEDGER, SUMMARY, AUDIT, BOARD, REPORT, JSON_OUT, FEED):
        assert p.exists(), p
        data = p.read_bytes()
        data.decode("ascii")
        assert b"\xe2\x80\x94" not in data and "\u2014".encode("utf-8") not in data, p


def test_downloads_copies_match_byte_for_byte():
    if not DL.exists():
        pytest.skip("Downloads folder not present (CI)")
    for repo_p, dl_p in DL_PAIRS:
        assert dl_p.exists(), dl_p
        assert dl_p.read_bytes() == repo_p.read_bytes(), dl_p.name


def test_ledger_schema_counts_and_scoreboard():
    r = rows(LEDGER)
    assert len(r[0].keys()) == 30
    assert len(r) >= 400
    c = Counter((x["card_group"], x["outcome"]) for x in r)
    g = lambda grp, o: c.get((grp, o), 0)  # noqa: E731
    assert (g("OFFICIAL_SUN_PERIOD", "WON"), g("OFFICIAL_SUN_PERIOD", "LOST"), g("OFFICIAL_SUN_PERIOD", "PUSHED")) == (28, 33, 3)
    assert sum(v for (grp, _), v in c.items() if grp == "OFFICIAL_SUN_PERIOD") == 64
    assert (g("OFFICIAL_SUN_PROP", "WON"), g("OFFICIAL_SUN_PROP", "LOST"), g("OFFICIAL_SUN_PROP", "VOID")) == (124, 112, 2)
    assert sum(v for (grp, _), v in c.items() if grp == "OFFICIAL_SUN_PROP") == 238
    assert (g("LIVE_DEBIASED_SNF_CARD", "WON"), g("LIVE_DEBIASED_SNF_CARD", "LOST")) == (6, 4)
    assert (g("OFFICIAL_PARLAY_SGP", "WON"), g("OFFICIAL_PARLAY_SGP", "LOST"), g("OFFICIAL_PARLAY_SGP", "PENDING")) == (1, 7, 1)
    assert sum(v for (grp, _), v in c.items() if grp == "TNF_CALL_SHEET_MODEL_LEAN_PASS") > 90
    for x in r:
        for col in DIAG:
            assert x[col].strip(), (x["row_id"], col)


def test_totals_summary_reconciles_with_ledger():
    r = rows(LEDGER)
    s = rows(SUMMARY)
    staked = [x for x in r if x["card_group"] in ("OFFICIAL_SUN_PERIOD", "OFFICIAL_SUN_PROP")]
    cc = Counter(x["outcome"] for x in staked)
    row = next(x for x in s if x["scope"] == "TOTAL" and x["slice"] == "official_sunday_staked")
    assert int(row["won"]) == cc["WON"] and int(row["lost"]) == cc["LOST"]
    assert int(row["pushed"]) == cc["PUSHED"] and int(row["void"]) == cc["VOID"]
    assert (cc["WON"], cc["LOST"]) == (152, 145)


def test_audit_csv_covers_all_grains_and_games_with_no_blank_diagnostics():
    a = rows(AUDIT)
    grains = {x["grain"] for x in a}
    for need in ("GRAIN_1_TEAM_SNAP_SPINE", "GRAIN_1B_SNAP_STATE_CELL", "GRAIN_2_SIM_PASS_PROGRESSION",
                 "GRAIN_3_PASS_DISCIPLINE_SUMMARY", "GRAIN_4_COACHING_AND_CHARTING_SIGNALS", "GRAIN_5_DFS_MILP_PORTFOLIO"):
        assert need in grains, need
    seen = {x["matchup"] for x in a}
    for m in COMPLETED:
        assert m in seen, m
    g1 = {x["matchup"] for x in a if x["grain"] == "GRAIN_1_TEAM_SNAP_SPINE"}
    assert set(COMPLETED) <= g1
    for x in a:
        for col in AUDIT_DIAG:
            assert x[col].strip(), (x["audit_id"], col)


def test_full_evaluated_board_includes_published_and_pass_across_boards():
    b = rows(BOARD)
    assert len(b) >= 2500
    for src in ("CYCLE16_PROPS", "CYCLE17_1_PROPS", "CYCLE16_PERIODS", "CYCLE17_1_PERIODS", "TNF_IND_HOU_STAGE5"):
        sub = [x for x in b if x["source_board"] == src]
        assert sub, src
    assert any(x["publish_allowed"] == "True" for x in b if x["source_board"] == "CYCLE16_PROPS")
    assert any(x["publish_allowed"] == "False" for x in b if x["source_board"] == "CYCLE16_PROPS")
    assert any(x["publish_allowed"] == "True" for x in b if x["source_board"] == "CYCLE17_1_PROPS")
    assert any(x["publish_allowed"] == "False" for x in b if x["source_board"] == "CYCLE17_1_PROPS")
    assert any(x["publish_allowed"] == "False" for x in b if x["source_board"] == "TNF_IND_HOU_STAGE5")
    # published Cycle 16 Sunday props must reconcile with the ledger (124-112-2 void)
    pub = Counter(x["would_have_outcome"] for x in b if x["source_board"] == "CYCLE16_PROPS" and x["publish_allowed"] == "True" and x["matchup"] != "CIN@WAS")
    assert (pub["WON"], pub["LOST"], pub["VOID"]) == (124, 112, 2)


def test_json_summary_counts():
    j = json.loads(JSON_OUT.read_text(encoding="ascii"))
    assert j["pbp_rows_audited"] == 2050
    assert j["jev_spine_snaps_audited"] == 1883
    assert j["games_completed_audited"] == 12
    assert j["scrimmage_snaps_audited"] >= 1400
    assert set(COMPLETED) <= set(j["per_game"])


def test_trainer_feed_is_valid_jsonl_and_never_touches_mind():
    lines = [ln for ln in FEED.read_text(encoding="ascii").splitlines() if ln.strip()]
    assert len(lines) >= 20
    for ln in lines:
        o = json.loads(ln)
        for k in ("source", "category", "path", "text"):
            assert str(o[k]).strip(), k
    cats = {json.loads(ln)["category"] for ln in lines}
    assert "game_full_grain_postmortem" in cats and "pass_discipline_summary" in cats and "dfs_milp_portfolio" in cats
    assert FEED.name != "mind.jsonl"
