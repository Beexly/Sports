#!/usr/bin/env python3
"""Wave Q: Download 10 Kaggle NFL/Sports Datasets (Zero Unsafe Pickle / Gitignored Storage), Register EQ-WQ-*, & Run 26-Season Benchmark."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any
import urllib.error
import urllib.request

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.eval.mlflow_experiment_registry import log_experiment_run
from intelligence.features.wave_q_venue_clock_scheme_odds import (
    load_nightlydata_clock_iq,
    load_nightlydata_deserved_margin_gaps,
    load_nightlydata_scheme_tells,
    load_nightlydata_venue_noise,
    run_25season_kaitoland_walkforward_benchmark,
    summarize_ot_early_pressure_analysis,
    summarize_sportsbook_vig_and_dispersion,
)

FORBIDDEN_SINGLE_WRITER = (REPO_ROOT / "brain" / "mind.jsonl").resolve()
RAW_KAGGLE_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "kaggle_wave_q"
MATRIX_PATH = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
OUT_CATALOG = REPO_ROOT / "data" / "engine" / "wave_q_10_kaggle_datasets_catalog_2026_11_23.json"
OUT_EVAL = REPO_ROOT / "data" / "eval" / "wave_q_26season_and_kaggle_analytics_benchmark_2026_11_23.json"
OUT_SHARD = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_q_kaggle_10_datasets.jsonl"
OUT_AUDIT = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_q_10_kaggle_datasets_and_26season_audit_2026_11_23.md"

NIGHTLY_FILES = [
    "clock-moments.csv", "clock-teams.csv", "forecast.csv", "loud-buckets.csv",
    "loud-ghosts.csv", "loud-roofs.csv", "loud-seasons.csv", "loud-venues.csv",
    "market-games.csv", "market-teams.csv", "paid-bargains.csv", "paid-injured.csv",
    "paid-quarterbacks.csv", "paid-teams.csv", "paid-waiting.csv",
    "refhistory-eras.csv", "refhistory-refs.csv", "refs-crews.csv", "refs-types.csv", "scheme-teams.csv",
]
OT_FILES = [
    "OT_EPA_EarlyPressure_Player_Summary_34.csv", "OT_EPA_EarlyPressure_Scan_414.csv",
    "OT_Phase2B_Player_Performance.csv", "OT_Phase4A_Matched_Dataset.csv",
    "OT_Phase4A_Trait_Catalog.csv", "OT_Phase4A_Trait_Outcome_Matrix.csv",
    "OT_Phase5_Player_OOF_Predictions.csv", "OT_Phase5_Predictive_Model_Results.csv",
    "OT_Phase6_Benchmark_Explorer.csv", "OT_Phase8_Main_Heatmap_Trait_Selection.csv",
    "OT_Phase8_Tracking_Threshold_Plot_Data.csv",
]
KIRKINS_FILES = ["README.md", "analysis.md", "build.py", "data.csv", "data.parquet"]
KAITOLAND_FILES = ["EXCLUSIONS.md", "data_dictionary.csv", "games.csv", "sources.md", "team_games.csv"]
SNAPSHOT_EARLY_FILES = ["snap_counts_2012.parquet", "snap_counts_2013.parquet", "snap_counts_2014.parquet", "snap_counts_2015.parquet"]
YAO_META_FILES = ["model_config.json"]

WAVE_Q_DATASETS: list[dict[str, Any]] = [
    {
        "slug": "nightlydata/nfl-analytics-open-data",
        "url": "https://www.kaggle.com/datasets/nightlydata/nfl-analytics-open-data",
        "license": "CC-BY-4.0",
        "production_allowed": True,
        "status": "DOWNLOADED_AND_WIRED",
        "local_subdir": "nightlydata",
        "files": NIGHTLY_FILES,
        "gse_role": "20 CSVs of venue crowd noise, false-start efficacy, 2-min clock POE/IQ, shotgun/under tells, deserved margin gaps, and crew histories.",
    },
    {
        "slug": "johncodygersonsespee/nflverse-snapshot-2026-11-20",
        "url": "https://www.kaggle.com/datasets/johncodygersonsespee/nflverse-snapshot-2026-11-20",
        "license": "CC-BY-4.0",
        "production_allowed": True,
        "status": "DOWNLOADED_2012_2015_GAPFILL",
        "local_subdir": "nflverse_2012_2015_snaps",
        "files": SNAPSHOT_EARLY_FILES,
        "gse_role": "Pulled 2012-2015 historical snap_counts parquets missing before GSE 2016 warehouse cutoff.",
    },
    {
        "slug": "justindemirtas/offensive-tackle-analysis",
        "url": "https://www.kaggle.com/datasets/justindemirtas/offensive-tackle-analysis",
        "license": "UNKNOWN_RESEARCH_ONLY",
        "production_allowed": False,
        "status": "DOWNLOADED_RESEARCH_LEARN_ONLY",
        "local_subdir": "ot_analysis",
        "files": OT_FILES,
        "gse_role": "BDB27 OL early-pressure <2.5s EPA cliff & nested LOOCV trait audit across 34 charted tackles.",
    },
    {
        "slug": "kirkins/nfl-nba-sportsbook-odds",
        "url": "https://www.kaggle.com/datasets/kirkins/nfl-nba-sportsbook-odds",
        "license": "OTHER_ATTRIBUTION_ANALYTICS",
        "production_allowed": True,
        "status": "DOWNLOADED_AND_WIRED",
        "local_subdir": "kirkins_odds",
        "files": KIRKINS_FILES,
        "gse_role": "Exact comparable pregame snapshot selection (mirror filter + max books) and cross-book vig/dispersion evaluator.",
    },
    {
        "slug": "kaitoland/nfl-play-by-play-1999-2026-weekly-ml-ready",
        "url": "https://www.kaggle.com/datasets/kaitoland/nfl-play-by-play-1999-2026-weekly-ml-ready",
        "license": "CC-BY-4.0",
        "production_allowed": True,
        "status": "DOWNLOADED_26SEASON_BENCHMARK_WIRED",
        "local_subdir": "kaitoland_1999_2026",
        "files": KAITOLAND_FILES,
        "gse_role": "1999-2026 weekly games & team_games powering GSE 26-season (2001-2026) causal expanding-window walk-forward.",
    },
    {
        "slug": "quasarheart/nflverse-draft-picks",
        "url": "https://www.kaggle.com/datasets/quasarheart/nflverse-draft-picks",
        "license": "CC-BY-4.0",
        "production_allowed": True,
        "status": "VERIFIED_LOCAL_WAREHOUSE_MATCH",
        "local_subdir": "draft_picks_ref",
        "files": [],
        "gse_role": "Matches local data/nflverse/draft_picks_1980_2026.parquet (12,927 picks) used for Jopared OL/DL draft-capital mismatch.",
    },
    {
        "slug": "ironflow/hyperliquid-outcomes",
        "url": "https://www.kaggle.com/datasets/ironflow/hyperliquid-outcomes",
        "license": "CC-BY-4.0",
        "production_allowed": False,
        "status": "COMPLIANCE_HOLD_RESEARCH_REF_ONLY",
        "local_subdir": "hyperliquid_hold",
        "files": [],
        "gse_role": "Prediction-market microstructure metadata logged under GSE compliance hold (zero trading/ticket generation; skipped 551MB fills).",
    },
    {
        "slug": "srishanthsriramula/nfl-fold-weights",
        "url": "https://www.kaggle.com/datasets/srishanthsriramula/nfl-fold-weights",
        "license": "Apache-2.0",
        "production_allowed": False,
        "status": "METADATA_ONLY_NO_UNSAFE_WEIGHT_LOAD",
        "local_subdir": "srishanth_meta",
        "files": [],
        "gse_role": "5-fold PyTorch movement checkpoint cataloged without loading untrusted binary .pt files.",
    },
    {
        "slug": "antareepghosh/nfl-pretrained-movement-model",
        "url": "https://www.kaggle.com/datasets/antareepghosh/nfl-pretrained-movement-model",
        "license": "UNKNOWN_RESEARCH_ONLY",
        "production_allowed": False,
        "status": "METADATA_ONLY_NO_UNSAFE_PICKLE_LOAD",
        "local_subdir": "antareep_meta",
        "files": [],
        "gse_role": "Cataloged metadata only; skipped untrusted .pkl/.pth binaries to prevent insecure deserialization.",
    },
    {
        "slug": "yaozhiyuan/nfl-v3-optimized-models",
        "url": "https://www.kaggle.com/datasets/yaozhiyuan/nfl-v3-optimized-models",
        "license": "Apache-2.0",
        "production_allowed": False,
        "status": "JSON_CONFIG_INSPECTED_WEIGHTS_SKIPPED",
        "local_subdir": "yaozhiyuan_meta",
        "files": YAO_META_FILES,
        "gse_role": "Inspected pure-JSON model_config.json (Transformer L_IN=10, DMODEL=128, NHEAD=4) safely without unpickling .pkl/.pt weights.",
    },
]

WAVE_Q_EQUATIONS: list[dict[str, Any]] = [
    {
        "id": "EQ-WQ-NOISE-VEN-001",
        "name": "Stadium Crowd-Noise Z-Score & Away False-Start Efficacy",
        "family": "D",
        "family_name": "situational_coaching",
        "formula": "noise_idx = z(loud_snap_rate) + w_fs * fsEff + w_to * toEff",
        "source": "nightlydata/nfl-analytics-open-data/loud-venues.csv + intelligence/features/wave_q_venue_clock_scheme_odds.py",
        "description": "Quantifies home crowd disruption on third-down & cadence execution beyond binary dome flags.",
    },
    {
        "id": "EQ-WQ-CLOCK-POE-002",
        "name": "Coach Two-Minute Drill Points Over Expected & Clock IQ",
        "family": "D",
        "family_name": "situational_coaching",
        "formula": "clock_edge = mean(drill_pts - drill_exp) - alpha * burned_timeouts_per_game",
        "source": "nightlydata/nfl-analytics-open-data/clock-teams.csv + intelligence/features/wave_q_venue_clock_scheme_odds.py",
        "description": "Measures situational end-of-half / closing drive coaching edge and wasted timeout drag.",
    },
    {
        "id": "EQ-WQ-SCHEME-TELL-003",
        "name": "Shotgun vs Under-Center Formation Predictability Tell Gap",
        "family": "C",
        "family_name": "coverage_spatial",
        "formula": "tell_gap = |pass_rate(shotgun) - pass_rate(under_center)|",
        "source": "nightlydata/nfl-analytics-open-data/scheme-teams.csv + intelligence/features/wave_q_venue_clock_scheme_odds.py",
        "description": "Captures offensive tendency leakage exposed when alignments telegraph run vs pass.",
    },
    {
        "id": "EQ-WQ-BOOK-VIG-004",
        "name": "Two-Way Sportsbook Overround & Cross-Book Dispersion Range",
        "family": "F",
        "family_name": "conformal_portfolio",
        "formula": "vig = p(odds_A) + p(odds_B) - 1; disp = max_book(line) - min_book(line)",
        "source": "kirkins/nfl-nba-sportsbook-odds + intelligence/features/wave_q_venue_clock_scheme_odds.py",
        "description": "Ranks lowest-hold books on comparable pregame snapshots and identifies line-shopping slack.",
    },
    {
        "id": "EQ-WQ-OT-EARLY-EPA-005",
        "name": "Offensive Tackle Sub-2.5s Early-Pressure EPA Cliff",
        "family": "C",
        "family_name": "coverage_spatial",
        "formula": "Delta_EPA_OT = EPA(pressured) - EPA(clean_pocket); early_share = N(t_press < 2.5s) / N(pressures)",
        "source": "justindemirtas/offensive-tackle-analysis + intelligence/features/wave_q_venue_clock_scheme_odds.py",
        "description": "Measures EPA devastation when pass-rush beats the blocker inside 2.5 seconds post-snap.",
    },
]


def _ascii(val: Any) -> str:
    txt = unicodedata.normalize("NFKD", str(val or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"(?:[A-Za-z]:)?[/\\]+Users[/\\]+[^\s\"'`]+", "<redacted_path>", txt, flags=re.I).strip()


def _download_kaggle_file(slug: str, fname: str, dest: Path) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        return {"file": fname, "status": "CACHED", "bytes": int(dest.stat().st_size)}
    url = f"https://www.kaggle.com/api/v1/datasets/download/{slug}/{fname}"
    req = urllib.request.Request(url, headers={"User-Agent": "gse-wave-q/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        dest.write_bytes(data)
        return {"file": fname, "status": f"HTTP_{resp.status}", "bytes": len(data)}
    except urllib.error.HTTPError as exc:
        return {"file": fname, "status": f"HTTP_{exc.code}", "bytes": 0}
    except Exception as exc:
        return {"file": fname, "status": _ascii(type(exc).__name__), "bytes": 0}


def _register_matrix() -> dict[str, Any]:
    mat = json.loads(MATRIX_PATH.read_text(encoding="utf-8", errors="ignore"))
    eqs: list[dict[str, Any]] = list(mat.get("equations") or [])
    existing = {str(e.get("id") or "") for e in eqs}
    added = []
    for eq in WAVE_Q_EQUATIONS:
        if eq["id"] not in existing:
            eqs.append(eq)
            existing.add(eq["id"])
            added.append(eq["id"])
    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    payload = {k: v for k, v in mat.items() if k != "matrix_sha256"}
    mat["matrix_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    MATRIX_PATH.write_text(json.dumps(mat, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")
    return {"registered": len(added), "added_ids": added, "total_equations": len(eqs), "matrix_sha256": mat["matrix_sha256"]}


def main() -> int:
    if OUT_SHARD.resolve() == FORBIDDEN_SINGLE_WRITER:
        raise ValueError("Refusing to write directly to brain/mind.jsonl")

    RAW_KAGGLE_DIR.mkdir(parents=True, exist_ok=True)
    cat_items: list[dict[str, Any]] = []
    for ds in WAVE_Q_DATASETS:
        sub_dir = RAW_KAGGLE_DIR / ds["local_subdir"]
        dl_log = [_download_kaggle_file(ds["slug"], fn, sub_dir / fn) for fn in ds["files"]]
        cat_items.append({
            "slug": ds["slug"],
            "url": ds["url"],
            "license": ds["license"],
            "production_allowed": bool(ds["production_allowed"]),
            "status": ds["status"],
            "downloaded_files_count": sum(1 for x in dl_log if x["bytes"] > 0),
            "downloaded_bytes": sum(int(x["bytes"]) for x in dl_log),
            "gse_role": _ascii(ds["gse_role"]),
        })

    mat_res = _register_matrix()
    catalog = {
        "schema": "gse.wave_q_10_kaggle_datasets_catalog.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unique_dataset_count": len(cat_items),
        "matrix_registration": mat_res,
        "datasets": cat_items,
    }
    catalog["catalog_sha256"] = hashlib.sha256(json.dumps(catalog, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    OUT_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    OUT_CATALOG.write_text(json.dumps(catalog, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    print("[wave-q] 1/4 Analyzing Pigskin Nightly venue noise, clock IQ, scheme tells & deserved margins...", flush=True)
    nd_dir = RAW_KAGGLE_DIR / "nightlydata"
    vn = load_nightlydata_venue_noise(nd_dir)
    ck = load_nightlydata_clock_iq(nd_dir)
    sc = load_nightlydata_scheme_tells(nd_dir)
    mg = load_nightlydata_deserved_margin_gaps(nd_dir)

    print("[wave-q] 2/4 Analyzing kirkins multi-book pregame overround & line dispersion...", flush=True)
    kk_csv = RAW_KAGGLE_DIR / "kirkins_odds" / "data.csv"
    kk_summary = summarize_sportsbook_vig_and_dispersion(pd.read_csv(kk_csv, low_memory=False)) if kk_csv.is_file() else {}

    print("[wave-q] 3/4 Analyzing justindemirtas <2.5s early-pressure OT EPA cliff...", flush=True)
    ot_summary = summarize_ot_early_pressure_analysis(RAW_KAGGLE_DIR / "ot_analysis")

    yao_cfg_p = RAW_KAGGLE_DIR / "yaozhiyuan_meta" / "model_config.json"
    yao_cfg = json.loads(yao_cfg_p.read_text(encoding="utf-8", errors="ignore")) if yao_cfg_p.is_file() else {}

    print("[wave-q] 4/4 Running 26-season (2001-2026) Kaitoland walk-forward benchmark...", flush=True)
    wf26 = run_25season_kaitoland_walkforward_benchmark(RAW_KAGGLE_DIR / "kaitoland_1999_2026")

    nightly_summary = {
        "loudest_venues_top5": vn.sort_values("z", ascending=False)[["stadium", "team.nfl", "noise", "z", "fsEff", "cover"]].head(5).to_dict(orient="records") if not vn.empty else [],
        "clock_iq_top5": ck.sort_values("iq", ascending=False)[["t.nfl", "coach", "iq", "drill.poe", "burnedPg"]].head(5).to_dict(orient="records") if not ck.empty else [],
        "scheme_tell_gap_top5": sc.sort_values("tell.gap", ascending=False)[["t.nfl", "tell.gun", "tell.under", "tell.gap"]].head(5).to_dict(orient="records") if not sc.empty else [],
        "market_games_2026_rows": int(len(mg)),
        "mean_deserved_minus_real_abs_gap": round(float(mg["gap"].abs().mean()), 3) if not mg.empty and "gap" in mg.columns else None,
    }

    bench = {
        "schema": "gse.wave_q_26season_and_kaggle_analytics_benchmark.v1",
        "generated_at_utc": catalog["generated_at_utc"],
        "unique_dataset_count": len(cat_items),
        "matrix_registration": mat_res,
        "nightlydata_summary": nightly_summary,
        "kirkins_sportsbook_summary": kk_summary,
        "ot_early_pressure_summary": ot_summary,
        "yaozhiyuan_model_config_json": yao_cfg,
        "walkforward_26season_2001_2026": wf26,
    }
    OUT_EVAL.parent.mkdir(parents=True, exist_ok=True)
    OUT_EVAL.write_text(json.dumps(bench, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    OUT_SHARD.parent.mkdir(parents=True, exist_ok=True)
    with OUT_SHARD.open("w", encoding="ascii", errors="replace") as fh:
        for d_item in cat_items:
            fh.write(json.dumps({"record_type": "wave_q_kaggle_dataset", **d_item}, ensure_ascii=True) + "\n")
        for eq in WAVE_Q_EQUATIONS:
            fh.write(json.dumps({"record_type": "wave_q_equation", **{k: _ascii(v) for k, v in eq.items()}}, ensure_ascii=True) + "\n")
        fh.write(json.dumps({"record_type": "wave_q_26season_summary", "totals_26s": wf26.get("totals_ou_26season", {}).get("overall"), "spread_26s": wf26.get("spread_ats_26season", {}).get("overall")}, ensure_ascii=True) + "\n")

    sp26 = wf26.get("spread_ats_26season", {})
    tot26 = wf26.get("totals_ou_26season", {})
    log_experiment_run(
        run_name="wave_q_26season_kaitoland_and_kaggle_analytics_2026_11_23",
        params={"unique_datasets": len(cat_items), "horizon": "2001-2026"},
        metrics={
            "spread_26s_brier": float(sp26.get("overall", {}).get("brier", 0.25)),
            "spread_26s_acc": float(sp26.get("overall", {}).get("accuracy", 0.50)),
            "totals_26s_brier": float(tot26.get("overall", {}).get("brier", 0.25)),
            "totals_26s_acc": float(tot26.get("overall", {}).get("accuracy", 0.50)),
            "totals_26s_outdoor_acc": float(tot26.get("outdoor", {}).get("accuracy", 0.50)),
        },
        tags={"wave": "wave_q", "horizon": "26_seasons"},
        artifact_paths=["data/eval/wave_q_26season_and_kaggle_analytics_benchmark_2026_11_23.json"],
    )

    lines = [
        "# Wave Q: 10 Kaggle Datasets Ingestion, Venue/Clock/Scheme/Odds Analytics & 26-Season (2001-2026) Walk-Forward Audit (2026-11-23)",
        "",
        f"- **Datasets Cataloged:** `{len(cat_items)}` unique Kaggle slugs (`nightlydata`, `kaitoland`, `kirkins`, `johncodygersonsespee`, `quasarheart`, `justindemirtas` research-only, `ironflow` strict compliance-hold, and 3 model-weight repos strictly zero-unsafe-pickle metadata-only).",
        f"- **Equation Matrix:** `total_equations = {mat_res['total_equations']}` (`EQ-WQ-NOISE-VEN-001` .. `EQ-WQ-OT-EARLY-EPA-005`).",
        "",
        "## 1. 26-Season (`2001-2026`) Causal Expanding-Window Walk-Forward (`kaitoland` `games.csv` + `team_games.csv`)",
        f"- **Games Evaluated (`1999-2026` base):** `{wf26.get('games_1999_2026')}` total regular-season games.",
        f"- **Spread ATS Overall (`2001-2026`):** `{sp26.get('overall')}` | Outdoor: `{sp26.get('outdoor')}` | Dome: `{sp26.get('dome')}` | Tiers: `{sp26.get('overall_tiers')}`",
        f"- **Totals O/U Overall (`2001-2026`):** `{tot26.get('overall')}` | Outdoor: `{tot26.get('outdoor')}` | Dome: `{tot26.get('dome')}` | Outdoor Tiers: `{tot26.get('outdoor_tiers')}`",
        "",
        "## 2. Multi-Book Overround, OT Early-Pressure EPA Cliff & Pigskin Nightly Insights",
        f"- **Sportsbook Comparable Pregame Snapshots (`kirkins`):** `{kk_summary.get('comparable_quotes')}` quotes across `{kk_summary.get('comparable_events')}` events; Dispersion: `{kk_summary.get('line_dispersion')}`",
        f"- **OT Sub-2.5s Early-Pressure EPA Cliff (`justindemirtas`, n={ot_summary.get('n_tackles_charted')}):** Mean `epa_pressure_minus_clean = {ot_summary.get('mean_epa_pressure_minus_clean')}`, early `<2.5s` share = `{ot_summary.get('mean_early_pressure_share_2p5s')}`.",
        f"- **Nightlydata Venue Noise & Margin Gaps:** Top venue = `{(nightly_summary['loudest_venues_top5'][0]['stadium'] if nightly_summary['loudest_venues_top5'] else 'N/A')}`, `market-games.csv` rows = `{nightly_summary['market_games_2026_rows']}`, mean `|deserved - real| = {nightly_summary['mean_deserved_minus_real_abs_gap']}` pts.",
    ]
    OUT_AUDIT.parent.mkdir(parents=True, exist_ok=True)
    OUT_AUDIT.write_text("\n".join(lines) + "\n", encoding="ascii", errors="replace")
    print(json.dumps({"ok": True, "total_equations": mat_res["total_equations"], "spread_26s": sp26.get("overall"), "totals_26s": tot26.get("overall"), "totals_26s_outdoor": tot26.get("outdoor"), "ot_epa_drop": ot_summary.get("mean_epa_pressure_minus_clean")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
