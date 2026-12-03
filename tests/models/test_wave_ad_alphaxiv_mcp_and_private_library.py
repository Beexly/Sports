"""Wave AD tests: alphaXiv Streamable HTTP MCP v1 client (25-tool registry, SSE parser,
fail-closed read-only guard, secret redaction), RFCDE Ghost EPV, SuperMimic differentiable
SHAC survival gradients, Szekely Combine matriculation hurdle, Hanin IZOF arousal,
live prop engine wiring, zero secret leakage, EQ-WAD-001..006 matrix hash & LanceDB recall.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.ingest.alphaxiv_mcp_client import (
    ALPHAXIV_25_TOOLS,
    MUTATING_OR_DESTRUCTIVE_TOOLS,
    READ_ONLY_TOOLS,
    AlphaXivMCPClient,
    extract_mcp_text_and_json,
    parse_alphaxiv_sse_payload,
)
from intelligence.models.prop_quantile_matchup_engine import (
    compute_supermimic_differentiable_survival_shac as wired_shac_fn,
    fit_predict_rfcde_ghost_defender_epv as wired_rfcde_fn,
)
from intelligence.models.wave_ad_alphaxiv_ghosts_supermimic_combine_and_izof_kernels import (
    compute_2d_ghost_defender_spatial_epv_delta,
    compute_izof_yerkes_dodson_arousal_modifier,
    compute_supermimic_differentiable_survival_shac,
    fit_evaluate_szekely_combine_matriculation_hurdle,
    fit_predict_rfcde_ghost_defender_epv,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_alphaxiv_mcp_client_contract_sse_and_fail_closed_guard() -> None:
    assert len(ALPHAXIV_25_TOOLS) == 25
    assert len(READ_ONLY_TOOLS) == 15
    assert len(MUTATING_OR_DESTRUCTIVE_TOOLS) == 10
    assert READ_ONLY_TOOLS.isdisjoint(MUTATING_OR_DESTRUCTIVE_TOOLS)

    dummy_key = "dummy_redacted_test_token"
    client = AlphaXivMCPClient(api_key=dummy_key, allow_writes=False)
    rep = repr(client)
    assert dummy_key not in rep
    assert "has_api_key=True" in rep

    # Fail-closed guard must block all 10 mutating/destructive tools when allow_writes=False
    for mut_tool in sorted(MUTATING_OR_DESTRUCTIVE_TOOLS):
        blocked = False
        try:
            client.call_tool(mut_tool, {})
        except PermissionError:
            blocked = True
        assert blocked is True, f"Mutating tool {mut_tool} was not blocked"

    # Unknown tools rejected cleanly
    unknown_blocked = False
    try:
        client.call_tool("nonexistent_mcp_tool", {})
    except ValueError:
        unknown_blocked = True
    assert unknown_blocked is True

    # SSE Streamable HTTP parser handles multi-line SSE frames & extracts inner JSON
    sse_raw = (
        "event: message\n"
        'data: {"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"{\\"papers\\":[{\\"universal_paper_id\\":\\"2611.00001\\"}]}"}]}}\n\n'
    )
    parsed_rpc = parse_alphaxiv_sse_payload(sse_raw)
    inner = extract_mcp_text_and_json(parsed_rpc)
    assert inner["papers"][0]["universal_paper_id"] == "2611.00001"


def test_wave_ad_rfcde_supermimic_hurdle_and_izof_kernels() -> None:
    rng = np.random.default_rng(20261124)

    # 1. NFL Ghosts RFCDE & 2D spatial EPV delta + live wiring
    X_tr = rng.normal(0.0, 1.0, size=(120, 3))
    y_tr = 4.5 + 1.8 * X_tr[:, 0] + rng.normal(0.0, 1.5, size=120)
    X_te = np.array([[1.2, 0.0, 0.0], [-1.2, 0.0, 0.0]], dtype=np.float64)
    rfc = wired_rfcde_fn(X_tr, y_tr, X_te, bw_yds=1.5, n_trees=40, y_te=np.array([6.5, 2.5]))
    assert rfc["cond_mean"][0] > rfc["cond_mean"][1]
    assert np.all(rfc["q10"] <= rfc["q50"]) and np.all(rfc["q50"] <= rfc["q90"])
    assert math.isfinite(rfc["mean_crps"])
    assert wired_rfcde_fn is fit_predict_rfcde_ghost_defender_epv

    sp_delta = compute_2d_ghost_defender_spatial_epv_delta(
        [10.0, 20.0], [[10.0, 20.0], [15.0, 25.0], [18.0, 22.0]], [0.10, 0.45, 0.40], observed_epv=0.10
    )
    assert sp_delta["delta_epv_vs_ghost"] < 0.0

    # 2. SuperMimic differentiable survival SHAC analytic vs central finite-difference gradient check
    rewards = np.array([1.2, 1.5, 1.1, 0.8], dtype=np.float64)
    d_probs = np.array([0.10, 0.20, 0.15, 0.12], dtype=np.float64)
    shac = wired_shac_fn(rewards, d_probs, terminal_critic_val=2.5, gamma=0.95)
    assert wired_shac_fn is compute_supermimic_differentiable_survival_shac
    eps = 1e-6
    for k in range(len(d_probs)):
        d_plus = d_probs.copy()
        d_minus = d_probs.copy()
        d_plus[k] += eps
        d_minus[k] -= eps
        j_plus = compute_supermimic_differentiable_survival_shac(rewards, d_plus, 2.5, gamma=0.95)["expected_return_j"]
        j_minus = compute_supermimic_differentiable_survival_shac(rewards, d_minus, 2.5, gamma=0.95)["expected_return_j"]
        fd = (j_plus - j_minus) / (2.0 * eps)
        assert abs(shac["grad_term_probs"][k] - fd) < 1e-6

    # 3. Szekely Two-Stage Matriculation Hurdle
    Xh = rng.normal(0.0, 1.0, size=(200, 4))
    p_m = 1.0 / (1.0 + np.exp(-2.0 * Xh[:, 0]))
    mat_flag = (rng.random(200) < p_m).astype(float)
    snaps = mat_flag * np.maximum(5.0, 400.0 + 120.0 * Xh[:, 1] + rng.normal(0.0, 200.0, size=200))
    hurdle = fit_evaluate_szekely_combine_matriculation_hurdle(Xh[:130], snaps[:130], Xh[130:], snaps[130:])
    assert hurdle["stage1_matriculation_roc_auc"] > 0.70

    # 4. Hanin IZOF & Yerkes-Dodson inverted-U arousal curve
    iz_opt = compute_izof_yerkes_dodson_arousal_modifier(0.55)
    iz_hi = compute_izof_yerkes_dodson_arousal_modifier(0.95)
    iz_lo = compute_izof_yerkes_dodson_arousal_modifier(0.10)
    assert iz_opt["regime"] == "IN_IZOF_FLOW" and iz_opt["epa_play_modifier"] > iz_hi["epa_play_modifier"]
    assert iz_opt["epa_play_modifier"] > iz_lo["epa_play_modifier"]


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_ad_artifacts_security_matrix_and_lancedb() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_ad_alphaxiv_mcp_and_private_library_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_ad_alphaxiv_mcp_and_private_library_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_ad_alphaxiv_mcp_and_private_library.jsonl"
    doc_p = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24" / "wave_ad_alphaxiv_mcp_and_private_library_synthesis_2026_11_24.md"
    cli_p = REPO_ROOT / "intelligence" / "ingest" / "alphaxiv_mcp_client.py"

    token_prefix = "axv" + "2_"
    for p in (cat_p, ev_p, sh_p, doc_p, cli_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"
        assert token_prefix not in txt, f"Secret token substring detected in {p}"

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["mcp_tool_count"] == 25
    assert cat["live_private_library_paper_count"] == 6

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] > 20350
    assert ev["benchmark_2_nfl_ghosts_rfcde_ngs"]["n_oos_wr_te_weeks"] >= 200
    assert math.isfinite(ev["benchmark_2_nfl_ghosts_rfcde_ngs"]["rfcde_mean_crps"])
    assert ev["benchmark_3_supermimic_and_izof_proofs"]["max_analytic_vs_fd_grad_error"] < 1e-6

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WAD-{i:03d}" for i in range(1, 7)}.issubset(eq_ids)

    hits = query_mind_hybrid("NFL Ghosts RFCDE SuperMimic alphaXiv MCP Private Papers", top_k=3)
    assert len(hits) == 3


def test_alphaxiv_mcp_client_airgapped_env_override_resolution(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("ALPHAXIV_API_KEY", raising=False)
    airgap_env = tmp_path / "alphaxiv.env"
    airgap_env.write_text("# comment\nALPHAXIV_API_KEY=dummy_airgap_token_for_unit_test\n", encoding="utf-8")
    airgap_env.chmod(0o600)
    dotenv_dir = tmp_path / "repo"
    dotenv_dir.mkdir(parents=True, exist_ok=True)
    dotenv_file = dotenv_dir / ".env.local"
    dotenv_file.write_text("ALPHAXIV_API_KEY=dummy_dotenv_fallback\n", encoding="utf-8")
    dotenv_file.chmod(0o600)

    client = AlphaXivMCPClient(repo_root=dotenv_dir, env_file_override=airgap_env)
    assert client._api_key == "dummy_airgap_token_for_unit_test"
    assert "dummy_airgap_token_for_unit_test" not in repr(client)
    assert "has_api_key=True" in repr(client)

    placeholder_env = tmp_path / "placeholder.env"
    placeholder_env.write_text("ALPHAXIV_API_KEY=<ROTATE_ME>\n", encoding="utf-8")
    placeholder_env.chmod(0o600)
    fallback_client = AlphaXivMCPClient(repo_root=dotenv_dir, env_file_override=placeholder_env)
    assert fallback_client._api_key == "dummy_dotenv_fallback"
