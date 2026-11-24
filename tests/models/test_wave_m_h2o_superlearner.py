"""Wave M unit tests: H2O-3 SuperLearner simplex metalearner, MOJO spec, 8-repo catalog & 10-season OOS eval."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import numpy as np

from intelligence.models.h2o_superlearner_stacked_ensemble import (
    build_h2o_mojo_scoring_spec,
    fit_nonnegative_superlearner_weights,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_nonnegative_superlearner_weights_prefers_sharpest_learner() -> None:
    rng = np.random.default_rng(7)
    y = (rng.random(400) > 0.48).astype(float)
    p_sharp = np.where(y == 1.0, 0.72, 0.28)
    p_noisy = rng.uniform(0.35, 0.65, size=400)
    p_bad = np.where(y == 1.0, 0.42, 0.58)
    oof = np.column_stack([p_bad, p_sharp, p_noisy, np.full(400, 0.5)])

    w = fit_nonnegative_superlearner_weights(oof, y)
    assert w.shape == (4,)
    assert np.all(w >= -1e-9)
    assert abs(float(np.sum(w)) - 1.0) < 1e-6
    assert int(np.argmax(w)) == 1

    mojo = build_h2o_mojo_scoring_spec(w, ["f1", "f2"])
    assert mojo["feature_count"] == 2
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mojo.items() if k != "spec_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mojo["spec_sha256"] == chk


def test_wave_m_h2o_catalog_matrix_and_eval_artifacts() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_m_8_repo_h2o_catalog_2026_11_23.json"
    eval_p = REPO_ROOT / "data" / "eval" / "wave_m_h2o_superlearner_10season_oos_2026_11_23.json"
    mat_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"

    for p in (cat_p, eval_p):
        raw = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in raw)
        assert not re.search(r"C:\\Users|C:/Users", raw, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["unique_repo_count"] == 8
    by_slug = {r["slug"]: r for r in cat["repositories"]}
    assert by_slug["h2oai/h2o-danube3"]["status"] == "VERIFIED_GITHUB_HTTP_404"
    assert by_slug["h2oai/h2o-wizard-lm"]["status"] == "VERIFIED_GITHUB_HTTP_404"
    assert by_slug["h2oai/h2o-3"]["status"] == "WIRED_EXECUTABLE"

    mat = json.loads(mat_p.read_text(encoding="utf-8"))
    ids = {e["id"] for e in mat.get("equations") or []}
    assert "EQ-WM-H2O-STACK-001" in ids and "EQ-WM-LOFO-PRUNE-002" in ids
    expected_sha = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == expected_sha

    ev = json.loads(eval_p.read_text(encoding="utf-8"))
    sp = ev["spread_ats_superlearner"]
    tot = ev["totals_ou_superlearner"]
    assert sp["overall"]["n"] >= 2000 and 0.20 < sp["overall"]["brier"] < 0.27
    assert tot["overall"]["n"] >= 2000 and 0.20 < tot["overall"]["brier"] < 0.27
    assert abs(sum(sp["metalearner_weights"].values()) - 1.0) < 1e-3
