"""Wave Y Deep-Source Evaluation, Causal Event-DAG Oracle Verification, Multi-Reviewer SxS,
Non-Simulated Learning Deltas, X Beat Ranker, and Trading Decision Memory Bank:
- NVIDIA-AI-Blueprints/deep-researcher-agent (`freshqa/evaluator.py`: temporal volatility categories)
- facebookresearch/meta-agents-research-environments (`are/simulation/validation/`: causal event DAG verifier)
- google-research/paper-orchestra (`autoraters/agent_review.py` & `sxs_paper_quality.py`)
- darkzOGx/youtube-automation-agent (`utils/channel-learning-engine.js`: non-simulated provenance deltas)
- rohunvora/x-research-skill (`x-search.ts`, `lib/cache.ts`, `lib/format.ts`: TTL deduped engagement ranker)
- SkyworkAI/DeepResearchAgent (`online_trading_memory_system.py`) + jmiao24/Paper2Agent (`pdf_to_skill.py`)

Strict 7-bit ASCII, zero external pickle loads.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Sequence
import numpy as np


def compute_freshqa_temporal_breakdown(
    records: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """NVIDIA-AI-Blueprints/deep-researcher-agent (`frontends/benchmarks/freshqa/src/evaluator.py`):
    Evaluate accuracy stratified across temporal volatility (`fast_changing`, `slow_changing`,
    `never_changing`, `false_premise`).
    """
    categories = ("fast_changing", "slow_changing", "never_changing", "false_premise")
    by_cat: Dict[str, Dict[str, int]] = {c: {"correct": 0, "total": 0} for c in categories}
    total_correct = 0
    total_n = 0
    for rec in records:
        cat = str(rec.get("volatility", "never_changing")).strip().lower()
        if cat not in by_cat:
            by_cat[cat] = {"correct": 0, "total": 0}
        ok = bool(rec.get("is_correct", False))
        by_cat[cat]["total"] += 1
        total_n += 1
        if ok:
            by_cat[cat]["correct"] += 1
            total_correct += 1

    breakdown = {}
    for cat, counts in by_cat.items():
        tot = counts["total"]
        breakdown[cat] = {
            "correct": counts["correct"],
            "total": tot,
            "accuracy": float(counts["correct"] / tot) if tot > 0 else 0.0,
        }
    return {
        "overall_correct": total_correct,
        "overall_total": total_n,
        "overall_accuracy": float(total_correct / max(total_n, 1)),
        "by_volatility": breakdown,
    }


def verify_causal_event_dag_order(
    executed_events: Sequence[Dict[str, Any]],
    required_dependencies: Dict[str, Sequence[str]],
    kickoff_ts: float,
) -> Dict[str, Any]:
    """facebookresearch/meta-agents-research-environments (`are/simulation/validation/`):
    Verify strictly causal event timeline:
      1. Every event occurs strictly before `kickoff_ts` (zero future leakage).
      2. Every prerequisite stage in `required_dependencies[stage]` finished earlier.
    """
    ts_by_event: Dict[str, float] = {}
    violations: List[str] = []
    for ev in executed_events:
        nm = str(ev.get("event", "")).strip()
        ts = float(ev.get("ts", 0.0))
        if ts >= float(kickoff_ts):
            violations.append(f"Lookahead leakage: {nm} ts={ts} >= kickoff_ts={kickoff_ts}")
        if nm not in ts_by_event or ts < ts_by_event[nm]:
            ts_by_event[nm] = ts

    for target, deps in required_dependencies.items():
        if target not in ts_by_event:
            violations.append(f"Missing required stage: {target}")
            continue
        t_ts = ts_by_event[target]
        for dep in deps:
            if dep not in ts_by_event:
                violations.append(f"Missing prerequisite {dep} for {target}")
            elif ts_by_event[dep] > t_ts:
                violations.append(f"Out-of-order execution: {dep} ({ts_by_event[dep]}) after {target} ({t_ts})")

    return {"valid": len(violations) == 0, "violations": violations, "events_checked": len(executed_events)}


def aggregate_multi_reviewer_sxs(
    reviews: Sequence[Dict[str, Any]],
    sxs_comparisons: Sequence[Dict[str, Any]] = (),
) -> Dict[str, Any]:
    """google-research/paper-orchestra (`autoraters/agent_review.py` & `sxs_paper_quality.py`):
    Combine multi-persona numeric reviews (worst-case min, mean, std) and Side-by-Side (SxS)
    candidate tournament preferences (`prefer_candidate`: 'A' | 'B' | 'TIE').
    """
    scores = [float(r.get("score", 0.0)) for r in reviews]
    if not scores:
        mean_s, min_s, std_s = 0.0, 0.0, 0.0
    else:
        arr = np.asarray(scores, dtype=np.float64)
        mean_s, min_s, std_s = float(np.mean(arr)), float(np.min(arr)), float(np.std(arr))

    wins_a = sum(1 for c in sxs_comparisons if str(c.get("prefer", "")).upper() == "A")
    wins_b = sum(1 for c in sxs_comparisons if str(c.get("prefer", "")).upper() == "B")
    ties = sum(1 for c in sxs_comparisons if str(c.get("prefer", "")).upper() == "TIE")
    tot_sxs = max(wins_a + wins_b, 1)
    return {
        "reviewer_count": len(scores),
        "mean_score": mean_s,
        "min_score": min_s,
        "std_score": std_s,
        "sxs_wins_a": wins_a,
        "sxs_wins_b": wins_b,
        "sxs_ties": ties,
        "sxs_win_rate_a": float(wins_a / tot_sxs),
    }


def compute_non_simulated_learning_deltas(
    snapshots: Sequence[Dict[str, Any]],
    candidate: Dict[str, Any],
    surface_key: str = "market_type",
) -> Dict[str, Any]:
    """darkzOGx/youtube-automation-agent (`utils/channel-learning-engine.js` lines 12-140):
    Refuse simulated observations from updating live empirical baselines (`excluded_from_learning`),
    filter verified peer snapshots matching `surface_key`, and compute percentage deltas vs medians.
    """
    if bool(candidate.get("simulated", False)):
        return {"excluded_from_learning": True, "reason": "simulated_flag_true", "deltas": {}}

    surf = candidate.get(surface_key, "default")
    peers = [
        s
        for s in snapshots
        if (not bool(s.get("simulated", False))) and (s.get(surface_key, "default") == surf)
    ]
    cand_metrics = candidate.get("metrics", {}) or {}
    baseline: Dict[str, float] = {}
    deltas: Dict[str, float | None] = {}
    for k, val in cand_metrics.items():
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            continue
        peer_vals = [
            float(s.get("metrics", {}).get(k))
            for s in peers
            if isinstance((s.get("metrics") or {}).get(k), (int, float))
            and not isinstance((s.get("metrics") or {}).get(k), bool)
        ]
        if peer_vals:
            med = float(np.median(peer_vals))
            baseline[k] = med
            deltas[k] = round(((float(val) - med) / abs(med)) * 100.0, 2) if abs(med) > 1e-12 else None
        else:
            deltas[k] = None
    return {
        "excluded_from_learning": False,
        "peer_count": len(peers),
        "baseline": baseline,
        "deltas": deltas,
    }


def rank_x_beat_signals_with_ttl(
    posts: Sequence[Dict[str, Any]],
    now_ts: float,
    ttl_seconds: float = 3600.0,
) -> Dict[str, Any]:
    """rohunvora/x-research-skill (`x-search.ts`, `lib/cache.ts`, `lib/format.ts`):
    Prune stale posts beyond TTL, dedup by `conversation_id`, and rank beat/injury updates
    by freshness-decayed engagement score.
    """
    kept_by_conv: Dict[str, Dict[str, Any]] = {}
    expired_count = 0
    for p in posts:
        ts = float(p.get("created_ts", 0.0))
        age_sec = max(0.0, float(now_ts) - ts)
        if age_sec > float(ttl_seconds):
            expired_count += 1
            continue
        likes = float(p.get("likes", 0))
        rts = float(p.get("retweets", 0))
        bms = float(p.get("bookmarks", 0))
        quotes = float(p.get("quotes", 0))
        age_hrs = age_sec / 3600.0
        eng_score = (likes + 2.0 * rts + 3.0 * bms + 1.5 * quotes + 1.0) * math.exp(-age_hrs / 6.0)
        conv_id = str(p.get("conversation_id") or p.get("id") or "")
        item = {
            "id": str(p.get("id", "")),
            "conversation_id": conv_id,
            "username": str(p.get("username", "")),
            "text": str(p.get("text", ""))[:240],
            "score": float(eng_score),
        }
        if conv_id not in kept_by_conv or eng_score > kept_by_conv[conv_id]["score"]:
            kept_by_conv[conv_id] = item

    ranked = sorted(kept_by_conv.values(), key=lambda x: x["score"], reverse=True)
    return {"expired_pruned": expired_count, "ranked_count": len(ranked), "ranked_posts": ranked}


class TradingDecisionMemoryBank:
    """SkyworkAI/DeepResearchAgent (`online_trading_memory_system.py`):
    Bounded rolling summary + structured insight memory bank tracking winning, losing,
    and risk patterns without unbounded prompt growth.
    """

    def __init__(self, max_summaries: int = 15, max_insights: int = 50) -> None:
        self.max_summaries = max(1, int(max_summaries))
        self.max_insights = max(1, int(max_insights))
        self.summaries: List[Dict[str, Any]] = []
        self.insights: List[Dict[str, Any]] = []

    def add_decision_outcome(
        self,
        decision_id: str,
        market: str,
        pnl_units: float,
        lesson: str,
        insight_type: str = "risk_lesson",
    ) -> None:
        self.summaries.append({"id": decision_id, "market": market, "pnl_units": float(pnl_units)})
        if len(self.summaries) > self.max_summaries:
            self.summaries = self.summaries[-self.max_summaries :]
        self.insights.append({"id": decision_id, "type": insight_type, "lesson": str(lesson)[:240], "pnl": float(pnl_units)})
        if len(self.insights) > self.max_insights:
            self.insights = self.insights[-self.max_insights :]

    def summarize(self) -> Dict[str, Any]:
        tot_pnl = sum(float(s["pnl_units"]) for s in self.summaries)
        wins = sum(1 for s in self.summaries if float(s["pnl_units"]) > 0.0)
        return {
            "summary_count": len(self.summaries),
            "insight_count": len(self.insights),
            "cumulative_pnl_units": float(tot_pnl),
            "win_rate": float(wins / max(len(self.summaries), 1)),
        }


def inspect_pdf_extractability(text_chars_per_page: Sequence[int], image_count: int) -> Dict[str, Any]:
    """jmiao24/Paper2Agent (`paper2skill/scripts/pdf_to_skill.py`):
    Detect scanned vs native-text PDFs before ingestion to route OCR automatically.
    """
    arr = [max(0, int(c)) for c in text_chars_per_page]
    mean_chars = float(np.mean(arr)) if arr else 0.0
    looks_scanned = (mean_chars < 120.0) and (int(image_count) > 0)
    return {
        "mean_chars_per_page": mean_chars,
        "image_count": int(image_count),
        "looks_scanned": bool(looks_scanned),
        "recommended_pipeline": "ocr_fallback" if looks_scanned else "native_pymupdf",
    }


def evaluate_coach_press_conference_and_beat_discourse(
    transcripts: Sequence[Sequence[Dict[str, Any]]],
    target_terms: Sequence[str],
    cliche_pivots: Sequence[str] = (),
) -> Dict[str, Any]:
    """Wave AE clean-room qualitative discourse integration (SonalPi concepts, GPL-3.0 quarantined):
    Combine speaker-diarized spontaneous vs prompted-only vs bide/dodge rates with
    syntagmatic pivot word-tree branching entropy across coach interviews and beat transcripts.
    """
    from intelligence.features.wave_ae_qualitative_lexicometry_and_coach_discourse_engine import (
        compute_pivot_word_tree_branching_entropy,
        evaluate_interview_lexical_spontaneity,
    )

    spont = evaluate_interview_lexical_spontaneity(transcripts, target_terms)
    response_texts = [
        str(turn.get("text") or "")
        for tr in transcripts
        for turn in tr
        if not bool(turn.get("is_question", False) or str(turn.get("speaker", "")).endswith("?"))
    ]
    word_trees = {
        str(piv).strip().lower(): compute_pivot_word_tree_branching_entropy(response_texts, str(piv))
        for piv in cliche_pivots
        if str(piv).strip()
    }
    return {
        "spontaneity_audit": spont,
        "cliche_word_trees": word_trees,
        "response_turn_count": len(response_texts),
    }


__all__ = [
    "compute_freshqa_temporal_breakdown",
    "verify_causal_event_dag_order",
    "aggregate_multi_reviewer_sxs",
    "compute_non_simulated_learning_deltas",
    "rank_x_beat_signals_with_ttl",
    "TradingDecisionMemoryBank",
    "inspect_pdf_extractability",
    "evaluate_coach_press_conference_and_beat_discourse",
]
