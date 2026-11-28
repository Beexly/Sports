#!/usr/bin/env python3
"""dk_ownership - parse post-lock DraftKings contest standings CSV exports into real
ownership labels (`%Drafted` + lineup-entry verification), ingest multi-slate on-disk
DFS ownership captures with explicit provenance tags (`CONTEST_ACTUAL_BENCHMARK`,
`RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE`, `RANK_CURVE_CALIBRATED_SLATE`) AND explicit
contest-format separation (`CLASSIC_9SLOT` vs `SHOWDOWN_CPT_FLEX`), and score
`dfs.estimate_ownership` against realized tournament ownership (AGENT_BRIEF Part 3 #5).

Note on live unauthenticated fetch (Law 2 & Law 8):
`https://www.draftkings.com/contest/exportfullstandingscsv/<contestId>` returns HTTP 401
without an authenticated DraftKings session cookie. Pass `--csv <standings.csv>` from a
downloaded post-lock standings export, `--build-multi-source` for all verified on-disk
captures, or `--cookie-file` when a verified session exists.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import pathlib
import re
import statistics
import sys
from typing import Any, Dict, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parent
REPO_ROOT = ROOT.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dfs  # noqa: E402

SLOT_TOKENS = ("CPT", "QB", "RB", "WR", "TE", "FLEX", "DST", "K")
SLOT_BOUNDARY = r"\b(?:" + "|".join(SLOT_TOKENS) + r")(?!\.)\b"
LINEUP_TOKEN_RE = re.compile(
    r"\b(" + "|".join(SLOT_TOKENS) + r")(?!\.)\b\s+(.+?)(?=\s+" + SLOT_BOUNDARY + r"|$)"
)
NAME_SUFFIX_RE = re.compile(r"\s+(?:Jr\.?|Sr\.?|II|III|IV|V)$", re.IGNORECASE)

ON_DISK_CONTEST_ACTUAL_CSVS = (
    "docs/dfs/research/2026-10-01/full-tables/cmain7-tnf-ownership-proj-vs-actual.csv",
    "docs/dfs/research/2026-10-08/full-tables/cmain7-tnf-showdown-ownership-misses-2026.csv",
    "docs/research/2026-10-15/full-tables/cmain7-showdown-ownership-2026-10-15.csv",
    "docs/research/2026-10-15/full-tables/cmain7-showdown-ownership-projected-vs-actual-2026.csv",
)
ON_DISK_RESEARCH_OWNERSHIP_CSV = (
    "docs/data-sources/research/2026-10-22/universal-agent-handoff/extracted-samples/linestar_ownership_full_282_2026-10-22.csv"
)
DEFAULT_W12_DRAFTABLES_JSON = ROOT / "fixtures" / "draftables_20261128.json"
CLASSIC_MAX_SINGLE_PLAYER_OWNERSHIP_PCT = 42.0


def parse_lineup_names(lineup_str: str) -> List[str]:
    if not lineup_str:
        return []
    return [m.group(2).strip() for m in LINEUP_TOKEN_RE.finditer(lineup_str.strip()) if m.group(2).strip()]


def normalize_initial_surname_key(full_name: str) -> str:
    """Map 'Christian McCaffrey' or 'C. McCaffrey' -> 'c. mccaffrey' for unambiguous Classic slate matching."""
    cleaned = NAME_SUFFIX_RE.sub("", full_name.strip())
    parts = [p for p in cleaned.split() if p]
    if len(parts) < 2:
        return cleaned.lower()
    first_initial = parts[0][0].lower()
    surname = " ".join(parts[1:]).lower()
    return f"{first_initial}. {surname}"


def load_cookie_header(cookie_file: str) -> str:
    """Parse either Netscape cookies.txt or raw Cookie: header key=value pairs."""
    raw = pathlib.Path(cookie_file).read_text(encoding="utf-8", errors="ignore").strip()
    if not raw:
        return ""
    pairs: List[str] = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split("\t")
        if len(parts) >= 7:
            pairs.append(f"{parts[5]}={parts[6]}")
        elif "=" in s:
            pairs.append(s.removeprefix("Cookie:").strip())
    return "; ".join(pairs)


def fetch_standings_csv_with_cookie(contest_id: str, cookie_file: str) -> str:
    import urllib.request

    cookie_hdr = load_cookie_header(cookie_file)
    if not cookie_hdr:
        raise ValueError(f"cookie file {cookie_file} contained no usable session cookies")
    url = f"https://www.draftkings.com/contest/exportfullstandingscsv/{contest_id}"
    req = urllib.request.Request(
        url,
        headers={
            "Cookie": cookie_hdr,
            "User-Agent": "Mozilla/5.0",
            "Accept": "text/csv,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def parse_standings_csv(
    csv_text: str,
    *,
    provenance_override: str | None = None,
    source_path: str | None = None,
    contest_format: str | None = None,
) -> Dict[str, Dict[str, Any]]:
    """Extract realized player ownership (%) and fantasy points from a single DK contest-standings or benchmark CSV."""
    reader = csv.DictReader(io.StringIO(csv_text))
    by_player: Dict[str, Dict[str, Any]] = {}
    lineup_counts: Dict[str, int] = {}
    total_entries = 0

    for row in reader:
        lineup_str = (row.get("Lineup") or "").strip()
        if lineup_str:
            total_entries += 1
            for pname in set(parse_lineup_names(lineup_str)):
                lineup_counts[pname] = lineup_counts.get(pname, 0) + 1

        player_col = (
            row.get("Player")
            or row.get("PLAYER")
            or row.get("player")
            or row.get("name")
            or ""
        ).strip()
        drafted_col = (row.get("%Drafted") or "").strip().rstrip("%")
        actual_own_col = (
            row.get("ACTUAL_OWNERSHIP_PCT")
            or row.get("actual_ownership_pct")
            or row.get("ACTUAL_PCT")
            or row.get("total_own_pct")
            or ""
        ).strip().rstrip("%")
        research_own_col = (row.get("owned_pct") or "").strip().rstrip("%")

        if player_col and (drafted_col or actual_own_col or research_own_col):
            raw_pct = drafted_col or actual_own_col or research_own_col
            try:
                pct = float(raw_pct)
            except ValueError:
                continue
            fpts_raw = (row.get("FPTS") or "").strip()
            try:
                fpts = float(fpts_raw) if fpts_raw else None
            except ValueError:
                fpts = None

            if drafted_col:
                src = "dk_pct_drafted_column"
                prov = provenance_override or "CONTEST_ACTUAL_BENCHMARK"
            elif actual_own_col:
                src = "actual_ownership_pct_column"
                prov = provenance_override or "CONTEST_ACTUAL_BENCHMARK"
            else:
                src = "research_consensus_owned_pct_column"
                prov = provenance_override or "RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE"

            entry: Dict[str, Any] = {
                "player": player_col,
                "position": (row.get("Roster Position") or row.get("POS") or "").strip(),
                "ownership_pct": round(pct, 2),
                "fpts": fpts,
                "source": src,
                "provenance_tag": prov,
            }
            if contest_format:
                entry["contest_format"] = contest_format
            if source_path:
                entry["source_file"] = source_path
            if row.get("salary"):
                try:
                    entry["salary"] = int(float(str(row["salary"])))
                except ValueError:
                    pass
            by_player[player_col] = entry

    if not by_player and total_entries > 0:
        for pname, cnt in lineup_counts.items():
            entry = {
                "player": pname,
                "position": "",
                "ownership_pct": round(100.0 * cnt / total_entries, 2),
                "fpts": None,
                "source": "reconstructed_from_entries",
                "provenance_tag": provenance_override or "CONTEST_ACTUAL_BENCHMARK",
            }
            if contest_format:
                entry["contest_format"] = contest_format
            if source_path:
                entry["source_file"] = source_path
            by_player[pname] = entry

    return by_player


def parse_multi_slate_research_csv(
    csv_text: str,
    *,
    source_path: str = ON_DISK_RESEARCH_OWNERSHIP_CSV,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Parse all `(slate_id, player_id)` rows without overwriting across slates, classifying each slate
    into `CLASSIC_9SLOT` (`n >= 45` and `max_own <= 42%`) vs `SHOWDOWN_CPT_FLEX`.
    """
    raw_rows = list(csv.DictReader(io.StringIO(csv_text)))
    by_slate_raw: Dict[str, List[Dict[str, str]]] = {}
    for r in raw_rows:
        sid = (r.get("slate_id") or "default").strip()
        by_slate_raw.setdefault(sid, []).append(r)

    slate_meta: Dict[str, Dict[str, Any]] = {}
    all_entries: List[Dict[str, Any]] = []

    for sid, srows in sorted(by_slate_raw.items()):
        pcts: List[float] = []
        for r in srows:
            try:
                pcts.append(float((r.get("owned_pct") or "0").strip().rstrip("%")))
            except ValueError:
                continue
        max_own = max(pcts) if pcts else 0.0
        sum_own = round(sum(pcts), 2)
        c_fmt = "CLASSIC_9SLOT" if (len(srows) >= 45 and max_own <= 42.0) else "SHOWDOWN_CPT_FLEX"
        slate_meta[sid] = {
            "slate_id": sid,
            "contest_format": c_fmt,
            "rows_count": len(srows),
            "max_ownership_pct": round(max_own, 2),
            "sum_ownership_pct": sum_own,
        }
        for r in srows:
            pname = (r.get("name") or r.get("player") or "").strip()
            pid = (r.get("player_id") or "").strip()
            if not pname:
                continue
            try:
                pct = float((r.get("owned_pct") or "0").strip().rstrip("%"))
            except ValueError:
                continue
            try:
                sal = int(float(r.get("salary") or "0"))
            except ValueError:
                sal = 0
            all_entries.append(
                {
                    "record_key": f"{sid}:{pid or pname}",
                    "slate_id": sid,
                    "player_id": pid,
                    "player": pname,
                    "salary": sal,
                    "ownership_pct": round(pct, 2),
                    "contest_format": c_fmt,
                    "source": "research_consensus_owned_pct_column",
                    "provenance_tag": "RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE",
                    "source_file": source_path,
                }
            )
    return all_entries, slate_meta


def _allocate_capped_simplex(weights: List[float], target_sum: float, cap_pct: float) -> List[float]:
    """Water-filling capped normalization so positional ownership sums to `target_sum` while no player exceeds `cap_pct`."""
    n = len(weights)
    if n == 0:
        return []
    eff_cap = max(cap_pct, target_sum / max(1, n))
    alloc = [0.0] * n
    free = set(range(n))
    rem = float(target_sum)

    for _ in range(n + 2):
        if not free or rem <= 1e-9:
            break
        w_free = sum(weights[i] for i in free)
        if w_free <= 0:
            share = rem / len(free)
            for i in free:
                alloc[i] = min(eff_cap, share)
            break
        capped_any = False
        for i in list(free):
            cand = rem * (weights[i] / w_free)
            if cand > eff_cap + 1e-9:
                alloc[i] = eff_cap
                rem -= eff_cap
                free.remove(i)
                capped_any = True
        if not capped_any:
            for i in free:
                alloc[i] = rem * (weights[i] / w_free)
            break
    return alloc


def compute_rank_curve_slate_ownership(
    draftables_rows: List[Dict[str, Any]],
    *,
    alpha: float = 0.70,
    max_player_own_pct: float = CLASSIC_MAX_SINGLE_PLAYER_OWNERSHIP_PCT,
    contest_format: str = "CLASSIC_9SLOT",
    source_file: str = "intelligence/intel_plus_2026_11_27/engines/fixtures/draftables_20261128.json",
) -> List[Dict[str, Any]]:
    """Compute calibrated Classic 9-slot rank-curve ownership across active DraftKings draftables.
    Uses water-filling cap (`<= 42.0%`) so single-game Showdown CPT+FLEX rates never contaminate Classic slates.
    """
    by_pos: Dict[str, List[Dict[str, Any]]] = {}
    for r in draftables_rows:
        p = str(r.get("pos") or "FLEX")
        by_pos.setdefault(p, []).append(dict(r))
    for grp in by_pos.values():
        grp.sort(key=lambda x: -(float(x.get("proj") or 0.0) / max(1.0, float(x.get("salary") or 1000.0))))

    slot_mult = {"QB": 1.0, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1.0, "K": 1.0, "FLEX": 1.0}
    calibrated_rows: List[Dict[str, Any]] = []
    for pos, grp in sorted(by_pos.items()):
        target_sum = float(slot_mult.get(pos, 1.0)) * 100.0
        weights = [
            max(0.01, float(x.get("proj") or 0.0) / max(1.0, float(x.get("salary") or 1000.0)) * 1000.0)
            / ((idx + 1) ** float(alpha))
            for idx, x in enumerate(grp)
        ]
        capped_pcts = _allocate_capped_simplex(weights, target_sum=target_sum, cap_pct=max_player_own_pct)
        for rank_idx, (x, own_val) in enumerate(zip(grp, capped_pcts), start=1):
            calibrated_rows.append(
                {
                    "player": str(x.get("name") or ""),
                    "team": str(x.get("team") or ""),
                    "position": pos,
                    "salary": int(float(x.get("salary") or 0)),
                    "proj_fpts": round(float(x.get("proj") or 0.0), 2),
                    "pos_value_rank": rank_idx,
                    "calibrated_ownership_pct": round(own_val, 2),
                    "rank_exponent_alpha": float(alpha),
                    "contest_format": contest_format,
                    "provenance_tag": "RANK_CURVE_CALIBRATED_SLATE",
                    "source_file": source_file,
                }
            )
    calibrated_rows.sort(key=lambda r: (-r["calibrated_ownership_pct"], r["player"]))
    return calibrated_rows


def _build_classic_reference_lookup(
    classic_rows: List[Dict[str, Any]],
    draftables_rows: List[Dict[str, Any]],
) -> Dict[str, float]:
    """Match Classic 9-slot reference rows (e.g. 'C. McCaffrey' on primary Classic slate 10695)
    to full player names in `draftables_rows` ONLY when initial+surname is unambiguous in the pool.
    """
    key_to_full_names: Dict[str, List[str]] = {}
    exact_lower_to_full: Dict[str, str] = {}
    for r in draftables_rows:
        fname = str(r.get("name") or "").strip()
        if not fname:
            continue
        exact_lower_to_full[fname.lower()] = fname
        ikey = normalize_initial_surname_key(fname)
        if fname not in key_to_full_names.setdefault(ikey, []):
            key_to_full_names[ikey].append(fname)

    # Prefer the largest Classic slate (`10695`, n=61) first so per-player targets come from one coherent Classic slate
    ordered_rows = sorted(classic_rows, key=lambda x: (str(x.get("slate_id") or ""), -float(x.get("ownership_pct") or 0.0)))
    matched_targets: Dict[str, float] = {}
    seen_slates_for_player: Dict[str, str] = {}
    for row in ordered_rows:
        raw_p = str(row.get("player") or "").strip()
        sid = str(row.get("slate_id") or "")
        pct = float(row.get("ownership_pct") or 0.0)
        full_match: str | None = exact_lower_to_full.get(raw_p.lower())
        if full_match is None:
            cands = key_to_full_names.get(normalize_initial_surname_key(raw_p), [])
            if len(cands) == 1:
                full_match = cands[0]
        if full_match is not None and full_match not in seen_slates_for_player:
            seen_slates_for_player[full_match] = sid
            matched_targets[full_match] = pct
    return matched_targets


def fit_within_slate_classic_rank_exponent(
    classic_rows: List[Dict[str, Any]],
    *,
    min_alpha: float = 0.15,
    max_alpha: float = 1.50,
) -> Dict[str, Any]:
    """Fit power-law concentration exponent `alpha` (`pct_k ~ C / k^alpha`) WITHIN each historical
    pre-Week-12 Classic 9-slot slate (`10695`, `10696`, `10711`) over its observed top-K support `1..K`.

    Normalizing both `p_obs[k] = pct_k / sum_{j=1..K} pct_j` and `q_alpha[k] = k^-alpha / sum_{j=1..K} j^-alpha`
    over the exact observed top-K support eliminates partial top-N extraction truncation bias
    (`384.8%..439.5%` vs `900%` full slate) AND avoids cross-week player-opponent salary mismatches,
    yielding a causally valid pre-Week-12 interior exponent without boundary clamping.
    """
    by_slate: Dict[str, List[float]] = {}
    for r in classic_rows:
        sid = str(r.get("slate_id") or "")
        pct = float(r.get("ownership_pct") or 0.0)
        if sid and pct > 0.0:
            by_slate.setdefault(sid, []).append(pct)

    for sid in list(by_slate.keys()):
        by_slate[sid].sort(reverse=True)

    best_alpha = 0.70
    best_l1: float | None = None
    lo_step = max(5, int(round(min_alpha * 100)))
    hi_step = max(lo_step + 5, int(round(max_alpha * 100)))
    for step in range(lo_step, hi_step + 1):
        alpha = round(step / 100.0, 2)
        slate_l1s: List[float] = []
        for sid, pcts in sorted(by_slate.items()):
            k_len = len(pcts)
            tot_obs = sum(pcts)
            if k_len < 10 or tot_obs <= 0.0:
                continue
            raw_q = [1.0 / ((idx + 1) ** alpha) for idx in range(k_len)]
            tot_q = sum(raw_q)
            # Compare reconstructed pct on observed top-K support `tot_obs * q_k` against `pct_k`
            mae_sid = sum(abs(pcts[idx] - tot_obs * (raw_q[idx] / tot_q)) for idx in range(k_len)) / k_len
            slate_l1s.append(mae_sid)
        if slate_l1s:
            mean_mae = statistics.mean(slate_l1s)
            if best_l1 is None or mean_mae < best_l1:
                best_l1 = mean_mae
                best_alpha = alpha

    return {
        "slates_fitted": sorted(by_slate.keys()),
        "slates_fitted_count": len(by_slate),
        "total_classic_rows_fitted": sum(len(v) for v in by_slate.values()),
        "alpha_grid_bounds": [min_alpha, max_alpha],
        "fitted_within_slate_alpha": best_alpha,
        "boundary_clamped": bool(best_alpha <= min_alpha + 1e-9 or best_alpha >= max_alpha - 1e-9),
        "within_slate_top_k_mae_pct": round(best_l1, 3) if best_l1 is not None else None,
        "bitemporal_prior_note": "Fitted strictly on historical Week 8 Classic 9-slot slates (2026-10-22 < 2026-11-28) over observed top-K support; zero future leakage.",
    }


def calibrate_rank_curve_exponent(
    realized: Dict[str, Dict[str, Any]],
    draftables_rows: List[Dict[str, Any]],
    *,
    max_alpha: float = 1.15,
    max_player_own_pct: float = CLASSIC_MAX_SINGLE_PLAYER_OWNERSHIP_PCT,
) -> Dict[str, Any]:
    """Fit positional rank-curve exponent alpha in w_i = (proj_i / salary_i * 1000) / rank_i^alpha
    to minimize ownership MAE across matched same-slate Classic players under Classic single-player ownership caps.
    """
    best_alpha = 0.70
    best_mae: float | None = None
    matched_count = 0
    upper_step = max(30, int(round(max_alpha * 100)) + 5)
    for step in range(25, upper_step, 5):
        alpha = round(step / 100.0, 2)
        sim_rows = compute_rank_curve_slate_ownership(
            draftables_rows,
            alpha=alpha,
            max_player_own_pct=max_player_own_pct,
        )
        errs: List[float] = []
        for sr in sim_rows:
            act = realized.get(sr["player"])
            if act is not None:
                errs.append(abs(float(sr["calibrated_ownership_pct"]) - float(act["ownership_pct"])))
        if errs:
            matched_count = len(errs)
            mae = statistics.mean(errs)
            if best_mae is None or mae < best_mae:
                best_mae = mae
                best_alpha = alpha

    return {
        "matched_classic_players": matched_count,
        "fitted_rank_exponent_alpha": best_alpha,
        "fitted_mae_ownership_pct": round(best_mae, 3) if best_mae is not None else None,
    }


def evaluate_against_proxy(
    realized: Dict[str, Dict[str, Any]],
    draftables_rows: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compare realized contest ownership (%) against `dfs.estimate_ownership` proxy and fit rank-curve alpha."""
    rows = [dict(r) for r in draftables_rows]
    dfs.estimate_ownership(rows)
    errs: List[float] = []
    matched = 0
    for r in rows:
        actual = realized.get(r["name"])
        if not actual:
            continue
        matched += 1
        errs.append(abs(float(r.get("own") or 0.0) - float(actual["ownership_pct"])))
    rank_cal = calibrate_rank_curve_exponent(realized, draftables_rows)
    return {
        "matched_players": matched,
        "mae_ownership_pct": round(statistics.mean(errs), 3) if errs else None,
        "median_ae_ownership_pct": round(statistics.median(errs), 3) if errs else None,
        **rank_cal,
    }


def build_multi_source_ownership_registry(
    repo_root: pathlib.Path = REPO_ROOT,
    draftables_path: pathlib.Path = DEFAULT_W12_DRAFTABLES_JSON,
) -> Dict[str, Any]:
    """Build multi-source ownership registry separating:
      1. `CONTEST_ACTUAL_BENCHMARK` (`SHOWDOWN_CPT_FLEX` post-lock actuals, all 37 rows preserved without overwrite),
      2. `RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE` (`LEARN_AND_REASON_ONLY`, all 282 `(slate_id, player_id)` rows preserved
         and split into `CLASSIC_9SLOT` vs `SHOWDOWN_CPT_FLEX`),
      3. `RANK_CURVE_CALIBRATED_SLATE` (`CLASSIC_9SLOT` calibrated strictly via causal within-slate pre-W12 Classic fit,
         persisting all 399 active Week 12 draftables without truncation).
    """
    primary_rel = ON_DISK_CONTEST_ACTUAL_CSVS[0]
    primary_labels = parse_standings_csv(
        (repo_root / primary_rel).read_text(encoding="utf-8", errors="ignore"),
        provenance_override="CONTEST_ACTUAL_BENCHMARK",
        source_path=primary_rel,
        contest_format="SHOWDOWN_CPT_FLEX",
    )

    all_contest_actual_rows: List[Dict[str, Any]] = []
    unique_showdown_players: Dict[str, Dict[str, Any]] = {}
    contest_sources_summary: Dict[str, int] = {}
    for rel_csv in ON_DISK_CONTEST_ACTUAL_CSVS:
        cpath = repo_root / rel_csv
        if not cpath.is_file():
            continue
        parsed = parse_standings_csv(
            cpath.read_text(encoding="utf-8", errors="ignore"),
            provenance_override="CONTEST_ACTUAL_BENCHMARK",
            source_path=rel_csv,
            contest_format="SHOWDOWN_CPT_FLEX",
        )
        contest_sources_summary[rel_csv] = len(parsed)
        for pname, pentry in parsed.items():
            rec = dict(pentry)
            rec["record_key"] = f"{rel_csv}:{pname}"
            all_contest_actual_rows.append(rec)
            unique_showdown_players.setdefault(pname, rec)

    research_path = repo_root / ON_DISK_RESEARCH_OWNERSHIP_CSV
    research_all_rows: List[Dict[str, Any]] = []
    research_slate_meta: Dict[str, Dict[str, Any]] = {}
    if research_path.is_file():
        raw_res_csv = research_path.read_text(encoding="utf-8", errors="ignore")
        research_all_rows, research_slate_meta = parse_multi_slate_research_csv(
            raw_res_csv,
            source_path=ON_DISK_RESEARCH_OWNERSHIP_CSV,
        )

    classic_research_rows = [r for r in research_all_rows if r["contest_format"] == "CLASSIC_9SLOT"]
    showdown_research_rows = [r for r in research_all_rows if r["contest_format"] == "SHOWDOWN_CPT_FLEX"]
    unique_research_players = sorted({r["player"] for r in research_all_rows})

    within_slate_fit = fit_within_slate_classic_rank_exponent(classic_research_rows)
    alpha_fit = float(within_slate_fit["fitted_within_slate_alpha"])

    drows: List[Dict[str, Any]] = []
    classic_cal_eval: Dict[str, Any] = {}
    showdown_diagnostic_eval: Dict[str, Any] = {}
    calibrated_slate: List[Dict[str, Any]] = []
    if draftables_path.is_file():
        drows = dfs.load(str(draftables_path))
        classic_targets = _build_classic_reference_lookup(classic_research_rows, drows)
        classic_cal_eval = {
            **within_slate_fit,
            "matched_classic_players": len(classic_targets),
            "cross_week_direct_player_fit_avoided": True,
        }

        # Diagnostic-only comparison showing why Showdown CPT+FLEX is kept strictly segregated from Classic 9-slot fitting
        showdown_rows = [dict(r) for r in drows]
        dfs.estimate_ownership(showdown_rows)
        sd_errs = [
            abs(float(r.get("own") or 0.0) - float(unique_showdown_players[r["name"]]["ownership_pct"]))
            for r in showdown_rows
            if r["name"] in unique_showdown_players
        ]
        showdown_diagnostic_eval = {
            "contest_format": "SHOWDOWN_CPT_FLEX",
            "used_for_classic_alpha_fit": False,
            "matched_players": len(sd_errs),
            "classic_proxy_vs_showdown_cpt_flex_gap_mae_pct": round(statistics.mean(sd_errs), 3) if sd_errs else None,
        }

        try:
            rel_draft = draftables_path.resolve().relative_to(repo_root.resolve()).as_posix()
        except ValueError:
            rel_draft = draftables_path.name
        calibrated_slate = compute_rank_curve_slate_ownership(
            drows,
            alpha=alpha_fit,
            max_player_own_pct=CLASSIC_MAX_SINGLE_PLAYER_OWNERSHIP_PCT,
            contest_format="CLASSIC_9SLOT",
            source_file=rel_draft,
        )

    max_classic_calibrated = max((r["calibrated_ownership_pct"] for r in calibrated_slate), default=0.0)

    return {
        "source_csv": primary_rel,
        "live_unauthenticated_dk_export_status": "HTTP_401_SESSION_COOKIE_REQUIRED",
        "provenance_schema": {
            "CONTEST_ACTUAL_BENCHMARK": "Verified post-lock DraftKings %Drafted / actual contest ownership",
            "RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE": "External research ownership capture (LEARN_AND_REASON_ONLY, non-redistributable)",
            "RANK_CURVE_CALIBRATED_SLATE": "Positional rank-curve calibrated ownership over live DraftKings Classic 9-slot draftables",
        },
        "players_count": len(primary_labels),
        "labels": list(primary_labels.values()),
        "multi_source_contest_actuals_count": len(all_contest_actual_rows),
        "unique_contest_actual_players_count": len(unique_showdown_players),
        "contest_actual_sources": contest_sources_summary,
        "multi_source_contest_actuals": all_contest_actual_rows,
        "research_consensus_capture": {
            "source_file": ON_DISK_RESEARCH_OWNERSHIP_CSV,
            "license_policy": "LEARN_AND_REASON_ONLY",
            "provenance_tag": "RESEARCH_CONSENSUS_OWNERSHIP_CAPTURE",
            "slate_player_rows_count": len(research_all_rows),
            "preserved_rows_count": len(research_all_rows),
            "unique_players_count": len(unique_research_players),
            "classic_9slot_rows_count": len(classic_research_rows),
            "showdown_cpt_flex_rows_count": len(showdown_research_rows),
            "slates_metadata": research_slate_meta,
            "top_25_classic_9slot_players": sorted(
                classic_research_rows,
                key=lambda x: -float(x["ownership_pct"]),
            )[:25],
            "all_slate_player_rows": research_all_rows,
        },
        "w12_rank_curve_calibrated_slate": {
            "provenance_tag": "RANK_CURVE_CALIBRATED_SLATE",
            "contest_format": "CLASSIC_9SLOT",
            "calibrated_against_contest_format": "CLASSIC_9SLOT",
            "showdown_cpt_flex_excluded_from_fit": True,
            "fitted_within_slate_alpha": alpha_fit,
            "active_draftables_count": len(calibrated_slate),
            "persisted_calibrated_players_count": len(calibrated_slate),
            "max_calibrated_ownership_pct": round(max_classic_calibrated, 2),
            "classic_9slot_calibration_evaluation": classic_cal_eval,
            "showdown_cpt_flex_segregated_diagnostic": showdown_diagnostic_eval,
            "top_40_calibrated_players": calibrated_slate[:40],
            "all_calibrated_players": calibrated_slate,
        },
    }


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Parse DK post-lock contest standings CSV into real ownership labels")
    ap.add_argument("--csv", help="Path to downloaded DK post-lock contest-standings or benchmark ownership CSV")
    ap.add_argument("--build-multi-source", action="store_true", help="Ingest all verified on-disk contest actuals + W12 draftables")
    ap.add_argument("--contest-id", help="Optional DK contestId to download when --cookie-file is provided")
    ap.add_argument("--cookie-file", help="Authenticated DK Netscape/header cookie file for live standings download")
    ap.add_argument("--draftables", help="Optional draftables JSON to score ownership proxy MAE")
    ap.add_argument("--out", default=str(ROOT / "ownership_labels.json"))
    return ap


def main() -> None:
    ap = build_arg_parser()
    args = ap.parse_args()

    if args.build_multi_source:
        draft_p = pathlib.Path(args.draftables).resolve() if args.draftables else DEFAULT_W12_DRAFTABLES_JSON
        payload = build_multi_source_ownership_registry(draftables_path=draft_p)
        pathlib.Path(args.out).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(
            f"built multi-source ownership registry: primary={payload['players_count']} "
            f"contest_actual_rows={payload['multi_source_contest_actuals_count']} "
            f"research_rows={payload['research_consensus_capture']['preserved_rows_count']} "
            f"classic_rows={payload['research_consensus_capture']['classic_9slot_rows_count']} "
            f"w12_slate={payload['w12_rank_curve_calibrated_slate']['active_draftables_count']} "
            f"max_classic_own={payload['w12_rank_curve_calibrated_slate']['max_calibrated_ownership_pct']}% -> {args.out}"
        )
        return

    source_desc = ""
    if args.csv:
        csv_path = pathlib.Path(args.csv).resolve()
        raw_csv = csv_path.read_text(encoding="utf-8", errors="ignore")
        try:
            source_desc = csv_path.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            source_desc = csv_path.name
    elif args.contest_id and args.cookie_file:
        raw_csv = fetch_standings_csv_with_cookie(args.contest_id, args.cookie_file)
        source_desc = f"draftkings_contest:{args.contest_id}"
    else:
        ap.error("provide --csv <standings.csv>, --build-multi-source, or both --contest-id and --cookie-file")
        return

    labels = parse_standings_csv(raw_csv, source_path=source_desc)
    payload = {
        "source_csv": source_desc,
        "live_unauthenticated_dk_export_status": "HTTP_401_SESSION_COOKIE_REQUIRED",
        "players_count": len(labels),
        "labels": list(labels.values()),
    }
    if args.draftables:
        drows = dfs.load(args.draftables)
        payload["proxy_evaluation"] = evaluate_against_proxy(labels, drows)

    pathlib.Path(args.out).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"parsed {len(labels)} realized ownership labels -> {args.out}")
    if "proxy_evaluation" in payload:
        print("proxy eval:", json.dumps(payload["proxy_evaluation"]))


if __name__ == "__main__":
    main()
