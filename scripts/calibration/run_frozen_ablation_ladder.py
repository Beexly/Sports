"""Walk-Forward Frozen Ablation Ladder Runner (`scripts/calibration/run_frozen_ablation_ladder.py`).

Evaluates every JSON config under `configs/ablation_ladder/` strictly walk-forward using
the immutable frozen scorer (`evaluation/frozen/score_walkforward_calibration_v1.py`) across:
  1. Legacy 5-slice regression contract (`synthetic_settled`, `real_moneyline`, `real_spread`,
     `real_total`, `nflverse_2026_wr_te_rec_38_5` hydrated through Week 11 when available).
  2. Sovereign V56 6-slice zero-synthetic 2026 W1-W11 all-position expanding walk-forward
     suite (`QB`, `RB`, `WR`, `TE`, `K`, `DST`) written to
     `docs/engine/research/2026-11-25/frozen-ablation-ladder-w11-all-positions-v56.json`.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.frozen.score_walkforward_calibration_v1 import (  # noqa: E402
    apply_calibration_transform,
    paired_brier_empirical_bernstein_lcb,
    score_predictions,
)

CONFIG_DIR = REPO_ROOT / "configs" / "ablation_ladder"
OFFLINE_DATA_DIR = REPO_ROOT / "scripts" / "calibration-offline" / "data"
NFLVERSE_2026_W11 = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_player_week_2026.parquet"
NFLVERSE_2026_TEAM_W11 = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_team_week_2026.parquet"
NFLVERSE_2026_FALLBACK = REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet"
V56_RECEIPT_PATH = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-11-25"
    / "frozen-ablation-ladder-w11-all-positions-v56.json"
)


def _resolve_player_week_parquet() -> Path:
    return NFLVERSE_2026_W11 if NFLVERSE_2026_W11.exists() else NFLVERSE_2026_FALLBACK


def load_ablation_configs(config_dir: Path = CONFIG_DIR) -> list[dict[str, Any]]:
    configs: list[dict[str, Any]] = []
    for p in sorted(config_dir.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["_config_file"] = p.name
        configs.append(obj)
    return configs


def _load_jsonl_series(path: Path) -> tuple[list[float], list[int], list[float] | None]:
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    has_ts = any(("settledAt" in r or "settled_at" in r or "t" in r) for r in rows)
    if has_ts:
        rows.sort(key=lambda r: float(r.get("settledAt") or r.get("settled_at") or r.get("t") or 0.0))
    probs = [float(r.get("p_model") if r.get("p_model") is not None else r.get("p", 0.5)) for r in rows]
    outcomes = [int(r.get("y", r.get("outcome", 0))) for r in rows]
    has_clv = any(r.get("clvValue") is not None for r in rows)
    clv = (
        [float(r["clvValue"]) for r in rows if r.get("clvValue") is not None]
        if has_clv and all(r.get("clvValue") is not None for r in rows)
        else None
    )
    return probs, outcomes, clv


def _build_position_walkforward_series(
    df: pd.DataFrame,
    positions: list[str],
    stat_col: str,
    min_activity_col: str,
    min_activity_val: float,
    line_val: float,
    scale_sd: float,
    prior_k: float = 4.0,
) -> tuple[list[float], list[int]]:
    if stat_col not in df.columns or min_activity_col not in df.columns:
        return [], []
    sub = df[(df["position"].isin(positions)) & (df[min_activity_col].fillna(0) >= min_activity_val)].sort_values(
        ["week", "player_id"]
    )
    # Group per player, then sort emitted predictions chronologically by week so split is strictly temporal!
    dated_rows: list[tuple[int, float, int]] = []
    for _, grp in sub.groupby("player_id"):
        rows = grp.sort_values("week").to_dict("records")
        if len(rows) < 3:
            continue
        for idx in range(2, len(rows)):
            prior = rows[:idx]
            curr = rows[idx]
            wk = int(curr.get("week", 0) or 0)
            if wk < 4:
                continue
            avg_stat = sum(float(r.get(stat_col, 0.0) or 0.0) for r in prior) / float(len(prior))
            shrunk = (len(prior) / (len(prior) + prior_k)) * avg_stat + (prior_k / (len(prior) + prior_k)) * line_val
            z = (shrunk - line_val) / scale_sd
            p = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
            dated_rows.append((wk, min(0.95, max(0.05, p)), 1 if float(curr.get(stat_col, 0.0) or 0.0) > line_val else 0))
    dated_rows.sort(key=lambda t: t[0])
    return [t[1] for t in dated_rows], [t[2] for t in dated_rows]


def _build_nflverse_wr_te_walkforward_series() -> tuple[list[float], list[int]]:
    df = pd.read_parquet(_resolve_player_week_parquet())
    return _build_position_walkforward_series(
        df, ["WR", "TE"], "receiving_yards", "targets", 2.0, 38.5, 24.0
    )


def _build_all_6_position_w11_zero_synthetic_slices() -> list[tuple[str, list[float], list[int]]]:
    df = pd.read_parquet(_resolve_player_week_parquet())
    out: list[tuple[str, list[float], list[int]]] = []
    specs = [
        ("qb_pass_yds_215_5", ["QB"], "passing_yards", "attempts", 15.0, 215.5, 58.0),
        ("rb_rush_yds_48_5", ["RB"], "rushing_yards", "carries", 6.0, 48.5, 28.0),
        ("wr_rec_yds_42_5", ["WR"], "receiving_yards", "targets", 3.0, 42.5, 26.0),
        ("te_rec_yds_28_5", ["TE"], "receiving_yards", "targets", 2.0, 28.5, 19.0),
        ("k_fg_made_1_5", ["K"], "fg_made", "fg_att", 1.0, 1.5, 1.15),
    ]
    for name, pos, scol, acol, aval, line, sd in specs:
        p, y = _build_position_walkforward_series(df, pos, scol, acol, aval, line, sd)
        if len(p) >= 40:
            out.append((name, p, y))

    # DST team-week sacks + takeaways walk-forward slice
    if NFLVERSE_2026_TEAM_W11.exists():
        tdf = pd.read_parquet(NFLVERSE_2026_TEAM_W11).sort_values(["week", "team"])
        s_col = "def_sacks" if "def_sacks" in tdf.columns else None
        i_col = "def_interceptions" if "def_interceptions" in tdf.columns else None
        if s_col and i_col:
            dated_dst: list[tuple[int, float, int]] = []
            for _, grp in tdf.groupby("team"):
                rows = grp.sort_values("week").to_dict("records")
                for idx in range(2, len(rows)):
                    prior = rows[:idx]
                    curr = rows[idx]
                    wk = int(curr.get("week", 0) or 0)
                    if wk < 4:
                        continue
                    prior_ev = [
                        float(r.get(s_col, 0.0) or 0.0) + float(r.get(i_col, 0.0) or 0.0)
                        for r in prior
                    ]
                    curr_ev = float(curr.get(s_col, 0.0) or 0.0) + float(curr.get(i_col, 0.0) or 0.0)
                    avg_ev = sum(prior_ev) / len(prior_ev)
                    shrunk = (len(prior_ev) / (len(prior_ev) + 4.0)) * avg_ev + (4.0 / (len(prior_ev) + 4.0)) * 3.5
                    p = 0.5 * (1.0 + math.erf(((shrunk - 3.5) / 1.85) / math.sqrt(2.0)))
                    dated_dst.append((wk, min(0.95, max(0.05, p)), 1 if curr_ev > 3.5 else 0))
            dated_dst.sort(key=lambda t: t[0])
            if len(dated_dst) >= 40:
                out.append(("dst_sacks_plus_ints_3_5", [t[1] for t in dated_dst], [t[2] for t in dated_dst]))
    return out


def evaluate_slice_walkforward(
    slice_name: str,
    probs: list[float],
    outcomes: list[int],
    clv: list[float] | None,
    configs: list[dict[str, Any]],
) -> dict[str, Any]:
    cut = max(20, int(0.60 * len(probs)))
    tr_p, tr_y = probs[:cut], outcomes[:cut]
    te_p, te_y = probs[cut:], outcomes[cut:]
    te_clv = clv[cut:] if clv is not None else None

    raw_preds, _ = apply_calibration_transform(te_p, temp_scale=1.0, conformal_shrinkage=0.0)
    runs: dict[str, Any] = {}
    for cfg in configs:
        name = str(cfg["name"])
        preds, va_width = apply_calibration_transform(
            te_p,
            temp_scale=float(cfg.get("temp_scale", 1.0)),
            conformal_shrinkage=float(cfg.get("conformal_shrinkage", 0.0)),
            venn_abers_weight=float(cfg.get("venn_abers_weight", 0.0)),
            aci_gamma=float(cfg.get("aci_gamma", 0.0)),
            train_p=tr_p,
            train_y=tr_y,
            test_y=te_y,
        )
        metrics = score_predictions(te_y, preds, clv_values=te_clv, config=cfg)
        eb_vs_raw = paired_brier_empirical_bernstein_lcb(te_y, raw_preds, preds)
        runs[name] = {
            **metrics,
            "mean_venn_abers_width": round(va_width, 6),
            "eb_vs_raw_mean_imp": eb_vs_raw["mean_improvement"],
            "eb_vs_raw_lcb": eb_vs_raw["lcb"],
        }
    return {
        "slice": slice_name,
        "train_n": len(tr_p),
        "test_n": len(te_p),
        "configs": runs,
    }


def run_all_ablations(write_receipt: bool = True) -> dict[str, Any]:
    configs = load_ablation_configs()
    slices: list[tuple[str, list[float], list[int], list[float] | None]] = []

    syn_p, syn_y, syn_clv = _load_jsonl_series(OFFLINE_DATA_DIR / "synthetic-settled.jsonl")
    slices.append(("synthetic_settled", syn_p, syn_y, syn_clv))

    for market in ("moneyline", "spread", "total"):
        p, y, c = _load_jsonl_series(OFFLINE_DATA_DIR / f"real-{market}.jsonl")
        slices.append((f"real_{market}", p, y, c))

    wr_p, wr_y = _build_nflverse_wr_te_walkforward_series()
    slices.append(("nflverse_2026_wr_te_rec_38_5", wr_p, wr_y, None))

    slice_results = [
        evaluate_slice_walkforward(name, p, y, c, configs)
        for name, p, y, c in slices
    ]

    v56_pos_slices = [
        evaluate_slice_walkforward(name, p, y, None, configs)
        for name, p, y in _build_all_6_position_w11_zero_synthetic_slices()
    ]

    pw_src = _resolve_player_week_parquet()
    max_wk = int(pd.read_parquet(pw_src, columns=["week"])["week"].max())

    report = {
        "schema": "gse_frozen_ablation_ladder_v1",
        "scorer": "evaluation/frozen/score_walkforward_calibration_v1.py",
        "config_count": len(configs),
        "max_nflverse_week_evaluated": max_wk,
        "slices": slice_results,
        "v56_all_positions_w11_zero_synthetic_slices": v56_pos_slices,
    }
    if write_receipt:
        V56_RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        V56_RECEIPT_PATH.write_text(
            json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
        )
    return report


if __name__ == "__main__":
    out = run_all_ablations(write_receipt=True)
    for sl in out["slices"] + out["v56_all_positions_w11_zero_synthetic_slices"]:
        raw = sl["configs"]["ladder_0_raw"]
        va = sl["configs"]["ladder_3_venn_abers_shrink"]
        aci = sl["configs"].get("ladder_4_aci_online") or {}
        print(
            f"{sl['slice']} (test_n={sl['test_n']}): raw[brier={raw['brier']}, ece={raw['ece']}] "
            f"-> venn_abers[brier={va['brier']}, ece={va['ece']}, eb_lcb={va['eb_vs_raw_lcb']}] "
            f"-> aci[brier={aci.get('brier')}, ece={aci.get('ece')}]"
        )
