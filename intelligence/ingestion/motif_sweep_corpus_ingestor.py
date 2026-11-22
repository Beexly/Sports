#!/usr/bin/env python3
"""Ingestor & structured Week 11 signal mapper for Motif's 2026-11-14..2026-11-21 sweep corpus.

Reads all JSONL files under ``docs/data-sources/research/2026-11-14/sweep-ingestion/``,
deduplicates by ``(lane, item_key)``, tallies verdicts under strict research/learn-only
provenance, extracts structured football signals for the 24 active Week 11 Sun-Mon teams,
and writes a trainer-ready mind-feed delta under ``brain/feeds/2026-11-21/``.
"""

from __future__ import annotations

import json
import pathlib
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

TEAM_ALIAS_PATTERNS: dict[str, tuple[str, ...]] = {
    "ARI": (r"\bcardinals\b", r"\barizona\b"),
    "BAL": (r"\bravens\b", r"\bbaltimore\b"),
    "BUF": (r"\bbills\b", r"\bbuffalo\b", r"\bjosh allen\b"),
    "CAR": (r"\bpanthers\b", r"\bcarolina\b", r"\bbryce young\b"),
    "CHI": (r"\bbears\b", r"\bchicago\b", r"\bcaleb williams\b"),
    "CIN": (r"\bbengals\b", r"\bcincinnati\b", r"\bjoe burrow\b"),
    "DAL": (r"\bcowboys\b", r"\bdallas\b", r"\bdak prescott\b"),
    "DEN": (r"\bbroncos\b", r"\bdenver\b", r"\bbo nix\b"),
    "DET": (r"\blions\b", r"\bdetroit\b", r"\bjared goff\b", r"\bjahmyr gibbs\b"),
    "JAX": (r"\bjaguars\b", r"\bjacksonville\b", r"\btrevor lawrence\b"),
    "KC":  (r"\bchiefs\b", r"\bkansas city\b", r"\bmahomes\b"),
    "LAC": (r"\bchargers\b", r"\bjustin herbert\b"),
    "LV":  (r"\braiders\b", r"\blas vegas\b", r"\bmendoza\b"),
    "MIA": (r"\bdolphins\b", r"\bmiami\b"),
    "MIN": (r"\bvikings\b", r"\bminnesota\b", r"\bbrian flores\b", r"\bkirk cousins\b"),
    "NO":  (r"\bsaints\b", r"\bnew orleans\b", r"\bshough\b"),
    "NYG": (r"\bgiants\b", r"\bdexter lawrence\b", r"\bmccarthy\b"),
    "NYJ": (r"\bjets\b", r"\bgeno smith\b", r"\bmorgan moses\b", r"\bgarrett wilson\b"),
    "PHI": (r"\beagles\b", r"\bphiladelphia\b"),
    "PIT": (r"\bsteelers\b", r"\bpittsburgh\b", r"\baaron rodgers\b"),
    "SF":  (r"\b49ers\b", r"\bsan francisco\b", r"\bpurdy\b", r"\bmike evans\b", r"\bshanahan\b"),
    "TB":  (r"\bbuccaneers\b", r"\bbucs\b", r"\btampa\b", r"\bmayfield\b"),
    "TEN": (r"\btitans\b", r"\btennessee\b", r"\bcam ward\b"),
    "WAS": (r"\bcommanders\b", r"\bwashington\b", r"\bjayden daniels\b"),
}

SIGNAL_BUCKETS: dict[str, tuple[str, ...]] = {
    "pressure_and_ol": ("pressure", "sack", "blitz", "pass-rush", "overload", "stunt", "stance", "ol "),
    "coverage_and_separation": ("man coverage", "zone", "separation", "contested catch", "open/covered", "cb", "yprr"),
    "run_scheme_and_ypc": ("run concept", "zone rush", "missed tackle", "yards after contact", "badass", "ryoe"),
    "pace_and_quarter_script": ("pace", "seconds per play", "first-quarter", "first half", "second half", "play-caller", "proe"),
    "qb_efficiency_and_cpoe": ("cpoe", "adot", "turnover-worthy", "ball placement", "aggressiveness", "adjusted epa"),
    "leverage_and_situational": ("playoff leverage", "50,000 simulations", "altitude", "elevation", "travel", "rest"),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _verdict_bucket(v: str) -> str:
    u = (v or "").upper().strip()
    if not u:
        return "UNSPECIFIED"
    for head in ("ADOPT", "TEST", "LEARN-ONLY", "WATCH", "CONTEXT-ONLY", "INVENTORIED", "SKIP"):
        if u.startswith(head):
            return head
    return "OTHER"


def ingest_motif_sweep_corpus(repo_root: pathlib.Path = REPO_ROOT) -> dict[str, Any]:
    sweep_dir = repo_root / "docs" / "data-sources" / "research" / "2026-11-14" / "sweep-ingestion"
    jsonl_files = sorted(sweep_dir.glob("*.jsonl"))

    raw_rows = 0
    dedup: dict[tuple[str, str], dict[str, Any]] = {}
    verdict_counts: Counter[str] = Counter()
    lane_counts: Counter[str] = Counter()
    team_signals: dict[str, dict[str, Any]] = {
        tm: {
            "pressure_and_ol_score": 0.0,
            "coverage_and_separation_score": 0.0,
            "run_scheme_and_ypc_score": 0.0,
            "pace_and_quarter_script_score": 0.0,
            "qb_efficiency_and_cpoe_score": 0.0,
            "leverage_and_situational_score": 0.0,
            "signal_hits": 0,
            "recent_nov19_21_highlights": [],
        }
        for tm in sorted(TEAM_ALIAS_PATTERNS.keys())
    }
    mind_feed_records: list[dict[str, Any]] = []

    for fp in jsonl_files:
        for line in fp.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s:
                continue
            raw_rows += 1
            obj = json.loads(s)
            lane = str(obj.get("lane") or obj.get("source_file") or "unknown")
            key = str(obj.get("item_key") or obj.get("title_or_hook") or f"row-{raw_rows}")
            obj["_file"] = fp.name
            dedup[(lane, key)] = obj

    for (lane, key), obj in dedup.items():
        lane_counts[lane] += 1
        v_raw = str(obj.get("verdict") or "")
        vb = _verdict_bucket(v_raw)
        verdict_counts[vb] += 1

        text_blob = " ".join([
            str(obj.get("author") or ""),
            str(obj.get("title_or_hook") or ""),
            str(obj.get("summary") or ""),
            " ".join(obj.get("metrics_or_datasets") or []) if isinstance(obj.get("metrics_or_datasets"), list) else str(obj.get("metrics_or_datasets") or ""),
        ]).lower()

        is_recent = str(obj.get("run_date") or "") >= "2026-11-19"
        weight = 1.0 if vb in ("ADOPT", "TEST") else (0.65 if vb == "LEARN-ONLY" else 0.35)
        if is_recent:
            weight *= 1.5

        matched_teams = [
            tm for tm, pats in TEAM_ALIAS_PATTERNS.items()
            if any(re.search(pat, text_blob) for pat in pats)
        ]
        matched_cats = [
            cat for cat, kws in SIGNAL_BUCKETS.items()
            if any(kw in text_blob for kw in kws)
        ]

        if matched_teams and matched_cats:
            for tm in matched_teams:
                ts = team_signals[tm]
                ts["signal_hits"] += 1
                for cat in matched_cats:
                    ts[f"{cat}_score"] = round(ts[f"{cat}_score"] + weight, 3)
                if is_recent and len(ts["recent_nov19_21_highlights"]) < 6:
                    ts["recent_nov19_21_highlights"].append({
                        "date": obj.get("run_date"),
                        "author": obj.get("author"),
                        "verdict": vb,
                        "title": str(obj.get("title_or_hook") or "")[:140],
                        "categories": matched_cats,
                    })

        if is_recent and vb in ("ADOPT", "TEST", "LEARN-ONLY") and obj.get("title_or_hook"):
            mind_feed_records.append({
                "schema": "gse_mind_feed_v1",
                "ingested_at_utc": _utc_now(),
                "source_provenance": "research_learn_only_motif_sweep",
                "lane": lane,
                "item_key": key,
                "run_date": obj.get("run_date"),
                "author": obj.get("author"),
                "verdict": vb,
                "title": str(obj.get("title_or_hook") or "")[:200],
                "summary": str(obj.get("summary") or "")[:500],
                "teams_mapped": matched_teams,
                "signal_categories": matched_cats,
            })

    summary = {
        "schema": "gse_motif_sweep_week11_signals_v1",
        "generated_at_utc": _utc_now(),
        "provenance_policy": "research_and_learn_only_no_direct_commercial_resale",
        "jsonl_files_count": len(jsonl_files),
        "raw_records_parsed": raw_rows,
        "unique_dedup_records": len(dedup),
        "verdict_bucket_counts": dict(verdict_counts),
        "lane_counts": dict(lane_counts),
        "team_signals": team_signals,
    }
    return summary, mind_feed_records


def main() -> int:
    summary, feed = ingest_motif_sweep_corpus(REPO_ROOT)
    out_json = REPO_ROOT / "data" / "engine" / "motif_sweep_week11_structured_signals_2026_11_21.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    feed_path = REPO_ROOT / "brain" / "feeds" / "2026-11-21" / "motif_sweep_corpus_12353_feed.jsonl"
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    with feed_path.open("w", encoding="utf-8") as f:
        for row in feed:
            f.write(json.dumps(row, ensure_ascii=True) + "\n")

    print(
        f"[MOTIF SWEEP INGESTED] files={summary['jsonl_files_count']} "
        f"raw={summary['raw_records_parsed']} unique={summary['unique_dedup_records']} "
        f"mind_feed_rows={len(feed)} -> {out_json}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
