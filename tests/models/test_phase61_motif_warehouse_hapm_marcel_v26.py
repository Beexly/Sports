"""
Phase 61 (V26, BK-149..BK-152) TDD Suite:
Motif 14,286-Record Sweep & 19-CSV Provenance Warehouse, Split-Half/Marcel EB Stability,
HAPM Teammate-Bias-Free Receiver Value, and Source/AWS-Kiro Governance Gate.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from intelligence.warehouse.phase61_motif_14286_sweep_and_19csv_ingestor_v26 import (
    bk150_split_half_and_marcel_shrinkage,
    bk151_hapm_teammate_bias_free_receiver_epa,
    bk152_check_source_and_kiro_governance,
    build_motif_verified_bundle,
    load_real_2016_2026_player_week_panel,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk149_motif_19csv_and_14286_corpus_provenance_warehouse():
    bundle = build_motif_verified_bundle()
    assert bundle["corpus_running_total_manifest"] == 14286
    assert bundle["analytics_csv_count"] == 19
    assert bundle["new_delta_record_count"] == 252  # 45 + 66 + 51 + 22 + 68
    assert bundle["masters_candidates_count"] == 12
    assert bundle["sweeps_candidates_count"] == 10

    drive_tbl = bundle["analytics_19_csvs"][
        "gridironinfo-week11-average-drive-start-position-2124884982480965781.csv"
    ]
    assert len(drive_tbl) == 26
    assert drive_tbl[0]["team"] == "NYG"
    assert float(drive_tbl[0]["average_drive_start_own_yard_line"]) == pytest.approx(37.3)
    assert drive_tbl[-1]["team"] == "BAL"
    assert float(drive_tbl[-1]["average_drive_start_own_yard_line"]) == pytest.approx(23.1)

    quarantine = bundle["stale_data_quarantine"]
    assert quarantine["nov23_24row_2025footer_drive_start_blocked"] is True
    assert quarantine["pff_simmons_bears_graphic_label_flagged"] is True

    discrepancies = bundle["sheaf_provider_discrepancies"]
    keys = {d["discrepancy_id"] for d in discrepancies}
    assert "CARTER_WK11_PRESSURES_SUMER_10_VS_PFF_9" in keys
    assert "NGS_DESIGNED_ROLLOUT_EXTRACT_DRIFT" in keys
    assert "FANTASYPTS_RAVENS_BRISSETT_PAIRING_FLAG" in keys


def test_bk150_real_nfl_split_half_reliability_and_marcel_eb_sticky_share_vs_noisy_td():
    panel = load_real_2016_2026_player_week_panel()
    wr_te = panel[panel["position"].isin(["WR", "TE"]) & (panel["targets"] >= 1)].copy()
    wr_te["td_per_target"] = wr_te["receiving_tds"] / wr_te["targets"].clip(lower=1)

    share_res = bk150_split_half_and_marcel_shrinkage(
        wr_te, metric_col="target_share", volume_col="targets", min_games=8
    )
    td_res = bk150_split_half_and_marcel_shrinkage(
        wr_te, metric_col="td_per_target", volume_col="targets", min_games=8
    )

    assert 0.35 <= share_res["icc"] <= 0.85
    assert td_res["icc"] < 0.20
    assert share_res["icc"] > 3.0 * max(td_res["icc"], 1e-6)
    assert share_res["r_spearman_brown"] > td_res["r_spearman_brown"]
    assert share_res["k_stability_50"] < td_res["k_stability_50"]
    assert len(share_res["shrunk_values"]) == len(wr_te)


def test_bk151_hapm_excludes_trick_play_qbs_and_removes_qb_environment_inflation():
    # Construct controlled + real check: trick-play QB target row must be filtered out,
    # and WR1 producing high EPA on a weak passing team beats WR2 riding an elite QB environment.
    rng = np.random.default_rng(42)
    rows = []
    for wk in range(1, 11):
        # Elite QB team: QB throws +0.35 EPA/att to others, WR_coaster gets +0.20 EPA/tgt
        rows.append({
            "season": 2026, "week": wk, "team": "ELITE", "player_id": "WR_COASTER",
            "player_name": "Coaster WR", "position": "WR",
            "targets": 6, "receiving_epa": 1.20, "team_pass_attempts": 36, "team_pass_epa": 11.70,
        })
        # Weak QB team: QB throws -0.15 EPA/att to others, WR_ALPHA gets +0.55 EPA/tgt
        rows.append({
            "season": 2026, "week": wk, "team": "WEAK", "player_id": "WR_ALPHA",
            "player_name": "Alpha WR", "position": "WR",
            "targets": 8, "receiving_epa": 4.40, "team_pass_attempts": 34, "team_pass_epa": 0.50,
        })
        # Trick-play QB target row (like Caleb Williams on @sfdata9ers board)
        rows.append({
            "season": 2026, "week": wk, "team": "TRICK", "player_id": "QB_TRICK",
            "player_name": "Caleb Trick QB", "position": "QB",
            "targets": 1, "receiving_epa": 0.95, "team_pass_attempts": 32, "team_pass_epa": 3.20,
        })
    df = pd.DataFrame(rows)
    hapm = bk151_hapm_teammate_bias_free_receiver_epa(df, min_targets=20)
    assert "QB" not in set(hapm["position"])
    assert "QB_TRICK" not in set(hapm["player_id"])
    alpha_val = float(hapm.loc[hapm["player_id"] == "WR_ALPHA", "hapm_epa_per_target"].iloc[0])
    coaster_val = float(hapm.loc[hapm["player_id"] == "WR_COASTER", "hapm_epa_per_target"].iloc[0])
    assert alpha_val > 0.30
    assert coaster_val < 0.0
    assert alpha_val > coaster_val + 0.35


def test_bk152_external_charter_pure_ascii_affiliate_strip_and_aws_kiro_lock():
    charter_path = (
        REPO_ROOT
        / "docs/data-sources/research/2026-11-24/motif_sweeps_ftn_evstrike_statyx_rune_charter.json"
    )
    assert charter_path.exists()
    raw_bytes = charter_path.read_bytes()
    assert all(b < 128 for b in raw_bytes), "Charter JSON must be pure 7-bit ASCII"
    charter = json.loads(raw_bytes.decode("ascii"))
    sources = {s["source_id"]: s for s in charter["sources"]}
    for sid in ("ftn_stats_iq", "evstrike_free_tier", "statyx_io"):
        assert sources[sid]["COMMERCIAL_USE_BLOCKED"] is True
        assert sources[sid]["LEARN_AND_REASON_ONLY"] is True
        assert sources[sid]["evaluation_status"] == "UNTESTED - QUEUED FOR EVALUATION"
    assert "GHATZ25" not in json.dumps(sources["statyx_io"].get("canonical_url", ""))
    assert sources["rune_ui"]["canonical_repo"] == "https://github.com/anomalyco/rune"

    # Fail-closed AWS Activate lock while Kiro application is pending
    blocked = bk152_check_source_and_kiro_governance({
        "action": "FILE_AWS_ACTIVATE",
        "kiro_decision_landed": False,
        "url": "https://statyx.io/?promo=GHATZ25&ref=aff",
    })
    assert blocked["allowed"] is False
    assert "KIRO_SEQUENCING_LOCK" in blocked["reason"]
    assert blocked["sanitized_url"] == "https://statyx.io/"

    allowed_after_kiro = bk152_check_source_and_kiro_governance({
        "action": "FILE_AWS_ACTIVATE",
        "kiro_decision_landed": True,
        "aws_20usd_spend_limit_verified": True,
        "advanced_features_enabled": False,
        "url": "https://stats.ftnfantasy.com",
    })
    assert allowed_after_kiro["allowed"] is True
