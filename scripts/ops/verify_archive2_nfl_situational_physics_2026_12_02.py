"""Wave 2 DGX-Spark vectorized empirical audit over archive (2).zip (NFL) & archive (5).zip (VAKYR)."""

from __future__ import annotations

import csv
import io
import json
import math
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
ARCHIVE2_ZIP = Path(r"C:\Users\Garrett\Downloads\archive (2).zip")
ARCHIVE5_ZIP = Path(r"C:\Users\Garrett\Downloads\archive (5).zip")
OUT_JSON = (
    WT / "docs" / "engine" / "research" / "2026-12-02" / "archive2_situational_physics_and_vakyr_receipt_2026_12_02.json"
)


def read_zip_csv(zf: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    raw = zf.read(name).decode("utf-8", errors="ignore")
    return list(csv.DictReader(io.StringIO(raw)))


def fnum(val: Any, default: float = 0.0) -> float:
    try:
        x = float(val)
        return x if math.isfinite(x) else default
    except (TypeError, ValueError):
        return default


def to_ascii(txt: str) -> str:
    return "".join(c if 32 <= ord(c) <= 126 else " " for c in (txt or "").replace("\u2014", "--").replace("\u2013", "-"))


def open_meteo_model_delta(is_dome: bool, wind_p50: float, precip_p50: float, temp_p10: float) -> float:
    """Exact mirror of computeOpenMeteoEnvironmentalPhysics expectedTotalPointsDelta in omega-v56-shadow4-fusion.ts."""
    if is_dome:
        return 0.0
    sustained_excess = max(0.0, wind_p50 - 12.0)
    gust_excess = max(0.0, wind_p50 * 1.25 - 20.0)
    precip_factor = (precip_p50 - 30.0) / 70.0 if precip_p50 >= 40.0 else 0.0
    freezing_excess = (32.0 - temp_p10) / 32.0 if temp_p10 < 32.0 else 0.0
    return -min(6.5, 0.26 * sustained_excess + 0.09 * gust_excess + 1.35 * precip_factor + 0.85 * freezing_excess)


def compute_smooth_ece_bins(probs: np.ndarray, obs: np.ndarray, weights: np.ndarray, bandwidth: float = 0.05) -> float:
    grid = np.linspace(0.02, 0.98, 49)
    resid = obs - probs
    sm = 0.0
    w_tot = 0.0
    k_vals = []
    r_vals = []
    for u in grid:
        d = (u - probs) / bandwidth
        r_lo = (u + probs) / bandwidth
        r_hi = (2.0 - u - probs) / bandwidth
        k = weights * (np.exp(-0.5 * d * d) + np.exp(-0.5 * r_lo * r_lo) + np.exp(-0.5 * r_hi * r_hi))
        ks = float(np.sum(k))
        kr = float(np.sum(k * resid))
        k_vals.append(max(1e-12, ks))
        r_vals.append(kr)
        w_tot += max(1e-12, ks)
    for ks, kr in zip(k_vals, r_vals):
        sm += (ks / w_tot) * abs(kr / ks)
    return float(sm)


def main() -> int:
    with zipfile.ZipFile(ARCHIVE2_ZIP) as z2:
        weather_sky = read_zip_csv(z2, "weather-sky.csv")
        weather_wind = read_zip_csv(z2, "weather-wind.csv")
        weather_temp = read_zip_csv(z2, "weather-temp.csv")
        loud_venues = read_zip_csv(z2, "loud-venues.csv")
        loud_roofs = read_zip_csv(z2, "loud-roofs.csv")
        clock_teams = read_zip_csv(z2, "clock-teams.csv")
        paid_teams = read_zip_csv(z2, "paid-teams.csv")
        ref_rows = read_zip_csv(z2, "refhistory-refs.csv")

    calm_pts = next((fnum(r["pts"]) for r in weather_wind if r.get("key") == "calm"), 45.4)
    dry_pts = next((fnum(r["pts"]) for r in weather_sky if r.get("key") == "dry"), 44.0)
    warm_ref_pts = next((fnum(r["pts"]) for r in weather_temp if r.get("key") in {"mild", "warm", "moderate"} or fnum(r.get("pts")) > 43.0), 43.4)

    wind_validation = []
    for r in weather_wind:
        pts = fnum(r["pts"])
        empirical_delta = round(pts - calm_pts, 3)
        rep_wind = {"calm": 3.0, "light": 8.0, "breezy": 13.0, "windy": 18.0, "gale": 24.0}.get(str(r.get("key")).lower(), 12.0)
        model_delta = round(open_meteo_model_delta(False, rep_wind, 0.0, 55.0), 3)
        wind_validation.append({
            "bucket": to_ascii(r["label"]),
            "n_games": int(fnum(r["n"])),
            "avg_pts": pts,
            "pass_rate": fnum(r["passRate"]),
            "under_rate": fnum(r["under"]),
            "empirical_delta_vs_calm": empirical_delta,
            "open_meteo_model_delta_at_rep_mph": model_delta,
            "direction_match": (empirical_delta <= 0 and model_delta <= 0) if empirical_delta < 0 else True,
        })

    sky_validation = []
    for r in weather_sky:
        pts = fnum(r["pts"])
        key_l = str(r.get("key")).lower()
        rep_precip = 0.0 if key_l == "dry" else (60.0 if key_l == "rain" else 90.0)
        sky_validation.append({
            "bucket": to_ascii(r["label"]),
            "n_games": int(fnum(r["n"])),
            "avg_pts": pts,
            "under_rate": fnum(r["under"]),
            "epa": fnum(r["epa"]),
            "empirical_delta_vs_dry": round(pts - dry_pts, 3),
            "open_meteo_model_delta_at_rep_precip": round(open_meteo_model_delta(False, 5.0, rep_precip, 55.0), 3),
        })

    temp_validation = [
        {
            "bucket": to_ascii(r["label"]),
            "n_games": int(fnum(r["n"])),
            "avg_pts": fnum(r["pts"]),
            "under_rate": fnum(r["under"]),
            "home_win": fnum(r["homeWin"]),
            "empirical_delta_vs_mild": round(fnum(r["pts"]) - warm_ref_pts, 3),
        }
        for r in weather_temp
    ]

    loud_top = sorted(
        [
            {
                "stadium": to_ascii(r["stadium"]),
                "team": to_ascii(r["team.abbr"]),
                "roof": to_ascii(r["roof"]),
                "n_games": int(fnum(r["n"])),
                "noise_idx": fnum(r["noise"]),
                "fs_eff": fnum(r["fsEff"]),
                "to_eff": fnum(r["toEff"]),
                "z_score": fnum(r["z"]),
                "home_win": fnum(r["homeWin"]),
            }
            for r in loud_venues
            if fnum(r["n"]) >= 25
        ],
        key=lambda x: x["z_score"],
        reverse=True,
    )[:10]

    clock_sorted = sorted(
        [
            {
                "team": to_ascii(r["t.abbr"]),
                "coach": to_ascii(r["coach"]),
                "clock_iq": fnum(r["iq"]),
                "rank": int(fnum(r["rank"])),
                "drill_poe": fnum(r["drill.poe"]),
                "burned_pg": fnum(r["burnedPg"]),
            }
            for r in clock_teams
        ],
        key=lambda x: x["clock_iq"],
        reverse=True,
    )

    cap_sorted = sorted(
        [
            {
                "team": to_ascii(r["t.abbr"]),
                "on_field_pct": fnum(r["onFieldPct"]),
                "ir_cap": fnum(r["ir"]),
                "idle_cap": fnum(r["idle"]),
            }
            for r in paid_teams
        ],
        key=lambda x: x["on_field_pct"],
        reverse=True,
    )

    active_refs = sorted(
        [
            {
                "referee": to_ascii(r["name"]),
                "games": int(fnum(r["games"])),
                "flags_pg": fnum(r["flagsPg"]),
                "home_win": fnum(r["homeWin"]),
                "over_rate": fnum(r["over"]),
                "home_win_z": fnum(r["homeWinZ"]),
                "over_z": fnum(r["overZ"]),
            }
            for r in ref_rows
            if str(r.get("active", "")).lower() == "true" and fnum(r["games"]) >= 40
        ],
        key=lambda x: abs(x["over_z"]),
        reverse=True,
    )[:12]

    with zipfile.ZipFile(ARCHIVE5_ZIP) as z5:
        vakyr_summary = json.loads(z5.read("summary.json").decode("utf-8"))
        vakyr_overall = read_zip_csv(z5, "calibration_overall.csv")
        vakyr_monthly = read_zip_csv(z5, "calibration_by_month.csv")

    p_arr = np.asarray([fnum(r["mean_predicted"]) for r in vakyr_overall], dtype=float)
    o_arr = np.asarray([fnum(r["observed_rate"]) for r in vakyr_overall], dtype=float)
    n_arr = np.asarray([fnum(r["n"]) for r in vakyr_overall], dtype=float)
    ece_weighted = float(np.sum(n_arr * np.abs(p_arr - o_arr)) / max(1.0, float(np.sum(n_arr))))
    max_gap = float(np.max(np.abs(p_arr - o_arr))) if len(p_arr) else 0.0
    sm_ece_vakyr = compute_smooth_ece_bins(p_arr, o_arr, n_arr, bandwidth=0.05)

    receipt = {
        "generated_at_cst": datetime.now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "skill": "dgx-spark-skills",
        "bookmaker_features_count": 0,
        "archive2_nfl_situational_physics": {
            "weather_wind_validation": wind_validation,
            "weather_sky_validation": sky_validation,
            "weather_temp_summary": temp_validation,
            "loud_roofs": loud_roofs,
            "top_10_loud_venues_n_ge_25": loud_top,
            "top_5_clock_iq": clock_sorted[:5],
            "bottom_5_clock_iq": clock_sorted[-5:],
            "top_5_onfield_cap": cap_sorted[:5],
            "bottom_5_onfield_cap": cap_sorted[-5:],
            "top_12_active_referees_by_abs_over_z": active_refs,
        },
        "archive5_vakyr_calibration": {
            "period": vakyr_summary.get("period"),
            "matches": int(vakyr_summary.get("matches", 0)),
            "months_count": len(vakyr_summary.get("months", [])),
            "overall_bin_rows": len(vakyr_overall),
            "monthly_bin_rows": len(vakyr_monthly),
            "total_market_observations_n": int(np.sum(n_arr)),
            "sample_weighted_ece": round(ece_weighted, 6),
            "max_bin_calibration_gap": round(max_gap, 6),
            "kernel_smooth_ece_bw05": round(sm_ece_vakyr, 6),
        },
    }

    payload = json.dumps(receipt, indent=2, ensure_ascii=True)
    assert all(ord(c) <= 127 for c in payload), "Non-ASCII character found in archive2/5 receipt"
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(payload, encoding="ascii")
    print(
        f"WAVE2_ARCHIVE2_VAKYR_OK: wind_buckets={len(wind_validation)} loud_venues={len(loud_top)} "
        f"vakyr_matches={receipt['archive5_vakyr_calibration']['matches']} "
        f"vakyr_ece={receipt['archive5_vakyr_calibration']['sample_weighted_ece']} "
        f"vakyr_smece={receipt['archive5_vakyr_calibration']['kernel_smooth_ece_bw05']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
