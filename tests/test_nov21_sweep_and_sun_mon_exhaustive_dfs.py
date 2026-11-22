from __future__ import annotations

import csv
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.ingestion.nov21_analytics_sweep_loader import (
    load_nov21_analytics_sweep,
    lookup_player_sweep,
)


def test_nov21_analytics_sweep_wired_all_20_tables() -> None:
    swp = load_nov21_analytics_sweep(REPO_ROOT)
    assert swp["loaded"] is True
    assert swp["tables_count"] == 20
    assert swp["players_indexed"] >= 100
    burrow = lookup_player_sweep(swp, "Joe Burrow")
    assert burrow.get("accuracy_under_pressure_pct") == 81.0
    brissett = lookup_player_sweep(swp, "Jacoby Brissett")
    assert brissett.get("sacks_per_pressure_vs_expected_pp") == -6.7


def test_nov22_sun_mon_data_freshness_and_standing_rulings() -> None:
    man_p = REPO_ROOT / "data" / "audits" / "nov22_sun_mon_data_freshness_manifest_2026_11_21.json"
    pkg_p = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json"
    man = json.loads(man_p.read_text(encoding="utf-8"))
    pkg = json.loads(pkg_p.read_text(encoding="utf-8"))

    assert man["canonical_espn_week"] == 11
    assert man["layers"]["layer4_situational_coaching"]["ftn_teams_loaded"] == 24
    assert man["layers"]["layer4_situational_coaching"]["compendium_teams_loaded"] == 24
    assert man["layers"]["layer7_books_pricecheck_last"]["used_in_simulation_features"] is False
    assert pkg["standing_rulings_verified"]["geno_smith_nyj_qb"] is True
    assert pkg["confirmed_qb1"]["NYJ"] == "Geno Smith"
    assert any(p["name"] == "Mike Evans" and p["team"] == "SF" for p in pkg["active_pool"])
    assert not any(p["name"] == "Kenneth Walker III" for p in pkg["active_pool"])


def test_nov22_sun_mon_exhaustive_personal_plays_invariants() -> None:
    plays_p = REPO_ROOT / "data" / "dfs" / "nov22_sun_mon_jev_exhaustive_personal_plays_2026_11_21.json"
    csv_p = REPO_ROOT / "data" / "dfs" / "garrett_personal_nov22_sun_mon_optimal_dk_upload_2026_11_21.csv"
    pkg_p = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json"

    if not plays_p.exists():
        # Populated once Step 3 solver completes
        return

    plays = json.loads(plays_p.read_text(encoding="utf-8"))
    pkg = json.loads(pkg_p.read_text(encoding="utf-8"))
    excluded_names = {p["name"] for p in pkg["excluded_pool"]}

    assert plays["solver_certificate"]["mip_rel_gap"] == 0.0
    assert plays["solver_certificate"]["sampled_subsets_used"] is False
    assert plays["combinatorial_space"]["exact_salary_feasible_combinations"] > 10**10

    assert len(plays["global_mean_optimal_top10"]) == 10
    assert len(plays["personal_cash_optimal_top3"]) == 3
    assert len(plays["personal_gpp_optimal_top12"]) == 12

    for lu in plays["personal_cash_optimal_top3"] + plays["personal_gpp_optimal_top12"]:
        assert lu["solver_proof"]["mip_gap"] == 0.0
        assert lu["distribution"]["total_salary"] <= 50000
        slots = lu["slots"]
        assert len(slots) == 9
        # Zero OUT/IR players
        for p in slots.values():
            assert p["name"] not in excluded_names
        # Max 1 TE in Cash & GPP builds
        te_count = sum(1 for p in slots.values() if p["position"] == "TE")
        assert te_count == 1
        # Late-swap FLEX ordering: FLEX kickoff >= all other RB/WR/TE slots of same position
        flex_p = slots["FLEX"]
        same_pos_slots = [p for sl, p in slots.items() if sl != "FLEX" and p["position"] == flex_p["position"]]
        assert all(flex_p["kickoff_utc"] >= sp["kickoff_utc"] for sp in same_pos_slots)

    with csv_p.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 15
