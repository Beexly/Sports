"""
Phase 64 (Generation V28 Props, BK-165..BK-170) TDD Suite:
Pre-Contact YBC > 2.0 Explosive Run + Marcel EB + Negative Binomial Carries,
Broken-Tackle x Opponent-Missed-Tackle YAC Matchup, No-Screen YPRR & Man/Zone WR Funnel,
Drop-Erased QB Air Yards Buy-Low, Dirichlet-Multinomial Sticky-Share vs Noisy-TD Vacancy,
and Full 4-Market RFID Prop Retraining.
"""
from __future__ import annotations

import numpy as np
import pytest

from intelligence.models.phase64_ybc_mtf_noscreen_dirichlet_props_v28 import (
    bk165_precontact_ybc_marcel_nb_rushing,
    bk166_broken_tackle_x_def_missed_tackle_product,
    bk167_noscreen_yprr_and_man_zone_wr_matchup,
    bk168_drop_erased_qb_air_yards_buylow,
    bk169_dirichlet_sticky_share_noisy_td_vacancy,
    run_phase64_v28_prop_retraining,
)


def test_bk165_precontact_ybc_marcel_eb_kills_small_sample_hot_ypc_bias_and_nb_dispersion():
    # Small-sample RB (25 carries at 6.4 YPC) vs workhorse RB (210 carries at 4.9 YPC)
    small_hot = bk165_precontact_ybc_marcel_nb_rushing(
        carries_prior=25.0,
        obs_ypc=6.4,
        obs_ybc_avg=2.8,
        obs_yac_avg=3.6,
        obs_brkn_tkl_per_att=0.09,
        proj_carries_mean=14.0,
        carry_overdispersion_r=6.0,
    )
    workhorse = bk165_precontact_ybc_marcel_nb_rushing(
        carries_prior=210.0,
        obs_ypc=4.9,
        obs_ybc_avg=2.3,
        obs_yac_avg=2.6,
        obs_brkn_tkl_per_att=0.11,
        proj_carries_mean=14.0,
        carry_overdispersion_r=6.0,
    )
    # Small-sample 6.4 YPC must be pulled much harder toward ~4.35 league prior than 210-carry back
    assert small_hot["marcel_shrunk_ypc"] < 5.05
    assert abs(workhorse["marcel_shrunk_ypc"] - 4.9) < abs(small_hot["marcel_shrunk_ypc"] - 6.4)
    # Negative Binomial carry variance must exceed Poisson mean (overdispersion)
    assert small_hot["nb_carry_variance"] > small_hot["proj_carries_mean"] * 1.5


def test_bk166_and_bk167_mtf_x_def_missed_tackle_and_noscreen_yprr():
    prod = bk166_broken_tackle_x_def_missed_tackle_product(
        player_mtf_per_touch=np.array([0.28, 0.05]),
        opp_def_missed_tackle_pct=np.array([12.6, 8.7]),
    )
    assert prod[0] > prod[1] + 0.15

    # Evans-style downfield receiver (low screen share 6%) vs screen-inflated gadget WR (38% screens)
    downfield = bk167_noscreen_yprr_and_man_zone_wr_matchup(
        raw_yprr=3.10, screen_target_share=0.06, man_yprr_ratio=1.18, zone_yprr_ratio=1.05, opp_man_cov_rate=0.42
    )
    gadget = bk167_noscreen_yprr_and_man_zone_wr_matchup(
        raw_yprr=3.10, screen_target_share=0.38, man_yprr_ratio=0.82, zone_yprr_ratio=1.02, opp_man_cov_rate=0.42
    )
    assert downfield["noscreen_downfield_yprr"] > gadget["noscreen_downfield_yprr"] + 0.35
    assert downfield["coverage_adjusted_yprr"] > gadget["coverage_adjusted_yprr"] + 0.45


def test_bk168_drop_erased_qb_air_yards_buylow():
    # QB victimized by 79 drop-erased air yards vs QB with 0 drops
    victim = bk168_drop_erased_qb_air_yards_buylow(
        trailing_drop_pct=0.095,
        trailing_drop_lost_air_yards_per_gm=38.0,
        trailing_bad_throw_pct=0.13,
        past_sticks_td_share=0.72,
    )
    lucky = bk168_drop_erased_qb_air_yards_buylow(
        trailing_drop_pct=0.020,
        trailing_drop_lost_air_yards_per_gm=5.0,
        trailing_bad_throw_pct=0.19,
        past_sticks_td_share=0.45,
    )
    assert victim["next_week_pass_yds_buylow_adj"] > 4.0
    assert victim["next_week_pass_yds_buylow_adj"] > lucky["next_week_pass_yds_buylow_adj"] + 5.0


def test_bk169_dirichlet_sticky_share_noisy_td_vacancy_and_te_room_inheritance():
    # Room: [WR1 (OUT), WR2, WR3, TE1, RB1]; Rams-style high TE inheritance when WR1 is ruled OUT
    vac = bk169_dirichlet_sticky_share_noisy_td_vacancy(
        player_labels=["WR1_ALPHA", "WR2", "WR3", "TE1_COVERAGE_ANS", "RB1"],
        positions=["WR", "WR", "WR", "TE", "RB"],
        prior_target_counts=[90.0, 55.0, 35.0, 50.0, 30.0],
        recent_target_counts=[28.0, 16.0, 10.0, 15.0, 9.0],
        prior_td_rates_per_tgt=[0.14, 0.05, 0.04, 0.07, 0.03],
        out_indices=[0],
        team_td_budget=1.85,
        te_inheritance_boost=1.45,
        n_sims=8000,
    )
    active_shares = [r["mean_target_share"] for r in vac["reallocation_table"] if not r["is_out"]]
    assert sum(active_shares) == pytest.approx(1.0, abs=1e-5)
    assert vac["reallocation_table"][0]["mean_target_share"] == 0.0
    # Total expected receiving TDs must strictly conserve team_td_budget!
    total_tds = sum(r["expected_tds_conserved"] for r in vac["reallocation_table"])
    assert total_tds == pytest.approx(1.85, abs=1e-5)
    # TE1 with Rams-style 1.45x inheritance boost must gain a larger share delta than WR3
    te_row = next(r for r in vac["reallocation_table"] if r["player"] == "TE1_COVERAGE_ANS")
    wr3_row = next(r for r in vac["reallocation_table"] if r["player"] == "WR3")
    assert te_row["share_delta_from_vacancy"] > wr3_row["share_delta_from_vacancy"]
    assert 0.0 < te_row["sim_lead_team_rec_yds_prob"] < 1.0


def test_full_phase64_v28_prop_retraining():
    out = run_phase64_v28_prop_retraining()
    mkts = out["markets"]
    assert mkts["wr_te_receiving_yards"]["n_oos_player_weeks"] == 10577
    assert mkts["rb_rushing_yards"]["n_oos_player_weeks"] == 4426
    assert mkts["qb_passing_yards"]["n_oos_player_weeks"] == 4560
    assert mkts["wr_te_receiving_yards"]["v28_mae"] <= mkts["wr_te_receiving_yards"]["v24_ref_mae"]
    assert mkts["rb_rushing_yards"]["v28_mae"] <= mkts["rb_rushing_yards"]["v24_ref_mae"]
    assert mkts["qb_passing_yards"]["v28_mae"] <= mkts["qb_passing_yards"]["v24_ref_mae"]
    assert 0.77 <= mkts["wr_te_receiving_yards"]["n_aci_80_coverage"] <= 0.84
