"""Invariant tests for Week 13 Sunday/SNF/MNF All-Hands 5-Stage pipeline artifacts."""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = REPO_ROOT / "data" / "engine"
PUBLISHED_DIR = REPO_ROOT / "data" / "published"
ENGINE_DOSSIER_PATH = ENGINE_DIR / "week13_sunday_snf_mnf_5stage_jev_2026_12_06.json"
SNIPER_CARD_PATH = ENGINE_DIR / "week13_sunday_calibrated_sniper_card_2026_12_06.json"
MERKLE_COMMIT_PATH = ENGINE_DIR / "week13_sunday_merkle_commitment_2026_12_06.json"
ACTIVE_CARD_PATH = PUBLISHED_DIR / "active_sniper_card.json"
MANIFEST_PATH = PUBLISHED_DIR / "active_member_delivery_manifest.json"
SEALED_SLATE_PATH = REPO_ROOT / "apps" / "web" / "lib" / "slate" / "current-sealed-slate.json"
WRITEUPS_TS_PATH = REPO_ROOT / "apps" / "web" / "lib" / "writeups" / "week13-sunday-writeups.ts"
DK_POOL_PATH = REPO_ROOT / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"


def _norm_player(raw: str) -> str:
    s = re.sub(r"\s*\([^)]*\)", " ", str(raw or "").lower())
    s = re.sub(r"\b([a-z])\.([a-z])\.?", r"\1\2", s).replace("-", " ").replace("_", " ")
    s = re.sub(r"['.,]", "", s)
    s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def test_engine_dossier_all_13_games_five_stage_invariants() -> None:
    """Every Week 13 game satisfies books-last, JEV, 10k Sinkhorn, and conservation invariants."""
    raw = ENGINE_DOSSIER_PATH.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in raw)
    doc = json.loads(raw)
    assert doc["week"] == 13
    assert doc["upcoming_games_count"] == 13
    games = doc["games"]
    assert len(games) == 13

    for g in games:
        s2 = g["stage2_situational"]
        assert s2["bookmaker_features_count"] == 0
        assert abs(float(s2["cognitive_router"]["clamped_log_odds_delta"])) <= 0.35

        s3a = g["stage3a_jev"]
        assert int(s3a["jev_snaps"]) >= 60

        s3b = g["stage3b_sinkhorn_10k"]
        assert int(s3b["n_worlds"]) == 10000
        assert s3b["jev_state_tensor_active"] is True

        s4 = g["stage4_conformal_and_conservation"]
        for side_key in ("away_conservation", "home_conservation"):
            audit = s4[side_key]
            pass_gap = abs(
                float(audit["team_pass_yds_mean"]) - float(audit["conserved_rec_yds_sum"])
            )
            rush_gap = abs(
                float(audit["team_rush_yds_mean"]) - float(audit["conserved_rush_yds_sum"])
            )
            assert pass_gap <= 0.5
            assert rush_gap <= 0.5

        s5 = g["stage5_dk_360"]
        assert int(s5["two_sided_markets_scanned"]) > 50


def test_sniper_card_merkle_and_anti_leakage_invariants() -> None:
    """Sniper card enforces <=1/game, Merkle parity, no Out/Tee Higgins, and no public leaks."""
    card_raw = SNIPER_CARD_PATH.read_text(encoding="utf-8")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    merkle = json.loads(MERKLE_COMMIT_PATH.read_text(encoding="utf-8"))
    active = json.loads(ACTIVE_CARD_PATH.read_text(encoding="utf-8"))
    slate_raw = SEALED_SLATE_PATH.read_text(encoding="utf-8")
    writeups_raw = WRITEUPS_TS_PATH.read_text(encoding="utf-8")

    for txt in (card_raw, slate_raw, writeups_raw):
        assert all(ord(c) < 128 for c in txt)

    card = json.loads(card_raw)
    plays = card["sniper_card"]
    assert 1 <= len(plays) <= 8
    assert len({p["gameId"] for p in plays}) == len(plays)

    assert manifest["expected_merkle_root"] == merkle["merkle_root"]
    assert manifest["committed_pick_ids"] == [p["pickId"] for p in plays]
    assert active["status"] == "ACTIVE"
    assert active["unlocked"] is True
    assert len(active["plays"]) == len(plays)

    assert "%" not in card_raw
    assert not re.search(r"tee\s+higgins", card_raw, re.IGNORECASE)

    dossier = json.loads(ENGINE_DOSSIER_PATH.read_text(encoding="utf-8"))
    out_players_all: set[str] = set()
    for g in dossier["games"]:
        for tm_outs in (g["stage1_context"].get("out_players_lower") or {}).values():
            out_players_all.update(_norm_player(n) for n in tm_outs)

    for p in plays:
        m_conf = re.fullmatch(r"(\d{2})/100", p["confidence"])
        assert m_conf is not None
        assert 50 <= int(m_conf.group(1)) <= 78
        sel_norm = _norm_player(p["selection"])
        assert not any(out_n and out_n in sel_norm for out_n in out_players_all)
        assert p["selection"] not in slate_raw
        assert p["selection"] not in writeups_raw

    slate = json.loads(slate_raw)
    assert slate["week"] == 13
    assert slate["counts"]["publish"] == 0
    for item in slate["main"] + slate["passes"] + (slate.get("watch") or {}).get("one_q", []):
        assert item["publishAllowed"] is False


def test_dk_pool_strictly_zeroes_out_players() -> None:
    """Out/IR/Doubtful rows in active-dk-nfl-pool.json have 0.0 projections and pure ASCII."""
    raw = DK_POOL_PATH.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in raw)
    pool = json.loads(raw)
    assert len(pool["players"]) >= 700
    for pl in pool["players"]:
        if str(pl.get("status") or "").upper() in {"O", "IR", "D"}:
            assert float(pl.get("proj") or 0.0) == 0.0
