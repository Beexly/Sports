from __future__ import annotations

import json
from pathlib import Path

from scripts.ops.gse_ev_pickem_scanner import (
    _attach_nba_situational_context,
    load_nba_situational_context,
)


def test_load_nba_situational_context_rejects_stale_dossiers_and_sample_packets(
    tmp_path: Path,
) -> None:
    nba_dir = tmp_path / "data" / "nba"
    engine_dir = tmp_path / "data" / "engine" / "nba"
    nba_dir.mkdir(parents=True)
    engine_dir.mkdir(parents=True)

    # Sample packet must NEVER bleed into production situational context.
    (nba_dir / "nba_26_layer_sample_packet.json").write_text(
        json.dumps(
            {
                "home_team": "DEN",
                "away_team": "LAL",
                "layers": {
                    "L01_nba_schedule_and_tipoff": {"signals": {"away_is_b2b": True}},
                    "L06_nba_altitude_travel_and_dcap": {"signals": {"is_high_altitude_venue": True}},
                    "L24_nba_bench_stints_and_garbage_upside": {"signals": {"blowout_mop_up_prob": 0.4}},
                },
            }
        ),
        encoding="utf-8",
    )

    # Stale 2026-12-02 dossier must NEVER attach onto 2026-12-07 edges.
    (engine_dir / "nba_workflow_dossier_2026-12-02_tor_sas.json").write_text(
        json.dumps(
            {
                "slate_date": "2026-12-02",
                "home_team": "SAS",
                "away_team": "TOR",
                "matchup": "TOR@SAS",
                "stage0_roster_gate": {"stage0_receipt_sha256": "deadbeef"},
                "stage1_26_layer_context": {"l01_schedule": {"away_is_b2b": True}},
                "stage2_simulation": {"expected_margin": 9.89},
            }
        ),
        encoding="utf-8",
    )

    # Fresh 2026-12-07 dossier must attach cleanly.
    (engine_dir / "nba_workflow_dossier_2026-12-07_cha_tor.json").write_text(
        json.dumps(
            {
                "slate_date": "2026-12-07",
                "home_team": "TOR",
                "away_team": "CHA",
                "matchup": "CHA@TOR",
                "stage0_roster_gate": {"stage0_receipt_sha256": "freshsha256"},
                "stage1_26_layer_context": {"l01_schedule": {"home_is_b2b": True}},
                "stage2_simulation": {"expected_margin": 4.2},
            }
        ),
        encoding="utf-8",
    )

    # Stale stage0_truth_latest.json from Dec 2 must not mark Dec 7 edges stage0_verified.
    (nba_dir / "stage0_truth_latest.json").write_text(
        json.dumps({"slate_date": "2026-12-02", "scratched_players": ["collin murrayboyles"]}),
        encoding="utf-8",
    )

    ctx = load_nba_situational_context(repo_root=tmp_path, current_slate_date="2026-12-07")
    assert "DEN" not in ctx
    assert "LAL" not in ctx
    assert "SAS" not in ctx
    assert ctx["TOR"]["matchup"] == "CHA@TOR"
    assert ctx["TOR"]["b2b"] is True

    edges = [
        {"sport": "NBA", "team": "TOR", "player_name": "Collin Murray-Boyles"},
        {"sport": "NBA", "team": "GSW", "player_name": "Stephen Curry"},
    ]
    _attach_nba_situational_context(edges, repo_root=tmp_path, current_slate_date="2026-12-07")

    assert edges[0]["nba_situational"]["matchup"] == "CHA@TOR"
    assert edges[0]["stage0_verified"] is True
    assert "stage0_verified" not in (edges[1].get("situational_tags") or [])
    assert edges[1].get("stage0_verified") is None
