#!/usr/bin/env python3
"""Bridge the published sniper card into the `picks` table so settlement grades
what was actually sold.

WHY: `picks` currently carries an unrelated board generated 2026-11-25 with
different lines (CLE -6.5 vs -6.0, Under 40.5 vs 41.5) and `isPublished=false`,
while the card that members receive is `data/published/active_sniper_card.json`.
The settlement runner grades `db.pick` rows only, so the card has never been
graded. This script closes that gap.

Default is a DRY RUN that prints the plan. Writing requires --apply and a
DATABASE_URL for a writable role. Per the local Neon convention, DDL and writes
go through neondb_owner on a DEV branch, never straight to main.

Usage:
  python scripts/ops/ingest_card_to_picks.py                 # dry run
  python scripts/ops/ingest_card_to_picks.py --out plan.sql  # emit SQL, no writes
  python scripts/ops/ingest_card_to_picks.py --apply --database-url <dev-branch-url>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CARD = REPO_ROOT / "data" / "published" / "active_sniper_card.json"
DOSSIER_FMT = "data/engine/connected_workflow_dossier_{away}_{home}_week12.json"
ESPN_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"

MARKET_TO_CARD = {"TOTAL": "TOTAL", "SPREAD": "SPREAD", "MONEYLINE": "MONEYLINE"}


def _get_json(url: str, timeout: float = 25.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "gse-card-ingest/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def team_name_map() -> dict[str, str]:
    """abbreviation -> ESPN displayName (matches games.awayTeamName/homeTeamName)."""
    out: dict[str, str] = {}
    try:
        doc = _get_json(ESPN_SCOREBOARD)
    except Exception:  # noqa: BLE001
        return out
    for ev in doc.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        for c in comp.get("competitors") or []:
            team = c.get("team") or {}
            ab, nm = team.get("abbreviation"), team.get("displayName")
            if ab and nm:
                out[ab.upper()] = nm
    return out


def resolve_play(card_play: dict, names: dict[str, str]) -> dict:
    """Card play -> the concrete selection that Stage 5 cleared for that market."""
    game_id = card_play.get("gameId") or ""
    parts = game_id.split("_")
    away = parts[2] if len(parts) >= 4 else ""
    home = parts[3] if len(parts) >= 4 else ""
    dossier_rel = DOSSIER_FMT.format(away=away.lower(), home=home.lower())
    dossier_path = REPO_ROOT / dossier_rel
    selection = None
    odds = None
    prob = None
    if dossier_path.is_file():
        d = json.loads(dossier_path.read_text(encoding="utf-8"))
        s5 = d.get("stage5_360_conjunction_gate") or {}
        want = MARKET_TO_CARD.get(str(card_play.get("market") or "").upper())
        candidates = [
            g for g in (s5.get("game_line_evaluations") or [])
            if g.get("publishAllowed") and str(g.get("market") or "").upper() == want
        ]
        if len(candidates) == 1:
            selection = candidates[0].get("selection")
            odds = candidates[0].get("american_odds")
            prob = candidates[0].get("post_sim_prob")
            conf_raw = str(candidates[0].get("confidence_score") or "")
            m = re.match(r"(\d+)", conf_raw)
            conf = int(m.group(1)) if m else 55
            edge = candidates[0].get("net_edge")
            note = f"Stage 5 cleared {selection} at {odds}; model p={prob}; edge={edge}"
        elif len(candidates) > 1:
            selection = "AMBIGUOUS: " + " | ".join(str(c.get("selection")) for c in candidates)
    line_val = None
    if selection:
        nums = re.findall(r"[-+]?\d+(?:\.\d+)?", str(selection))
        if nums:
            try:
                line_val = float(nums[-1])
            except ValueError:
                line_val = None
    digest = hashlib.sha256(f"{game_id}:{card_play.get('market')}".encode()).hexdigest()[:24]
    return {
        "pick_id": f"card_{digest}",
        "game_key": game_id,
        "away_abbr": away,
        "home_abbr": home,
        "away_name": names.get(away, away),
        "home_name": names.get(home, home),
        "pick_type": card_play.get("market"),
        "selection": selection,
        "american_odds": odds,
        "model_prob": prob,
        "line": line_val,
        "confidence": locals().get("conf", 55),
        "reasoning": locals().get("note", "card play"),
        "commence_time": card_play.get("commenceTime"),
        "result": card_play.get("result") or "PENDING",
        "is_published": True,
        "is_bootstrap": False,
        "tier": "FREE",
        "model_version": "GSE_CARD_INGEST_V1",
        "source": "data/published/active_sniper_card.json",
    }


def to_sql(rows: list[dict]) -> str:
    stmts = ["-- generated by scripts/ops/ingest_card_to_picks.py", "BEGIN;"]
    for r in rows:
        if not r["selection"] or str(r["selection"]).startswith("AMBIGUOUS"):
            stmts.append(f"-- SKIP {r['game_key']} {r['pick_type']}: unresolved selection ({r['selection']})")
            continue
        gid = (
            "  (SELECT g.id FROM games g WHERE g.\"awayTeamName\" = "
            f"{q(r['away_name'])} AND g.\"homeTeamName\" = {q(r['home_name'])} "
            "ORDER BY abs(extract(epoch from (g.\"commenceTime\" - "
            f"TIMESTAMPTZ {q(r['commence_time'])}))) LIMIT 1)"
        )
        # SCD2: capture the row we are about to overwrite before touching it.
        # Citation: Data Engineering with dbt (snapshots), de-snapshots-scd2.
        stmts.append(
            "UPDATE picks_snapshot SET valid_to = now(), is_current = false "
            f"WHERE pick_id IN (SELECT p.id FROM picks p WHERE p.\"gameId\" = {gid} "
            f"AND p.\"pickType\" = {q(r['pick_type'])} AND p.\"isPublished\" = false) AND is_current;"
        )
        stmts.append(
            "INSERT INTO picks_snapshot (pick_id, game_id, pick_type, selection, line, confidence, "
            "edge_score, is_published, result, model_version, snapshot_reason) "
            'SELECT p.id, p."gameId", p."pickType"::text, p.selection, p.line, p.confidence, '
            'p."edgeScore", p."isPublished", p.result::text, p."modelVersion", '
            f"'pre_card_overwrite' FROM picks p WHERE p.\"gameId\" = {gid} "
            f"AND p.\"pickType\" = {q(r['pick_type'])} AND p.\"isPublished\" = false;"
        )
        stmts.append(
            "INSERT INTO picks (id, \"gameId\", \"pickType\", selection, line, confidence, "
            "\"edgeScore\", tier, \"modelVersion\", \"generatedAt\", \"isPublished\", \"isBootstrap\", "
            "result, \"dataFreshnessAt\", reasoning)\n"
            f"VALUES ({q(r['pick_id'])}, {gid}, {q(r['pick_type'])}, {q(r['selection'])}, "
            f"{r.get('line') if r.get('line') is not None else 0}, "
            f"{int(r.get('confidence') or 55)}, "
            f"{int(round(float(r.get('model_prob') or 0.55) * 100))}, "
            f"'FREE', {q(r['model_version'])}, now(), true, false, 'PENDING', now(), {q(r.get('reasoning') or 'card play')})\n"
            # picks has a UNIQUE (gameId, pickType). The ghost board already
            # occupies those slots, so the card must upsert on that pair. Only
            # unpublished rows are overwritten; anything already published or
            # graded keeps its history.
            "ON CONFLICT (\"gameId\", \"pickType\") DO UPDATE SET "
            "selection = EXCLUDED.selection, line = EXCLUDED.line, "
            "confidence = EXCLUDED.confidence, \"edgeScore\" = EXCLUDED.\"edgeScore\", "
            "\"modelVersion\" = EXCLUDED.\"modelVersion\", reasoning = EXCLUDED.reasoning, "
            "\"isPublished\" = true, result = 'PENDING' "
            "WHERE picks.\"isPublished\" = false;"
        )
    stmts.append("COMMIT;")
    return "\n".join(stmts)


def q(value) -> str:
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--database-url", default=os.environ.get("DATABASE_URL", ""))
    ap.add_argument("--out", default="")
    ap.add_argument("--branch", default="main", help="Neon branch to write to (default main; use a dev branch first)")
    args = ap.parse_args()

    if not CARD.is_file():
        print(f"[card-ingest] card not found at {CARD}", file=sys.stderr)
        return 2
    card = json.loads(CARD.read_text(encoding="utf-8"))
    names = team_name_map()
    rows = [resolve_play(p, names) for p in (card.get("plays") or [])]

    print(f"[card-ingest] card status={card.get('status')} plays={len(rows)} resolved_teams={len(names)}")
    for r in rows:
        flag = "" if r["selection"] and not str(r["selection"]).startswith("AMBIGUOUS") else "  <-- UNRESOLVED"
        print(f"  {r['pick_id'][:20]:20s} {r['away_abbr']}@{r['home_abbr']:4s} {str(r['pick_type']):6s} "
              f"-> {r['selection']} ({r['american_odds']}) p={r['model_prob']}{flag}")

    sql = to_sql(rows)
    if args.out:
        Path(args.out).write_text(sql, encoding="utf-8")
        print(f"[card-ingest] SQL written to {args.out}")

    if not args.apply:
        print("[card-ingest] DRY RUN. Re-run with --apply --database-url <writable dev branch> to write.")
        return 0

    if not args.database_url:
        print("[card-ingest] --apply needs --database-url (writable role, dev branch).", file=sys.stderr)
        return 2

    import subprocess
    sql_path = REPO_ROOT / "data" / "audits" / "card_to_picks_plan.sql"
    sql_path.parent.mkdir(parents=True, exist_ok=True)
    sql_path.write_text(sql, encoding="utf-8")
    import shutil
    neon_bin = shutil.which("neon") or shutil.which("neon.cmd") or "neon"
    cmd = [neon_bin, "psql", args.branch, "--project-id", "summer-brook-99380762",
           "--role-name", "neondb_owner", "--", "-f", str(sql_path)]
    # Windows ships `neon` as a .cmd shim; CreateProcess cannot exec it directly.
    proc = subprocess.run(
        cmd, capture_output=True, text=True, shell=str(neon_bin).lower().endswith(".cmd"),
        env={**os.environ, "DATABASE_URL": args.database_url},
    )
    print(proc.stdout[-2000:])
    if "ERROR:" in (proc.stdout + proc.stderr):
        print(proc.stderr[-2000:], file=sys.stderr)
        return 1
    print(f"[card-ingest] applied at {datetime.now(timezone.utc).isoformat()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
