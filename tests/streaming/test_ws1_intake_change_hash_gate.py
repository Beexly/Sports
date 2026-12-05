"""Tests for WS1 Python intake_change_hash_gate (3-tier gate, LCP suppression, slice budget, triage)."""

from __future__ import annotations

from pathlib import Path

from intelligence.streaming.intake_change_hash_gate import (
    TIER_0_IDENTICAL,
    TIER_1_STRUCTURED_DIFF,
    TIER_2_MATERIAL_CHANGE,
    IntakeChangeHashGate,
    extract_targeted_slice,
    triage_material_alert,
)


def test_three_tier_sqlite_cursor_persistence(tmp_path: Path) -> None:
    db_path = tmp_path / "cursors.sqlite"
    gate = IntakeChangeHashGate(cursor_path=db_path)

    poll1 = gate.evaluate(
        source="dk_odds",
        entity_id="KC_LAC",
        raw_payload={"spread": -3.0, "home_price": -110, "fetched_at": "2026-12-05T01:00:00Z"},
    )
    assert poll1["tier"] == TIER_2_MATERIAL_CHANGE
    assert poll1["db_write_required"] is True
    assert poll1["escalate_to_model"] is True
    assert poll1["llm_calls"] == 0

    # New instance reads persisted SQLite cursor -> Tier 0 identical
    gate2 = IntakeChangeHashGate(cursor_path=db_path)
    poll2 = gate2.evaluate(
        source="dk_odds",
        entity_id="KC_LAC",
        raw_payload={"spread": -3.0, "home_price": -110, "fetched_at": "2026-12-05T01:00:00Z"},
    )
    assert poll2["tier"] == TIER_0_IDENTICAL
    assert poll2["parsed"] is False
    assert poll2["db_write_required"] is False
    assert poll2["escalate_to_model"] is False

    # Poll 3: minor timestamp jitter + 0.25 spread + 5 cents vig -> Tier 1 deterministic update only
    poll3 = gate2.evaluate(
        source="dk_odds",
        entity_id="KC_LAC",
        raw_payload={"spread": -3.25, "home_price": -115, "fetched_at": "2026-12-05T01:05:00Z"},
    )
    assert poll3["tier"] == TIER_1_STRUCTURED_DIFF
    assert poll3["deterministic_update_only"] is True
    assert poll3["escalate_to_model"] is False

    # Poll 4: material >= 0.5 pt spread move -> Tier 2
    poll4 = gate2.evaluate(
        source="dk_odds",
        entity_id="KC_LAC",
        raw_payload={"spread": -4.0, "home_price": -115, "fetched_at": "2026-12-05T01:10:00Z"},
    )
    assert poll4["tier"] == TIER_2_MATERIAL_CHANGE
    assert poll4["escalate_to_model"] is True


def test_lcp_near_duplicate_suppression(tmp_path: Path) -> None:
    json_cursor = tmp_path / "cursors.json"
    gate = IntakeChangeHashGate(cursor_path=json_cursor, lcp_similarity_threshold=0.80)

    first_text = (
        "Chiefs wide receiver Xavier Worthy was limited in Thursday practice with an ankle injury "
        "according to the team injury report released after afternoon walkthrough."
    )
    res1 = gate.evaluate(
        source="beat_wire",
        entity_id="KC_WR",
        raw_payload=first_text,
    )
    assert res1["tier"] == TIER_2_MATERIAL_CHANGE

    # Minor wire re-header of the same beat report -> Cole-Vishkin LCP suppresses escalation
    near_dup_text = (
        "Update: Chiefs wide receiver Xavier Worthy was limited in Thursday practice with an ankle injury "
        "according to the team injury report released after afternoon walkthrough."
    )
    res2 = gate.evaluate(
        source="beat_wire",
        entity_id="KC_WR",
        raw_payload=near_dup_text,
    )
    assert res2["tier"] == TIER_1_STRUCTURED_DIFF
    assert res2["near_duplicate_suppressed"] is True
    assert res2["escalate_to_model"] is False
    assert res2["lcp_similarity"] >= 0.72

    triage = triage_material_alert(res2)
    assert triage["decision"] == "IGNORE"


def test_targeted_slice_extractor_enforces_under_50pct_context() -> None:
    boilerplate = "\n".join(
        [f"<nav>Menu link {i} Home Scores Odds Betting Guide</nav>" for i in range(120)]
    )
    huge_padding = " ".join(["paddingword"] * 40000)
    html = (
        f"<html><head><style>.a{{color:red}}</style><script>var x=1;</script></head>"
        f"<body>{boilerplate}"
        f"<table><tr><th>Player</th><th>Status</th></tr>"
        f"<tr><td>Patrick Mahomes</td><td>Questionable (Ankle)</td></tr>"
        f"<tr><td>Isiah Pacheco</td><td>OUT (Knee)</td></tr></table>"
        f"<p>{huge_padding}</p>"
        f"<footer>Copyright 2026</footer></body></html>"
    )
    sliced = extract_targeted_slice(
        html,
        entity_terms=["Patrick Mahomes", "Isiah Pacheco", "OUT", "Questionable"],
        max_context_tokens=1000,
    )
    assert sliced["within_budget"] is True
    assert sliced["utilization_ratio"] < 0.50
    assert sliced["slice_tokens_est"] < 500
    assert "Patrick Mahomes" in sliced["slice_text"]
    assert "Menu link" not in sliced["slice_text"]
    assert "Copyright 2026" not in sliced["slice_text"]
    assert sliced["byte_reduction_ratio"] > 0.90


def test_triage_material_alert_routes_fire_log_ignore() -> None:
    t0 = {"tier": TIER_0_IDENTICAL, "diffs": [], "escalate_to_model": False}
    assert triage_material_alert(t0)["decision"] == "IGNORE"

    t1 = {"tier": TIER_1_STRUCTURED_DIFF, "diffs": [], "escalate_to_model": False, "reason": "minor"}
    assert triage_material_alert(t1)["decision"] == "LOG_ONLY"

    ps_t2 = {"tier": TIER_2_MATERIAL_CHANGE, "diffs": [], "escalate_to_model": True}
    ps_res = triage_material_alert(
        ps_t2,
        alert_item={"headline": "Team elevates RB from practice squad for depth"},
    )
    assert ps_res["decision"] == "LOG_ONLY"

    qb_res = triage_material_alert(
        ps_t2,
        alert_item={"headline": "QB1 ruled OUT for Sunday with concussion", "status": "OUT", "is_starter": True},
    )
    assert qb_res["decision"] == "FIRE_UPDATE"
    assert qb_res["tier_used"] == "deterministic"
