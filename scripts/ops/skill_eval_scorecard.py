#!/usr/bin/env python3
"""Uber-style Agent-Skill Evaluation Telemetry & Weekly Scorecard (`X AM 2026-11-26 F3`).

Logs structured skill invocation outcomes (grounded in external verification checks:
pytest, guardrail, preflight, or settlement) into JSONL telemetry and aggregates
per-skill pass rates, Wilson 95% CIs, p50/p95 latencies, external verification
coverage, and AdMem-style noisy-OR utility into a weekly scorecard.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TELEMETRY_PATH = REPO_ROOT / "data" / "engine" / "skill_eval_telemetry.jsonl"
ALLOWED_STATUSES = frozenset({"pass", "fail", "partial"})
ALLOWED_PROOF_TYPES = frozenset({"pytest", "guardrail", "preflight", "settlement", "none"})


def _wilson_ci_95(wins: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = wins / float(n)
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def _percentile(sorted_vals: Sequence[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return round(float(sorted_vals[0]), 2)
    pos = (len(sorted_vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return round(float(sorted_vals[lo]), 2)
    frac = pos - lo
    val = sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac
    return round(float(val), 2)


def log_skill_invocation(
    *,
    skill_name: str,
    entrypoint: str,
    status: str,
    latency_ms: float,
    external_proof_type: str,
    external_proof_passed: bool,
    expected_outcome: str,
    realized_outcome: str,
    telemetry_path: str | Path | None = None,
) -> dict[str, Any]:
    """Append a single pure-ASCII skill evaluation event to telemetry JSONL."""
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Unsupported status '{status}'; expected one of {sorted(ALLOWED_STATUSES)}")
    if external_proof_type not in ALLOWED_PROOF_TYPES:
        raise ValueError(f"Unsupported proof type '{external_proof_type}'")

    event = {
        "invocation_id": f"sk_{uuid.uuid4().hex[:12]}",
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skill_name": skill_name,
        "entrypoint": entrypoint,
        "status": status,
        "polarity": "success" if status == "pass" else "failure",
        "latency_ms": round(float(latency_ms), 2),
        "external_proof_type": external_proof_type,
        "external_proof_passed": bool(external_proof_passed),
        "expected_outcome": expected_outcome,
        "realized_outcome": realized_outcome,
    }
    path = Path(telemetry_path) if telemetry_path is not None else DEFAULT_TELEMETRY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event) + "\n")
    return event


def run_measured_skill(
    *,
    skill_name: str,
    cmd: Sequence[str],
    expected_outcome: str,
    external_proof_type: str = "guardrail",
    telemetry_path: str | Path | None = None,
    cwd: str | Path | None = None,
) -> dict[str, Any]:
    """Execute a local skill command, measure latency/exit code, and log telemetry."""
    t0 = time.perf_counter()
    proc = subprocess.run(
        list(cmd),
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    ok = proc.returncode == 0
    tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-1:] or [""]
    realized = f"rc={proc.returncode} | {tail[0][:160]}"
    return log_skill_invocation(
        skill_name=skill_name,
        entrypoint=" ".join(cmd),
        status="pass" if ok else "fail",
        latency_ms=elapsed_ms,
        external_proof_type=external_proof_type,
        external_proof_passed=ok,
        expected_outcome=expected_outcome,
        realized_outcome=realized,
        telemetry_path=telemetry_path,
    )


def compute_skill_scorecard(telemetry_path: str | Path | None = None) -> dict[str, Any]:
    """Aggregate JSONL skill invocations into an enterprise evaluation scorecard."""
    path = Path(telemetry_path) if telemetry_path is not None else DEFAULT_TELEMETRY_PATH
    events: list[Mapping[str, Any]] = []
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line:
                events.append(json.loads(line))

    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for ev in events:
        grouped.setdefault(str(ev["skill_name"]), []).append(ev)

    skills_summary: list[dict[str, Any]] = []
    for name in sorted(grouped):
        rows = grouped[name]
        n = len(rows)
        passes = sum(1 for r in rows if r.get("status") == "pass")
        fails = sum(1 for r in rows if r.get("status") == "fail")
        partials = sum(1 for r in rows if r.get("status") == "partial")
        ext_verified = sum(
            1 for r in rows if r.get("external_proof_type") != "none" and bool(r.get("external_proof_passed"))
        )
        latencies = sorted(float(r.get("latency_ms", 0.0)) for r in rows)

        # AdMem-inspired noisy-OR utility: rewards verified passes, damps on unverified or failed runs
        prod_complement = 1.0
        fail_penalty = 1.0
        for r in rows:
            if r.get("status") == "pass":
                cred = 0.35 if r.get("external_proof_type") != "none" else 0.08
                prod_complement *= (1.0 - cred)
            elif r.get("status") == "fail":
                fail_penalty *= 0.85
        utility = round((1.0 - prod_complement) * fail_penalty, 4)

        pass_rate = passes / float(n) if n else 0.0
        ci_lo, ci_hi = _wilson_ci_95(passes, n)
        ext_ratio = round(ext_verified / float(n), 4) if n else 0.0

        if n < 5:
            health_band = "INSUFFICIENT_N"
        elif pass_rate >= 0.90 and ext_ratio >= 0.80:
            health_band = "HEALTHY"
        elif pass_rate >= 0.70:
            health_band = "WATCH"
        else:
            health_band = "QUARANTINE"

        skills_summary.append(
            {
                "skill_name": name,
                "invocations": n,
                "pass_count": passes,
                "fail_count": fails,
                "partial_count": partials,
                "pass_rate": round(pass_rate, 4),
                "wilson_ci_95": [ci_lo, ci_hi],
                "external_verified_count": ext_verified,
                "external_verified_ratio": ext_ratio,
                "p50_latency_ms": _percentile(latencies, 0.50),
                "p95_latency_ms": _percentile(latencies, 0.95),
                "noisy_or_utility": utility,
                "health_band": health_band,
            }
        )

    total_n = len(events)
    total_passes = sum(s["pass_count"] for s in skills_summary)
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "telemetry_path": str(path),
        "total_invocations": total_n,
        "overall_pass_rate": round(total_passes / float(total_n), 4) if total_n else 0.0,
        "skill_count": len(skills_summary),
        "skills": skills_summary,
    }


def audit_mcp_configs_and_hooks(
    telemetry_path: str | Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """MCP-V70-6: Audit workspace MCP configs & measure live V70 Code Mode + AgentDB search probes."""
    root = repo_root or REPO_ROOT
    t_path = Path(telemetry_path) if telemetry_path is not None else DEFAULT_TELEMETRY_PATH

    mcp_json_p = root / ".mcp.json"
    mcp_valid = False
    server_count = 0
    bad_tokens: list[str] = []
    if mcp_json_p.exists():
        raw_txt = mcp_json_p.read_text(encoding="utf-8")
        try:
            parsed = json.loads(raw_txt)
            servers = parsed.get("mcpServers") or {}
            mcp_valid = isinstance(servers, dict) and len(servers) > 0
            server_count = len(servers) if isinstance(servers, dict) else 0
            if "YOUR_" in raw_txt:
                bad_tokens.append("placeholder_YOUR_token_found")
            if "apple-notes" in servers and sys.platform.startswith("win"):
                bad_tokens.append("macos_only_apple_notes_on_windows")
        except Exception as exc:
            bad_tokens.append(f"json_parse_error:{exc}")

    log_skill_invocation(
        skill_name="mcp-config-hygiene",
        entrypoint="audit_mcp_configs_and_hooks",
        status="pass" if (mcp_valid and not bad_tokens) else "fail",
        latency_ms=2.0,
        external_proof_type="guardrail",
        external_proof_passed=bool(mcp_valid and not bad_tokens),
        expected_outcome="Valid .mcp.json with zero placeholders and Windows-safe connectors",
        realized_outcome=f"valid={mcp_valid} servers={server_count} issues={bad_tokens}",
        telemetry_path=t_path,
    )

    probes = [
        (
            "mcp-code-mode-gateway",
            [
                sys.executable,
                "-c",
                "from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer; s=GSEIntelligenceMCPServer(); r=s.handle_request({'jsonrpc':'2.0','id':1,'method':'code_mode/search','params':{'query':'conformal','role':'research_readonly','top_k':3}}); assert r and r['result']['ok']; print('CODE_MODE_OK')",
            ],
            "JSON-RPC code_mode/search returns typed stubs",
            "guardrail",
        ),
        (
            "agentdb-vector-search",
            [
                sys.executable,
                "scripts/ops/agentdb_vector_search.py",
                "search-tools",
                "--db",
                str(root / ".agentdb" / "gse_vectors.sqlite"),
                "--query",
                "conformal calibration",
                "--role",
                "research_readonly",
                "--top-k",
                "3",
            ],
            "AgentDB search-tools returns verified mcp_tools hits",
            "guardrail",
        ),
    ]
    for s_name, cmd, exp, proof in probes:
        run_measured_skill(
            skill_name=s_name,
            cmd=cmd,
            expected_outcome=exp,
            external_proof_type=proof,
            telemetry_path=t_path,
            cwd=root,
        )

    return {
        "ok": mcp_valid and not bad_tokens,
        "mcp_json_valid": mcp_valid,
        "server_count": server_count,
        "issues": bad_tokens,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agent-skill evaluation telemetry & scorecard")
    parser.add_argument("--telemetry", default=None, help="Telemetry JSONL path")
    parser.add_argument("--run-seed", action="store_true", help="Execute measured local skill checks and record telemetry")
    parser.add_argument("--check-mcp-hooks", action="store_true", help="Audit .mcp.json and run live MCP/AgentDB telemetry probes")
    parser.add_argument("--scorecard", action="store_true", help="Print aggregated scorecard")
    parser.add_argument("--out", default=None, help="Optional output scorecard JSON path")
    args = parser.parse_args(argv)

    t_path = Path(args.telemetry) if args.telemetry else DEFAULT_TELEMETRY_PATH
    if args.run_seed:
        specs = [
            (
                "structure-consistency-audit",
                [sys.executable, "scripts/ops/audit_structure_and_consistency.py", "--no-write"],
                "10/10 structure consistency audit passes",
                "guardrail",
            ),
            (
                "tao-setup",
                [sys.executable, "scripts/ops/tao_setup_preflight.py", "--check"],
                "TAO preflight + roster & ledger truth pass",
                "preflight",
            ),
            (
                "sweep-kernel-verifier",
                [sys.executable, "intelligence/kernels/sweep_2026_11_26_clean_pocket_escape_rest_kernels.py"],
                "Compute verified @nflmcp, W1 escape, W2 net rest kernels",
                "guardrail",
            ),
        ]
        for s_name, cmd, exp, proof in specs:
            run_measured_skill(
                skill_name=s_name,
                cmd=cmd,
                expected_outcome=exp,
                external_proof_type=proof,
                telemetry_path=t_path,
                cwd=REPO_ROOT,
            )

    mcp_audit = None
    if args.check_mcp_hooks:
        mcp_audit = audit_mcp_configs_and_hooks(telemetry_path=t_path, repo_root=REPO_ROOT)

    card = compute_skill_scorecard(t_path)
    if mcp_audit is not None:
        card["mcp_hook_audit"] = mcp_audit
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(card, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
