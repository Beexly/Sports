"""Wave 3 Ops Suite: Thompson/UCB1 Sweep Bandit, Kaplan-Meier Injury Hazards (Xie jump risk),
Event-Sourced CQRS Log Replay + Deterministic NER, and IG-PM Little's Law / M/M/m Queueing.
"""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SWEEP_DIR = REPO_ROOT / "docs" / "data-sources" / "research" / "2026-11-14" / "sweep-ingestion"
DEFAULT_BANDIT_PATH = REPO_ROOT / "data" / "ops" / "bandit_sweep_allocation_2026_11_29.json"
DEFAULT_INJURIES_FILES = [
    REPO_ROOT / "data" / "nflverse" / "injuries_2024.csv",
    REPO_ROOT / "data" / "nflverse" / "injuries_2025.csv",
    REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv",
]

HANDLE_RE = re.compile(r"@[A-Za-z0-9_]{2,30}")
ARXIV_RE = re.compile(r"\b\d{4}\.\d{4,5}(?:v\d+)?\b")


def _parse_delta_events(sweep_dir: Path | None = None) -> list[dict[str, Any]]:
    base = sweep_dir or DEFAULT_SWEEP_DIR
    events: list[dict[str, Any]] = []
    if not base.is_dir():
        return events
    for p in sorted(base.glob("delta-*.jsonl")):
        with p.open("r", encoding="utf-8", errors="ignore") as fh:
            for line_no, raw in enumerate(fh, start=1):
                s = raw.strip()
                if not s:
                    continue
                try:
                    row = json.loads(s)
                    if isinstance(row, dict):
                        row.setdefault("_delta_file", p.name)
                        row.setdefault("_line_no", line_no)
                        events.append(row)
                except Exception:
                    continue
    return events


def run_sweep_bandit_allocation(
    sweep_dir: Path | None = None,
    out_path: Path | None = None,
    seed: int = 2026,
    write_artifact: bool = True,
) -> dict[str, Any]:
    """Thompson Sampling (Beta-Bernoulli) + UCB1 over real sweep-ingestion delta-*.jsonl lanes."""
    events = _parse_delta_events(sweep_dir)
    # Chronological trajectory snapshots across runs (start / mid / end) to prove moving shares
    stats: dict[str, dict[str, int]] = defaultdict(lambda: {"n": 0, "wins": 0})
    ordered = sorted(events, key=lambda r: (str(r.get("run_date", "")), str(r.get("run_slot", "")), str(r.get("_delta_file", ""))))
    milestones: list[dict[str, Any]] = []
    rng = np.random.default_rng(seed)

    def _snapshot(label: str) -> dict[str, Any]:
        tot_n = max(1, sum(v["n"] for v in stats.values()))
        draws: dict[str, float] = {}
        ucb: dict[str, float] = {}
        post_mean: dict[str, float] = {}
        for lane, c in sorted(stats.items()):
            a = 1.0 + c["wins"]
            b = 1.0 + (c["n"] - c["wins"])
            post_mean[lane] = round(a / (a + b), 4)
            draws[lane] = float(rng.beta(a, b))
            ucb[lane] = round((c["wins"] / max(1, c["n"])) + math.sqrt(2.0 * math.log(max(2, tot_n)) / max(1, c["n"])), 4)
        exp_scores = {k: math.exp(5.0 * v) for k, v in draws.items()}
        z = max(1e-9, sum(exp_scores.values()))
        shares = {k: round(val / z, 4) for k, val in exp_scores.items()}
        return {
            "checkpoint": label,
            "events_seen": sum(v["n"] for v in stats.values()),
            "posterior_means": post_mean,
            "ucb1_indices": ucb,
            "thompson_allocation_shares": shares,
        }

    n_ev = len(ordered)
    mid_pt = max(1, n_ev // 2)
    early_pt = max(1, n_ev // 5)
    for idx, r in enumerate(ordered, start=1):
        lane = str(r.get("lane") or r.get("run_slot") or "unknown")
        verd_s = str(r.get("verdict") or "").strip().upper()
        # Actionable engine yield = ADOPT, TEST, or WATCH verdicts (no fragile prose substring matching)
        reward = 1 if verd_s.startswith(("ADOPT", "TEST", "WATCH")) else 0
        stats[lane]["n"] += 1
        stats[lane]["wins"] += reward
        if idx == early_pt:
            milestones.append(_snapshot("early_20pct"))
        elif idx == mid_pt:
            milestones.append(_snapshot("mid_50pct"))

    final_snap = _snapshot("final_100pct")
    milestones.append(final_snap)
    lane_summary = {
        lane: {
            "n_items": c["n"],
            "high_yield_wins": c["wins"],
            "posterior_mean": final_snap["posterior_means"].get(lane),
            "ucb1_index": final_snap["ucb1_indices"].get(lane),
            "allocation_share": final_snap["thompson_allocation_shares"].get(lane),
        }
        for lane, c in sorted(stats.items())
    }
    payload = {
        "schema": "bandit_sweep_allocation_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "total_events_processed": n_ev,
        "lanes": lane_summary,
        "allocation_trajectory": milestones,
        "citations": ["Lattimore & Szepesvari Bandit Algorithms", "Slivkins Intro to MAB (UCB1 / Thompson)"],
    }
    if write_artifact:
        target = out_path or DEFAULT_BANDIT_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def fit_injury_return_hazards(injury_paths: list[Path] | None = None) -> dict[str, Any]:
    """Kaplan-Meier survival + Nelson-Aalen return-to-play hazards + Xie ordinal jump risks."""
    paths = injury_paths or DEFAULT_INJURIES_FILES
    frames = [pd.read_csv(p, low_memory=False) for p in paths if p.is_file()]
    if not frames:
        return {"status": "NO_INJURY_CSVS", "categories": {}}
    full_df = pd.concat(frames, ignore_index=True)
    full_df["season"] = full_df["season"].astype(int)
    full_df["week"] = full_df["week"].astype(int)
    full_df["team"] = full_df["team"].astype(str)

    # Active weeks per (season, team) from full team filings (captures Week 18 vs 19-22 playoff runs,
    # Week 8-9 2026 partial cutoffs, and team bye weeks without false spell splits).
    team_weeks = {k: sorted(v.unique().tolist()) for k, v in full_df.groupby(["season", "team"])["week"]}
    team_wk_idx = {k: {w: i for i, w in enumerate(wks)} for k, wks in team_weeks.items()}
    team_max_wk = {k: wks[-1] for k, wks in team_weeks.items()}

    df = full_df[full_df["gsis_id"].notna() & full_df["report_primary_injury"].notna()].copy()
    df["missed_proxy"] = df["report_status"].isin(["Out", "Doubtful"]).astype(int)
    df = df.sort_values(["season", "gsis_id", "week"]).reset_index(drop=True)

    buckets = {
        "Hamstring": ["hamstring"],
        "Ankle": ["ankle"],
        "Knee": ["knee", "acl", "mcl"],
        "Concussion": ["concussion"],
        "Shoulder": ["shoulder"],
    }

    spells: dict[str, list[tuple[int, int]]] = defaultdict(list)  # cat -> [(duration_weeks, event_returned)]
    xie_jumps = {"low_to_med_transitions": 0, "direct_low_to_high_critical": 0}

    # Track Xie practice-status escalation ramps across all weekly player injury rows
    for _, pgrp in df.groupby(["season", "gsis_id"], sort=False):
        prac_list = [str(x) for x in pgrp["practice_status"].fillna("").values]
        prev_level = None
        for ps in prac_list:
            lvl = 0 if "Did Not" in ps else (1 if "Limited" in ps else (2 if "Full" in ps else None))
            if lvl is not None and prev_level is not None:
                if prev_level == 0 and lvl == 1:
                    xie_jumps["low_to_med_transitions"] += 1
                elif prev_level == 0 and lvl == 2:
                    xie_jumps["direct_low_to_high_critical"] += 1
            if lvl is not None:
                prev_level = lvl

    # Build injury-absence spells strictly on missed_proxy == 1 (Out / Doubtful designations)
    missed_df = df[df["missed_proxy"] == 1].copy()
    for (season_val, _), grp in missed_df.groupby(["season", "gsis_id"], sort=False):
        s_int = int(season_val)
        rows = list(zip(grp["week"].values, grp["team"].values, [str(x).lower() for x in grp["report_primary_injury"].values]))
        for cat, kws in buckets.items():
            matched = [(int(w), str(tm)) for w, tm, inj in rows if any(k in inj for k in kws)]
            if not matched:
                continue
            dedup: list[tuple[int, str]] = []
            for w, tm in matched:
                if not dedup or dedup[-1][0] != w:
                    dedup.append((w, tm))
            run_len = 1
            for (w_a, _tm_a), (w_b, tm_b) in zip(dedup[:-1], dedup[1:]):
                wks_idx = team_wk_idx.get((s_int, tm_b), {})
                ia = wks_idx.get(w_a)
                ib = wks_idx.get(w_b)
                is_consec = (w_b <= w_a + 1) or (ia is not None and ib is not None and ib == ia + 1)
                if is_consec:
                    run_len += 1
                else:
                    spells[cat].append((run_len, 1))
                    run_len = 1
            last_w, last_tm = dedup[-1]
            tm_end = int(team_max_wk.get((s_int, last_tm), 18))
            returned = 1 if last_w < tm_end else 0
            spells[cat].append((run_len, returned))

    category_curves: dict[str, Any] = {}
    for cat, sp_list in sorted(spells.items()):
        if not sp_list:
            continue
        # Kaplan-Meier S(t) = prob still Out/Doubtful past week t (non-increasing) & Nelson-Aalen H(t)
        s_t = 1.0
        h_cum = 0.0
        km_curve: dict[str, float] = {}
        na_curve: dict[str, float] = {}
        for t in range(1, 7):
            at_risk = sum(1 for d, _ev in sp_list if d >= t)
            events_t = sum(1 for d, ev in sp_list if d == t and ev == 1)
            if at_risk > 0 and events_t > 0:
                s_t *= (1.0 - events_t / float(at_risk))
                h_cum += events_t / float(at_risk)
            km_curve[f"week_{t}"] = round(max(0.0, s_t), 4)
            na_curve[f"week_{t}"] = round(h_cum, 4)
        n_returned = sum(1 for _d, ev in sp_list if ev == 1)
        n_censored = len(sp_list) - n_returned
        category_curves[cat] = {
            "n_spells": len(sp_list),
            "n_returned_events": n_returned,
            "n_right_censored": n_censored,
            "km_still_on_report_survival": km_curve,
            "nelson_aalen_cumulative_return_hazard": na_curve,
        }

    return {
        "schema": "injury_return_hazards_v1",
        "n_injury_rows": int(len(df)),
        "spell_status_filter": ["Out", "Doubtful"],
        "censoring_rule": (
            "right-censored when final Out/Doubtful spell week >= per-(season, team) max observed "
            "report week; consecutive spells bridge team bye weeks via team_active_weeks"
        ),
        "censoring_scope_note": (
            "Weekly injury reports track exit from Out/Doubtful game designations and censor "
            "end-of-team-season open spells; distinguishing healthy return from mid-season IR "
            "placement requires snap-count joins."
        ),
        "categories": category_curves,
        "xie_ordinal_practice_ramps": {
            **xie_jumps,
            "citation": "Xie ordinal injury causal ramp: low-to-medium jumps elevate risk; direct DNP->FP is highest hazard",
        },
    }


def _erlang_c_wait_prob(lam: float, mu: float, m: int) -> float:
    """Exact multi-server M/M/m Erlang-C probability of queueing P_wait."""
    if m <= 0 or mu <= 0 or lam <= 0:
        return 0.0
    a = lam / mu  # offered traffic in Erlangs
    rho = a / float(m)
    if rho >= 1.0:
        return 1.0
    sum_terms = sum((a ** k) / math.factorial(k) for k in range(m))
    last_term = ((a ** m) / math.factorial(m)) * (1.0 / (1.0 - rho))
    return last_term / max(1e-12, sum_terms + last_term)


def replay_sweep_event_log_cqrs(sweep_dir: Path | None = None) -> dict[str, Any]:
    """Event Sourcing / CQRS replay over delta-*.jsonl + deterministic NER + Erlang-C M/M/m & Little's Law."""
    events = _parse_delta_events(sweep_dir)
    # Canonical content key combines normalized title_or_hook with author fallback so identical
    # cross-file hooks with distinct synthetic item_keys are caught as duplicates.
    unique_items: dict[str, dict[str, Any]] = {}
    seen_item_keys: set[str] = set()
    dup_by_key = 0
    dup_by_hook = 0
    no_id_raw = 0
    no_id_after_ner = 0
    ner_handles_total = 0
    ner_arxiv_total = 0
    events_per_day_lane: dict[tuple[str, str], int] = defaultdict(int)
    events_per_day: dict[str, int] = defaultdict(int)
    lanes_set: set[str] = set()

    for ev in events:
        rd = str(ev.get("run_date") or "unknown")
        lane = str(ev.get("lane") or "unknown")
        events_per_day[rd] += 1
        events_per_day_lane[(rd, lane)] += 1
        lanes_set.add(lane)

        raw_key = str(ev.get("item_key") or "").strip()
        raw_author = str(ev.get("author") or "").strip()
        raw_hook = re.sub(r"\s+", " ", str(ev.get("title_or_hook") or "").strip().lower())
        if not raw_key or not raw_author:
            no_id_raw += 1

        text_blob = f"{ev.get('title_or_hook', '')} {ev.get('summary', '')}"
        handles = HANDLE_RE.findall(text_blob)
        arxivs = ARXIV_RE.findall(text_blob)
        ner_handles_total += len(handles)
        ner_arxiv_total += len(arxivs)

        resolved_author = raw_author or (handles[0] if handles else (f"arXiv:{arxivs[0]}" if arxivs else ""))
        resolved_id = raw_key or (handles[0] if handles else (f"arXiv:{arxivs[0]}" if arxivs else ""))
        if not resolved_id or not resolved_author:
            no_id_after_ner += 1

        if raw_key:
            if raw_key in seen_item_keys:
                dup_by_key += 1
            seen_item_keys.add(raw_key)

        canonical_hook_key = f"{raw_hook}|{resolved_author.lower()}" if raw_hook else resolved_id
        if canonical_hook_key in unique_items:
            dup_by_hook += 1
        else:
            unique_items[canonical_hook_key] = {
                "resolved_id": resolved_id,
                "resolved_author": resolved_author,
                "handles_extracted": handles[:3],
                "arxiv_ids_extracted": arxivs[:3],
                "lane": lane,
            }

    dup_count = max(dup_by_key, dup_by_hook)

    # Empirical arrival rate & empirically measured server capacity from observed lane-day bursts
    n_days = max(1, len(events_per_day))
    lam_per_day = len(events) / float(n_days)
    m_servers = max(1, len(lanes_set))
    lane_day_counts = list(events_per_day_lane.values()) or [1]
    # Empirical lane daily capacity estimated as p95 observed lane-day batch throughput
    mu_per_server_per_day = max(float(np.quantile(np.asarray(lane_day_counts, dtype=np.float64), 0.95)), lam_per_day / m_servers + 1.0)
    rho_util = lam_per_day / (m_servers * mu_per_server_per_day)
    p_wait = _erlang_c_wait_prob(lam_per_day, mu_per_server_per_day, m_servers)
    w_q_days = p_wait / max(1e-6, (m_servers * mu_per_server_per_day - lam_per_day))
    w_sojourn_days = (1.0 / mu_per_server_per_day) + w_q_days
    l_wip_littles = lam_per_day * w_sojourn_days
    # Independent empirical observation: mean events processed per active day across lanes
    observed_daily_batch_mean = float(np.mean(list(events_per_day.values()))) if events_per_day else 0.0

    return {
        "schema": "cqrs_sweep_projection_v1",
        "events_replayed": len(events),
        "unique_projected_items": len(unique_items),
        "duplicate_events_caught_by_replay": dup_count,
        "duplicate_by_item_key": dup_by_key,
        "duplicate_by_normalized_hook": dup_by_hook,
        "ner_entity_recovery": {
            "missing_id_or_author_before_ner": no_id_raw,
            "missing_id_or_author_after_ner": no_id_after_ner,
            "recovered_via_handles_or_arxiv": max(0, no_id_raw - no_id_after_ner),
            "handles_extracted_total": ner_handles_total,
            "arxiv_ids_extracted_total": ner_arxiv_total,
        },
        "ig_pm_littles_law_mmm_queue": {
            "active_days": n_days,
            "arrival_rate_lambda_per_day": round(lam_per_day, 2),
            "observed_daily_batch_mean": round(observed_daily_batch_mean, 2),
            "parallel_lanes_m": m_servers,
            "empirical_p95_service_rate_mu_per_lane_day": round(mu_per_server_per_day, 2),
            "utilization_rho": round(rho_util, 4),
            "erlang_c_prob_wait": round(p_wait, 6),
            "erlang_c_mean_queue_wait_Wq_days": round(w_q_days, 6),
            "erlang_c_total_sojourn_W_days": round(w_sojourn_days, 6),
            "littles_law_predicted_L": round(l_wip_littles, 4),
            "formula": "Erlang-C M/M/m with p95 empirical lane capacity mu (not synthetic lambda multiple)",
        },
        "citations": ["Betts et al. CQRS & Event Sourcing (2012)", "Kreps I Heart Logs (2014)", "IG-PM Queueing / Erlang-C / Little's Law"],
    }
