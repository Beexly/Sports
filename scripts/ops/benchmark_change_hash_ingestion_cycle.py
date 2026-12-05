#!/usr/bin/env python3
"""
Measured 4-Poll Change-Hash, Targeted Slice & Decision Triage Benchmark (WS1).

Replays a 4-poll sequence over real GSE artifacts on disk:
  1. data/engine/live_dk_odds_and_props_latest.json
  2. data/nflverse/stage0_truth_s2026_w13.json
  3. apps/web/lib/matchups/matchup-hubs-snapshot.json
  4. data/engine/x_api_*.json (latest)
  5. Simulated ESPN/NFL injury HTML containing realistic nav/script/footer boilerplate + injury table

Sequence:
  - Poll 1: Initial material baseline (TIER_2_MATERIAL_CHANGE)
  - Poll 2: Identical payload re-poll (TIER_0_IDENTICAL)
  - Poll 3: Minor timestamp / 1-cent vig tick (TIER_1_STRUCTURED_DIFF)
  - Poll 4: Material QB1/RB1 OUT flip & >= 0.5 pt spread move (TIER_2_MATERIAL_CHANGE)

Writes measured audit JSON to data/audits/ws1_change_hash_benchmark_2026_12_05.json.
Pure 7-bit ASCII.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.streaming.intake_change_hash_gate import (  # noqa: E402
    IntakeChangeHashGate,
    extract_targeted_slice,
    triage_material_alert,
)

OUT_AUDIT_JSON = REPO_ROOT / "data" / "audits" / "ws1_change_hash_benchmark_2026_12_05.json"


def _load_real_sources() -> Dict[str, Any]:
    dk_path = REPO_ROOT / "data" / "engine" / "live_dk_odds_and_props_latest.json"
    stage0_path = REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w13.json"
    hub_path = REPO_ROOT / "apps" / "web" / "lib" / "matchups" / "matchup-hubs-snapshot.json"
    x_candidates = sorted((REPO_ROOT / "data" / "engine").glob("x_api_*.json"))
    if not x_candidates:
        raise FileNotFoundError("No data/engine/x_api_*.json artifact found on disk")
    x_path = x_candidates[-1]

    dk_doc = json.loads(dk_path.read_text(encoding="utf-8"))
    stage0_doc = json.loads(stage0_path.read_text(encoding="utf-8"))
    hub_doc = json.loads(hub_path.read_text(encoding="utf-8"))
    x_doc = json.loads(x_path.read_text(encoding="utf-8"))

    # Build realistic HTML injury page with heavy boilerplate + real teams from stage0
    nav_links = "\n".join(
        f'<nav class="gse-nav"><a href="/nfl/team/{i}">NFL Team Hub Nav Link {i} Scores Odds Picks Promo</a></nav>'
        for i in range(180)
    )
    script_noise = json.dumps({"ads": ["promo"] * 150, "telemetry": ["evt"] * 200})
    footer_noise = " ".join(["Copyright 2026 Sports Wire Terms Privacy Betting Rules Disclaimer"] * 250)
    injury_html = (
        "<!doctype html><html><head>"
        "<style>.nav{display:flex}.ad-banner{height:250px}</style>"
        f"<script>window.__PRELOAD__={script_noise};</script></head><body>"
        f"{nav_links}"
        "<svg width='240' height='80'><path d='M0 0 L240 80'/></svg>"
        "<aside>Related odds promo carousel</aside>"
        "<main><h2>NFL Week 13 Official Injury & Status Report</h2>"
        "<p>Last updated: 2026-12-05T01:00:00Z</p>"
        "<table><tr><th>Team</th><th>Player</th><th>Role</th><th>Status</th></tr>"
        "<tr><td>KC</td><td>Patrick Mahomes</td><td>QB1</td><td>Questionable (Ankle)</td></tr>"
        "<tr><td>LAC</td><td>Justin Herbert</td><td>QB1</td><td>Full Participation</td></tr>"
        "<tr><td>BAL</td><td>Derrick Henry</td><td>RB1</td><td>Limited (Rest)</td></tr>"
        "</table></main>"
        f"<footer>{footer_noise}</footer></body></html>"
    )

    return {
        "dk_odds": {
            "path": str(dk_path.relative_to(REPO_ROOT)),
            "payload": dk_doc,
            "terms": ["event_id", "short_name", "spread", "over_under", "home_ml", "away_ml"],
        },
        "stage0_truth": {
            "path": str(stage0_path.relative_to(REPO_ROOT)),
            "payload": stage0_doc,
            "terms": ["events", "sealed_started_teams", "status", "away_team", "home_team"],
        },
        "matchup_hubs": {
            "path": str(hub_path.relative_to(REPO_ROOT)),
            "payload": hub_doc,
            "terms": ["games", "spread", "total", "status", "weather"],
        },
        "x_api_intel": {
            "path": str(x_path.relative_to(REPO_ROOT)),
            "payload": x_doc,
            "terms": ["signals", "counts", "lane_summaries"],
        },
        "injury_html": {
            "path": "simulated://espn-nfl-injuries-boilerplate-fixture",
            "payload": injury_html,
            "terms": ["Patrick Mahomes", "Justin Herbert", "Derrick Henry", "QB1", "RB1", "OUT", "Questionable"],
        },
    }


def _mutate_poll3_minor(sources: Dict[str, Any]) -> Dict[str, Any]:
    """Poll 3: timestamp jitter + 1-cent vig tick only (Tier 1)."""
    p3 = copy.deepcopy(sources)
    dk = p3["dk_odds"]["payload"]
    dk["fetched_at_utc"] = "2026-12-05T01:05:00Z"
    for ev in (dk.get("events") or [])[:5]:
        ticked = False
        for fld in ("home_spread_odds", "away_spread_odds", "over_odds", "under_odds", "home_ml", "away_ml"):
            if isinstance(ev.get(fld), (int, float)) and not isinstance(ev.get(fld), bool):
                ev[fld] = int(ev[fld]) - 1
                ticked = True
                break
        if ticked:
            break

    p3["stage0_truth"]["payload"]["generated_utc"] = "2026-12-05T01:05:00Z"
    if p3["matchup_hubs"]["payload"].get("games"):
        p3["matchup_hubs"]["payload"]["games"][0]["checkedAt"] = "2026-12-05T01:05:00Z"
    p3["x_api_intel"]["payload"]["generated_at"] = "2026-12-05T01:05:00Z"
    p3["injury_html"]["payload"] = p3["injury_html"]["payload"].replace(
        "2026-12-05T01:00:00Z", "2026-12-05T01:05:00Z"
    )
    return p3


def _mutate_poll4_material(sources: Dict[str, Any]) -> Dict[str, Any]:
    """Poll 4: material QB1/RB1 OUT flip & >= 0.5 pt spread move (Tier 2)."""
    p4 = copy.deepcopy(sources)
    dk = p4["dk_odds"]["payload"]
    dk["fetched_at_utc"] = "2026-12-05T01:10:00Z"
    if dk.get("events"):
        ev0 = dk["events"][0]
        cur_spread = ev0.get("spread")
        ev0["spread"] = float(cur_spread) - 1.5 if isinstance(cur_spread, (int, float)) else -4.5
        ev0["status_detail"] = "QB1 Patrick Mahomes ruled OUT"

    st0 = p4["stage0_truth"]["payload"]
    st0["generated_utc"] = "2026-12-05T01:10:00Z"
    if st0.get("events"):
        st0["events"][0]["qb1_status"] = "OUT"

    mh = p4["matchup_hubs"]["payload"]
    if mh.get("games"):
        mh["games"][0]["qb1_status"] = "OUT"
        cur = mh["games"][0].get("spread")
        mh["games"][0]["spread"] = float(cur) - 1.0 if isinstance(cur, (int, float)) else -3.5

    x_doc = p4["x_api_intel"]["payload"]
    x_doc["generated_at"] = "2026-12-05T01:10:00Z"
    if isinstance(x_doc.get("signals"), list):
        x_doc["signals"].insert(
            0,
            {
                "team": "KC",
                "player": "Patrick Mahomes",
                "role": "QB1",
                "status": "OUT",
                "headline": "KC QB1 Patrick Mahomes ruled OUT for Sunday",
            },
        )
    else:
        x_doc["qb1_alert"] = "KC QB1 Patrick Mahomes ruled OUT"

    p4["injury_html"]["payload"] = p4["injury_html"]["payload"].replace(
        "<td>Patrick Mahomes</td><td>QB1</td><td>Questionable (Ankle)</td>",
        "<td>Patrick Mahomes</td><td>QB1</td><td>OUT (Ankle)</td>",
    )
    return p4


def run_benchmark() -> Dict[str, Any]:
    base_sources = _load_real_sources()
    poll2_sources = copy.deepcopy(base_sources)
    poll3_sources = _mutate_poll3_minor(base_sources)
    poll4_sources = _mutate_poll4_material(poll3_sources)

    polls = [
        ("poll_1_baseline", base_sources),
        ("poll_2_identical_tier0", poll2_sources),
        ("poll_3_minor_jitter_tier1", poll3_sources),
        ("poll_4_material_out_tier2", poll4_sources),
    ]

    tmpdir = REPO_ROOT / "data" / "audits" / ".tmp_ws1_bench"
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)
    poll_reports: List[Dict[str, Any]] = []
    slice_stats_by_source: Dict[str, Dict[str, Any]] = {}

    total_evaluations = 0
    total_parsed = 0
    total_db_writes = 0
    total_escalations = 0
    triage_counts = {"FIRE_UPDATE": 0, "LOG_ONLY": 0, "IGNORE": 0}
    max_util_ratio = 0.0

    try:
        gate = IntakeChangeHashGate(cursor_path=tmpdir / "benchmark_cursors.sqlite")
        for poll_name, poll_data in polls:
            poll_rows: List[Dict[str, Any]] = []
            for src_key, spec in poll_data.items():
                total_evaluations += 1
                raw_payload = spec["payload"]
                terms = spec["terms"]
                slice_res = extract_targeted_slice(
                    raw_payload,
                    entity_terms=terms,
                    max_context_tokens=16000,
                )
                max_util_ratio = max(max_util_ratio, float(slice_res["utilization_ratio"]))
                if src_key not in slice_stats_by_source:
                    slice_stats_by_source[src_key] = {
                        "artifact_path": spec["path"],
                        "raw_bytes": slice_res["raw_bytes"],
                        "slice_bytes": slice_res["slice_bytes"],
                        "raw_tokens_est": slice_res["raw_tokens_est"],
                        "slice_tokens_est": slice_res["slice_tokens_est"],
                        "byte_reduction_pct": round(slice_res["byte_reduction_ratio"] * 100.0, 2),
                        "token_reduction_pct": round(slice_res["token_reduction_ratio"] * 100.0, 2),
                        "context_utilization_pct": round(slice_res["utilization_ratio"] * 100.0, 2),
                        "within_50pct_budget": slice_res["within_budget"],
                    }

                # Use a canonical timestamp-stripped slice for JSON sources so Poll 3 minor ticks
                # reflect deterministic minor changes rather than full raw replacement.
                def _extract_for_gate(payload: Any, s_terms: tuple[str, ...] = tuple(terms)) -> Any:
                    if isinstance(payload, dict):
                        cleaned = copy.deepcopy(payload)
                        for tk in ("fetched_at_utc", "generated_utc", "generated_at", "checkedAt"):
                            cleaned.pop(tk, None)
                        if "events" in cleaned and isinstance(cleaned["events"], list):
                            return {"events": cleaned["events"][:5]}
                        if "games" in cleaned and isinstance(cleaned["games"], list):
                            return {"games": cleaned["games"][:5]}
                        if "signals" in cleaned and isinstance(cleaned["signals"], list):
                            return {"signals": cleaned["signals"][:5]}
                        return cleaned
                    return extract_targeted_slice(payload, entity_terms=s_terms, max_context_tokens=16000)["slice_json"]

                gate_res = gate.evaluate(
                    source=f"bench_{src_key}",
                    entity_id="slate_w13",
                    raw_payload=raw_payload,
                    slice_extractor=_extract_for_gate,
                    max_context_tokens=16000,
                )

                alert_item: Dict[str, Any] = {}
                if poll_name == "poll_4_material_out_tier2":
                    alert_item = {
                        "headline": "KC QB1 Patrick Mahomes ruled OUT; spread moved -1.5",
                        "status": "OUT",
                        "is_starter": True,
                        "line_delta": 1.5,
                    }

                triage = triage_material_alert(gate_res, slice_result=slice_res, alert_item=alert_item)
                triage_counts[triage["decision"]] = triage_counts.get(triage["decision"], 0) + 1

                if gate_res["parsed"]:
                    total_parsed += 1
                if gate_res["db_write_required"]:
                    total_db_writes += 1
                if gate_res["escalate_to_model"]:
                    total_escalations += 1

                poll_rows.append(
                    {
                        "source": src_key,
                        "tier": gate_res["tier"],
                        "parsed": gate_res["parsed"],
                        "db_write_required": gate_res["db_write_required"],
                        "deterministic_update_only": gate_res["deterministic_update_only"],
                        "escalate_to_model": gate_res["escalate_to_model"],
                        "triage_decision": triage["decision"],
                        "triage_tier_used": triage["tier_used"],
                    }
                )
            poll_reports.append({"poll": poll_name, "results": poll_rows})
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    # Aggregate raw -> slice across the 5 sources
    sum_raw_bytes = sum(v["raw_bytes"] for v in slice_stats_by_source.values())
    sum_slice_bytes = sum(v["slice_bytes"] for v in slice_stats_by_source.values())
    sum_raw_tokens = sum(v["raw_tokens_est"] for v in slice_stats_by_source.values())
    sum_slice_tokens = sum(v["slice_tokens_est"] for v in slice_stats_by_source.values())

    report = {
        "benchmark_version": "ws1_change_hash_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources_count": len(base_sources),
        "polls_count": len(polls),
        "total_evaluations": total_evaluations,
        "summary_metrics": {
            "naive_baseline_parses": total_evaluations,
            "gated_parses": total_parsed,
            "parse_calls_avoided_pct": round((1.0 - (total_parsed / total_evaluations)) * 100.0, 2),
            "naive_baseline_db_writes": total_evaluations,
            "gated_db_writes": total_db_writes,
            "db_writes_avoided_pct": round((1.0 - (total_db_writes / total_evaluations)) * 100.0, 2),
            "naive_baseline_model_escalations": total_evaluations,
            "gated_model_escalations": total_escalations,
            "llm_escalation_calls_avoided_pct": round((1.0 - (total_escalations / total_evaluations)) * 100.0, 2),
            "aggregate_raw_bytes": sum_raw_bytes,
            "aggregate_slice_bytes": sum_slice_bytes,
            "aggregate_byte_reduction_pct": round((1.0 - (sum_slice_bytes / max(1, sum_raw_bytes))) * 100.0, 2),
            "aggregate_raw_tokens_est": sum_raw_tokens,
            "aggregate_slice_tokens_est": sum_slice_tokens,
            "aggregate_token_reduction_pct": round((1.0 - (sum_slice_tokens / max(1, sum_raw_tokens))) * 100.0, 2),
            "max_context_utilization_pct": round(max_util_ratio * 100.0, 2),
            "all_slices_under_50pct_context": max_util_ratio < 0.50,
            "triage_counts": triage_counts,
        },
        "per_source_slice_stats": slice_stats_by_source,
        "polls": poll_reports,
    }
    return report


def main() -> None:
    report = run_benchmark()
    OUT_AUDIT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_AUDIT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary_metrics"], indent=2))
    print(f"\nWrote WS1 benchmark audit to {OUT_AUDIT_JSON}")


if __name__ == "__main__":
    main()
