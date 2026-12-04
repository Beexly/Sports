"""Unit tests for GSE Multi-Platform Social Algorithm Scoring & Pack Generator."""

from __future__ import annotations

import json
import pathlib

from scripts.ops.gse_social_algorithm_optimizer import (
    PLATFORMS,
    generate_week13_algo_optimized_pack,
    score_post_for_platform,
)


def test_self_touting_and_pick_leaks_are_blocked() -> None:
    tout = score_post_for_platform(
        "x",
        "Check out our lock of the week on our 47-19-1 card! Link in bio https://example.com #NFL #Betting #Locks #DFS #Week13",
        has_visual=False,
        has_external_link_in_body=True,
        hashtag_count=5,
    )
    assert tout["tier"] == "REWRITE_BEFORE_POST"
    assert tout["algo_score"] <= 49.0
    assert any("self_touting_or_voided_record_hits" in v for v in tout["blocking_violations"])

    jargon_or_pick = score_post_for_platform(
        "x",
        "Mahomes UNDER 238.5 passing yards after Sinkhorn and 10,000 worlds analysis.",
        has_visual=True,
    )
    assert jargon_or_pick["tier"] == "REWRITE_BEFORE_POST"
    assert any("free_pick_or_unit_leak" in v for v in jargon_or_pick["blocking_violations"])
    assert any("internal_jargon_leak" in v for v in jargon_or_pick["blocking_violations"])


def test_native_high_utility_post_clears_promote_candidate() -> None:
    good = score_post_for_platform(
        "x",
        "Quiet KC @ LA mismatch (52/100 Surprise Risk): KC averages 6.8 yds/carry right guard vs LA's softest run lane.\nBookmark before Thursday kickoff -- can LA tighten that gap without bringing a safety into the box?",
        has_visual=True,
        has_external_link_in_body=False,
        hashtag_count=0,
        has_reply_or_debate_prompt=True,
        has_share_or_save_cue=True,
    )
    assert good["blocking_violations"] == []
    assert good["tier"] == "PROMOTE_CANDIDATE"
    assert good["algo_score"] >= 85.0


def test_watermark_and_external_link_penalties() -> None:
    ig_wm = score_post_for_platform(
        "instagram",
        "Watch why KC runs right guard at 6.8 y/c! Send this to a friend before kickoff.",
        has_visual=True,
        hashtag_count=3,
        has_share_or_save_cue=True,
        has_watermark=True,
    )
    assert "cross_platform_watermark_suppression" in ig_wm["blocking_violations"]
    assert ig_wm["tier"] == "REWRITE_BEFORE_POST"

    reddit_link = score_post_for_platform(
        "reddit",
        "[OC] Why KC averages 6.8 y/c right guard vs LA https://galaxysportsedge.com",
        has_visual=False,
        has_external_link_in_body=True,
        hashtag_count=0,
    )
    reddit_clean = score_post_for_platform(
        "reddit",
        "[OC] Why KC averages 6.8 y/c right guard vs LA -- full drive split discussion. Does LA adjust?",
        has_visual=True,
        has_external_link_in_body=False,
        hashtag_count=0,
        has_reply_or_debate_prompt=True,
    )
    assert reddit_clean["subscores"]["native_hygiene_dwell"] > reddit_link["subscores"]["native_hygiene_dwell"]


def test_generate_week13_algo_optimized_pack_roundtrip(tmp_path: pathlib.Path) -> None:
    manifest = {
        "schema": "gse_visual_matchup_social_manifest_v1",
        "week": 13,
        "games": [
            {
                "game_id": "2026_13_KC_LA",
                "matchup": "KC @ LA",
                "away": "KC",
                "home": "LA",
                "kickoff_label": "Week 13 | December 3, 2026 | 8:15 PM ET",
                "chaos_score": 52,
                "pdf_file": "2026_13_KC_LA_redline_briefing.pdf",
                "social_x_png": "2026_13_KC_LA_social_x_16x9.png",
                "x_root_caption": "NFL Week 13: Kansas City Chiefs at Los Angeles Rams\nSurprise Risk: 52/100 | Indoors, calm 70 F | Healthy cap: KC 88% vs LA 81%.\nQuiet mismatch: KC run game eyes Right Guard (6.8 y/c) and LA dodged 5 close calls on picks.",
            },
            {
                "game_id": "2026_13_DAL_SEA",
                "matchup": "DAL @ SEA",
                "away": "DAL",
                "home": "SEA",
                "kickoff_label": "Week 13 | December 7, 2026 | 8:15 PM ET",
                "chaos_score": 40,
                "pdf_file": "2026_13_DAL_SEA_redline_briefing.pdf",
                "social_x_png": "2026_13_DAL_SEA_social_x_16x9.png",
                "x_root_caption": "NFL Week 13: Dallas Cowboys at Seattle Seahawks\nSurprise Risk: 40/100 | Rain 48 F | Healthy cap: DAL 84% vs SEA 86%.\nQuiet mismatch: DAL right-tackle pass protection faces SEA edge pressure.",
            },
        ],
    }
    mpath = tmp_path / "social_manifest.json"
    out_json = tmp_path / "pack.json"
    out_md = tmp_path / "pack.md"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")

    pack = generate_week13_algo_optimized_pack(mpath, out_json, out_md)
    assert pack["game_count"] == 2
    assert pack["total_drafts"] == 2 * len(PLATFORMS)
    assert pack["blocking_violations_total"] == 0
    assert pack["min_algo_score"] >= 80.0
    assert pack["publish_gate"]["mute_bot"] is True
    assert pack["publish_gate"]["draft_only"] is True
    assert pack["publish_gate"]["muse_x_publish_approved"] is False
    assert pack["games"][0]["flagship_recommended"] is True

    for plat, pdata in pack["games"][0]["platforms"].items():
        assert "Sunday" not in pdata["body"], f"TNF leak of Sunday in {plat}"
        assert ".)." not in pdata["body"], f"Broken double punctuation in {plat}"
        assert pdata["body"].count("Surprise Risk") <= 1, f"Duplicate Surprise Risk in {plat}"
        for k, v in pdata.items():
            if isinstance(v, str) and "galaxysportsedge.com" in v:
                assert "utm_source=" in v and "utm_medium=" in v and "utm_campaign=" in v, f"Untagged UTM in {plat}.{k}"
    assert "utm_source=x" in pack["games"][0]["platforms"]["x"]["reply_funnel_cta"]
    assert "utm_source=youtube" in pack["games"][0]["platforms"]["youtube_shorts"]["pinned_comment_cta"]
    assert "Thursday night" in pack["games"][0]["platforms"]["instagram"]["body"]
    assert "Thursday night" in pack["games"][0]["platforms"]["linkedin"]["body"]
    assert "Monday night" in pack["games"][1]["platforms"]["instagram"]["body"]
    assert "Monday night" in pack["games"][1]["platforms"]["linkedin"]["body"]
    assert "Sunday" not in pack["games"][1]["platforms"]["instagram"]["body"]
    assert out_json.exists() and out_md.exists()
