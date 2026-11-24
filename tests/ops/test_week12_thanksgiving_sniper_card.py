from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from scripts.ops.build_week12_thanksgiving_sniper_card import (
    FALLBACK_W12_GAMES,
    build_week12_thanksgiving_sniper_card,
)


def test_week12_thanksgiving_card_offline_is_paywall_safe_and_accurate(tmp_path: Path, monkeypatch):
    card_out = tmp_path / "w12_card.json"
    pack_out = tmp_path / "w12_pack.json"
    merkle_out = tmp_path / "w12_merkle.json"
    active_out = tmp_path / "active_sniper_card.json"
    csv_out = tmp_path / "w12.csv"

    # Seed active_sniper_card with one expired play and one future play to verify merge discipline
    active_out.write_text(
        json.dumps(
            {
                "schema": "gse.sniper_card.v1",
                "plays": [
                    {
                        "id": "expired_mnf",
                        "gameId": "2026_11_CIN_WAS",
                        "market": "RUSH_YDS",
                        "isPublished": True,
                        "result": "PENDING",
                        "commenceTime": "2026-11-24T01:15:00Z",
                        "fiveStageReceipt": {"schemaVersion": "2026-11-13-v1", "gatePassed": True},
                    },
                    {
                        "id": "future_existing",
                        "gameId": "2026_12_FUTURE",
                        "market": "SPREAD",
                        "isPublished": True,
                        "result": "PENDING",
                        "commenceTime": "2026-11-28T18:00:00Z",
                        "fiveStageReceipt": {"schemaVersion": "2026-11-13-v1", "gatePassed": True},
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    # Mock live ESPN, weather, and JEV cleanly so deterministic test exercises full flow without network
    monkeypatch.setattr(
        "scripts.ops.build_week12_thanksgiving_sniper_card.fetch_live_w12_thanksgiving_slate",
        lambda: [json.loads(json.dumps(g)) for g in FALLBACK_W12_GAMES],
    )
    monkeypatch.setattr(
        "scripts.ops.build_week12_thanksgiving_sniper_card.fetch_outdoor_weather_for_team",
        lambda home_team, commence_time_utc: (37.5, 15.5),
    )
    monkeypatch.setattr(
        "scripts.ops.build_week12_thanksgiving_sniper_card._run_jev_thanksgiving_synthesis",
        lambda state, fetch_live=False: {
            "status": "mocked_jev",
            "home_cover_situational_tilt": {"choice": "home", "probabilities": {"away": 0.08, "neutral": 0.13, "home": 0.79}},
            "scoring_tempo_tilt": {"choice": "lower", "probabilities": {"lower": 0.90, "neutral": 0.08, "higher": 0.02}},
            "short_week_upset_risk": {"noul": 0.65},
        },
    )

    doc = build_week12_thanksgiving_sniper_card(
        card_out_path=card_out,
        pack_out_path=pack_out,
        merkle_out_path=merkle_out,
        active_card_path=active_out,
        downloads_csv_path=csv_out,
        fetch_live=True,
        now_utc=datetime(2026, 11, 24, 1, 20, 0, tzinfo=timezone.utc),
    )

    assert doc["schema"] == "gse_week12_thanksgiving_calibrated_card_v1"
    assert len(doc["games"]) == 5

    envs = {g["matchup"]: g["environment"] for g in doc["games"]}
    assert envs["CHI@DET"] == "indoor_dome"
    assert envs["PHI@DAL"] == "indoor_dome"
    assert envs["GB@LA"] == "indoor_dome"
    assert envs["KC@BUF"] == "outdoor"
    assert envs["DEN@PIT"] == "outdoor"

    sniper = doc["sniper_card"]
    assert 1 <= len(sniper) <= 5
    # Max 1 play per game
    assert len({p["gameId"] for p in sniper}) == len(sniper)

    # Active card drops expired MNF play, keeps valid future plays, and NEVER exposes pick selections
    active = json.loads(active_out.read_text(encoding="utf-8"))
    assert active["unlocked"] is True
    ids = {p["id"] for p in active["plays"]}
    assert "expired_mnf" not in ids
    assert "future_existing" in ids
    for p in active["plays"]:
        assert "selection" not in p
        assert p["fiveStageReceipt"]["schemaVersion"] == "2026-11-13-v1"
        assert p["fiveStageReceipt"]["gatePassed"] is True
