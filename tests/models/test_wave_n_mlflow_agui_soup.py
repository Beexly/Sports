"""Wave N tests: MLflow experiment registry, AG-UI paywall sanitizer, Soup recipe & free-one-api quarantine."""
from __future__ import annotations

import json
from pathlib import Path
import re

from intelligence.eval.ag_ui_protocol_emitter import build_five_stage_agui_stream, sanitize_public_agui_state
from intelligence.eval.mlflow_experiment_registry import evaluate_challenger_vs_champion, log_experiment_run

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_mlflow_registry_and_challenger_gate(tmp_path: Path) -> None:
    reg_p = tmp_path / "mlflow_reg.json"
    r1 = log_experiment_run("test_run", {"lr": 0.04}, {"brier": 0.2491}, registry_path=reg_p)
    assert r1["run_name"] == "test_run"
    verdict = evaluate_challenger_vs_champion(
        {"brier": 0.2510, "accuracy_or_hit_rate": 0.504},
        {"brier": 0.2494, "accuracy_or_hit_rate": 0.526, "monotonic_tiers": True, "zero_leakage_verified": True},
    )
    assert verdict["eligible"] is True and verdict["brier_delta"] < 0.0

    prod_reg = json.loads((REPO_ROOT / "data" / "eval" / "mlflow_experiment_registry_2026_11_23.json").read_text(encoding="utf-8"))
    assert prod_reg["run_count"] >= 5


def test_agui_sse_stream_paywall_sanitization() -> None:
    dirty = {"officialPlayCount": 3, "plays": [{"gameId": "2026_12_CHI_DET", "selection": "CHI -2.5", "line": -2.5}]}
    clean = sanitize_public_agui_state(dirty)
    assert "selection" not in json.dumps(clean)
    assert "line" not in clean["plays"][0]
    frames = build_five_stage_agui_stream("run_123", dirty)
    assert len(frames) == 21
    joined = "".join(frames)
    assert "RUN_STARTED" in joined and "RUN_FINISHED" in joined
    assert "REASONING_START" in joined and "TEXT_MESSAGE_CONTENT" in joined
    assert "CHI -2.5" not in joined


def test_soup_recipe_and_wave_n_free_one_api_quarantine() -> None:
    soup_p = REPO_ROOT / "data" / "mind_staging" / "soup_gse_mind_8b_layer_stream_recipe.yaml"
    soup_txt = soup_p.read_text(encoding="utf-8")
    assert "base: Qwen/Qwen2.5-7B-Instruct" in soup_txt
    assert "stream_layers: true" in soup_txt
    assert "brain/mind.jsonl" in soup_txt  # mentioned only in single-writer prohibition comment
    assert "backend: transformers" in soup_txt

    cat_p = REPO_ROOT / "data" / "engine" / "wave_n_7_repo_mlops_agui_catalog_2026_11_23.json"
    cat_raw = cat_p.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in cat_raw)
    assert not re.search(r"C:\\Users|C:/Users", cat_raw, re.I)
    cat = json.loads(cat_raw)
    assert cat["unique_repo_count"] == 7
    by_slug = {r["slug"]: r for r in cat["repositories"]}
    assert by_slug["RockChinQ/free-one-api"]["status"] == "QUARANTINED_POLICY_BLOCKED"
    assert by_slug["RockChinQ/free-one-api"]["production_allowed"] is False
