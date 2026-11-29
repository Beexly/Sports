"""Tests for WIRING-ORDER Item 4: previously dead loaders in signals.py are now
wired into production reasoning/layers paths and produce real signals from repo data.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTELLIGENCE = ROOT / "intelligence"
for p in (str(INTELLIGENCE), str(INTELLIGENCE / "qb-behavior" / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from reasoning.signals import (
    signals_from_action_network,
    signals_from_cognitive_digest,
    signals_from_firecrawl_injuries,
    signals_from_injuries,
    signals_from_nemotron_vision,
    signals_from_ngs_2026,
)
from reasoning_engine.run_game import reason_game
from intelligence.reasoning.layers.layer_registry import build_context_packet


def test_all_six_loaders_fire_on_real_repo_artifacts():
    ngs = signals_from_ngs_2026(
        ROOT / "docs/data-sources/research/2026-10-13/ngs/ngs_statboard_2026-10-13.json",
        {"PHI": "PHI win", "SEA": "SEA win", "BUF": "BUF win", "LAR": "LAR win", "KC": "KC win"},
    )
    assert len(ngs) > 0

    fc = signals_from_firecrawl_injuries(
        ROOT / "docs/data-sources/research/2026-10-13/firecrawl/alexandria_nfl_injuries_2026-10-14T01-47-09Z.json",
        {"DEN": "DEN win", "SEA": "SEA win", "KC": "KC win", "BAL": "BAL win"},
    )
    assert len(fc) > 0

    inj = signals_from_injuries(
        ROOT / "docs/data-sources/research/2026-10-13/injuries/espn_nfl_injuries_week6.json",
        {"CAR": "CAR opp", "GB": "GB opp", "BUF": "BUF opp", "BAL": "BAL opp"},
    )
    assert len(inj) > 0

    cog = signals_from_cognitive_digest(
        ROOT / "docs/data-sources/research/2026-10-18/cognitive/cognitive_signals.json",
        {"KC": "KC win", "BUF": "BUF win", "BAL": "BAL win", "PHI": "PHI win", "SF": "SF win", "CLE": "CLE win"},
    )
    assert len(cog) > 0

    an = signals_from_action_network(
        ROOT / "artifacts/gapbreak/actionnetwork.com/api_actionnetwork_com_web_v2_scoreboard_nfl_book_ds_15_periods_event.json",
        {"GB": "GB", "CAR": "CAR", "NYJ": "NYJ", "LV": "LV", "DAL": "DAL", "ARI": "ARI", "TB": "TB", "ATL": "ATL"},
    )
    assert len(an) > 0

    vis = signals_from_nemotron_vision(
        ROOT / "intelligence/vision/data",
        {"KC": "KC win", "BUF": "BUF win", "BAL": "BAL win", "PHI": "PHI win", "LAR": "LAR win", "DET": "DET win"},
    )
    assert len(vis) > 0
    assert all(s.metric == "vision_wr_separation_soe" and s.likelihood_ratio != 1.0 for s in vis)


def test_production_run_game_and_l22_consume_dead_loaders():
    doc = reason_game(home="BAL", away="KC", week=7, season=2026)
    rb = doc["ranked_board"]
    metrics = set(rb["ingested_loader_metrics"])
    assert any(m.startswith("ngs_") for m in metrics)
    assert "vision_wr_separation_soe" in metrics or len(metrics) >= 3
    assert "post_market_book_signals" in doc

    pkt = build_context_packet(
        {
            "game_id": "2026_09_JAX_BAL",
            "home_team": "BAL",
            "away_team": "JAX",
            "kickoff_utc": "2026-11-06T01:15:00Z",
            "as_of": "2026-11-05T18:00:00Z",
        },
        write_to_disk=False,
    )
    l22 = pkt["layers"]["L22_receiving_separation_and_yac"]["signals"]
    assert "ngs_2026_signals_count" in l22
    assert "vision_calibrated_soe_signals_count" in l22
    assert "action_network_book_signals_count" in pkt["layers"]["L26_market_price_check_last"]["signals"]
