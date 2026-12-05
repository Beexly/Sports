"""WS5 Python parity tests for Exp C 8x8 empirical residual copula artifact."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_expc_copula_8x8_spd_symmetry_and_zero_market_inputs() -> None:
    """Verify expC_copula_8x8_residuals.json is SPD, symmetric, unit-diagonal, and market-free."""
    p = REPO_ROOT / "data" / "engine" / "expC_copula_8x8_residuals.json"
    assert p.is_file()
    data = json.loads(p.read_text(encoding="utf-8"))

    assert data["zero_market_inputs"] is True
    assert data["slots"] == ["QB", "WR1", "WR2", "TE1", "RB1", "OppWR1", "DST", "OppDST"]
    assert data["n_team_games"] >= 3000

    mat = np.asarray(data["spd_8x8"], dtype=np.float64)
    assert mat.shape == (8, 8)
    assert np.all(np.isfinite(mat))
    assert np.allclose(mat, mat.T, atol=1e-9)
    assert np.allclose(np.diag(mat), np.ones(8), atol=1e-9)
    min_eig = float(np.min(np.linalg.eigvalsh(mat)))
    assert min_eig > 0.0
    assert math.isclose(min_eig, data["min_eigenvalue_after_spd"], abs_tol=1e-4)

    # Verified core 6 cells intact
    assert mat[0, 1] == 0.274
    assert mat[0, 2] == 0.236
    assert mat[0, 3] == 0.178
    assert mat[0, 4] == 0.054
    assert mat[0, 5] == 0.068
    assert mat[1, 2] == 0.02

    # Unmeasured DST/cross pairs populated strictly from empirical measurements (non-zero)
    measured = data["measured_empirical_pairs"]
    required = (
        "RB1_SameDST",
        "DST_OppQB",
        "DST_OppWR1",
        "DST_OppRB1",
        "TE1_WR1",
        "RB1_WR1",
        "WR1_SameDST",
    )
    for k in required:
        assert k in measured
        val = float(measured[k])
        assert math.isfinite(val)
        assert abs(val) > 0.01, f"Expected meaningful empirical measurement for {k}, got {val}"


def test_expc_non_offensive_td_exclusion_shifts_dst_residuals(
    tmp_path: Path, monkeypatch: object
) -> None:
    """Verify opponent non-offensive TDs are subtracted before computing DK DST PA bonus."""
    import gzip
    import json

    from scripts.research import expC_copula

    monkeypatch.setattr(expC_copula, "SEASONS", [2024])  # type: ignore[attr-defined]
    cols = expC_copula.PBP_COLS

    roster_lines = [
        json.dumps({"gsis_id": f"QB_{tm}", "position": "QB"})
        for tm in ("AAA", "BBB")
    ] + [
        json.dumps({"gsis_id": f"{pos}_{tm}", "position": pos.rstrip("12")})
        for tm in ("AAA", "BBB")
        for pos in ("WR1", "WR2", "TE1", "RB1")
    ]
    (tmp_path / "rosters-2024.jsonl").write_text("\n".join(roster_lines) + "\n", encoding="utf-8")

    def _row(base: dict[str, str], **kw: str) -> str:
        rec = dict(base)
        rec.update(kw)
        return ",".join(rec[c] for c in cols)

    def _write_pbp(pick_six_on_last: bool) -> dict[str, object]:
        rows: list[str] = [",".join(cols)]
        # Build 9 sequential weeks (AAA vs BBB); 4 warmup + 5 evaluated
        for wk in range(1, 10):
            gid = f"2024_{wk:02d}_BBB_AAA"
            opp_pts = 14 if wk == 9 else (7 + ((wk * wk) % 4) * 7)
            home_pts = 17 + ((wk * 3) % 5) * 3
            base = {c: "" for c in cols}
            base.update(
                {
                    "game_id": gid,
                    "season": "2024",
                    "week": str(wk),
                    "home_team": "AAA",
                    "away_team": "BBB",
                    "home_score": str(home_pts),
                    "away_score": str(opp_pts),
                    "pass_attempt": "0",
                    "rush_attempt": "0",
                    "complete_pass": "0",
                    "passing_yards": "0",
                    "rushing_yards": "0",
                    "receiving_yards": "0",
                    "pass_touchdown": "0",
                    "rush_touchdown": "0",
                    "return_touchdown": "0",
                    "interception": "0",
                    "fumble_lost": "0",
                    "sack": "0",
                    "safety": "0",
                    "touchdown": "0",
                }
            )
            for tm, opp in (("AAA", "BBB"), ("BBB", "AAA")):
                shift = 0 if tm == "AAA" else 3
                rows.append(
                    _row(
                        base,
                        posteam=tm,
                        defteam=opp,
                        pass_attempt="1",
                        complete_pass="1",
                        passing_yards=str(60 + ((wk * wk + shift) % 11) * 18),
                        receiving_yards=str(60 + ((wk * wk + shift) % 11) * 18),
                        pass_touchdown="1" if (wk + shift) % 2 == 0 else "0",
                        touchdown="1" if (wk + shift) % 2 == 0 else "0",
                        td_team=tm if (wk + shift) % 2 == 0 else "",
                        passer_player_id=f"QB_{tm}",
                        receiver_player_id=f"WR1_{tm}",
                    )
                )
                rows.append(
                    _row(
                        base,
                        posteam=tm,
                        defteam=opp,
                        pass_attempt="1",
                        complete_pass="1",
                        passing_yards=str(20 + ((wk * 5 + shift) % 9) * 11),
                        receiving_yards=str(20 + ((wk * 5 + shift) % 9) * 11),
                        passer_player_id=f"QB_{tm}",
                        receiver_player_id=f"WR2_{tm}",
                    )
                )
                rows.append(
                    _row(
                        base,
                        posteam=tm,
                        defteam=opp,
                        pass_attempt="1",
                        complete_pass="1",
                        passing_yards=str(15 + ((wk * 7 + shift) % 8) * 10),
                        receiving_yards=str(15 + ((wk * 7 + shift) % 8) * 10),
                        passer_player_id=f"QB_{tm}",
                        receiver_player_id=f"TE1_{tm}",
                    )
                )
                rows.append(
                    _row(
                        base,
                        posteam=tm,
                        defteam=opp,
                        rush_attempt="1",
                        rushing_yards=str(25 + ((wk * 3 + shift) % 10) * 14),
                        rush_touchdown="1" if (wk + shift) % 3 == 0 else "0",
                        touchdown="1" if (wk + shift) % 3 == 0 else "0",
                        td_team=tm if (wk + shift) % 3 == 0 else "",
                        sack="1" if (wk + shift) % 2 == 1 else "0",
                        rusher_player_id=f"RB1_{tm}",
                    )
                )

            if pick_six_on_last and wk == 9:
                rows.append(
                    _row(
                        base,
                        posteam="AAA",
                        defteam="BBB",
                        pass_attempt="1",
                        return_touchdown="1",
                        interception="1",
                        touchdown="1",
                        td_team="BBB",
                        passer_player_id="QB_AAA",
                    )
                )

        with gzip.open(tmp_path / "pbp_2024.csv.gz", "wt", encoding="utf-8") as gz:
            gz.write("\n".join(rows) + "\n")
        return expC_copula.compute_empirical_residuals(pbp_dir=tmp_path, roster_dir=tmp_path)

    res_no_ret = _write_pbp(False)
    res_with_ret = _write_pbp(True)
    assert res_no_ret["n_team_games"] >= 8
    assert res_with_ret["n_team_games"] == res_no_ret["n_team_games"]
    assert res_no_ret["empirical_8x8"] != res_with_ret["empirical_8x8"]
