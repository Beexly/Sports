#!/usr/bin/env python3
"""dbt-equivalent data tests for the GSE warehouse.

The reference stack (dbt on Snowflake / BigQuery) does four things this repo was
missing: declarative generic tests, freshness checks, SCD2 snapshots, and a
layered staging -> marts discipline. This module implements the first two against
the live Neon warehouse, using the five dbt generic tests:

  unique            no duplicate values in a key column
  not_null          a required column never arrives empty
  accepted_values   categorical columns stay inside their enum
  relationships     every foreign key resolves to a parent row
  freshness         the data is recent enough to be trusted

Each test emits SQL that returns the failing rows, so a failure names the rows
rather than only a count. Runs read-only through `neon psql` and prints a report.

Usage:
  python scripts/data/gse_data_tests.py
  python scripts/data/gse_data_tests.py --json out.json
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT_LOCAL = Path(__file__).resolve().parents[2]
PROJECT_ID = "summer-brook-99380762"
BRANCH = "main"
ROLE = "hermes_ro"


@dataclass
class Test:
    name: str
    kind: str
    sql: str               # must return the failing rows
    description: str = ""
    severity: str = "error"   # error | warn
    meta: dict[str, Any] = field(default_factory=dict)


def _q(sql: str) -> str:
    """Wrap a query so it returns a single JSON array."""
    return f"select coalesce(json_agg(t), '[]'::json) from ({sql}) t"


TESTS: list[Test] = [
    # ---- picks -------------------------------------------------------------
    Test(
        name="picks_unique_id",
        kind="unique",
        sql='select id, count(*) c from picks group by id having count(*) > 1',
        description="picks.id must be unique",
    ),
    Test(
        name="picks_not_null_line",
        kind="not_null",
        sql='select id, "gameId", "pickType" from picks where line is null',
        description="picks.line is NOT NULL; a null line makes a pick ungradable",
    ),
    Test(
        name="picks_not_null_confidence",
        kind="not_null",
        sql='select id from picks where confidence is null',
        description="picks.confidence is NOT NULL",
    ),
    Test(
        name="picks_not_null_reasoning",
        kind="not_null",
        sql="select id from picks where reasoning is null or reasoning = ''",
        description="picks.reasoning is NOT NULL",
    ),
    Test(
        name="picks_unique_game_market",
        kind="unique",
        sql='select "gameId", "pickType", count(*) c from picks group by 1,2 having count(*) > 1',
        description="picks carries UNIQUE (gameId, pickType)",
    ),
    Test(
        name="picks_relationships_games",
        kind="relationships",
        sql='select p.id, p."gameId" from picks p left join games g on g.id = p."gameId" where g.id is null',
        description="every pick must resolve to a game",
    ),
    Test(
        name="picks_accepted_result",
        kind="accepted_values",
        sql="select id, result from picks where result::text not in "
            "('WIN','LOSS','PUSH','PENDING','VOID','CANCELLED')",
        description="picks.result stays inside its enum",
    ),
    # ---- games -------------------------------------------------------------
    Test(
        name="games_unique_external_id",
        kind="unique",
        sql="select \"externalId\", count(*) c from games where \"externalId\" is not null "
            "group by 1 having count(*) > 1",
        description="games.externalId must be unique per fixture",
        severity="warn",
    ),
    Test(
        name="games_not_null_commence",
        kind="not_null",
        sql='select id from games where "commenceTime" is null',
        description="a game without kickoff time cannot be settled",
    ),
    Test(
        name="games_freshness",
        kind="freshness",
        sql="select max(\"updatedAt\") as latest, now() - max(\"updatedAt\") as age "
            "from games where \"commenceTime\" > now() - interval '2 days'",
        description="live games must have been touched in the last 24h",
        meta={"max_age_hours": 24},
    ),
    # ---- Kimball dimensional rules (verbatim primitives, p56-p107) ---------
    Test(
        name="facts_not_null_dimension_keys",
        kind="not_null",
        sql='select id from picks where "gameId" is null',
        description="Kimball p78: a fact may have a null measure, never a null dimension key",
    ),
    Test(
        name="gate_decisions_not_null_game_key",
        kind="not_null",
        sql='select id from gate_decisions where "gameId" is null',
        description="factless fact rows must still carry the dimension key",
    ),
    Test(
        name="picks_snapshot_exists",
        kind="unique",
        sql="select 1 where to_regclass('public.picks_snapshot') is null",
        description="Kimball p46 + dbt snapshots: accumulating-snapshot facts must keep history",
    ),
    Test(
        name="dim_conformed_team_naming",
        kind="accepted_values",
        sql='select distinct p."gameId" from picks p join games g on g.id = p."gameId" '
            "where g.\"awayTeamName\" <> trim(g.\"awayTeamName\") "
            'or g."homeTeamName" <> trim(g."homeTeamName")',
        description="Kimball p58: conformed dimensions mean one spelling per team, no whitespace variants",
    ),

    # ---- gate decisions ----------------------------------------------------
    Test(
        name="gate_decisions_relationships_games",
        kind="relationships",
        sql='select d.id, d."gameId" from gate_decisions d left join games g on g.id = d."gameId" '
            "where g.id is null",
        description="every gate decision must resolve to a game",
    ),
    Test(
        name="gate_decisions_accepted_status",
        kind="accepted_values",
        sql="select id, status from gate_decisions where status::text not in "
            "('PUBLISHED','GATED','REJECTED','PENDING','HELD')",
        description="gate_decisions.status stays inside its enum",
        severity="warn",
    ),
    Test(
        name="gate_decisions_model_version_single",
        kind="accepted_values",
        # group by game only: grouping by modelVersion makes count(distinct) always 1
        sql="select d.\"gameId\", count(distinct d.\"modelVersion\") versions, "
            "array_agg(distinct d.\"modelVersion\") as models from gate_decisions d "
            "join games g on g.id = d.\"gameId\" "
            "where g.\"commenceTime\" between now() - interval '2 days' and now() + interval '2 days' "
            "group by 1 having count(distinct d.\"modelVersion\") > 1",
        description="a live game must be evaluated by exactly one gate model version",
        severity="warn",
    ),
]


CANON_FILES = [
    REPO_ROOT_LOCAL / "data" / "corpus" / "data_engineering_primitives_2026.json",
    REPO_ROOT_LOCAL / "data" / "corpus" / "dimensional_modeling_primitives_2026.json",
    REPO_ROOT_LOCAL / "data" / "corpus" / "canon_wave2_primitives_2026.json",
]


def canon_coverage() -> list[dict]:
    """Every extracted data-engineering primitive must name an enforcement point
    that actually exists on disk. Coverage is reported every run so a rule that
    silently loses its implementation shows up as a warning."""
    prims = []
    for cf in CANON_FILES:
        if cf.is_file():
            prims.extend(json.loads(cf.read_text(encoding="utf-8")).get("primitives") or [])
    if not prims:
        return [{"primitive": "(none)", "layer": "-", "severity": "warn",
                 "enforcement": str(CANON_FILES[0]), "exists": False,
                 "detail": "canon files missing; run scripts/corpus/extract_*_canon.py"}]
    rows = []
    for prim in prims:
        enf = str(prim.get("enforcement") or "")
        # take the first path-looking token from the enforcement description
        token = None
        for part in enf.replace(";", " ").split():
            if "/" in part or part.endswith(".py") or part.endswith(".json"):
                token = part.strip(",().")
                break
        exists = bool(token) and (REPO_ROOT_LOCAL / token).exists() if token else False
        rows.append({
            "primitive": prim.get("id"),
            "layer": prim.get("layer"),
            "severity": prim.get("severity"),
            "enforcement": enf[:120],
            "token": token,
            "exists": exists,
        })
    return rows


CONTRACT_LATEST: dict[str, Path] = {}


def validate_contracts() -> list[dict]:
    """Runtime schema validation for the four written data contracts.

    The canon has carried `de_data_contracts` as a doc-only pointer since the
    first extraction pass. A contract nobody executes is a wish. This walks the
    real artifacts the pipelines emit and fails when an emitter drops a field, so
    a reader that trusts the contract breaks in CI instead of in production.

    Every check is offline: no network, no database, no fixture invented to make
    a test pass. If an artifact is absent the result is `warn`, never `pass`.
    """
    checks: list[tuple[str, str, list[str], str | None, list[str]]] = [
        # name, glob, required top-level keys, list key, required keys per list item
        ("board_artifact", "data/engine/*_dk_live_board.json",
         ["schema", "fetched_at_utc", "event", "game_lines", "props_count", "props"], "props",
         ["athlete", "market", "line", "has_price"]),
        ("calibration_pairs", "data/engine/prop_calibration_pairs_2026.json",
         ["schema", "n_pairs", "pairs", "temperature"], "pairs", ["p_raw", "y", "line", "stat"]),
        ("corpus_primitives", "data/corpus/data_engineering_primitives_2026.json",
         ["schema", "count", "primitives"], "primitives", ["id", "layer", "severity"]),
        ("card_to_picks", "data/audits/full_workflow/*.json",
         ["matchup", "stage5_360_conjunction_gate"], "stage5_360_conjunction_gate", []),
    ]
    rows: list[dict] = []
    for name, pattern, required, list_key, item_required in checks:
        found = sorted(REPO_ROOT_LOCAL.glob(pattern))
        if not found:
            rows.append({"contract": name, "status": "warn", "detail": f"no artifact matching {pattern}"})
            continue
        path = found[-1]
        CONTRACT_LATEST[name] = path
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            rows.append({"contract": name, "status": "fail", "detail": f"{path.name}: {type(exc).__name__}: {exc}"})
            continue
        if not isinstance(doc, dict):
            rows.append({"contract": name, "status": "fail",
                         "detail": f"{path.name}: top level is {type(doc).__name__}, expected object"})
            continue
        missing = [k for k in required if k not in doc]
        detail = path.name
        status = "pass"
        if missing:
            status = "fail"
            detail += f" missing {missing}"
        else:
            items = doc.get(list_key)
            if isinstance(items, list) and item_required:
                bad = sum(
                    1 for it in items
                    if not isinstance(it, dict) or any(k not in it for k in item_required)
                )
                if bad:
                    status = "fail"
                    detail += f" {bad}/{len(items)} {list_key} items missing {item_required}"
                else:
                    detail += f" {len(items)} {list_key} ok"
            # Declared-count assertions. A file claiming n_pairs 1080 while holding
            # 1079 pairs is a lie the reader would inherit silently.
            declared = {"props": "props_count", "pairs": "n_pairs", "primitives": "count"}.get(list_key)
            if declared and declared in doc and isinstance(doc.get(list_key), list):
                if int(doc[declared]) != len(doc[list_key]):
                    status = "fail"
                    detail += f" | {declared}={doc[declared]} but len({list_key})={len(doc[list_key])}"
        rows.append({"contract": name, "status": status, "detail": detail, "path": str(path)})
    return rows


def _database_url() -> str:
    env = os.environ.get("DATABASE_URL", "").strip()
    if env:
        return env
    for cand in ("/opt/data/work/dburl", str(REPO_ROOT_LOCAL / ".env.local")):
        p = Path(cand)
        if p.is_file():
            text = p.read_text(encoding="utf-8").strip()
            if text.startswith("postgres"):
                return text
            for line in text.splitlines():
                if line.startswith("DATABASE_URL="):
                    return line.split("=", 1)[1].strip().strip('"')
    return ""


def _direct_sql(sql: str) -> tuple[bool, Any, str] | None:
    """Run the statement over psycopg when a URL is available, else None for the neon path."""
    url = _database_url()
    if not url:
        return None
    try:
        import psycopg  # noqa: F401
    except ImportError:
        return None
    import psycopg

    if "sslmode=" not in url:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    try:
        import socket
        from urllib.parse import urlsplit, urlunsplit

        _parts = urlsplit(url)
        _infos = socket.getaddrinfo(_parts.hostname, _parts.port or 5432, socket.AF_INET, socket.SOCK_STREAM)
        if _infos:  # no IPv6 route on some workers; Neon answers AAAA first
            url += f"&hostaddr={_infos[0][4][0]}"
    except Exception:  # noqa: BLE001
        pass
    try:
        with psycopg.connect(url, connect_timeout=20) as conn:
            conn.read_only = True
            row = conn.execute(sql).fetchone()
    except Exception as exc:  # noqa: BLE001 - surface, never mask
        return False, None, f"{type(exc).__name__}: {str(exc).splitlines()[0][:300]}"
    if row is None:
        return True, [], ""
    value = row[0]
    if isinstance(value, (list, dict)):
        return True, value, ""
    try:
        return True, json.loads(value), ""
    except (TypeError, json.JSONDecodeError):
        return True, value, ""


def run_sql(branch: str, sql: str) -> tuple[bool, Any, str]:
    """Run SQL through neon psql.

    The Windows `neon` entry point is a .cmd shim, and subprocess with shell=True
    joins argv without quoting, which silently mangles any SQL containing quotes
    or spaces (every test returned 0 rows until this was fixed). Write the
    statement to a file and use -f so the SQL never touches the shell.
    """
    # Prefer a direct connection when one is configured: the neon CLI is not installed on
    # every worker, and this also removes the shell-quoting hazard entirely.
    direct = _direct_sql(sql)
    if direct is not None:
        return direct

    import tempfile
    neon_bin = shutil.which("neon") or shutil.which("neon.cmd") or "neon"
    tmp = Path(tempfile.gettempdir()) / "gse_data_test.sql"
    tmp.write_text(sql, encoding="utf-8")
    cmd = [neon_bin, "psql", branch, "--project-id", PROJECT_ID, "--role-name", ROLE,
           "--", "-t", "-A", "-f", str(tmp)]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          shell=str(neon_bin).lower().endswith(".cmd"), timeout=240)
    out = (proc.stdout or "").strip()
    if proc.returncode != 0:
        return False, None, (proc.stderr or out)[-400:]
    # strip the CLI banner lines and keep the last JSON-looking line
    for line in reversed(out.splitlines()):
        line = line.strip()
        if line.startswith("[") or line.startswith("{"):
            try:
                return True, json.loads(line), ""
            except json.JSONDecodeError:
                continue
    return True, [], ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--branch", default=BRANCH)
    ap.add_argument("--json", default="")
    ap.add_argument("--exposure-field", default="",
                    help="Report de-exposure blast radius for a changed field/column and exit")
    args = ap.parse_args()

    if args.exposure_field:
        import sys
        sys.path.insert(0, str(REPO_ROOT_LOCAL))
        from intelligence.kernels.de_exposure_blast_radius import blast_radius
        rep = blast_radius(args.exposure_field)
        print(json.dumps(rep, indent=1)[:4000])
        return 0 if rep["resolved"] else 1

    results = []
    failures = 0
    print(f"GSE data tests | branch={args.branch} | {len(TESTS)} tests\n")
    for t in TESTS:
        ok, rows, err = run_sql(args.branch, _q(t.sql))
        if not ok:
            status = "ERROR"
            detail = err
            failures += 1
        elif t.kind == "freshness":
            row = (rows or [{}])[0] if isinstance(rows, list) and rows else {}
            age = str(row.get("age") or "")
            hours = None
            try:
                parts = age.replace("days", "d").split()
                hours = 0.0
                for p in parts:
                    if p.endswith("d"):
                        hours += float(p[:-1]) * 24
                    elif p.endswith(":"):
                        pass
                    elif ":" in p:
                        h, m, s = p.split(":")
                        hours += int(h) + int(m) / 60 + float(s) / 3600
                    elif p.endswith("day") or p.endswith("days"):
                        hours += float(p.split()[0]) * 24
            except Exception:  # noqa: BLE001
                hours = None
            limit = t.meta.get("max_age_hours", 24)
            status = "PASS" if (hours is not None and hours <= limit) else "WARN"
            detail = f"latest={row.get('latest')} age={age}"
            if status != "PASS" and t.severity == "error":
                failures += 1
        else:
            n = len(rows) if isinstance(rows, list) else 0
            status = "PASS" if n == 0 else ("FAIL" if t.severity == "error" else "WARN")
            detail = f"{n} failing row(s)" if n else "clean"
            if n:
                detail += f": {json.dumps(rows[:3])[:200]}"
            if status == "FAIL":
                failures += 1
        print(f"  [{status:5s}] {t.name:34s} {t.kind:16s} {detail[:160]}")
        results.append({"test": t.name, "kind": t.kind, "status": status,
                        "severity": t.severity, "detail": detail,
                        "description": t.description})

    cov = canon_coverage()
    missing = [c for c in cov if not c["exists"]]
    print("")
    print(f"  [CANON] {len(cov)} corpus primitives across {len(CANON_FILES)} canon files, "
          f"{len(missing)} without a resolvable enforcement point")
    for c in missing[:10]:
        print(f"    [WARN ] {c['primitive']:34s} {c['layer']:11s} -> {str(c['token'])[:50]}")

    contracts = validate_contracts()
    print("")
    print(f"  [CONTRACT] {len(contracts)} artifact contracts validated at runtime")
    for c in contracts:
        tag = {"pass": "PASS ", "warn": "WARN ", "fail": "FAIL "}[c["status"]]
        print(f"    [{tag}] {c['contract']:20s} {c['detail'][:120]}")
        if c["status"] == "fail":
            failures += 1

    payload = {
        "schema": "gse_data_tests_v1",
        "canon_coverage": {"total": len(cov), "missing": len(missing), "rows": cov},
        "contracts": contracts,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "branch": args.branch,
        "total": len(TESTS),
        "failures": failures,
        "results": results,
    }
    if args.json:
        Path(args.json).write_text(json.dumps(payload, indent=1), encoding="utf-8")
        print(f"\nwrote {args.json}")
    print(f"\n{failures} failure(s) of {len(TESTS)} tests")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
