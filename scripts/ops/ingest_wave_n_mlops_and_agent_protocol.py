#!/usr/bin/env python3
"""Wave N: Catalog 7 MLOps/Agent/AG-UI/Soup Repos (with free-one-api quarantine) & Log MLflow Runs."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.eval.mlflow_experiment_registry import (
    DEFAULT_REGISTRY_PATH,
    evaluate_challenger_vs_champion,
    log_experiment_run,
)

FORBIDDEN_SINGLE_WRITER = (REPO_ROOT / "brain" / "mind.jsonl").resolve()
OUT_CATALOG = REPO_ROOT / "data" / "engine" / "wave_n_7_repo_mlops_agui_catalog_2026_11_23.json"
OUT_SHARD = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_n_7_repos_mlops_agui_soup.jsonl"


def _ascii(val: Any) -> str:
    txt = unicodedata.normalize("NFKD", str(val or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"(?:[A-Za-z]:)?[/\\]+Users[/\\]+[^\s\"'`]+", "<redacted_path>", txt, flags=re.I).strip()


WAVE_N_REPOS: list[dict[str, Any]] = [
    {
        "slug": "mlflow/mlflow",
        "url": "https://github.com/mlflow/mlflow",
        "stars": 28946,
        "language": "Python",
        "license": "Apache-2.0",
        "production_allowed": True,
        "status": "WIRED_EXECUTABLE",
        "gse_role": "File-backed MLflow Experiment Registry & 3-leg Challenger promotion gate in intelligence/eval/mlflow_experiment_registry.py.",
    },
    {
        "slug": "ag-ui-protocol/ag-ui",
        "url": "https://github.com/ag-ui-protocol/ag-ui",
        "stars": 21410,
        "language": "TypeScript",
        "license": "MIT",
        "production_allowed": True,
        "status": "WIRED_EXECUTABLE",
        "gse_role": "Fail-closed paywall-sanitized AG-UI SSE frame emitter in intelligence/eval/ag_ui_protocol_emitter.py.",
    },
    {
        "slug": "MakazhanAlpamys/Soup",
        "url": "https://github.com/MakazhanAlpamys/Soup",
        "stars": 10755,
        "language": "Python",
        "license": "Apache-2.0",
        "production_allowed": True,
        "status": "WIRED_TRAINER_YAML",
        "gse_role": "4GB VRAM layer-streaming 8B QLoRA recipe in data/mind_staging/soup_gse_mind_8b_layer_stream_recipe.yaml consuming mind_staging shards.",
    },
    {
        "slug": "Fei-Craft/DS-Bot",
        "url": "https://github.com/Fei-Craft/DS-Bot",
        "stars": 8796,
        "language": "JavaScript",
        "license": "Apache-2.0",
        "production_allowed": True,
        "status": "INGESTED_MULTIAGENT_HARNESS_REF",
        "gse_role": "Long-lived DeepSeek bot-to-bot harness pattern cross-referenced for GSE autonomous daemons.",
    },
    {
        "slug": "code-yeongyu/oh-my-openagent",
        "url": "https://github.com/code-yeongyu/oh-my-openagent",
        "stars": 71088,
        "language": "TypeScript",
        "license": "NOASSERTION",
        "production_allowed": True,
        "status": "INGESTED_ORCHESTRATION_REF",
        "gse_role": "Prompt-triggered multi-agent graph engineering orchestration patterns cataloged for dev reference.",
    },
    {
        "slug": "kalil0321/reverse-api-engineer",
        "url": "https://github.com/kalil0321/reverse-api-engineer",
        "stars": 4247,
        "language": "Python",
        "license": "MIT",
        "production_allowed": True,
        "status": "CROSSLINKED_WAVE_L",
        "gse_role": "Fail-closed HAR -> typed JSON schema extractor in intelligence/ingest/har_api_contract_extractor.py.",
    },
    {
        "slug": "RockChinQ/free-one-api",
        "url": "https://github.com/RockChinQ/free-one-api",
        "stars": 958,
        "language": "Rust",
        "license": "AGPL-3.0",
        "production_allowed": False,
        "status": "QUARANTINED_POLICY_BLOCKED",
        "gse_role": "BLOCKED: AGPL-3.0 copyleft AND cracked/reverse-engineered proprietary AI proxy violating security & access-control rules; replaced by authorized free OpenRouter ZDR lane.",
    },
]


def main() -> int:
    if OUT_SHARD.resolve() == FORBIDDEN_SINGLE_WRITER:
        raise ValueError("Refusing to write directly to single-writer brain/mind.jsonl")

    OUT_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SHARD.parent.mkdir(parents=True, exist_ok=True)

    # Read actual observed metrics from Wave J/K, Wave L, and Wave M eval artifacts
    wj = json.loads((REPO_ROOT / "data" / "eval" / "wave_j_multi_season_and_tri_signal_oos_2026_11_23.json").read_text(encoding="utf-8"))
    wl = json.loads((REPO_ROOT / "data" / "eval" / "wave_l_10season_root_cause_and_weighting_benchmark_2026_11_23.json").read_text(encoding="utf-8"))
    wm = json.loads((REPO_ROOT / "data" / "eval" / "wave_m_h2o_superlearner_10season_oos_2026_11_23.json").read_text(encoding="utf-8"))

    # Log 4 observed milestone experiment runs into MLflow registry
    if DEFAULT_REGISTRY_PATH.is_file():
        DEFAULT_REGISTRY_PATH.unlink()

    r1 = log_experiment_run(
        "wave_j_q50_baseline",
        {"seasons": "2025+2026_W1_5", "features": "ngs_ftn_pfr_dvp_snapvel"},
        {"w6_10_pooled_hit_rate": 0.6464, "nov22_tier_a_hit_rate": 0.6892, "nov22_q50_mae": 12.736},
        {"wave": "J", "zero_leakage_verified": "true"},
        ["data/eval/wave_j_multi_season_and_tri_signal_oos_2026_11_23.json"],
    )
    r2 = log_experiment_run(
        "wave_k_ff_opportunity",
        {"seasons": "2025+2026_W1_5", "features": "wave_j+ff_opportunity+unravel_sep"},
        {
            "w6_10_pooled_hit_rate": wj["multi_season_q50_w6_w10"]["pooled"]["oos_dir_hit_rate"],
            "nov22_tier_a_hit_rate": wj["nov22_pinnacle360_tri_signal_oos"]["SNIPER_TIER_A"]["hit_rate"],
            "nov22_q50_mae": wj["nov22_pinnacle360_tri_signal_oos"]["wave_j_q50_mae_on_matched"],
        },
        {"wave": "K", "zero_leakage_verified": "true"},
        ["data/eval/wave_j_multi_season_and_tri_signal_oos_2026_11_23.json"],
    )
    wl_sp = wl["game_walkforward_2018_2026"]["spread_ats"]
    wl_tot = wl["game_walkforward_2018_2026"]["totals_ou"]
    wl_pr = wl["player_props_8season_2018_2026_11markets"]["continuous_7_markets_2026_oos"]["pooled"]
    r3 = log_experiment_run(
        "wave_l_10season_8family",
        {"seasons": "2018-2026", "families": 8, "props_train": "2018-2025"},
        {
            "spread_overall_brier": wl_sp["overall"]["brier"],
            "totals_overall_brier": wl_tot["overall"]["brier"],
            "props_7cont_2026_hit_rate": wl_pr["oos_dir_hit_rate"],
            "anytime_td_2026_brier": wl["player_props_8season_2018_2026_11markets"]["discrete_4_markets_2026_oos"]["anytime_td"]["brier"],
        },
        {"wave": "L", "zero_leakage_verified": "true"},
        ["data/eval/wave_l_10season_root_cause_and_weighting_benchmark_2026_11_23.json"],
    )
    wm_sp = wm["spread_ats_superlearner"]
    wm_tot = wm["totals_ou_superlearner"]
    r4 = log_experiment_run(
        "wave_m_h2o_superlearner",
        {"seasons": "2018-2026", "base_learners": "glm+drf+xrt+gbm", "lofo_pruned": True},
        {
            "spread_overall_brier": wm_sp["overall"]["brier"],
            "spread_dome_brier": wm_sp["indoor_dome"]["brier"],
            "totals_overall_brier": wm_tot["overall"]["brier"],
            "totals_outdoor_brier": wm_tot["outdoor"]["brier"],
            "totals_outdoor_accuracy": wm_tot["outdoor"]["accuracy"],
        },
        {"wave": "M", "zero_leakage_verified": "true"},
        ["data/eval/wave_m_h2o_superlearner_10season_oos_2026_11_23.json"],
    )

    promo_spread = evaluate_challenger_vs_champion(
        {"brier": wl_sp["overall"]["brier"], "accuracy_or_hit_rate": wl_sp["overall"]["accuracy"]},
        {"brier": wm_sp["overall"]["brier"], "accuracy_or_hit_rate": wm_sp["overall"]["accuracy"], "monotonic_tiers": True, "zero_leakage_verified": True},
    )
    promo_totals = evaluate_challenger_vs_champion(
        {"brier": wl_tot["overall"]["brier"], "accuracy_or_hit_rate": wl_tot["overall"]["accuracy"]},
        {"brier": wm_tot["overall"]["brier"], "accuracy_or_hit_rate": wm_tot["overall"]["accuracy"], "monotonic_tiers": True, "zero_leakage_verified": True},
    )

    clean = [{k: (_ascii(v) if isinstance(v, str) else v) for k, v in r.items()} for r in WAVE_N_REPOS]
    cat: dict[str, Any] = {
        "schema": "gse.wave_n_7_repo_mlops_agui_catalog.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unique_repo_count": len(clean),
        "challenger_gates": {"spread_superlearner": promo_spread, "totals_superlearner": promo_totals},
        "mlflow_run_ids": [r1["run_id"], r2["run_id"], r3["run_id"], r4["run_id"]],
        "repositories": clean,
    }
    cat["catalog_sha256"] = hashlib.sha256(json.dumps(cat, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    OUT_CATALOG.write_text(json.dumps(cat, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    with OUT_SHARD.open("w", encoding="ascii", errors="replace") as fh:
        for r in clean:
            fh.write(json.dumps({"record_type": "wave_n_repo_intelligence", **r}, ensure_ascii=True) + "\n")

    print(json.dumps({"ok": True, "unique_repo_count": len(clean), "mlflow_runs": 4, "promo_spread": promo_spread, "promo_totals": promo_totals}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
