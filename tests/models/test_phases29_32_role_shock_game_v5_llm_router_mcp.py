"""
Regression & Integration Test Suite for Phases 29-32:
  - Phase 29: BK-32 West-Harrison Role-Transition Estimator & BK-33 Split-Conformal / Catalyst Weights
  - Phase 30: BK-34 10-Catalyst Zero-Book-Copying Game Confluence v5 Sniper
  - Phase 31: OfficialFreeLLMChannelRouter (sanctioned allowlist, 429 circuit-breaker failover, telemetry)
  - Phase 32: GSEIntelligenceMCPServer (full JSON-RPC 2.0 protocol + live LanceDB corpus + stdio subprocess)
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from intelligence.kernels.role_transition_and_conformal_kernels_v7 import (
    bk32_causal_role_transition_override,
    bk33_fit_conformal_and_catalyst_weights,
    bk33_score_conformal_margin,
    bk34_score_10_game_catalysts,
    bk35_com_poisson_over_prob,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.ops.official_llm_channel_router import (
    OfficialFreeLLMChannelRouter,
    OfficialLLMChannel,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk32_role_transition_promotion_and_variance_inflation() -> None:
    # Emerging RB1 starter promotion: L8 snaps=35%, L3 snaps=74%, depth_rank=1, vacated carries=24%
    promo = bk32_causal_role_transition_override(
        market="rush_yds",
        mu_base=44.0,
        mu_l3=78.0,
        mu_l8=36.0,
        emp_std=18.0,
        snap_pct_l3=0.74,
        snap_pct_l8=0.35,
        snap_pct_szn=0.40,
        depth_rank_curr=1.0,
        vacated_car_share=0.24,
    )
    assert promo["regime"] == "EMERGING_STARTER_PROMOTION"
    assert promo["is_role_transition"] is True
    assert promo["mu_adj"] > 44.0
    assert promo["sigma_adj"] > 18.0  # West-Harrison discount-factor variance inflation
    assert promo["var_inflation"] > 1.15

    # Stable role leaves mu_base unchanged
    stable = bk32_causal_role_transition_override(
        market="rec_yds",
        mu_base=62.5,
        mu_l3=64.0,
        mu_l8=61.0,
        emp_std=22.0,
        snap_pct_l3=0.84,
        snap_pct_l8=0.82,
        snap_pct_szn=0.83,
        depth_rank_curr=1.0,
    )
    assert stable["regime"] == "STABLE_ROLE"
    assert stable["is_role_transition"] is False
    assert abs(stable["mu_adj"] - 62.5) < 1e-6


def test_bk33_conformal_and_catalyst_lift_weighting() -> None:
    rng = np.random.default_rng(7)
    n = 300
    mu = rng.uniform(35.0, 85.0, size=n)
    q20 = mu - 12.0
    q80 = mu + 12.0
    y = mu + rng.normal(0.0, 14.0, size=n)

    # Construct synthetic catalyst tags where C1 hits 78% and C8 hits 46%
    tags = []
    hits = np.zeros(n)
    for i in range(n):
        if i % 2 == 0:
            tags.append(["C1_UNANIMOUS_MULTI_ARCH", "C3_SNAP_ROLE_DOMINANCE"])
            hits[i] = 1.0 if (i % 10 != 0) else 0.0
        else:
            tags.append(["C8_PRO_PASS_SCRIPT_ENVIRONMENT"])
            hits[i] = 1.0 if (i % 3 == 0) else 0.0

    cal = bk33_fit_conformal_and_catalyst_weights(
        y_true=y, mu_pred=mu, q20_pred=q20, q80_pred=q80, min_scale=4.0,
        catalyst_names_per_row=tags, hits=hits, alpha=0.20, eb_prior_n=25.0,
    )
    assert cal["conformal_q_hat"] > 0.8
    assert cal["catalyst_weights"]["C1"] > cal["catalyst_weights"]["C8"]

    scored = bk33_score_conformal_margin(
        mu=72.0, line=54.5, q20=60.0, q80=84.0, min_scale=4.0,
        conformal_q_hat=cal["conformal_q_hat"],
        catalyst_tags=["C1_UNANIMOUS_MULTI_ARCH", "C3_SNAP_ROLE_DOMINANCE"],
        catalyst_weights=cal["catalyst_weights"],
    )
    assert scored["conformal_z"] > 0.5
    assert scored["weighted_catalyst_score"] > 2.0


def test_bk34_10_game_catalysts_ats_and_totals() -> None:
    row_ats = {
        "diff_off_ed_pass": 0.14,
        "diff_off_ed_rush": 0.06,
        "diff_def_ed_pass": 0.08,
        "diff_def_ed_rush": 0.04,
        "diff_luck_rebound_pts": 1.35,
        "trench_h_pass_adv": 0.03,
        "diff_ftn_twp": 0.015,
        "diff_wheatcroft_cod": -4.2,
        "diff_bt_rating": 0.80,
        "diff_go4": 0.12,
        "rest_diff": 3.0,
        "away_dome_cold_shock": 1.0,
        "qb_chg_diff": 0.0,
        "ref_ats_bias": 0.80,
    }
    res = bk34_score_10_game_catalysts("ats", True, row_ats, [0.61, 0.59, 0.60, 0.62])
    assert res["unanimous"] is True
    assert res["catalyst_count"] == 10
    assert res["certainty_bits"] > 0.02

    row_tot_under = {
        "sum_ed_pass_epa": -0.18,
        "sum_explosive": 0.48,
        "sum_rz_reg_pts": -1.1,
        "sum_plays_pace": 118.0,
        "sum_proe": -0.06,
        "wind_mph": 18.0,
        "temp_f": 31.0,
        "is_dome": 0.0,
        "short_week": 1.0,
        "div_game": 1.0,
        "away_dome_cold_shock": 1.0,
        "sum_ftn_pa_mot": 1.05,
        "any_qb_chg": 1.0,
        "ref_tot_bias": -1.0,
    }
    res_u = bk34_score_10_game_catalysts("total", False, row_tot_under, [0.39, 0.41, 0.40, 0.38])
    assert res_u["unanimous"] is True
    assert res_u["catalyst_count"] == 10


def test_official_llm_channel_router_sanctioned_allowlist_and_failover(tmp_path: Path) -> None:
    # 1. Must strictly block unsanctioned/reverse-engineered proxy hosts!
    bad_ch = OfficialLLMChannel(
        channel_id="rogue-proxy",
        provider="unofficial",
        base_url="https://sketchy-reverse-proxy.example.com/v1",
        model="gpt-fake",
    )
    with pytest.raises(ValueError, match="SANCTIONED_OFFICIAL_HOSTS"):
        OfficialFreeLLMChannelRouter(channels=[bad_ch], telemetry_path=None)

    # 2. Automatic 429 circuit-breaker failover across official channels
    ch1 = OfficialLLMChannel(
        channel_id="gemini-free",
        provider="google_gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        model="gemini-2.5-flash",
        weight=2.0,
        api_key_env="",
    )
    ch2 = OfficialLLMChannel(
        channel_id="ollama-local",
        provider="ollama_local",
        base_url="http://127.0.0.1:11434/v1",
        model="qwen2.5:7b-instruct",
        weight=1.0,
        api_key_env="",
    )
    calls = []

    def fake_transport(ch: OfficialLLMChannel, messages, temp):
        calls.append(ch.channel_id)
        if ch.channel_id == "gemini-free":
            raise RuntimeError("HTTP_429_RATE_LIMIT")
        return {"content": "SANCTIONED_OK", "model": ch.model, "usage": {"total_tokens": 12}}

    telem = tmp_path / "router_telem.jsonl"
    router = OfficialFreeLLMChannelRouter(channels=[ch1, ch2], transport=fake_transport, telemetry_path=telem)
    out = router.chat_completion([{"role": "user", "content": "ping"}], require_creds=False)
    assert out["ok"] is True
    assert out["channel_id"] == "ollama-local"
    assert out["failovers"] == 1
    assert calls == ["gemini-free", "ollama-local"]
    assert ch1.circuit_state() == "OPEN"
    assert telem.exists() and len(telem.read_text(encoding="utf-8").strip().splitlines()) == 2


def test_gse_intelligence_mcp_server_protocol_and_stdio_roundtrip() -> None:
    srv = GSEIntelligenceMCPServer()

    # Initialize handshake
    r_init = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert r_init is not None
    assert r_init["result"]["serverInfo"]["name"] == "gse-prediction-intelligence-mcp"

    # List tools, resources, prompts
    r_tools = srv.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tool_names = {t["name"] for t in r_tools["result"]["tools"]}
    assert {"query_book_corpus", "evaluate_bk32_role_transition", "evaluate_bk34_game_catalysts", "critique_with_mem0_memory"} <= tool_names

    r_res = srv.handle_request({"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "gse://engine/status"}})
    status = json.loads(r_res["result"]["contents"][0]["text"])
    assert status["verified_kernels_count"] >= 31
    assert status["mem0_lessons_count"] >= 8

    # Live LanceDB BM25 book/paper search tool via MCP
    r_search = srv.handle_request({
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {"name": "query_book_corpus", "arguments": {"query": "Kelly criterion calibration sports betting", "top_k": 3}},
    })
    search_payload = json.loads(r_search["result"]["content"][0]["text"])
    if status["lancedb_present"]:
        assert search_payload["ok"] is True
        assert search_payload["count"] >= 1

    # Real stdio subprocess roundtrip
    payload_in = (
        json.dumps({"jsonrpc": "2.0", "id": 10, "method": "ping"}) + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 11, "method": "prompts/get", "params": {"name": "pregame_zero_book_sniper_audit", "arguments": {"matchup": "GB @ DET", "week": "12"}}}) + "\n"
    )
    proc = subprocess.run(
        [sys.executable, "-m", "intelligence.mcp.gse_intelligence_mcp_server"],
        input=payload_in,
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr
    lines = [json.loads(ln) for ln in proc.stdout.strip().splitlines() if ln.strip()]
    assert len(lines) == 2
    assert lines[0]["id"] == 10 and lines[0]["result"] == {}
    assert "GB @ DET" in lines[1]["result"]["messages"][0]["content"]["text"]


def test_bk35_com_poisson_under_and_over_dispersion() -> None:
    # Underdispersed pass_tds (Fano=0.80 < 1.0) -> tighter tails than Poisson!
    u = bk35_com_poisson_over_prob(mu=1.6, line=1.5, fano_ratio=0.80)
    p = bk35_com_poisson_over_prob(mu=1.6, line=1.5, fano_ratio=1.00)
    o = bk35_com_poisson_over_prob(mu=1.6, line=1.5, fano_ratio=1.80)
    assert abs(u["realized_mean"] - 1.6) < 0.01
    assert abs(p["realized_mean"] - 1.6) < 0.01
    assert abs(o["realized_mean"] - 1.6) < 0.01
    assert u["realized_fano"] < 0.95 < p["realized_fano"] < o["realized_fano"]
    # Exact Poisson P(X >= 2 | mu=1.6) = 1 - exp(-1.6)*(1+1.6) = 0.475069
    assert abs(p["p_over"] - 0.475069) < 0.002
    # Underdispersed around mu=1.6 places MORE mass near 1-2 and LESS extreme tail at >=3.5
    u_tail = bk35_com_poisson_over_prob(mu=1.6, line=3.5, fano_ratio=0.80)
    o_tail = bk35_com_poisson_over_prob(mu=1.6, line=3.5, fano_ratio=1.80)
    assert u_tail["p_over"] < o_tail["p_over"]

