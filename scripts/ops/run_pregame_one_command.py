#!/usr/bin/env python3
"""GSE canonical ONE-COMMAND pregame runner (PROC-00 .. PROC-06).

    python scripts/ops/run_pregame_one_command.py --away CAR --home TB --week 12 [--dfs] [--strict-gates]

Self-healing on environment, fail-closed on data/model integrity:
  * PYTHONPATH (repo_root, repo_root/src, hermes-jev-skills), tsx resolution
    (node_modules/.bin/tsx OR `node node_modules/tsx/dist/cli.mjs`), OpenRouter JEV key resolved
    in memory (env, then ~/.config/jev/credentials-openrouter) with the dead TYPESAFE_API_KEY dropped
    from every child environment, GSE_OPERATOR_APPROVED_SIM_WEEKS always {week-1, week}.
  * All 7 data/nflverse/pbp/w11_w12_live parquets validated against
    data/ops/parquet_schema_registry.json; a missing/truncated games.parquet is re-hydrated from
    schedules_2026.csv (46 columns) and re-validated.
  * Processes run in strict order; every receipt SHA-256 is chained to the previous one. A FAILED
    process BLOCKS every later one (status NOT_RUN) - nothing is skipped silently and nothing is
    swallowed.
  * One manifest: data/audits/pregame_manifest_{away}_{home}_w{week}.json. The nine-item checklist is
    evaluated from the dossier/board/guard receipts; a missing metric is a FAIL, never a pass. When any
    checklist item fails, official_gate_cleared_plays is emptied (verdict BLOCKED_CHECKLIST).

Exit codes: 0 ok | 2 a process failed (integrity) | 3 checklist failed under --strict-gates.
No import-time side effects: everything lives in functions so tests can drive each piece.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
PARQUET_DIR_REL = Path("data/nflverse/pbp/w11_w12_live")
REGISTRY_REL = Path("data/ops/parquet_schema_registry.json")
SCHEDULES_REL = Path("data/nflverse/schedules_2026.csv")
PROC_ORDER = ["PROC-00", "PROC-01", "PROC-02", "PROC-03", "PROC-04", "PROC-05", "PROC-06"]


class PregameFailure(RuntimeError):
    """A process failed an integrity requirement; downstream processes must not run."""


# ───────────────────────── env / preflight primitives ─────────────────────────
def build_pythonpath(repo_root: Path, environ: dict[str, str] | None = None) -> list[str]:
    env = environ if environ is not None else os.environ
    jev = env.get("HERMES_JEV_SKILLS") or str(Path.home() / "hermes-jev-skills")
    return [str(repo_root), str(repo_root / "src"), jev]


def resolve_tsx(repo_root: Path, which: Callable[[str], str | None] = shutil.which) -> list[str]:
    """argv prefix that runs tsx: .bin shim first, else `node node_modules/tsx/dist/cli.mjs`."""
    for shim in (repo_root / "node_modules/.bin/tsx.cmd", repo_root / "node_modules/.bin/tsx"):
        if shim.is_file():
            return [str(shim)]
    cli = repo_root / "node_modules/tsx/dist/cli.mjs"
    node = which("node")
    if cli.is_file() and node:
        return [node, str(cli)]
    raise PregameFailure("cannot resolve tsx: no node_modules/.bin/tsx and no node + tsx/dist/cli.mjs")


def _key_from_text(text: str) -> str:
    line = text.strip().splitlines()[-1] if text.strip() else ""
    val = line.split("=", 1)[-1].strip().strip("'\"")
    return val


def resolve_openrouter_key(environ: dict[str, str], home: Path) -> tuple[str, str]:
    """(source_label, key). The key is returned for in-memory use only and is never logged."""
    k = (environ.get("OPENROUTER_API_KEY") or "").strip()
    if k:
        return "env:OPENROUTER_API_KEY", k
    f = home / ".config" / "jev" / "credentials-openrouter"
    if f.is_file():
        k = _key_from_text(f.read_text(encoding="utf-8", errors="replace"))
        if k:
            return "file:~/.config/jev/credentials-openrouter", k
    raise PregameFailure("no OpenRouter key: set OPENROUTER_API_KEY or ~/.config/jev/credentials-openrouter")


def build_child_env(repo_root: Path, week: int, environ: dict[str, str], key: str, tsx: list[str]) -> dict[str, str]:
    env = dict(environ)
    env["PYTHONPATH"] = os.pathsep.join(build_pythonpath(repo_root, environ))
    env["OPENROUTER_API_KEY"] = key
    env.pop("TYPESAFE_API_KEY", None)  # dead key must never shadow the working OpenRouter key
    have = {int(x) for x in env.get("GSE_OPERATOR_APPROVED_SIM_WEEKS", "").replace(" ", "").split(",") if x.isdigit()}
    have |= {week - 1, week}
    env["GSE_OPERATOR_APPROVED_SIM_WEEKS"] = ",".join(str(w) for w in sorted(have) if w > 0)
    env["GSE_TSX_CMD"] = " ".join(tsx)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def validate_parquets(repo_root: Path, hydrate: bool = True) -> dict[str, Any]:
    """Assert all registry parquets exist with the registered schema; hydrate games.parquet if needed."""
    import pandas as pd

    reg = json.loads((repo_root / REGISTRY_REL).read_text(encoding="utf-8"))
    pdir = repo_root / PARQUET_DIR_REL
    pdir.mkdir(parents=True, exist_ok=True)
    out: dict[str, Any] = {"hydrated": []}
    for name, spec in reg["files"].items():
        path = pdir / f"{name}.parquet"
        if name == "games":
            need = not path.is_file()
            if not need:
                need = len(pd.read_parquet(path).columns) != spec["n_columns"]
            if need:
                if not hydrate:
                    raise PregameFailure("games.parquet missing/truncated and hydration disabled")
                sched = repo_root / SCHEDULES_REL
                if not sched.is_file():
                    raise PregameFailure(f"cannot hydrate games.parquet: {SCHEDULES_REL} missing")
                pd.read_csv(sched).to_parquet(path, index=False)
                out["hydrated"].append("games")
        if not path.is_file():
            raise PregameFailure(f"missing required parquet: {PARQUET_DIR_REL / (name + '.parquet')}")
        df = pd.read_parquet(path)
        cols = set(map(str, df.columns))
        missing = set(spec["columns"]) - cols
        if len(df.columns) < spec["n_columns"] or missing:
            raise PregameFailure(
                f"{name}.parquet schema drift: {len(df.columns)} cols (need {spec['n_columns']}), missing {sorted(missing)[:5]}"
            )
        if name == "games" and len(df.columns) != spec["n_columns"]:
            raise PregameFailure(f"games.parquet has {len(df.columns)} cols, canonical is {spec['n_columns']}")
        if len(df) < spec.get("min_rows", 1):
            raise PregameFailure(f"{name}.parquet has {len(df)} rows < min_rows {spec['min_rows']}")
        out[name] = {"columns": len(df.columns), "rows": int(len(df))}
    return out


# ───────────────────────── subprocess seam (patched in tests) ─────────────────────────
def _run(argv: list[str], *, cwd: Path, env: dict[str, str], timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def _need_ok(cp: subprocess.CompletedProcess, label: str) -> str:
    if cp.returncode != 0:
        tail = ((cp.stderr or "") + (cp.stdout or ""))[-400:]
        tail = re.sub(r"(sk-[A-Za-z0-9_\-]{8,})", "[redacted]", tail)
        raise PregameFailure(f"{label} failed rc={cp.returncode}: {tail}")
    return cp.stdout or ""


# ───────────────────────── dossier metric extraction (pure) ─────────────────────────
def _dig(d: Any, *path: str) -> Any:
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def _collect_keys(node: Any, key: str, acc: list[float]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key and isinstance(v, (int, float)) and not isinstance(v, bool):
                acc.append(float(v))
            else:
                _collect_keys(v, key, acc)
    elif isinstance(node, list):
        for v in node:
            _collect_keys(v, key, acc)


def extract_dossier_metrics(bundle: dict[str, Any]) -> dict[str, Any]:
    s1b, s2, s5 = (bundle.get(k) or {} for k in
                   ("stage1b_5367_equations_pre_sim_review", "stage2_jev_spine_and_10k_simulation", "stage5_360_conjunction_gate"))
    gaps: list[float] = []
    for k in ("sinkhorn_l1_marginal_error", "max_world_conservation_residual", "conservation_residual_linf"):
        _collect_keys(bundle, k, gaps)
    fit = s5.get("board_fitness") or {}
    return {
        "jev_snaps": _dig(s2, "sovereign_v63_frontier_receipt", "upstream_bridge_deltas", "jev_snaps_ingested"),
        "jev_l1_prior_shift": _dig(s2, "jev_v61_coupling_receipt", "l1_prior_shift"),
        "stage1b_js_shrinkage": _dig(s1b, "cognitive_router_4stage_execution", "stage_d_james_stein_shrinkage"),
        "msra_streams_skipped": _dig(s1b, "master_situational_reasoning_aggregator", "streams_skipped_count"),
        "sinkhorn_conservation_gap": max(gaps) if gaps else None,
        "board_two_sided_coverage": fit.get("two_sided_coverage"),
        "board_age_hours": fit.get("board_age_hours"),
    }


def evaluate_checklist(metrics: dict[str, Any], dossier_guard_ok: bool | None, secret_hits: int | None) -> dict[str, dict[str, Any]]:
    """Nine checklist items. A missing (None) metric is always FAIL."""
    def chk(val: Any, ok: Callable[[Any], bool]) -> dict[str, Any]:
        return {"value": val, "pass": bool(val is not None and ok(val))}

    m = metrics
    return {
        "jev_snaps>=120": chk(m.get("jev_snaps"), lambda v: v >= 120),
        "jev_l1_prior_shift>0": chk(m.get("jev_l1_prior_shift"), lambda v: v > 0),
        "stage1b_js_shrinkage!=0": chk(m.get("stage1b_js_shrinkage"), lambda v: v != 0),
        "msra_streams_skipped==0": chk(m.get("msra_streams_skipped"), lambda v: v == 0),
        "sinkhorn_conservation_gap<1e-4": chk(m.get("sinkhorn_conservation_gap"), lambda v: v < 1e-4),
        "board_two_sided_coverage>=0.95": chk(m.get("board_two_sided_coverage"), lambda v: v >= 0.95),
        "board_age_hours<=2.0": chk(m.get("board_age_hours"), lambda v: v <= 2.0),
        "dossier_guard==PASS": {"value": dossier_guard_ok, "pass": dossier_guard_ok is True},
        "secret_scan==0": {"value": secret_hits, "pass": secret_hits == 0},
    }


def rank_plays(bundle: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Split Stage-5 evaluations into official vs quarantined. Confidence stays integer XX/100."""
    s5 = bundle.get("stage5_360_conjunction_gate") or {}
    official: list[dict[str, Any]] = []
    gated: list[dict[str, Any]] = []
    for ev in list(s5.get("game_line_evaluations") or []) + list(s5.get("core_prop_evaluations") or []):
        dec = str(ev.get("decision") or "")
        row = {
            "market": ev.get("market"), "selection": ev.get("selection"),
            "confidence": ev.get("confidence_score"), "edge": ev.get("net_edge"),
            "decision": dec, "gate_reason": ev.get("gate_reason"),
        }
        if ev.get("publishAllowed") is True and not dec.startswith("PASS") and dec not in ("", "NONE"):
            official.append(row)
        else:
            gated.append(row)

    def conf_key(r: dict[str, Any]) -> int:
        m = re.match(r"\s*(\d+)\s*/\s*100", str(r.get("confidence") or ""))
        return int(m.group(1)) if m else -1

    official.sort(key=conf_key, reverse=True)
    gated.sort(key=conf_key, reverse=True)
    return {"official_gate_cleared_plays": official, "quarantined_gated_markets": gated}


def cross_model_alerts(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    s2 = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
    v61 = s2.get("sovereign_v61_coach_first_summary") or {}
    bm = s2.get("baker_mchale_analytic_crosscheck") or {}
    out: list[dict[str, Any]] = []
    for k in ("projected_car", "projected_total", "projected_spread"):
        a, b = v61.get(k), bm.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) >= 1.0:
            out.append({"field": k, "v61": a, "baker_mchale": b, "abs_gap": round(abs(a - b), 3)})
    return out


# ───────────────────────── processes ─────────────────────────
class Ctx:
    def __init__(self, away: str, home: str, week: int, dfs: bool, repo_root: Path, environ: dict[str, str]):
        self.away, self.home, self.week, self.dfs = away, home, week, dfs
        self.root, self.environ = repo_root, dict(environ)
        self.env: dict[str, str] = {}
        self.tsx: list[str] = []
        self.started = time.time()
        self.data: dict[str, Any] = {}

    @property
    def tag(self) -> str:
        return f"{self.away}@{self.home}"

    @property
    def lc(self) -> str:
        return f"{self.away.lower()}_{self.home.lower()}"

    def board_rel(self) -> str:
        return f"data/engine/week{self.week}_{self.lc}_dk_live_board.json"

    def dossier_path(self) -> Path:
        return self.root / "data/engine" / f"connected_workflow_dossier_{self.lc}_week{self.week}.json"

    def py(self, script: str, *args: str, timeout: int = 900) -> str:
        cp = _run([sys.executable, str(self.root / script), *args], cwd=self.root, env=self.env, timeout=timeout)
        return _need_ok(cp, script)


def proc00(c: Ctx) -> dict[str, Any]:
    c.tsx = resolve_tsx(c.root)
    src, key = resolve_openrouter_key(c.environ, Path.home())
    c.env = build_child_env(c.root, c.week, c.environ, key, c.tsx)
    pq = validate_parquets(c.root)
    return {"tsx": c.tsx[-1].replace("\\", "/").split("/node_modules/")[-1], "openrouter_key_source": src,
            "typesafe_key_dropped": True, "approved_weeks": c.env["GSE_OPERATOR_APPROVED_SIM_WEEKS"], "parquets": pq}


def proc01(c: Ctx) -> dict[str, Any]:
    """Rebuild the DK/ESPN board then ALWAYS merge Pinnacle two-sided prices (--drop-unpriced)."""
    c.py("scripts/ops/build_board_from_dk_live.py", "--away", c.away, "--home", c.home, "--week", str(c.week), timeout=600)
    snaps = sorted((c.root / "data/engine").glob("*pinnacle_360_pricecheck*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    snap = next((s for s in snaps if c.tag in (json.loads(s.read_text(encoding="utf-8")).get("games") or {})), None)
    if snap is None:
        raise PregameFailure(f"no Pinnacle 360 snapshot covers {c.tag}; run fetch_pinnacle_360_pricecheck.py")
    c.py("scripts/ops/merge_pinnacle_prices_into_board.py", "--board", c.board_rel(),
         "--pinnacle", str(snap.relative_to(c.root)), "--tag", c.tag, "--drop-unpriced", timeout=300)
    board = json.loads((c.root / c.board_rel()).read_text(encoding="utf-8"))
    return assert_board_fit(board, c.board_rel(), snap.name)


def assert_board_fit(board: dict[str, Any], rel: str, snap_name: str = "", now: datetime | None = None) -> dict[str, Any]:
    """Fail closed on an unpriced or stale board (the 0/168 regression and 3-week-old snapshots)."""
    props = board.get("props") or []
    total = int(board.get("props_count") or len(props))
    if board.get("two_sided_priced_count") is not None:
        priced = int(board["two_sided_priced_count"])
    else:
        priced = sum(1 for r in props if r.get("has_price") is True)
    if total <= 0:
        raise PregameFailure(f"{rel}: board has zero props")
    cov = priced / total
    if cov < 0.95:
        raise PregameFailure(f"{rel}: two_sided_coverage {priced}/{total}={cov:.3f} < 0.95 after Pinnacle merge")
    ts = board.get("fetched_at_utc") or board.get("generated_at_utc")
    if not ts:
        raise PregameFailure(f"{rel}: board carries no timestamp")
    dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    age = ((now or datetime.now(timezone.utc)) - dt).total_seconds() / 3600.0
    if age > 2.0:
        raise PregameFailure(f"{rel}: board age {age:.2f}h > 2.0h")
    return {"board": rel, "pinnacle_snapshot": snap_name, "props": total, "priced": priced,
            "two_sided_coverage": round(cov, 4), "board_age_hours": round(age, 3)}


_STAGE0_SNIPPET = (
    "import json,sys\n"
    "from scripts.ops.enforce_stage0_roster_and_board_allowlist import apply_stage0_qb1_live_starter_resolutions as ap, require_week as rw, load_stage0_game_roster_allowlist as la\n"
    "away,home,week,board=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]\n"
    "s=ap(rw(week),week); q=s['confirmed_qb1']\n"
    "miss=[t for t in (away,home) if not str(q.get(t) or '').strip()]\n"
    "if miss: raise SystemExit('no confirmed QB1 for '+','.join(miss))\n"
    "al=la(away=away,home=home,week=week,board_rel_path=board)\n"
    "print('STAGE0_RESULT: '+json.dumps({'confirmed_qb1':{t:q[t] for t in (away,home)},'allowlist_keys':sorted(al)[:8]},default=str))\n"
)


def proc02(c: Ctx) -> dict[str, Any]:
    c.py("scripts/ops/build_live_stage0_truth.py", "--season", "2026", "--week", str(c.week), timeout=600)
    cp = _run([sys.executable, "-c", _STAGE0_SNIPPET, c.away, c.home, str(c.week), c.board_rel()],
              cwd=c.root, env=c.env, timeout=300)
    out = _need_ok(cp, "stage0 roster/allowlist gate")
    line = next((l for l in out.splitlines() if l.startswith("STAGE0_RESULT: ")), None)
    if not line:
        raise PregameFailure("stage0 gate emitted no STAGE0_RESULT")
    return json.loads(line[len("STAGE0_RESULT: "):])


def proc03(c: Ctx) -> dict[str, Any]:
    out = c.py("scripts/ops/build_jev_spine_for_game.py", "--away", c.away, "--home", c.home, "--week", str(c.week), timeout=1500)
    line = next((l for l in out.splitlines() if l.startswith("SPINE_RESULT: ")), None)
    if not line:
        raise PregameFailure("JEV spine builder emitted no SPINE_RESULT line")
    res = json.loads(line[len("SPINE_RESULT: "):])
    if not res.get("valid"):
        raise PregameFailure(f"JEV spine invalid: {res}")
    snaps = res.get("snaps")
    if not isinstance(snaps, int) or snaps < 120:
        raise PregameFailure(f"JEV spine snaps={snaps} < 120")
    c.data["spine"] = res
    return {"spine": res}


def proc04(c: Ctx) -> dict[str, Any]:
    c.py("scripts/ops/gse_connected_game_workflow.py", "--away", c.away, "--home", c.home, "--week", str(c.week),
         "--board-json", c.board_rel(), "--n-sims", "10000", "--coach-first", timeout=2400)
    p = c.dossier_path()
    if not p.is_file() or p.stat().st_mtime < c.started - 5:
        raise PregameFailure(f"workflow did not write a fresh dossier at {p.name}")
    bundle = json.loads(p.read_text(encoding="utf-8"))
    if str(bundle.get("matchup", "")).replace(" ", "").upper() != c.tag:
        raise PregameFailure(f"dossier matchup {bundle.get('matchup')!r} != {c.tag}")
    c.data["bundle"] = bundle
    m = extract_dossier_metrics(bundle)
    c.data["metrics"] = m
    return {"dossier": p.name, "master_bundle_sha256": bundle.get("master_bundle_sha256"), "metrics": m}


def proc05(c: Ctx) -> dict[str, Any]:
    dossier = str(c.dossier_path().relative_to(c.root))
    c.py("scripts/ops/autonomous_pregame_board.py", "--game", c.away, c.home, "--week", str(c.week),
         "--force", "--bundle", dossier, timeout=900)
    out = c.py("scripts/ops/eval_period_families.py", "--bundle", dossier, "--matchup", c.tag, timeout=300)
    c.data["period_stdout_tail"] = out.strip().splitlines()[-12:]
    res: dict[str, Any] = {"board_refresh": "ok", "period_families_lines": len(out.splitlines())}
    if c.dfs:
        c.py("scripts/ops/build_mnf_showdown_dfs_audit.py", "--dossier", dossier, timeout=900)
        res["showdown_dfs"] = "built"
    return res


def proc06(c: Ctx) -> dict[str, Any]:
    r: dict[str, Any] = {}
    sc = _run(["node", "scripts/guardrails/secret-scan.mjs", "--all"], cwd=c.root, env=c.env, timeout=600)
    m = re.search(r"(\d+)\s+secrets?\s+found", (sc.stdout or "").lower())
    hits = int(m.group(1)) if m else (0 if sc.returncode == 0 else None)
    r["secret_hits"] = hits
    dg = _run([sys.executable, "scripts/guardrails/connected-workflow-dossier-guard.py"], cwd=c.root, env=c.env, timeout=600)
    r["dossier_guard_ok"] = dg.returncode == 0
    for label, argv in (
        ("consistency_gate", ["node", "scripts/ops/consistency-gate.mjs"]),
        ("gse_data_tests", [sys.executable, "scripts/data/gse_data_tests.py"]),
    ):
        r[label] = _run(argv, cwd=c.root, env=c.env, timeout=900).returncode == 0
    if c.env.get("DATABASE_URL") or Path("/opt/data/work/dburl").is_file():
        np_ = _run([sys.executable, "scripts/ops/neon_probe.py"], cwd=c.root, env=c.env, timeout=120)
        r["neon_probe"] = "PASS" if np_.returncode == 0 else "ATTENTION"
    else:
        r["neon_probe"] = "UNVERIFIED_NO_DB_URL"
    c.data["proc06"] = r
    bad = [k for k in ("consistency_gate", "gse_data_tests", "dossier_guard_ok") if r[k] is not True]
    if hits is None or hits > 0:
        bad.append("secret_scan")
    if r["neon_probe"] == "ATTENTION":
        bad.append("neon_probe")
    if bad:
        raise PregameFailure(f"verification failed: {bad}")
    return r


PROCS: list[tuple[str, Callable[[Ctx], dict[str, Any]]]] = [
    ("PROC-00", proc00), ("PROC-01", proc01), ("PROC-02", proc02), ("PROC-03", proc03),
    ("PROC-04", proc04), ("PROC-05", proc05), ("PROC-06", proc06),
]


# ───────────────────────── orchestration ─────────────────────────
def _canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, default=str, separators=(",", ":"))


def run_chain(c: Ctx, procs: list[tuple[str, Callable[[Ctx], dict[str, Any]]]] | None = None) -> dict[str, Any]:
    procs = procs or PROCS
    receipts: dict[str, Any] = {}
    prev = "GENESIS"
    blocked_by: str | None = None
    for pid, fn in procs:
        if blocked_by:
            receipts[pid] = {"status": "NOT_RUN", "wall_clock_sec": 0.0, "receipt_sha256": "",
                             "reason": f"blocked by failed {blocked_by}"}
            continue
        t0 = time.monotonic()
        try:
            result = fn(c)
            status, reason = "PASS", None
        except Exception as exc:  # recorded verbatim in the manifest, and it blocks every later process
            result, status = {}, "FAIL"
            reason = re.sub(r"(sk-[A-Za-z0-9_\-]{8,})", "[redacted]", f"{type(exc).__name__}: {exc}")
            blocked_by = pid
        sha = hashlib.sha256((prev + _canon({"pid": pid, "status": status, "result": result, "reason": reason})).encode()).hexdigest()
        receipts[pid] = {"status": status, "wall_clock_sec": round(time.monotonic() - t0, 3),
                         "receipt_sha256": sha, "prev_sha256": prev, "result": result}
        if reason:
            receipts[pid]["reason"] = reason
        prev = sha
        print(f"[{pid}] {status} {receipts[pid]['wall_clock_sec']}s sha={sha[:12]}" + (f" :: {reason}" if reason else ""), flush=True)
    return receipts


def build_manifest(c: Ctx, receipts: dict[str, Any]) -> dict[str, Any]:
    failed = [p for p, r in receipts.items() if r["status"] != "PASS"]
    bundle = c.data.get("bundle") or {}
    p06 = c.data.get("proc06") or {}
    checklist = evaluate_checklist(c.data.get("metrics") or {}, p06.get("dossier_guard_ok"), p06.get("secret_hits"))
    cl_ok = all(v["pass"] for v in checklist.values())
    ranked = rank_plays(bundle) if bundle else {"official_gate_cleared_plays": [], "quarantined_gated_markets": []}
    if failed or not cl_ok:  # fail closed: nothing is "official" off an unverified run
        ranked["quarantined_gated_markets"] = ranked["official_gate_cleared_plays"] + ranked["quarantined_gated_markets"]
        ranked["official_gate_cleared_plays"] = []
    ranked["period_markets_vs_pinnacle_kalshi"] = c.data.get("period_stdout_tail", [])
    ranked["cross_model_disagreement_alerts"] = cross_model_alerts(bundle) if bundle else []
    verdict = "FAILED_PROCESS" if failed else ("CLEARED" if cl_ok else "BLOCKED_CHECKLIST")
    return {
        "schema": "gse_pregame_manifest_v2", "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "matchup": c.tag, "week": c.week, "verdict": verdict, "failed_processes": failed,
        "processes": receipts, "checklist": checklist, "ranked_confidence": ranked,
        "chain_head_sha256": next((r["receipt_sha256"] for r in reversed(list(receipts.values())) if r.get("receipt_sha256")), ""),
    }


def main(argv: list[str] | None = None, repo_root: Path = REPO_ROOT, environ: dict[str, str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSE one-command pregame runner (PROC-00..PROC-06)")
    ap.add_argument("--away", required=True)
    ap.add_argument("--home", required=True)
    ap.add_argument("--week", type=int, required=True)
    ap.add_argument("--dfs", action="store_true", help="also build the Showdown DFS audit (PROC-05)")
    ap.add_argument("--strict-gates", action="store_true", help="exit 3 unless every checklist item passes")
    a = ap.parse_args(argv)
    c = Ctx(a.away.upper(), a.home.upper(), a.week, a.dfs, repo_root, environ if environ is not None else dict(os.environ))
    receipts = run_chain(c)
    manifest = build_manifest(c, receipts)
    out = repo_root / "data/audits" / f"pregame_manifest_{c.away}_{c.home}_w{c.week}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    r = manifest["ranked_confidence"]
    print(f"\nverdict={manifest['verdict']} official={len(r['official_gate_cleared_plays'])} "
          f"gated={len(r['quarantined_gated_markets'])} alerts={len(r['cross_model_disagreement_alerts'])}\nmanifest: {out}")
    if manifest["failed_processes"]:
        return 2
    if a.strict_gates and manifest["verdict"] != "CLEARED":
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
