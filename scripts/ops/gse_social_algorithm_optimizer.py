"""GSE Multi-Platform Social Algorithm Scoring & Organic Distribution Engine.

Pure stdlib module synthesizing platform recommendation mechanics across 7 channels
(X/Twitter Phoenix, Instagram Mosseri Sends/Trial Reels, TikTok, YouTube Shorts,
Reddit OC, LinkedIn 360Brew Document Carousels, and Substack Notes Restacks)
with Kaggle empirical virality correlations and arXiv/alphaXiv RecSys findings.

Key algorithmic principles enforced fail-closed:
  1. Never tout or beg: suppresses hype phrases, legacy records, free-pick leaks,
     and internal pipeline jargon.
  2. Hook first (0-3s / line 1): empirically strongest virality lever (r=+0.4226
     with breakout growth and r=+0.7186 with 90-day growth across 10k creators).
  3. High-weight catalysts over passive likes: X author-reply debate & bookmarks,
     IG DM Sends-per-Reach, TikTok shares/loops, Substack Restacks, LinkedIn PDF
     carousel dwell time, and Reddit zero-link OC depth.
  4. Hashtag neutrality: penalizes >3 hashtags (Kaggle r=-0.0056) and root external
     links on platforms that penalize off-platform bounce.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
from typing import Any

PLATFORMS: tuple[str, ...] = (
    "x",
    "instagram",
    "tiktok",
    "youtube_shorts",
    "reddit",
    "linkedin",
    "substack_notes",
)

PLATFORM_ALGO_SPECS: dict[str, dict[str, Any]] = {
    "x": {
        "engine": "xai-org/x-algorithm Phoenix Transformer",
        "primary_visibility_gate": "3s+ dwell + media stop-scroll",
        "top_positive_weights": ["author_reply_loop (75x-150x like)", "reply (27x like)", "bookmark (20x like)", "dwell_time"],
        "promotion_lever": "Mutual/author reply threads + saveable 1-chart/4-panel visuals; put link in self-reply only",
        "suppression_triggers": ["link_in_root_with_bounce", "not_interested (-43.2)", "mute (-58.8)", "report (-234.0)"],
        "ideal_hashtags": 0,
        "allow_root_link": False,
    },
    "instagram": {
        "engine": "Mosseri Dual-Ranker (Connected + Unconnected Trial Reels)",
        "primary_visibility_gate": "<=1.7-3s skip rate in non-follower Trial Reels / initial seed pool",
        "top_positive_weights": ["sends_per_reach (DM shares #1 for non-followers)", "watch_time_replays", "saves", "likes_per_reach"],
        "promotion_lever": "Send-to-a-friend debate/trench graphic or Trial Reel; SEO caption keywords, <=3 hashtags",
        "suppression_triggers": ["aggregator_repost_30d_ban", "visible_tiktok_watermark", "trial_rerun_spam"],
        "ideal_hashtags": 3,
        "allow_root_link": False,
    },
    "tiktok": {
        "engine": "Cold-Start Pool + Watch-Time Quantile / Share Velocity",
        "primary_visibility_gate": "3-second hook retention (r=+0.4226) + zero-swipe pause",
        "top_positive_weights": ["completion_and_loop_rate", "shares_per_1k_views (r=+0.3271)", "comments_per_1k (r=+0.2917)", "trending_audio (r=+0.2254)"],
        "promotion_lever": "Open mid-action on frame 1 with concrete matchup discrepancy + visual loop back to hook",
        "suppression_triggers": ["slow_intro_over_3s", "static_talking_head", "overstuffed_hashtags"],
        "ideal_hashtags": 3,
        "allow_root_link": False,
    },
    "youtube_shorts": {
        "engine": "Viewed vs. Swiped-Away + Loop Retention + Search Indexing",
        "primary_visibility_gate": "Viewed > Swiped Away ratio in initial seed test",
        "top_positive_weights": ["viewed_vs_swiped_away_pct", "audience_retention >= 85-100%", "comment_trigger", "descriptive_search_title"],
        "promotion_lever": "Visual telestrator/chart motion every 2s + pinned comment pointing to /matchups hub",
        "suppression_triggers": ["external_watermark", "swipe_away_spike_first_2s", "clickbait_mismatch"],
        "ideal_hashtags": 2,
        "allow_root_link": False,
    },
    "reddit": {
        "engine": "Log-Scaled Early Upvote Velocity + Mod/Rule OC Gate",
        "primary_visibility_gate": "First-hour upvote-to-downvote ratio + strict anti-self-promo 90/10 compliance",
        "top_positive_weights": ["early_upvotes_first_60m", "comment_discussion_depth", "native_markdown_data_table"],
        "promotion_lever": "100% self-contained OC film/stat breakdown with honest caveats; answer Qs without dropping URLs",
        "suppression_triggers": ["bare_promo_link", "blogspam", "sales_cta_in_post", "copy_paste_same_sub_spam"],
        "ideal_hashtags": 0,
        "allow_root_link": False,
    },
    "linkedin": {
        "engine": "360Brew LLM Semantic Ranker + Depth/Dwell Score",
        "primary_visibility_gate": "Depth score + See-More expansion + carousel page swipes",
        "top_positive_weights": ["pdf_document_carousel_swipes", "dwell_time", "saves", "substantive_comment_threads"],
        "promotion_lever": "Upload native 1-page / multi-slide 1080x1350 PDF visual brief focusing on sports biomech/engineering",
        "suppression_triggers": ["engagement_bait_comment_yes", "external_link_in_post_body", "pod_spam"],
        "ideal_hashtags": 3,
        "allow_root_link": False,
    },
    "substack_notes": {
        "engine": "Non-Follower Discovery Graph + Restack Amplifier",
        "primary_visibility_gate": "Restack probability (metric #1 for pushing to second-degree reader networks)",
        "top_positive_weights": ["restacks", "quote_restacks", "note_to_free_subscribe_conversion"],
        "promotion_lever": "Sharp counter-consensus 1-paragraph football insight or single chart inviting Restack debate",
        "suppression_triggers": ["hard_paywall_pitch_without_insight", "spam_mentioning"],
        "ideal_hashtags": 0,
        "allow_root_link": True,
    },
}

_TOUTING_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bbuy\s+(our|now|the\s+pack)\b", re.I),
    re.compile(r"\block\s+of\s+the\b|\block\s+it\s+in\b|\block\s+in\s+now\b|\bsmash\s+the\b", re.I),
    re.compile(r"\bguaranteed\b|\bwhale\s+play\b|\bfree\s+money\b|\beasy\s+cash\b", re.I),
    re.compile(r"\bDM\s+(me|us)\s+for\b|\bdrop\s+a\s+\w+\s+for\b|\bcomment\s+YES\b", re.I),
    re.compile(r"\b(?:official\s+)?(?:47-19-1|62-23(?:-1)?|31-11|16-5|14-6)\b", re.I),
)

_PICK_LEAK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(ML\s*[+-]\d+|parlay|SGP|same\s+game\s+parlay)\b", re.I),
    re.compile(r"\b(OVER|UNDER)\s+\d+\.5\b"),
    re.compile(r"[+-]\d+\.\d+u\b|\+\d+\.\d+\s+units\b", re.I),
)

_JARGON_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:10,000\s+worlds|Sinkhorn|Cholesky|Romano|tau_hat|JEV|conformal\s+prediction)\b", re.I),
)

_CLINICAL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:concussion|lesion|clinical|patient|FDA|biomarker|sepsis|return-to-play)\b", re.I),
)

_SHARE_SAVE_CUE_RE = re.compile(
    r"\b(send\s+this|share\s+with|bookmark|save\s+this|tag\s+a|who\s+else|before\s+kickoff|save\s+for)\b",
    re.I,
)


def _has_strong_opening_hook(text: str) -> tuple[bool, float]:
    first_chunk = text.strip().splitlines()[0] if text.strip() else ""
    words = first_chunk.split()
    head_15 = " ".join(words[:15])
    score = 12.0
    has_concrete_num = bool(re.search(r"\d+(\.\d+)?%|\d+/100|\d+[\s-]*(mph|yds|y/c|F|sec|snaps|snap|plays|calls)", head_15, re.I))
    has_hook_word = bool(
        re.search(r"\b(why|quiet|nobody|watch|spot|mismatch|hidden|gap|silent|trap|actually|most)\b", head_15, re.I)
    )
    has_weak_opener = bool(re.match(r"^(check\s+out|happy\s+|new\s+post|good\s+morning|we\s+are\s+live)\b", head_15, re.I))
    if has_concrete_num:
        score += 10.0
    if has_hook_word:
        score += 8.0
    if has_weak_opener:
        score -= 8.0
    return (has_concrete_num or has_hook_word) and not has_weak_opener, max(0.0, min(30.0, score))


def score_post_for_platform(
    platform: str,
    text: str,
    *,
    has_visual: bool = False,
    has_external_link_in_body: bool = False,
    hashtag_count: int = 0,
    has_reply_or_debate_prompt: bool = False,
    has_share_or_save_cue: bool = False,
    video_duration_sec: int | None = None,
    has_watermark: bool = False,
) -> dict[str, Any]:
    """Score draft copy (0-100) against verified platform algorithm & guardrail rules."""
    plat = platform.strip().lower()
    if plat not in PLATFORM_ALGO_SPECS:
        raise ValueError(f"Unsupported platform: {platform}")
    if not text.strip():
        raise ValueError("text must be non-empty")

    spec = PLATFORM_ALGO_SPECS[plat]
    blocking_violations: list[str] = []
    recommendations: list[str] = []

    if not text.isascii():
        blocking_violations.append("non_ascii_characters_detected")

    for pat in _JARGON_PATTERNS:
        if pat.search(text):
            blocking_violations.append(f"internal_jargon_leak:{pat.pattern}")

    for pat in _PICK_LEAK_PATTERNS:
        if pat.search(text):
            blocking_violations.append(f"free_pick_or_unit_leak:{pat.pattern}")

    for pat in _CLINICAL_PATTERNS:
        if pat.search(text):
            blocking_violations.append(f"clean_room_clinical_term:{pat.pattern}")

    touting_hits = sum(1 for pat in _TOUTING_PATTERNS if pat.search(text))
    if touting_hits > 0:
        blocking_violations.append(f"self_touting_or_voided_record_hits:{touting_hits}")

    if has_watermark:
        blocking_violations.append("cross_platform_watermark_suppression")

    # Subscore 1: Hook Strength (0-30) — Kaggle top predictor r=+0.4226 / +0.7186
    strong_hook, hook_score = _has_strong_opening_hook(text)
    if not strong_hook:
        recommendations.append("Open line 1 with a concrete stat or contrarian matchup hook (first 12 words).")

    # Subscore 2: Anti-Touting Credibility (0-25)
    anti_touting_score = max(0.0, 25.0 - 12.5 * touting_hits)
    if "link in bio" in text.lower():
        anti_touting_score = max(0.0, anti_touting_score - 6.0)
        recommendations.append("Replace 'link in bio' sales phrasing with native insight + reply-level link.")

    # Subscore 3: Platform-Weighted Engagement Catalyst (0-25)
    catalyst_score = 5.0
    debate_detected = has_reply_or_debate_prompt or ("?" in text)
    share_detected = has_share_or_save_cue or bool(_SHARE_SAVE_CUE_RE.search(text))
    if plat in {"x", "reddit", "substack_notes"}:
        if debate_detected:
            catalyst_score += 12.0
        else:
            recommendations.append("Add a genuine football question to trigger replies/Restacks (27x-150x ranker weight).")
        if share_detected:
            catalyst_score += 8.0
    else:
        if share_detected:
            catalyst_score += 12.0
        else:
            recommendations.append("Add a high-utility bookmark/DM-send trigger (Sends per Reach drives non-follower scale).")
        if debate_detected:
            catalyst_score += 8.0

    # Subscore 4: Native Hygiene & Visual Dwell (0-20)
    hygiene_score = 12.0 if has_visual else 4.0
    if not has_visual and plat in {"x", "instagram", "tiktok", "youtube_shorts", "linkedin"}:
        recommendations.append("Attach native chart/card/PDF/video; bare text loses 3s+ stop-scroll dwell.")

    if has_external_link_in_body or ("http://" in text or "https://" in text):
        if not spec["allow_root_link"]:
            hygiene_score -= 8.0
            recommendations.append(f"Move external URL out of root {plat} body into self-reply or pinned comment.")
        else:
            hygiene_score += 4.0
    else:
        hygiene_score += 4.0

    if hashtag_count > 3:
        hygiene_score -= 6.0
        recommendations.append("Trim hashtags to <=3 (Kaggle N=10,000 shows hashtags have r=-0.0056 zero virality lift).")
    elif hashtag_count == 0 and plat in {"x", "reddit", "substack_notes"}:
        hygiene_score += 4.0
    else:
        hygiene_score += 3.0

    if plat in {"tiktok", "youtube_shorts"} and video_duration_sec is not None:
        if video_duration_sec > 58:
            hygiene_score -= 4.0
            recommendations.append("Tighten short-form pacing under 55s to protect loop completion rate.")

    if plat == "reddit" and has_external_link_in_body:
        hygiene_score -= 6.0

    hygiene_score = max(0.0, min(20.0, hygiene_score))
    total_score = round(hook_score + anti_touting_score + catalyst_score + hygiene_score, 2)
    if blocking_violations:
        total_score = min(total_score, 49.0)

    if blocking_violations or total_score < 60.0:
        tier = "REWRITE_BEFORE_POST"
    elif total_score >= 80.0:
        tier = "PROMOTE_CANDIDATE"
    else:
        tier = "TEST_COHORT"

    return {
        "platform": plat,
        "algo_score": total_score,
        "tier": tier,
        "subscores": {
            "hook_strength": round(hook_score, 2),
            "anti_touting": round(anti_touting_score, 2),
            "engagement_catalyst": round(catalyst_score, 2),
            "native_hygiene_dwell": round(hygiene_score, 2),
        },
        "blocking_violations": blocking_violations,
        "recommendations": recommendations,
    }


FLAGSHIP_GAME_IDS: frozenset[str] = frozenset({
    "2026_13_KC_LA",
    "2026_13_HOU_PIT",
    "2026_13_DAL_SEA",
})


def _game_day_phrase(kickoff_label: str) -> str:
    low = kickoff_label.lower()
    if "december 3" in low or "thu" in low:
        return "Thursday night"
    if "december 7" in low or "mon" in low:
        return "Monday night"
    if "8:20 pm" in low:
        return "Sunday night"
    return "Sunday"


def _extract_game_signals(game: dict[str, Any]) -> dict[str, str]:
    matchup = str(game.get("matchup", "AWAY @ HOME"))
    away = str(game.get("away", "AWAY"))
    home = str(game.get("home", "HOME"))
    chaos = str(game.get("chaos_score", 50))
    kickoff_label = str(game.get("kickoff_label", "Week 13"))
    root = str(game.get("x_root_caption", ""))
    lines = [ln.strip() for ln in root.splitlines() if ln.strip()]
    raw_cond = lines[1] if len(lines) > 1 else f"Surprise Risk {chaos}/100"
    cond_line = re.sub(r"^Surprise\s+Risk:\s*\d+/100\s*\|\s*", "", raw_cond, flags=re.IGNORECASE).strip().rstrip(".")
    mismatch_line = lines[2].replace("Quiet mismatch:", "").strip() if len(lines) > 2 else f"{away} vs {home} trench mismatch."
    return {
        "game_id": str(game.get("game_id", "")),
        "matchup": matchup,
        "away": away,
        "home": home,
        "chaos": chaos,
        "day_phrase": _game_day_phrase(kickoff_label),
        "cond_line": cond_line,
        "mismatch_line": mismatch_line,
        "kickoff_label": kickoff_label,
        "pdf_file": str(game.get("pdf_file", "")),
        "social_x_png": str(game.get("social_x_png", "")),
    }


def _utm_campaign_slug(away: str, home: str, day_phrase: str, week: int = 13) -> str:
    dp = day_phrase.lower()
    suffix = "-tnf" if "thursday" in dp else ("-snf" if "sunday night" in dp else ("-mnf" if "monday" in dp else ""))
    return f"w{week}-{away.lower()}-{home.lower()}{suffix}"


def _utm_url(path: str, *, source: str, medium: str, campaign: str) -> str:
    clean_path = path if path.startswith("/") else f"/{path}"
    return f"https://www.galaxysportsedge.com{clean_path}?utm_source={source}&utm_medium={medium}&utm_campaign={campaign}"


def build_platform_drafts_for_game(game: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Build 7 platform-native, zero-touting, scored drafts for a single game."""
    s = _extract_game_signals(game)
    m = s["matchup"]
    away = s["away"]
    home = s["home"]
    chaos = s["chaos"]
    day_phrase = s["day_phrase"]
    cond = s["cond_line"]
    mismatch = s["mismatch_line"]
    campaign = _utm_campaign_slug(away, home, day_phrase, week=13)

    raw_drafts: dict[str, dict[str, Any]] = {
        "x": {
            "body": (
                f"Quiet {m} matchup tell ({s['kickoff_label']}): Surprise Risk sits at {chaos}/100.\n"
                f"Conditions: {cond}.\n"
                f"On film: {mismatch}\n\n"
                f"Bookmark this 1-page visual guide for {day_phrase} kickoff, and tell us if {home}'s front can adjust before Q2?"
            ),
            "reply_funnel_cta": (
                f"Interactive {m} matchup splits + 1Q/1H rhythm context live on /matchups -- "
                f"full Week 13 board behind the paywall at {_utm_url('/packages', source='x', medium='social', campaign=campaign)}"
            ),
            "asset": s["social_x_png"],
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 0,
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": None,
        },
        "instagram": {
            "body": (
                f"Why {m} has a {chaos}/100 Surprise Risk heading into {day_phrase}:\n"
                f"{mismatch}\n"
                f"Setup snapshot: {cond}.\n\n"
                f"Send this card to the friend in your group chat still only checking final scores before kickoff. "
                f"Which side controls the trenches in Q1?"
            ),
            "bio_link_cta": _utm_url("/packages", source="instagram", medium="social", campaign=campaign),
            "asset": s["social_x_png"],
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 3,
            "hashtags": ["#NFL", "#NFLFilm", "#FootballAnalytics"],
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": 35,
        },
        "tiktok": {
            "body": (
                f"0-3s Hook: Watch this hidden {m} gap ({chaos}/100 Surprise Risk) that swings early drives.\n"
                f"3-20s Visual Breakdown: {mismatch} ({cond}).\n"
                f"20-35s Loop Prompt: Save this before {day_phrase} kickoff and share it with someone who still ignores 1Q/1H pacing. "
                f"Does {away}'s offensive line hold up late?"
            ),
            "bio_link_cta": _utm_url("/packages", source="tiktok", medium="social", campaign=campaign),
            "asset": f"{s['game_id']}_vertical_short_1080x1920",
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 3,
            "hashtags": ["#NFL", "#FootballBreakdown", "#Week13NFL"],
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": 35,
        },
        "youtube_shorts": {
            "body": (
                f"{m} Week 13 Film Alert ({day_phrase}): {chaos}/100 Surprise Risk | {mismatch}\n"
                f"Context: {cond}.\n"
                f"Save this breakdown before kickoff -- can {home} shut down {away}'s primary run lane without blitzing?"
            ),
            "pinned_comment_cta": (
                f"Explore free interactive Week 13 matchup environment splits: "
                f"{_utm_url('/matchups', source='youtube', medium='social', campaign=campaign)}"
            ),
            "asset": f"{s['game_id']}_vertical_short_1080x1920",
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 2,
            "hashtags": ["#NFLShorts", "#NFLWeek13"],
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": 35,
        },
        "reddit": {
            "body": (
                f"[OC] Quiet {m} Film Note ({day_phrase}) -- Surprise Risk {chaos}/100 ({cond})\n\n"
                f"Key trench & situational observation: {mismatch}\n\n"
                f"Save this breakdown if you follow 1Q scripted drive efficiency vs. 2H adjustment splits instead of full-game box scores. "
                f"For fans following {away} and {home} closely this week, is {home}'s run-fit discipline better than the raw season totals suggest?"
            ),
            "profile_link_cta": _utm_url("/matchups", source="reddit", medium="social", campaign=campaign),
            "asset": "text_oc_with_native_chart_upload",
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 0,
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": None,
        },
        "linkedin": {
            "body": (
                f"Why traditional box-score models miss the quiet {m} mismatch (Surprise Risk {chaos}/100, 150-snap view):\n"
                f"Breaking down 1-page environment telemetry exposes clear run-gap and turnover luck gaps ({mismatch} | {cond}).\n\n"
                f"Swipe through the 1-page visual briefing PDF and save it for {day_phrase}. Where do traditional box-score models blindside analysts most?"
            ),
            "comment_cta": _utm_url("/packages", source="linkedin", medium="social", campaign=campaign),
            "asset": s["pdf_file"],
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 3,
            "hashtags": ["#SportsAnalytics", "#DataVisualization", "#NFL"],
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": None,
        },
        "substack_notes": {
            "body": (
                f"Most public breakdowns ignore how fast early game scripts flip {m} ({day_phrase}, Surprise Risk {chaos}/100).\n"
                f"{mismatch} ({cond}).\n"
                f"Restack if you track quarter-by-quarter game environment instead of trusting generic box scores -- what is your biggest read on {away} vs {home}?"
            ),
            "comment_cta": _utm_url("/packages", source="substack", medium="social", campaign=campaign),
            "asset": s["social_x_png"],
            "has_visual": True,
            "has_external_link_in_body": False,
            "hashtag_count": 0,
            "has_reply_or_debate_prompt": True,
            "has_share_or_save_cue": True,
            "video_duration_sec": None,
        },
    }

    scored: dict[str, dict[str, Any]] = {}
    for plat, item in raw_drafts.items():
        evaluation = score_post_for_platform(
            plat,
            item["body"],
            has_visual=bool(item["has_visual"]),
            has_external_link_in_body=bool(item["has_external_link_in_body"]),
            hashtag_count=int(item["hashtag_count"]),
            has_reply_or_debate_prompt=bool(item["has_reply_or_debate_prompt"]),
            has_share_or_save_cue=bool(item["has_share_or_save_cue"]),
            video_duration_sec=item["video_duration_sec"],
            has_watermark=False,
        )
        scored[plat] = {**item, "algo_audit": evaluation}
    return scored


def generate_week13_algo_optimized_pack(
    manifest_path: pathlib.Path,
    out_json: pathlib.Path | None = None,
    out_md: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Generate and audit all 14 games x 7 platforms under fail-closed gates."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_games = list(manifest.get("games", []))
    highest_chaos_sun_id = ""
    best_sun_chaos = -1
    for g in raw_games:
        gid = str(g.get("game_id", ""))
        if gid not in FLAGSHIP_GAME_IDS and int(g.get("chaos_score", 0)) > best_sun_chaos:
            best_sun_chaos = int(g.get("chaos_score", 0))
            highest_chaos_sun_id = gid
    flagship_ids = set(FLAGSHIP_GAME_IDS)
    if highest_chaos_sun_id:
        flagship_ids.add(highest_chaos_sun_id)

    games_out: list[dict[str, Any]] = []
    all_scores: list[float] = []
    violation_count = 0

    for g in raw_games:
        drafts = build_platform_drafts_for_game(g)
        for plat in PLATFORMS:
            audit = drafts[plat]["algo_audit"]
            all_scores.append(float(audit["algo_score"]))
            violation_count += len(audit["blocking_violations"])
        gid = str(g.get("game_id", ""))
        games_out.append(
            {
                "game_id": gid,
                "matchup": g.get("matchup"),
                "chaos_score": g.get("chaos_score"),
                "flagship_recommended": gid in flagship_ids,
                "platforms": drafts,
            }
        )

    pack = {
        "schema": "gse_multi_platform_algo_pack_v1",
        "week": manifest.get("week", 13),
        "posting_cadence_policy": "FOCUS_3_TO_4_FLAGSHIP_MATCHUPS_DO_NOT_SPAM_ALL_14_TEMPLATES",
        "flagship_game_ids": sorted(flagship_ids),
        "publish_gate": {
            "mute_bot": True,
            "draft_only": True,
            "muse_x_publish_approved": False,
            "requires_owner_flip": True,
        },
        "game_count": len(games_out),
        "platform_count": len(PLATFORMS),
        "total_drafts": len(all_scores),
        "blocking_violations_total": violation_count,
        "mean_algo_score": round(sum(all_scores) / max(len(all_scores), 1), 2),
        "min_algo_score": round(min(all_scores), 2) if all_scores else 0.0,
        "games": games_out,
    }

    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_txt = json.dumps(pack, indent=2) + "\n"
        assert out_txt.isascii()
        out_json.write_text(out_txt, encoding="utf-8")

    if out_md is not None:
        md_lines = [
            "# GSE Week 13 Multi-Platform Algorithm-Engineered Content Pack (2026-12-02)",
            "",
            f"- **Total Scored Drafts:** {pack['total_drafts']} ({pack['game_count']} games x {pack['platform_count']} platforms)",
            f"- **Mean / Min Algo Score:** `{pack['mean_algo_score']} / 100` (min `{pack['min_algo_score']}`)",
            f"- **Blocking Guardrail Violations:** `{pack['blocking_violations_total']}`",
            "- **Publish Gate:** `mute_bot=true`, `draft_only=true`, `muse_x_publish_approved=false`",
            "",
        ]
        for item in games_out:
            md_lines.append(f"## {item['matchup']} (`{item['game_id']}`, Surprise Risk {item['chaos_score']}/100)")
            for plat in PLATFORMS:
                p = item["platforms"][plat]
                sc = p["algo_audit"]["algo_score"]
                md_lines.append(f"### `{plat}` (Score: `{sc}/100` | Tier: `{p['algo_audit']['tier']}` | Asset: `{p['asset']}`)")
                md_lines.append("```text")
                md_lines.append(p["body"])
                md_lines.append("```")
                if "reply_funnel_cta" in p:
                    md_lines.append(f"- **Self-Reply Funnel CTA:** {p['reply_funnel_cta']}")
                if "pinned_comment_cta" in p:
                    md_lines.append(f"- **Pinned Comment CTA:** {p['pinned_comment_cta']}")
                if "bio_link_cta" in p:
                    md_lines.append(f"- **Bio Link CTA:** {p['bio_link_cta']}")
                if "profile_link_cta" in p:
                    md_lines.append(f"- **Profile Link CTA:** {p['profile_link_cta']}")
                if "comment_cta" in p:
                    md_lines.append(f"- **Comment CTA:** {p['comment_cta']}")
            md_lines.append("")
        md_txt = "\n".join(md_lines)
        assert md_txt.isascii()
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(md_txt, encoding="utf-8")

    return pack


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=pathlib.Path, required=True, help="Path to social_manifest.json")
    ap.add_argument("--out-json", type=pathlib.Path, help="Output JSON pack path")
    ap.add_argument("--out-md", type=pathlib.Path, help="Output readable Markdown pack path")
    args = ap.parse_args(argv)
    pack = generate_week13_algo_optimized_pack(args.manifest, args.out_json, args.out_md)
    print(
        json.dumps(
            {
                "game_count": pack["game_count"],
                "total_drafts": pack["total_drafts"],
                "blocking_violations_total": pack["blocking_violations_total"],
                "mean_algo_score": pack["mean_algo_score"],
                "min_algo_score": pack["min_algo_score"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
