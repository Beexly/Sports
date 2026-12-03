"""Wave Q unit & integration tests for 10 Kaggle datasets, sportsbook vig/dispersion, OT EPA cliff & 26-season OOS."""
from __future__ import annotations

import pytest
import hashlib
import json
from pathlib import Path
import re

import pandas as pd

from intelligence.features.wave_q_venue_clock_scheme_odds import (
    compute_two_way_overround,
    load_nightlydata_clock_iq,
    load_nightlydata_deserved_margin_gaps,
    load_nightlydata_scheme_tells,
    load_nightlydata_venue_noise,
    select_comparable_pregame_quotes,
    summarize_ot_early_pressure_analysis,
    summarize_sportsbook_vig_and_dispersion,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
KAGGLE_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "kaggle_wave_q"


def test_sportsbook_overround_and_pregame_selection() -> None:
    vig_110 = compute_two_way_overround(-110, -110)
    assert abs(vig_110 - 0.047619) < 1e-4

    sample = pd.DataFrame([
        {"league": "NFL", "event_id": "G1", "market": "point_spread", "book_key": "betmgm_nj", "collected_at": "2026-11-16T10:00:00Z", "start_time": "2026-11-16T18:00:00Z", "status": "scheduled", "is_mirror": False, "price_1": -108, "price_2": -112, "point_1": -2.5},
        {"league": "NFL", "event_id": "G1", "market": "point_spread", "book_key": "fanduel_nj", "collected_at": "2026-11-16T10:00:00Z", "start_time": "2026-11-16T18:00:00Z", "status": "scheduled", "is_mirror": False, "price_1": -110, "price_2": -110, "point_1": -3.0},
        {"league": "NFL", "event_id": "G1", "market": "point_spread", "book_key": "mirror_book", "collected_at": "2026-11-16T10:00:00Z", "start_time": "2026-11-16T18:00:00Z", "status": "scheduled", "is_mirror": True, "price_1": -110, "price_2": -110, "point_1": -3.0},
    ])
    comp = select_comparable_pregame_quotes(sample)
    assert len(comp) == 2 and "mirror_book" not in set(comp["book_key"])
    summ = summarize_sportsbook_vig_and_dispersion(sample)
    assert summ["comparable_quotes"] == 2
    assert abs(summ["line_dispersion"]["NFL::point_spread"]["max_range_pts"] - 0.5) < 1e-6


# Motif Group A (2026-12-03): reads gitignored data/nflverse/pbp/kaggle_wave_q datasets
@pytest.mark.host_data
def test_nightlydata_and_ot_early_pressure_real_loaders() -> None:
    nd = KAGGLE_DIR / "nightlydata"
    vn = load_nightlydata_venue_noise(nd)
    ck = load_nightlydata_clock_iq(nd)
    sc = load_nightlydata_scheme_tells(nd)
    mg = load_nightlydata_deserved_margin_gaps(nd)
    assert not vn.empty and "noise" in vn.columns
    assert not ck.empty and "drill.poe" in ck.columns
    assert not sc.empty and "tell.gap" in sc.columns
    assert not mg.empty and "deserved" in mg.columns

    ot = summarize_ot_early_pressure_analysis(KAGGLE_DIR / "ot_analysis")
    assert ot["ok"] is True and ot["n_tackles_charted"] >= 30
    assert ot["mean_epa_pressure_minus_clean"] < -0.30


def test_wave_q_catalog_26season_benchmark_and_matrix_integrity() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_q_10_kaggle_datasets_catalog_2026_11_23.json"
    eval_p = REPO_ROOT / "data" / "eval" / "wave_q_26season_and_kaggle_analytics_benchmark_2026_11_23.json"
    mat_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    assert cat_p.is_file() and eval_p.is_file()
    for p in (cat_p, eval_p):
        raw = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in raw)
        assert not re.search(r"C:\\Users|C:/Users", raw, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["unique_dataset_count"] == 10
    by_slug = {d["slug"]: d for d in cat["datasets"]}
    assert by_slug["ironflow/hyperliquid-outcomes"]["status"] == "COMPLIANCE_HOLD_RESEARCH_REF_ONLY"
    assert by_slug["ironflow/hyperliquid-outcomes"]["production_allowed"] is False
    assert by_slug["antareepghosh/nfl-pretrained-movement-model"]["production_allowed"] is False

    ev = json.loads(eval_p.read_text(encoding="utf-8"))
    wf = ev["walkforward_26season_2001_2026"]
    assert wf["spread_ats_26season"]["overall"]["n"] >= 5500
    assert wf["totals_ou_26season"]["overall"]["n"] >= 5500

    mat = json.loads(mat_p.read_text(encoding="utf-8"))
    chk = hashlib.sha256(json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    assert mat["matrix_sha256"] == chk and mat["total_equations"] >= 9988
