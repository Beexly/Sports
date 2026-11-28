#!/usr/bin/env python3
"""dk_draftables — fetch real unblocked DraftKings player pools via www.draftkings.com
(`lobby/getcontests` + `lineup/getavailableplayers`) and emit the canonical draftables JSON
consumed by `dfs.py` and `dfs_metrics.py` (AGENT_BRIEF Part 3 #4).

Unlike `api.draftkings.com/draftgroups/v1/...` (which IP-blocks non-browser clients with 403),
`https://www.draftkings.com/lineup/getavailableplayers?draftGroupId=<id>` serves the live
salary, position, team, FPPG, and injury-status pool over plain HTTPS (HTTP 200).

  python3 dk_draftables.py --sport NFL --list-slates
  python3 dk_draftables.py --draft-group 157066 --out fixtures/draftables_20261128.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import urllib.request
from typing import Any, Dict, List

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"
EXCLUDED_INJURY_CODES = frozenset({"O", "IR", "OUT", "SUSP", "PUP", "NFI"})


def get_json(url: str, timeout: int = 20) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_draft_groups(sport: str = "NFL") -> List[Dict[str, Any]]:
    lobby = get_json(f"https://www.draftkings.com/lobby/getcontests?sport={sport.upper()}")
    return list(lobby.get("DraftGroups") or [])


def build_team_map(team_list: Any) -> Dict[int, str]:
    mapping: Dict[int, str] = {}
    if isinstance(team_list, dict):
        iterable = team_list.values()
    elif isinstance(team_list, list):
        iterable = team_list
    else:
        return mapping
    for entry in iterable:
        if not isinstance(entry, dict):
            continue
        if entry.get("htid") is not None and entry.get("ht"):
            mapping[int(entry["htid"])] = str(entry["ht"]).strip().upper()
        if entry.get("atid") is not None and entry.get("at"):
            mapping[int(entry["atid"])] = str(entry["at"]).strip().upper()
    return mapping


def normalize_available_players(
    payload: Dict[str, Any],
    *,
    include_out: bool = False,
) -> Dict[str, Any]:
    """Convert `getavailableplayers` payload into canonical `{draftables: [...]}` JSON."""
    team_map = build_team_map(payload.get("teamList"))
    seen_ids: set[int] = set()
    draftables: List[Dict[str, Any]] = []
    skipped_out = 0

    for raw in payload.get("playerList") or []:
        if not isinstance(raw, dict):
            continue
        pid = raw.get("pid")
        if pid is None or int(pid) in seen_ids:
            continue
        if raw.get("IsDisabledFromDrafting") is True:
            skipped_out += 1
            continue
        inj = str(raw.get("i") or "").strip().upper()
        if not include_out and inj in EXCLUDED_INJURY_CODES:
            skipped_out += 1
            continue
        salary = int(raw.get("s") or 0)
        if salary <= 0:
            continue
        try:
            fppg = round(float(raw.get("ppg") or 0.0), 2)
        except (TypeError, ValueError):
            fppg = 0.0
        pos = str(raw.get("pn") or "").strip().upper()
        if pos in ("D", "DEF"):
            pos = "DST"
        tid = raw.get("tid")
        team = team_map.get(int(tid), "") if tid is not None else ""
        if not team and tid is not None:
            if raw.get("htid") == tid and raw.get("htabbr"):
                team = str(raw["htabbr"]).strip().upper()
            elif raw.get("atid") == tid and raw.get("atabbr"):
                team = str(raw["atabbr"]).strip().upper()
        fn = str(raw.get("fn") or "").strip()
        ln = str(raw.get("ln") or "").strip()

        seen_ids.add(int(pid))
        draftables.append(
            {
                "playerDkId": int(pid),
                "salary": salary,
                "fppg": fppg,
                "injuryStatus": inj,
                "player": {
                    "firstName": fn,
                    "lastName": ln,
                    "position": pos,
                    "teamAbbreviation": team,
                },
            }
        )

    return {
        "source": "https://www.draftkings.com/lineup/getavailableplayers",
        "count": len(draftables),
        "skippedOutOrIr": skipped_out,
        "draftables": draftables,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch real DraftKings draftable pools from www.draftkings.com")
    ap.add_argument("--sport", default="NFL")
    ap.add_argument("--list-slates", action="store_true")
    ap.add_argument("--draft-group", type=int, help="DraftGroupId (e.g. 157066 for NFL W12 Sunday Main)")
    ap.add_argument("--include-out", action="store_true")
    ap.add_argument("--out", default="fixtures/draftables_20261128.json")
    args = ap.parse_args()

    if args.list_slates or not args.draft_group:
        for dg in list_draft_groups(args.sport):
            print(
                f"dg={dg.get('DraftGroupId')} type={dg.get('ContestTypeId')} "
                f"games={dg.get('GameCount')} start={dg.get('StartDateEst')} "
                f"suffix={dg.get('ContestStartTimeSuffix')}"
            )
        if not args.draft_group:
            return

    raw = get_json(f"https://www.draftkings.com/lineup/getavailableplayers?draftGroupId={args.draft_group}")
    normalized = normalize_available_players(raw, include_out=args.include_out)
    normalized["draftGroupId"] = args.draft_group
    out_p = pathlib.Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(normalized, separators=(",", ":")) + "\n", encoding="utf-8")
    print(
        f"wrote {normalized['count']} active draftables "
        f"(excluded {normalized['skippedOutOrIr']} OUT/IR) -> {out_p} ({out_p.stat().st_size} B)"
    )


if __name__ == "__main__":
    main()
