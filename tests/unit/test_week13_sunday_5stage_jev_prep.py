import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_JSON = REPO_ROOT / "data" / "engine" / "week13_sunday_snf_mnf_5stage_jev_2026_12_04.json"
DOSSIER_MD = REPO_ROOT / "docs" / "predictions" / "research" / "2026-12-04" / "week13-sunday-snf-mnf-5stage-jev-prep-2026-12-04.md"
INJURIES_JSON = REPO_ROOT / "apps" / "web" / "lib" / "slate" / "week13-public-injuries-snapshot.json"
WRITEUPS_TS = REPO_ROOT / "apps" / "web" / "lib" / "writeups" / "week13-sunday-writeups.ts"


def _assert_ascii_lf(path: Path) -> str:
    raw = path.read_bytes()
    assert b"\r\n" not in raw, f"CRLF detected in {path}"
    text = raw.decode("ascii")
    return text


def test_week13_sunday_5stage_jev_artifacts_complete_and_clean():
    for path in (ENGINE_JSON, DOSSIER_MD, INJURIES_JSON, WRITEUPS_TS):
        assert path.is_file(), f"Missing artifact: {path}"
        _assert_ascii_lf(path)

    payload = json.loads(ENGINE_JSON.read_text(encoding="ascii"))
    assert payload["schema"] == "gse_week13_sunday_snf_mnf_5stage_dossier_v1"
    assert payload["week"] == 13
    assert payload["upcoming_games_count"] == 13
    assert payload["tnf_settlement"]["scoreLine"] == "KC 17 @ LAR 10"
    assert payload["ledger_seal"]["content_hash"]

    games = payload["games"]
    assert len(games) == 13

    matchups = {g["matchup"] for g in games}
    assert "HOU @ PIT" in matchups
    assert "DAL @ SEA" in matchups

    for g in games:
        s1 = g["stage1_context"]
        assert s1["away_qb1"]
        assert s1["home_qb1"]
        assert isinstance(s1["injuries_by_team"], dict)

        s2 = g["stage2_situational"]
        assert s2["schema"]
        assert isinstance(s2["six_families"], dict) and len(s2["six_families"]) >= 1
        assert "pregame_ledger_sha256" in s2

        s3a = g["stage3a_jev"]
        assert s3a["jev_snaps"] >= 0
        if g["matchup"] in set(payload["flagship_jev_matchups"]):
            assert s3a["jev_snaps"] >= 100

        s3b = g["stage3b_sinkhorn_10k"]
        assert s3b["n_worlds"] == 10000
        assert len(s3b["total_pts"]) >= 7
        assert "p05" in s3b["total_pts"] and "p95" in s3b["total_pts"]

        s4 = g["stage4_conformal"]
        lo, hi = s4["total_90_interval"]
        assert lo < hi

        s5 = g["stage5_gate_and_firewalls"]
        assert s5["decision"] == "PASS"
        assert s5["publishAllowed"] is False
        assert s5["solo_vs_combined_tackle_firewall"]["mismatch_blocked"] is True
        assert s5["solo_vs_combined_tackle_firewall"]["matched_allowed"] is True

    inj = json.loads(INJURIES_JSON.read_text(encoding="ascii"))
    assert len(inj["games"]) == 13
