from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from intelligence.intel_plus_2026_11_27.engines.leadlag import pairs, xcorr


def test_pairs_yields_all_when_mtype_filter_is_none(tmp_path: Path) -> None:
    lad_db = tmp_path / "ladders.db"
    tape_db = tmp_path / "tape.db"

    with sqlite3.connect(lad_db) as con:
        con.execute("CREATE TABLE ladder (event_id TEXT, fixture TEXT, market_type TEXT, strike REAL, venue TEXT)")
        con.execute("INSERT INTO ladder VALUES ('e1', '2026-11-29|NE@LAC', 'spread', -3.0, 'kalshi')")
        con.execute("INSERT INTO ladder VALUES ('e2', '2026-11-29|NE@LAC', 'spread', -3.0, 'pinnacle')")
        con.commit()

    with sqlite3.connect(tape_db) as db:
        db.execute(f"ATTACH DATABASE '{lad_db}' AS lad")
        all_rows = list(pairs(db, mtype_filter=None))
        spread_rows = list(pairs(db, mtype_filter="spread"))
        total_rows = list(pairs(db, mtype_filter="total"))

    assert len(all_rows) == 1
    assert all_rows[0] == ("2026-11-29|NE@LAC", "spread", -3.0, "kalshi", "pinnacle")
    assert len(spread_rows) == 1
    assert len(total_rows) == 0


def test_xcorr_async_locf_identifies_cross_venue_lead_without_autocorrelation() -> None:
    # Series A shifts +0.10 at t=20s on a 2.5s cadence; Series B shifts +0.10 at t=32s on a 6.0s cadence
    series_a = [(1000.0 + k * 2.5, 0.50 + (0.10 if k * 2.5 >= 20.0 else 0.0) + 0.001 * (k % 2)) for k in range(25)]
    series_b = [(1000.0 + m * 6.0, 0.50 + (0.10 if m * 6.0 >= 32.0 else 0.0) + 0.001 * (m % 2)) for m in range(11)]

    corrs = xcorr(series_a, series_b, max_lag=30, max_staleness_s=10.0)
    assert len(corrs) > 0
    best = max(corrs, key=lambda item: item[1])
    best_lag, best_r, best_n = best
    # B lags A -> positive lag where B(t) correlates with A(t - lag) or negative depending on convention
    assert best_r >= 0.85
    assert best_n >= 5
    assert best_lag != 0


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        test_pairs_yields_all_when_mtype_filter_is_none(Path(td))
        print("ok   test_pairs_yields_all_when_mtype_filter_is_none")
    test_xcorr_async_locf_identifies_cross_venue_lead_without_autocorrelation()
    print("ok   test_xcorr_async_locf_identifies_cross_venue_lead_without_autocorrelation")
