#!/usr/bin/env python3
"""dk_ownership — parse post-lock DraftKings contest standings CSV exports into real
ownership labels (`%Drafted` + lineup-entry verification) and score `dfs.estimate_ownership`
against realized tournament ownership (AGENT_BRIEF Part 3 #5).

Note on live unauthenticated fetch (Law 2 & Law 8):
`https://www.draftkings.com/contest/exportfullstandingscsv/<contestId>` returns HTTP 401
without an authenticated DraftKings session cookie. Pass `--csv <standings.csv>` from a
downloaded post-lock standings export or `--cookie-file` when a verified session exists.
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
from typing import Any, Dict, List

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dfs  # noqa: E402

SLOT_TOKENS = ("CPT", "QB", "RB", "WR", "TE", "FLEX", "DST", "K")
SLOT_BOUNDARY = r"\b(?:" + "|".join(SLOT_TOKENS) + r")(?!\.)\b"
LINEUP_TOKEN_RE = re.compile(
    r"\b(" + "|".join(SLOT_TOKENS) + r")(?!\.)\b\s+(.+?)(?=\s+" + SLOT_BOUNDARY + r"|$)"
)


def parse_lineup_names(lineup_str: str) -> List[str]:
    if not lineup_str:
        return []
    return [m.group(2).strip() for m in LINEUP_TOKEN_RE.finditer(lineup_str.strip()) if m.group(2).strip()]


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


def parse_standings_csv(csv_text: str) -> Dict[str, Dict[str, Any]]:
    """Extract realized player ownership (%) and fantasy points from DK contest-standings CSV."""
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

        player_col = (row.get("Player") or row.get("PLAYER") or "").strip()
        drafted_col = (row.get("%Drafted") or "").strip().rstrip("%")
        actual_own_col = (row.get("ACTUAL_OWNERSHIP_PCT") or row.get("actual_ownership_pct") or "").strip().rstrip("%")
        if player_col and (drafted_col or actual_own_col):
            raw_pct = drafted_col if drafted_col else actual_own_col
            try:
                pct = float(raw_pct)
            except ValueError:
                continue
            fpts_raw = (row.get("FPTS") or "").strip()
            try:
                fpts = float(fpts_raw) if fpts_raw else None
            except ValueError:
                fpts = None
            by_player[player_col] = {
                "player": player_col,
                "position": (row.get("Roster Position") or row.get("POS") or "").strip(),
                "ownership_pct": round(pct, 2),
                "fpts": fpts,
                "source": "dk_pct_drafted_column" if drafted_col else "actual_ownership_pct_column",
            }

    if not by_player and total_entries > 0:
        for pname, cnt in lineup_counts.items():
            by_player[pname] = {
                "player": pname,
                "position": "",
                "ownership_pct": round(100.0 * cnt / total_entries, 2),
                "fpts": None,
                "source": "reconstructed_from_entries",
            }

    return by_player


def calibrate_rank_curve_exponent(
    realized: Dict[str, Dict[str, Any]],
    draftables_rows: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Fit positional rank-curve exponent alpha in w_i = (proj_i / salary_i * 1000) / rank_i^alpha
    to minimize realized ownership MAE across matched contest players.
    """
    by_pos: Dict[str, List[Dict[str, Any]]] = {}
    for r in draftables_rows:
        p = str(r.get("pos") or "FLEX")
        by_pos.setdefault(p, []).append(dict(r))
    for grp in by_pos.values():
        grp.sort(key=lambda x: -(float(x.get("proj") or 0.0) / max(1.0, float(x.get("salary") or 1000.0))))

    slot_mult = {"QB": 1, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1, "K": 1, "FLEX": 1}
    best_alpha = 0.65
    best_mae: float | None = None
    for step in range(25, 205, 5):
        alpha = round(step / 100.0, 2)
        errs: List[float] = []
        for pos, grp in by_pos.items():
            mult = float(slot_mult.get(pos, 1.0)) * 100.0
            weights = [
                max(0.01, float(x.get("proj") or 0.0) / max(1.0, float(x.get("salary") or 1000.0)) * 1000.0)
                / ((idx + 1) ** alpha)
                for idx, x in enumerate(grp)
            ]
            w_sum = sum(weights) or 1.0
            for x, w in zip(grp, weights):
                act = realized.get(str(x.get("name") or ""))
                if act is not None:
                    pred_own = mult * (w / w_sum)
                    errs.append(abs(pred_own - float(act["ownership_pct"])))
        if errs:
            mae = statistics.mean(errs)
            if best_mae is None or mae < best_mae:
                best_mae = mae
                best_alpha = alpha

    return {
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


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Parse DK post-lock contest standings CSV into real ownership labels")
    ap.add_argument("--csv", help="Path to downloaded DK post-lock contest-standings or benchmark ownership CSV")
    ap.add_argument("--contest-id", help="Optional DK contestId to download when --cookie-file is provided")
    ap.add_argument("--cookie-file", help="Authenticated DK Netscape/header cookie file for live standings download")
    ap.add_argument("--draftables", help="Optional draftables JSON to score ownership proxy MAE")
    ap.add_argument("--out", default="ownership_labels.json")
    return ap


def main() -> None:
    ap = build_arg_parser()
    args = ap.parse_args()

    source_desc = ""
    if args.csv:
        csv_path = pathlib.Path(args.csv).resolve()
        raw_csv = csv_path.read_text(encoding="utf-8", errors="ignore")
        repo_root = ROOT.parents[2]
        try:
            source_desc = csv_path.relative_to(repo_root).as_posix()
        except ValueError:
            source_desc = csv_path.name
    elif args.contest_id and args.cookie_file:
        raw_csv = fetch_standings_csv_with_cookie(args.contest_id, args.cookie_file)
        source_desc = f"draftkings_contest:{args.contest_id}"
    else:
        ap.error("provide either --csv <standings.csv> or both --contest-id and --cookie-file")
        return

    labels = parse_standings_csv(raw_csv)
    payload: Dict[str, Any] = {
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
