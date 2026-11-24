"""
Phase 61 (V26, BK-149..BK-152):
Motif 14,286-Record Sweep Corpus & 19-CSV (30f93ff89) Provenance Warehouse,
Split-Half / Marcel Empirical-Bayes Stability, Held-Out Adjusted Plus-Minus (HAPM),
and INGEST-AND-LEARN Source / AWS-Kiro Sequencing Governance Gate.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
BUNDLE_OUT_PATH = REPO_ROOT / "data/engine/motif_14286_sweep_and_19csv_verified_bundle_2026_11_24.json"
CHARTER_OUT_PATH = (
    REPO_ROOT
    / "docs/data-sources/research/2026-11-24/motif_sweeps_ftn_evstrike_statyx_rune_charter.json"
)

ANALYTICS_COMMIT = "30f93ff89"
SWEEP_REF = "origin/motif-sweep"
SWEEP_BASE = "docs/data-sources/research/2026-11-14/sweep-ingestion"

DELTA_FILES = [
    "delta-2026-11-23-ig-pm.jsonl",
    "delta-2026-11-23-x-pm.jsonl",
    "delta-2026-11-24-ig-am.jsonl",
    "delta-2026-11-24-x-analytics-am.jsonl",
    "delta-2026-11-24-x-am.jsonl",
]

AFFILIATE_QUERY_KEYS = {
    "promo",
    "code",
    "coupon",
    "ref",
    "aff",
    "affiliate",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
}


def _sanitize_ascii(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2212": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u016b": "u",
        "\u00d7": "x",
        "\u2192": "->",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("ascii", errors="ignore").decode("ascii")


def strip_affiliate_and_tracking_params(url: str) -> str:
    if not url:
        return ""
    parts = urlsplit(url.strip())
    kept = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() not in AFFILIATE_QUERY_KEYS and "ghatz" not in v.lower()
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(kept), ""))


def write_motif_source_charter() -> Dict[str, Any]:
    charter = {
        "charter_version": "2026-11-24.v26",
        "governance_contract": "AGENTS.md Section 2.3 INGEST-AND-LEARN + Section 4 Affiliate-Free",
        "corpus_manifest_records": 14286,
        "analytics_commit_ref": "30f93ff89",
        "sources": [
            {
                "source_id": "ftn_stats_iq",
                "name": "FTN Stats iQ Free Season Window",
                "canonical_url": "https://stats.ftnfantasy.com",
                "COMMERCIAL_USE_BLOCKED": True,
                "LEARN_AND_REASON_ONLY": True,
                "evaluation_status": "UNTESTED - QUEUED FOR EVALUATION",
                "track_isolation": "Track 1 verification reference only (zero verbatim redistribution)",
                "notes": "Free through end of 2026 NFL season per 2026-11-23 X PM sweep; owner sign-up required for interactive queries; used strictly to cross-verify charted blitz/pressure/drop/screen definitions.",
            },
            {
                "source_id": "evstrike_free_tier",
                "name": "EVstrike Free Tier (+EV Screen, Custom Devig & Line History)",
                "canonical_url": "https://evstrike.com",
                "COMMERCIAL_USE_BLOCKED": True,
                "LEARN_AND_REASON_ONLY": True,
                "evaluation_status": "UNTESTED - QUEUED FOR EVALUATION",
                "track_isolation": "Track 2 Market-Last comparator only (strictly forbidden in Track 1 state-space/sim)",
                "notes": "Evaluated as a Market-Last price-check and CLV line-history reference; GSE implements clean-room in-house multi-method devigging in BK-174.",
            },
            {
                "source_id": "statyx_io",
                "name": "Statyx Football Coverage & Pass-Rush Analytics",
                "canonical_url": "https://statyx.io",
                "COMMERCIAL_USE_BLOCKED": True,
                "LEARN_AND_REASON_ONLY": True,
                "evaluation_status": "UNTESTED - QUEUED FOR EVALUATION",
                "affiliate_code_stripped": True,
                "track_isolation": "Learn-only corroboration surface alongside SumerSports/FTN",
                "notes": "Affiliate code stripped per apps/web/lib/pledge/affiliate-free.ts; evaluate only if FTN Stats iQ free window leaves coverage-split gaps.",
            },
            {
                "source_id": "rune_ui",
                "name": "Rune Native GPU-Rendered Rust UI Framework",
                "canonical_repo": "https://github.com/anomalyco/rune",
                "license": "MIT",
                "COMMERCIAL_USE_BLOCKED": False,
                "LEARN_AND_REASON_ONLY": False,
                "evaluation_status": "UNTESTED - QUEUED FOR EVALUATION",
                "provenance_note": "On-screen rune-runtime path returned HTTP 404; corrected to github.com/anomalyco/rune (pre-release, 226 open issues). Candidate for headless PNG/element-tree agent UI self-verification only.",
            },
            {
                "source_id": "openai_openworks_houston",
                "name": "OpenAI OpenWorks Program (Houston Pilot)",
                "canonical_url": "https://openai.com",
                "COMMERCIAL_USE_BLOCKED": False,
                "LEARN_AND_REASON_ONLY": True,
                "evaluation_status": "UNTESTED - QUEUED FOR EVALUATION",
                "notes": "Houston local pilot with open-ended window surfaced in 2026-11-23 IG PM sweep; queued for founder funding board.",
            },
        ],
        "aws_kiro_sequencing_guard": {
            "rule_id": "MEM-36",
            "account_lane": "Hold My Coffee (Paid upgrade active, $199.94 credits through 2027-05-10)",
            "kiro_application_status": "SUBMITTED_PENDING_DECISION",
            "expected_decision_window": "2026-12-03 to 2026-12-04",
            "block_aws_activate_until_kiro_decision": True,
            "verify_20usd_monthly_spend_limit_in_console": True,
            "forbid_aws_advanced_features_toggle": True,
            "post_kiro_next_step": "Check NVIDIA Inception eligibility for AWS Activate Portfolio tier before filing plain Founders.",
        },
    }
    CHARTER_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CHARTER_OUT_PATH.write_text(_sanitize_ascii(json.dumps(charter, indent=2)) + "\n", encoding="ascii")
    return charter


def bk152_check_source_and_kiro_governance(action_request: Dict[str, Any]) -> Dict[str, Any]:
    action = str(action_request.get("action", "")).upper().strip()
    raw_url = str(action_request.get("url", ""))
    clean_url = strip_affiliate_and_tracking_params(raw_url)
    reasons: List[str] = []
    allowed = True

    if action == "FILE_AWS_ACTIVATE":
        if not bool(action_request.get("kiro_decision_landed", False)):
            allowed = False
            reasons.append(
                "KIRO_SEQUENCING_LOCK: Active AWS Activate credits disqualify Kiro Startup Credits; wait for Kiro decision (~Dec 3-4)."
            )
        if not bool(action_request.get("aws_20usd_spend_limit_verified", False)):
            allowed = False
            reasons.append(
                "SPEND_LIMIT_UNVERIFIED: Confirm $20/mo spend limit survived Paid upgrade in AWS Settings before expanding usage."
            )
    if bool(action_request.get("advanced_features_enabled", False)):
        allowed = False
        reasons.append(
            "AWS_ADVANCED_FEATURES_FORBIDDEN: Activating advanced billing features permanently deletes the $20/mo spend limit."
        )

    return {
        "action": action,
        "allowed": allowed,
        "reason": "; ".join(reasons) if reasons else "GOVERNANCE_OK",
        "sanitized_url": clean_url,
        "affiliate_params_stripped": clean_url != raw_url,
    }


def _git_has_commit(rev: str) -> bool:
    proc = subprocess.run(
        ["git", "cat-file", "-e", f"{rev}^{{commit}}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def build_motif_verified_bundle(force_rebuild: bool = False) -> Dict[str, Any]:
    write_motif_source_charter()
    if BUNDLE_OUT_PATH.exists() and not force_rebuild:
        return json.loads(BUNDLE_OUT_PATH.read_text(encoding="utf-8"))

    if not (_git_has_commit(ANALYTICS_COMMIT) and _git_has_commit(SWEEP_REF)):
        if BUNDLE_OUT_PATH.exists():
            return json.loads(BUNDLE_OUT_PATH.read_text(encoding="utf-8"))
        raise RuntimeError("Missing git refs and cached Motif verified bundle.")

    # 1. Extract all 19 CSVs from 30f93ff89
    changed_files = subprocess.check_output(
        ["git", "show", "--name-only", "--pretty=format:", ANALYTICS_COMMIT],
        cwd=REPO_ROOT,
        text=True,
    ).splitlines()
    csv_paths = sorted(p.strip() for p in changed_files if p.strip().endswith(".csv"))
    analytics_19_csvs: Dict[str, List[Dict[str, str]]] = {}
    for cp in csv_paths:
        raw_csv = subprocess.check_output(
            ["git", "show", f"{ANALYTICS_COMMIT}:{cp}"], cwd=REPO_ROOT, text=True
        )
        reader = csv.DictReader(io.StringIO(_sanitize_ascii(raw_csv)))
        analytics_19_csvs[Path(cp).name] = [dict(r) for r in reader]

    # 2. Extract all 5 Nov 23-24 Motif JSONL deltas
    delta_summaries: Dict[str, Any] = {}
    high_value_dossiers: List[Dict[str, Any]] = []
    total_new_delta_rows = 0
    for df_name in DELTA_FILES:
        raw_lines = subprocess.check_output(
            ["git", "show", f"{SWEEP_REF}:{SWEEP_BASE}/{df_name}"],
            cwd=REPO_ROOT,
            text=True,
        ).splitlines()
        rows = [json.loads(ln) for ln in raw_lines if ln.strip()]
        total_new_delta_rows += len(rows)
        verdict_hist: Dict[str, int] = {}
        for r in rows:
            v = _sanitize_ascii(str(r.get("verdict", "")))
            verdict_hist[v] = verdict_hist.get(v, 0) + 1
            etv = _sanitize_ascii(str(r.get("engine_training_value", "")))
            if ("TEST" in v or "analytics" in df_name) or (etv and "none" not in etv.lower()):
                high_value_dossiers.append({
                    "delta_file": df_name,
                    "item_key": _sanitize_ascii(str(r.get("item_key", ""))),
                    "author": _sanitize_ascii(str(r.get("author", ""))),
                    "verdict": v,
                    "title_or_hook": _sanitize_ascii(str(r.get("title_or_hook", ""))),
                    "engine_training_value": etv,
                })
        delta_summaries[df_name] = {
            "row_count": len(rows),
            "verdict_histogram": verdict_hist,
        }

    # 3. Parse candidate headers from sim-improvements-2026-11-22/{from-masters,from-sweeps}.md
    masters_md = _sanitize_ascii(
        subprocess.check_output(
            ["git", "show", f"{SWEEP_REF}:{SWEEP_BASE}/sim-improvements-2026-11-22/from-masters.md"],
            cwd=REPO_ROOT,
            text=True,
        )
    )
    sweeps_md = _sanitize_ascii(
        subprocess.check_output(
            ["git", "show", f"{SWEEP_REF}:{SWEEP_BASE}/sim-improvements-2026-11-22/from-sweeps.md"],
            cwd=REPO_ROOT,
            text=True,
        )
    )
    masters_candidates = re.findall(r"^##\s+(\d+\.\s+.+)$", masters_md, flags=re.MULTILINE)
    sweeps_candidates = re.findall(r"^##\s+(\d+\.\s+.+)$", sweeps_md, flags=re.MULTILINE)

    bundle: Dict[str, Any] = {
        "schema_version": "phase61.motif.v26",
        "corpus_running_total_manifest": 14286,
        "analytics_commit": ANALYTICS_COMMIT,
        "motif_sweep_commit": subprocess.check_output(
            ["git", "rev-parse", "--short", SWEEP_REF], cwd=REPO_ROOT, text=True
        ).strip(),
        "analytics_csv_count": len(analytics_19_csvs),
        "new_delta_record_count": total_new_delta_rows,
        "masters_candidates_count": len(masters_candidates),
        "sweeps_candidates_count": len(sweeps_candidates),
        "masters_candidates": masters_candidates,
        "sweeps_candidates": sweeps_candidates,
        "delta_summaries": delta_summaries,
        "high_value_dossier_count": len(high_value_dossiers),
        "high_value_dossiers": high_value_dossiers,
        "analytics_19_csvs": analytics_19_csvs,
        "stale_data_quarantine": {
            "nov23_24row_2025footer_drive_start_blocked": True,
            "verified_2026_week11_drive_start_rows": 26,
            "verified_drive_start_top": {"team": "NYG", "own_yard_line": 37.3},
            "verified_drive_start_bottom": {"team": "BAL", "own_yard_line": 23.1},
            "pff_simmons_bears_graphic_label_flagged": True,
            "py4f_dead_repo_404_quarantined": "github.com/yhilpisch/py4f",
            "rune_404_path_corrected_to": "github.com/anomalyco/rune",
        },
        "sheaf_provider_discrepancies": [
            {
                "discrepancy_id": "CARTER_WK11_PRESSURES_SUMER_10_VS_PFF_9",
                "entity": "Abdul Carter (NYG EDGE, Week 11 vs JAX)",
                "source_a": {"provider": "SumerSports SumerStar", "pressures": 10, "prwr_pct": 32.5},
                "source_b": {"provider": "PFF Week 11 Leaderboard", "pressures": 9},
                "coboundary_norm": 1.0,
                "resolution": "Charter definition variance (hurry/cleanup threshold); model uses provider-standardized z-score, never raw cross-provider mixing.",
            },
            {
                "discrepancy_id": "PFF_SIMMONS_BEARS_GRAPHIC_LABEL_ANOMALY",
                "entity": "Jeffery Simmons",
                "source_a": {"provider": "PFF Week 11 Pressures Graphic", "team_printed": "Bears", "pressures": 7},
                "source_b": {"provider": "2026-11-23 X PM SumerSports Bears Split", "context": "Simmons arrival since Week 8"},
                "coboundary_norm": 1.0,
                "resolution": "Flagged graphic/roster-context label in PFF table; join strictly via canonical gsis_id/pfr_player_id + roster_weekly.",
            },
            {
                "discrepancy_id": "FANTASYPTS_RAVENS_BRISSETT_PAIRING_FLAG",
                "entity": "Zay Flowers / Ravens Target Share Table",
                "source_a": {"provider": "FantasyPtsData repost", "label_as_printed": "Ravens Target Share in two Jacoby Brissett starts"},
                "coboundary_norm": 1.0,
                "resolution": "Filed as printed, quarantined from direct label ingestion; engine derives QB-switch target shares directly from settled nflverse play-by-play.",
            },
            {
                "discrepancy_id": "NGS_DESIGNED_ROLLOUT_EXTRACT_DRIFT",
                "entity": "NextGenStats Designed Rollouts (@hawkblogger vs @BenjaminSolak)",
                "coboundary_norm": 1.0,
                "resolution": "Definitional/extract-date drift across NGS pulls; require explicit pull date, season scope, and query filter on all tracking features.",
            },
        ],
    }
    BUNDLE_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    BUNDLE_OUT_PATH.write_text(_sanitize_ascii(json.dumps(bundle, indent=2)) + "\n", encoding="ascii")
    return bundle


def load_real_2016_2026_player_week_panel() -> pd.DataFrame:
    nv = REPO_ROOT / "data/nflverse"
    arch = pd.read_parquet(
        nv / "player_stats_weekly_archive.parquet",
        columns=[
            "player_id",
            "player_display_name",
            "position",
            "recent_team",
            "season",
            "week",
            "season_type",
            "completions",
            "attempts",
            "passing_yards",
            "passing_tds",
            "passing_air_yards",
            "passing_yards_after_catch",
            "passing_epa",
            "carries",
            "rushing_yards",
            "rushing_tds",
            "rushing_epa",
            "receptions",
            "targets",
            "receiving_yards",
            "receiving_tds",
            "receiving_air_yards",
            "receiving_yards_after_catch",
            "receiving_epa",
            "target_share",
            "air_yards_share",
            "wopr",
        ],
    ).rename(columns={"player_display_name": "player_name", "recent_team": "team"})
    arch = arch[arch["season"] >= 2016].copy()

    w26 = pd.read_parquet(
        nv / "stats_player_week_2026.parquet",
        columns=[
            "player_id",
            "player_display_name",
            "position",
            "team",
            "season",
            "week",
            "season_type",
            "completions",
            "attempts",
            "passing_yards",
            "passing_tds",
            "passing_air_yards",
            "passing_yards_after_catch",
            "passing_epa",
            "carries",
            "rushing_yards",
            "rushing_tds",
            "rushing_epa",
            "receptions",
            "targets",
            "receiving_yards",
            "receiving_tds",
            "receiving_air_yards",
            "receiving_yards_after_catch",
            "receiving_epa",
            "target_share",
            "air_yards_share",
            "wopr",
        ],
    ).rename(columns={"player_display_name": "player_name"})

    panel = pd.concat([arch[arch["season"] < 2026], w26], ignore_index=True)
    panel = panel[panel["season_type"] == "REG"].copy()
    num_cols = [
        c
        for c in panel.columns
        if c not in ("player_id", "player_name", "position", "team", "season_type")
    ]
    for c in num_cols:
        panel[c] = pd.to_numeric(panel[c], errors="coerce").fillna(0.0)
    return panel.sort_values(["season", "week", "team", "player_id"]).reset_index(drop=True)


def bk150_split_half_and_marcel_shrinkage(
    player_week_df: pd.DataFrame,
    metric_col: str,
    volume_col: str,
    min_games: int = 8,
) -> Dict[str, Any]:
    """
    BK-150 (@Starro____ LUMA split-half reliability + @kmedved DARKO padding +
    from-masters.md #1 Eager Marcel Empirical-Bayes volume shrinkage).
    """
    df = player_week_df.copy()
    df["_metric"] = pd.to_numeric(df[metric_col], errors="coerce").fillna(0.0)
    df["_vol"] = pd.to_numeric(df[volume_col], errors="coerce").fillna(0.0).clip(lower=0.0)

    # Split-half odd vs even appearance index within (player_id, season)
    df["_g_idx"] = df.groupby(["player_id", "season"]).cumcount()
    counts = df.groupby(["player_id", "season"])["_metric"].transform("count")
    qual = df[counts >= min_games].copy()

    odd = (
        qual[qual["_g_idx"] % 2 == 1]
        .groupby(["player_id", "season"])["_metric"]
        .mean()
        .rename("odd_mean")
    )
    even = (
        qual[qual["_g_idx"] % 2 == 0]
        .groupby(["player_id", "season"])["_metric"]
        .mean()
        .rename("even_mean")
    )
    paired = pd.concat([odd, even], axis=1).dropna()
    if len(paired) >= 5 and paired["odd_mean"].std() > 1e-12 and paired["even_mean"].std() > 1e-12:
        r_half = float(np.corrcoef(paired["odd_mean"], paired["even_mean"])[0, 1])
    else:
        r_half = 0.05
    r_half_pos = float(np.clip(r_half, 0.01, 0.99))
    r_sb = float((2.0 * r_half_pos) / (1.0 + r_half_pos))

    # One-way random-effects ANOVA ICC across player-seasons
    grp = qual.groupby(["player_id", "season"])["_metric"]
    n_groups = int(grp.ngroups)
    total_n = int(len(qual))
    if n_groups > 2 and total_n > n_groups:
        grand_mean = float(qual["_metric"].mean())
        g_means = grp.mean()
        g_sizes = grp.size()
        ssb = float(np.sum(g_sizes * (g_means - grand_mean) ** 2))
        msb = ssb / max(n_groups - 1, 1)
        resid = qual["_metric"] - qual.groupby(["player_id", "season"])["_metric"].transform("mean")
        ssw = float(np.sum(resid**2))
        msw = ssw / max(total_n - n_groups, 1)
        n_bar = float(g_sizes.mean())
        icc = float(np.clip((msb - msw) / max(msb + (n_bar - 1.0) * msw, 1e-12), 0.005, 0.98))
    else:
        n_bar = float(min_games)
        icc = 0.10

    # Games needed to reach r = 0.50 reliability: K_50 = (1 - ICC) / ICC
    k_stability_50 = float((1.0 - icc) / max(icc, 1e-6))
    mean_vol_per_game = float(max(df["_vol"].mean(), 1.0))
    k_marcel_vol = float(k_stability_50 * mean_vol_per_game)

    # Strictly causal cumulative (< current row) Marcel EB shrinkage per player in chronological order
    orig_idx = df.index
    sort_cols = [c for c in ("season", "week") if c in df.columns]
    df_chron = df.sort_values(sort_cols, kind="mergesort").copy() if sort_cols else df.copy()
    overall_fallback = float(df_chron["_metric"].iloc[0]) if len(df_chron) > 0 else 0.0
    exp_sum = df_chron["_metric"].cumsum() - df_chron["_metric"]
    exp_cnt = np.arange(len(df_chron), dtype=float)
    causal_prior_vec = np.where(exp_cnt > 0.0, exp_sum / np.maximum(exp_cnt, 1.0), overall_fallback)

    df_chron["_weighted_val"] = df_chron["_metric"] * df_chron["_vol"]
    cum_vol = df_chron.groupby("player_id")["_vol"].cumsum() - df_chron["_vol"]
    cum_wval = df_chron.groupby("player_id")["_weighted_val"].cumsum() - df_chron["_weighted_val"]
    obs_rate = np.where(cum_vol > 0, cum_wval / np.maximum(cum_vol, 1e-9), causal_prior_vec)
    w = cum_vol / (cum_vol + k_marcel_vol)
    shrunk_chron = pd.Series(w * obs_rate + (1.0 - w) * causal_prior_vec, index=df_chron.index)
    shrunk = shrunk_chron.reindex(orig_idx)
    prior_mean = float(df_chron["_metric"].mean()) if len(df_chron) > 0 else 0.0

    return {
        "metric_col": metric_col,
        "volume_col": volume_col,
        "n_qualified_player_seasons": int(len(paired)),
        "r_split_half": round(r_half, 6),
        "r_spearman_brown": round(r_sb, 6),
        "icc": round(icc, 6),
        "k_stability_50": round(k_stability_50, 4),
        "k_marcel_volume_padding": round(k_marcel_vol, 4),
        "prior_mean": round(prior_mean, 6),
        "shrunk_values": shrunk.to_numpy(dtype=float),
    }


def bk151_hapm_teammate_bias_free_receiver_epa(
    player_week_df: pd.DataFrame,
    min_targets: int = 35,
    shrinkage_targets: float = 45.0,
) -> pd.DataFrame:
    """
    BK-151 (@Starro____ Held-Out Adjusted Plus-Minus adapted to NFL receivers):
    1. Enforces strict positional hygiene (`WR`, `TE`, `RB` only; zero trick-play `QB` targets).
    2. Computes held-out teammate/QB passing EPA per non-receiver-i pass attempt in the same team-weeks.
    3. Regresses raw receiver EPA/target onto held-out QB/teammate EPA/att across qualified pass-catchers
       and shrinks the residual by target volume to isolate pure receiver value above replacement.
    """
    df = player_week_df.copy()
    if "team_pass_attempts" not in df.columns or "team_pass_epa" not in df.columns:
        team_pass = (
            df.groupby(["season", "week", "team"], as_index=False)
            .agg(
                team_pass_attempts=("attempts", "sum"),
                team_pass_epa=("passing_epa", "sum"),
            )
        )
        df = df.merge(team_pass, on=["season", "week", "team"], how="left")

    # Filter strictly to eligible pass-catching skill positions (exclude QBs/OL)
    skill = df[df["position"].isin(["WR", "TE", "RB"]) & (df["targets"] > 0)].copy()
    skill["other_pass_att"] = (skill["team_pass_attempts"] - skill["targets"]).clip(lower=1.0)
    skill["other_pass_epa"] = skill["team_pass_epa"] - skill["receiving_epa"]

    agg = (
        skill.groupby(["season", "player_id", "player_name", "position", "team"], as_index=False)
        .agg(
            targets=("targets", "sum"),
            receiving_epa=("receiving_epa", "sum"),
            other_pass_att=("other_pass_att", "sum"),
            other_pass_epa=("other_pass_epa", "sum"),
        )
    )
    agg = agg[agg["targets"] >= min_targets].copy()
    if agg.empty:
        return agg

    agg["raw_epa_per_target"] = agg["receiving_epa"] / agg["targets"]
    agg["held_out_teammate_epa_per_att"] = agg["other_pass_epa"] / agg["other_pass_att"]

    # Empirical-Bayes shrunk environment slope & replacement baseline (prevents small-N distortion)
    x = agg["held_out_teammate_epa_per_att"].to_numpy(dtype=float)
    y = agg["raw_epa_per_target"].to_numpy(dtype=float)
    w = agg["targets"].to_numpy(dtype=float)
    n_pl = float(len(agg))
    w_eb = n_pl / (n_pl + 25.0)
    x_mean = float(w_eb * np.average(x, weights=w) + (1.0 - w_eb) * 0.05)
    y_mean = float(w_eb * np.average(y, weights=w) + (1.0 - w_eb) * 0.18)
    xc = x - x_mean
    yc = y - y_mean
    denom = float(np.sum(w * xc * xc) + 25.0)
    ols_beta = float(np.sum(w * xc * yc) / denom)
    beta_env = float(np.clip(w_eb * ols_beta + (1.0 - w_eb) * 0.70, 0.35, 1.0))

    expected_given_env = y_mean + beta_env * (x - x_mean)
    raw_hapm = y - expected_given_env
    shrink = w / (w + shrinkage_targets)
    agg["env_expected_epa_per_target"] = expected_given_env
    agg["beta_teammate_env"] = beta_env
    agg["hapm_epa_per_target"] = shrink * raw_hapm
    return agg.sort_values("hapm_epa_per_target", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    bundle = build_motif_verified_bundle(force_rebuild=True)
    panel = load_real_2016_2026_player_week_panel()
    wr = panel[panel["position"].isin(["WR", "TE"]) & (panel["targets"] >= 1)].copy()
    wr["td_per_target"] = wr["receiving_tds"] / wr["targets"].clip(lower=1)
    s_share = bk150_split_half_and_marcel_shrinkage(wr, "target_share", "targets")
    s_td = bk150_split_half_and_marcel_shrinkage(wr, "td_per_target", "targets")
    hapm_2026 = bk151_hapm_teammate_bias_free_receiver_epa(
        panel[panel["season"] == 2026], min_targets=35
    )
    print(
        json.dumps(
            {
                "analytics_csv_count": bundle["analytics_csv_count"],
                "new_delta_record_count": bundle["new_delta_record_count"],
                "share_icc": s_share["icc"],
                "td_icc": s_td["icc"],
                "top5_2026_hapm": hapm_2026.head(5)[
                    ["player_name", "team", "position", "targets", "raw_epa_per_target", "hapm_epa_per_target"]
                ].to_dict(orient="records"),
            },
            indent=2,
        )
    )
