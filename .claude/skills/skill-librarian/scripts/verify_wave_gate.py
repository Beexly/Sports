#!/usr/bin/env python3
"""Stage 5 (Deterministic Gate & Advance): 6-Check Wave Verification Gate.

Enforces all 6 mandatory invariants for a locked Skill Librarian wave:
  1. Hash integrity (immutable contract fields + referenced SKILL.md hashes + prior wave DAG)
  2. Completeness (100% of wave steps status == "passed" or signed "waived_by_human")
  3. Fresh evidence (exists, non-empty, inside allowed roots, mtime >= run_started_at)
  4. Command & Workspace proof (command steps exit_code == 0 + fresh log; workspace snapshot proof)
  5. Blind refuter survival (refuter-report-wave-<N>.json fresh, 100% step coverage, 0 refuted)
  6. Bounded loop guard (.skill-librarian/runs/<run_id>/gate-state.json, default max 3 blocks)

Exit codes:
  0 -> Wave PASSED all 6 checks
  2 -> Fixable gate failure (retry_count < max_retries)
  3 -> Retry exhausted / escalated block (retry_count >= max_retries -> blocked_for_human)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _common import (  # noqa: E402
    ContractValidationError,
    append_bus_telemetry,
    compute_waiver_signature,
    extract_immutable_contract_digest,
    find_active_run,
    is_within_allowed_roots,
    parse_iso_utc_timestamp,
    read_json_utf8,
    sha256_file,
    to_posix_str,
    utc_now_floored,
    validate_and_order_wave_dag,
    write_json_lf,
)
from verify_workspace_evidence import verify_workspace_snapshot  # noqa: E402


def _resolve_evidence_file(raw_path: str, workspace_root: Path, run_dir: Path) -> Path:
    p = Path(raw_path).expanduser()
    if p.is_absolute():
        return p
    ws_candidate = workspace_root / p
    if ws_candidate.exists():
        return ws_candidate
    run_candidate = run_dir / p
    if run_candidate.exists():
        return run_candidate
    return ws_candidate


def _locate_refuter_report(run_dir: Path, wave_id: str) -> Path:
    candidates = [run_dir / f"refuter-report-wave-{wave_id}.json"]
    if wave_id.lower().startswith("wave-"):
        suffix = wave_id[5:]
        if suffix:
            candidates.append(run_dir / f"refuter-report-wave-{suffix}.json")
        candidates.append(run_dir / f"refuter-report-{wave_id}.json")
    elif wave_id.lower().startswith("wave_"):
        suffix = wave_id[5:]
        if suffix:
            candidates.append(run_dir / f"refuter-report-wave-{suffix}.json")
    for cand in candidates:
        if cand.is_file():
            return cand
    return candidates[0]


def evaluate_wave_gate(
    *,
    run_dir: Path,
    wave_id: str | None = None,
    workspace_root: Path | None = None,
    extra_allowed_roots: list[Path] | None = None,
    max_retries_override: int | None = None,
) -> tuple[int, dict[str, Any]]:
    """Run all 6 wave gate checks and return (exit_code, structured_summary)."""
    ws = (workspace_root or Path.cwd()).resolve()
    rdir = run_dir.resolve()
    allowed_roots = [ws, rdir, *(extra_allowed_roots or [])]

    lock_path = rdir / "run-lock.json"
    contract_path = rdir / "wave-contract.json"
    gate_state_path = rdir / "gate-state.json"

    violations: list[str] = []
    missing_steps: list[str] = []
    refuted_steps: list[str] = []

    # Load existing gate-state early so loop guard always tracks attempts accurately
    gate_state: dict[str, Any] = {"schema_version": 1, "waves": {}}
    if gate_state_path.is_file():
        try:
            loaded_gs = read_json_utf8(gate_state_path)
            if isinstance(loaded_gs, dict) and isinstance(loaded_gs.get("waves"), dict):
                gate_state = loaded_gs
        except Exception:
            violations.append("gate-state.json is corrupted or unreadable")

    # ── Check 1: Hash Integrity & Lock Validation ──────────────────────────
    run_lock: dict[str, Any] | None = None
    contract: dict[str, Any] | None = None
    run_started_epoch: float = 0.0

    if not lock_path.is_file():
        violations.append(f"Missing run-lock.json at {to_posix_str(lock_path)}")
    else:
        try:
            loaded_lock = read_json_utf8(lock_path)
            if not isinstance(loaded_lock, dict):
                violations.append("run-lock.json root must be a JSON object")
            else:
                run_lock = loaded_lock
        except Exception as exc:
            violations.append(f"Failed to parse run-lock.json: {exc}")

    if not contract_path.is_file():
        violations.append(f"Missing wave-contract.json at {to_posix_str(contract_path)}")
    else:
        try:
            loaded_contract = read_json_utf8(contract_path)
            if not isinstance(loaded_contract, dict):
                violations.append("wave-contract.json root must be a JSON object")
            else:
                contract = loaded_contract
        except Exception as exc:
            violations.append(f"Failed to parse wave-contract.json: {exc}")

    target_wave_id = wave_id
    if not target_wave_id:
        active_info = find_active_run(ws)
        if active_info and Path(active_info[1].get("run_dir", "")).resolve() == rdir:
            target_wave_id = str(active_info[1].get("active_wave") or "")
        if not target_wave_id and run_lock:
            topo = run_lock.get("topological_wave_order") or []
            for wid in topo:
                if not gate_state["waves"].get(wid, {}).get("passed"):
                    target_wave_id = str(wid)
                    break
            if not target_wave_id and topo:
                target_wave_id = str(topo[-1])
    target_wave_id = str(target_wave_id or "unknown")

    max_retries = max_retries_override or int((run_lock or {}).get("max_retries") or 3)

    if run_lock is not None:
        try:
            run_started_epoch = parse_iso_utc_timestamp(str(run_lock.get("run_started_at") or ""))
        except ValueError as exc:
            violations.append(f"Invalid run_started_at in run-lock.json: {exc}")

        skill_hashes = run_lock.get("skill_hashes")
        if not isinstance(skill_hashes, dict) or not skill_hashes:
            violations.append("run-lock.json missing non-empty 'skill_hashes'")
        else:
            for sname, sinfo in skill_hashes.items():
                spath = Path(str(sinfo.get("skill_md_path") or ""))
                expected_sha = str(sinfo.get("sha256") or "")
                if not spath.is_file():
                    violations.append(f"Locked SKILL.md missing for skill {sname!r}: {to_posix_str(spath)}")
                else:
                    actual_sha = sha256_file(spath)
                    if actual_sha != expected_sha:
                        violations.append(
                            f"SKILL.md hash mismatch for {sname!r} (locked={expected_sha[:12]}..., actual={actual_sha[:12]}...)"
                        )

    target_wave_obj: dict[str, Any] | None = None
    if contract is not None and run_lock is not None:
        try:
            validate_and_order_wave_dag(contract.get("waves", []))
            current_immutable, current_sha = extract_immutable_contract_digest(contract)
            locked_sha = str(run_lock.get("contract_immutable_sha256") or "")
            if current_sha != locked_sha:
                violations.append(
                    "Contract tamper detected: wave-contract.json immutable requirements or DAG differ from run-lock.json"
                )
            locked_steps = run_lock.get("immutable_steps") or []
            if current_immutable != locked_steps:
                violations.append("Contract step definitions differ from locked baseline in run-lock.json")
        except ContractValidationError as exc:
            violations.append(f"Contract validation failed: {exc}")

        for w in contract.get("waves", []):
            if isinstance(w, dict) and str(w.get("wave_id")) == target_wave_id:
                target_wave_obj = w
                break

        if target_wave_obj is None:
            violations.append(f"Wave {target_wave_id!r} does not exist in wave-contract.json")
        else:
            # Verify prior wave dependencies have already passed
            for dep_wave in target_wave_obj.get("depends_on") or []:
                dep_state = gate_state["waves"].get(str(dep_wave), {})
                if not dep_state.get("passed"):
                    violations.append(
                        f"Wave {target_wave_id!r} cannot pass before dependency wave {dep_wave!r} has passed"
                    )

    # ── Checks 2, 3, 4: Completeness, Fresh Evidence, Command/Workspace Proof ──
    active_step_ids_for_refuter: list[str] = []
    waivers_map = (run_lock or {}).get("human_waivers") or {}
    run_id_str = str((run_lock or contract or {}).get("run_id") or rdir.name)

    if target_wave_obj is not None and run_lock is not None:
        for step in target_wave_obj.get("steps", []):
            step_id = str(step.get("step_id") or "")
            status = str(step.get("status") or "pending")
            vtype = str(step.get("verification_type") or "")

            if status == "waived_by_human":
                import hmac

                winfo = waivers_map.get(step_id)
                if not isinstance(winfo, dict):
                    missing_steps.append(step_id)
                    violations.append(f"Step {step_id!r} marked waived_by_human without run-lock waiver entry")
                    continue
                try:
                    expected_sig = compute_waiver_signature(
                        run_id_str,
                        step_id,
                        str(winfo.get("waived_by") or ""),
                        str(winfo.get("reason") or ""),
                    )
                except ContractValidationError as exc:
                    missing_steps.append(step_id)
                    violations.append(f"Step {step_id!r} human waiver rejected: {exc}")
                    continue
                actual_sig = str(winfo.get("signature_sha256") or "")
                if not hmac.compare_digest(actual_sig, expected_sig):
                    missing_steps.append(step_id)
                    violations.append(f"Step {step_id!r} has invalid human waiver signature in run-lock.json")
                continue

            active_step_ids_for_refuter.append(step_id)

            if status != "passed":
                missing_steps.append(step_id)
                violations.append(f"Step {step_id!r} status is {status!r} (must be 'passed')")
                continue

            # Check 3: Fresh, non-empty, safely contained evidence_path
            raw_ev = step.get("evidence_path")
            if not isinstance(raw_ev, str) or not raw_ev.strip():
                missing_steps.append(step_id)
                violations.append(f"Step {step_id!r} is missing 'evidence_path'")
                continue

            ev_path = _resolve_evidence_file(raw_ev.strip(), ws, rdir)
            if not is_within_allowed_roots(ev_path, allowed_roots):
                missing_steps.append(step_id)
                violations.append(
                    f"Step {step_id!r} evidence_path {to_posix_str(ev_path)} resolves outside allowed roots"
                )
                continue
            if not ev_path.is_file():
                missing_steps.append(step_id)
                violations.append(f"Step {step_id!r} evidence file does not exist: {to_posix_str(ev_path)}")
                continue

            ev_stat = ev_path.stat()
            if ev_stat.st_size <= 0:
                missing_steps.append(step_id)
                violations.append(f"Step {step_id!r} evidence file is empty (0 bytes): {to_posix_str(ev_path)}")
                continue
            if ev_stat.st_mtime < run_started_epoch:
                missing_steps.append(step_id)
                violations.append(
                    f"Step {step_id!r} evidence file is stale (mtime {ev_stat.st_mtime:.6f} < run_started_at {run_started_epoch:.6f})"
                )
                continue

            # Check 4a: Command proof
            if vtype == "command":
                exit_code = step.get("exit_code")
                if type(exit_code) is not int or exit_code != 0:
                    missing_steps.append(step_id)
                    violations.append(
                        f"Command step {step_id!r} requires integer exit_code == 0 (got {exit_code!r})"
                    )
                    continue
                raw_log = step.get("command_log_path") or raw_ev
                log_path = _resolve_evidence_file(str(raw_log).strip(), ws, rdir)
                if not is_within_allowed_roots(log_path, allowed_roots):
                    missing_steps.append(step_id)
                    violations.append(
                        f"Command step {step_id!r} log path escapes allowed roots: {to_posix_str(log_path)}"
                    )
                    continue
                if not log_path.is_file() or log_path.stat().st_size <= 0:
                    missing_steps.append(step_id)
                    violations.append(
                        f"Command step {step_id!r} missing non-empty raw output log: {to_posix_str(log_path)}"
                    )
                    continue
                if log_path.stat().st_mtime < run_started_epoch:
                    missing_steps.append(step_id)
                    violations.append(f"Command step {step_id!r} raw output log is stale")
                    continue

            # Check 4b: Workspace proof
            elif vtype == "workspace":
                ws_verdict = verify_workspace_snapshot(
                    ev_path,
                    run_started_epoch=run_started_epoch,
                    expected_resource_id=step.get("workspace_resource_id"),
                    assertions=step.get("workspace_assertions") or [],
                    allowed_roots=allowed_roots,
                )
                if not ws_verdict["verified"]:
                    missing_steps.append(step_id)
                    for r in ws_verdict["reasons"]:
                        violations.append(f"Workspace step {step_id!r}: {r}")
                    continue

    # ── Check 5: Blind Refuter Survival ────────────────────────────────────
    if target_wave_obj is not None and run_lock is not None and active_step_ids_for_refuter:
        ref_path = _locate_refuter_report(rdir, target_wave_id)
        if not is_within_allowed_roots(ref_path, allowed_roots):
            violations.append(f"Refuter report {to_posix_str(ref_path)} escapes allowed roots")
        elif not ref_path.is_file():
            violations.append(f"Missing blind Refuter report at {to_posix_str(ref_path)}")
        else:
            ref_stat = ref_path.stat()
            if ref_stat.st_size <= 0:
                violations.append(f"Refuter report {to_posix_str(ref_path)} is empty")
            elif ref_stat.st_mtime < run_started_epoch:
                violations.append(
                    f"Refuter report {to_posix_str(ref_path)} is stale (mtime < run_started_at)"
                )
            else:
                try:
                    ref_data = read_json_utf8(ref_path)
                except Exception as exc:
                    ref_data = None
                    violations.append(f"Failed to parse Refuter report JSON: {exc}")

                if isinstance(ref_data, dict):
                    if ref_data.get("builder_narrative_excluded") is not True:
                        violations.append(
                            "Refuter report violated blindness (builder_narrative_excluded must be boolean true)"
                        )
                    expected_run_id = str(run_lock.get("run_id") or "")
                    rep_run = ref_data.get("run_id")
                    if not isinstance(rep_run, str) or rep_run != expected_run_id:
                        violations.append(
                            f"Refuter report run_id {rep_run!r} does not match locked run_id {expected_run_id!r}"
                        )
                    rep_wave = ref_data.get("wave_id")
                    if not isinstance(rep_wave, str) or rep_wave != target_wave_id:
                        violations.append(
                            f"Refuter report wave_id {rep_wave!r} does not match target wave {target_wave_id!r}"
                        )

                    verdicts_raw = ref_data.get("verdicts")
                    if not isinstance(verdicts_raw, list):
                        violations.append("Refuter report missing 'verdicts' list")
                    else:
                        by_step: dict[str, dict[str, Any]] = {}
                        for vitem in verdicts_raw:
                            if isinstance(vitem, dict) and isinstance(vitem.get("step_id"), str):
                                sid = vitem["step_id"].strip()
                                if sid in by_step:
                                    violations.append(f"Duplicate step_id {sid!r} in Refuter report")
                                by_step[sid] = vitem

                        for req_sid in active_step_ids_for_refuter:
                            vitem = by_step.get(req_sid)
                            if vitem is None:
                                violations.append(f"Refuter report missing verdict for step {req_sid!r}")
                                missing_steps.append(req_sid)
                                continue
                            verdict_val = str(vitem.get("verdict") or "").strip()
                            inspected = vitem.get("inspected_paths")
                            if (
                                not isinstance(inspected, list)
                                or len(inspected) == 0
                                or not all(isinstance(x, str) and x.strip() for x in inspected)
                            ):
                                violations.append(
                                    f"Refuter verdict for step {req_sid!r} missing non-empty 'inspected_paths'"
                                )
                            if verdict_val == "refuted":
                                refuted_steps.append(req_sid)
                                ce = str(vitem.get("counter_evidence") or "refuted by blind red-team").strip()
                                violations.append(f"Refuter REFUTED step {req_sid!r}: {ce}")
                            elif verdict_val != "survives":
                                refuted_steps.append(req_sid)
                                violations.append(
                                    f"Refuter returned invalid verdict {verdict_val!r} for step {req_sid!r}"
                                )
                elif ref_data is not None:
                    violations.append("Refuter report root must be a JSON object")

    missing_steps = list(dict.fromkeys(missing_steps))
    refuted_steps = list(dict.fromkeys(refuted_steps))
    now_iso, _ = utc_now_floored()
    prev_wave_state = gate_state["waves"].get(target_wave_id, {})

    # ── Check 6: Loop Guard & State Persistence ────────────────────────────
    if len(violations) == 0:
        gate_state["run_id"] = run_id_str
        gate_state["updated_at"] = now_iso
        gate_state["waves"][target_wave_id] = {
            "passed": True,
            "status": "passed",
            "consecutive_blocks": 0,
            "total_attempts": int(prev_wave_state.get("total_attempts") or 0) + 1,
            "escalated": False,
            "passed_at": prev_wave_state.get("passed_at") or now_iso,
            "updated_at": now_iso,
        }
        write_json_lf(gate_state_path, gate_state)

        # Advance active-run.json to Wave N+1 or mark completed (idempotent if already advanced)
        active_info = find_active_run(ws)
        if active_info is not None and run_lock is not None:
            ptr_path, active_payload = active_info
            if Path(active_payload.get("run_dir", "")).resolve() == rdir:
                topo = [str(w) for w in (run_lock.get("topological_wave_order") or [])]
                next_wave: str | None = None
                for wid in topo:
                    if not gate_state["waves"].get(wid, {}).get("passed"):
                        next_wave = wid
                        break
                if next_wave is not None:
                    active_payload["active_wave"] = next_wave
                    active_payload["status"] = "active"
                else:
                    active_payload["active_wave"] = target_wave_id
                    active_payload["status"] = "completed"
                active_payload["updated_at"] = now_iso
                write_json_lf(ptr_path, active_payload)

        append_bus_telemetry(
            ws,
            {
                "event": "wave_gate_passed",
                "run_id": run_id_str,
                "wave_id": target_wave_id,
                "at": now_iso,
            },
        )

        summary = {
            "passed": True,
            "run_id": run_id_str,
            "wave_id": target_wave_id,
            "blocked_reason": None,
            "missing_steps": [],
            "refuted_steps": [],
            "retry_count": 0,
            "max_retries": max_retries,
            "retry_exhausted": False,
            "violations": [],
        }
        return 0, summary

    # Gate failed: increment consecutive_blocks
    retry_count = int(prev_wave_state.get("consecutive_blocks") or 0) + 1
    retry_exhausted = retry_count >= max_retries
    blocked_reason = "; ".join(violations[:5])
    if len(violations) > 5:
        blocked_reason += f" (+{len(violations) - 5} more)"

    gate_state["run_id"] = run_id_str
    gate_state["updated_at"] = now_iso
    gate_state["waves"][target_wave_id] = {
        "passed": False,
        "status": "blocked_for_human" if retry_exhausted else "retry_pending",
        "consecutive_blocks": retry_count,
        "total_attempts": int(prev_wave_state.get("total_attempts") or 0) + 1,
        "escalated": retry_exhausted,
        "last_blocked_reason": blocked_reason,
        "updated_at": now_iso,
    }
    if rdir.is_dir():
        write_json_lf(gate_state_path, gate_state)

    if retry_exhausted:
        active_info = find_active_run(ws)
        if active_info is not None:
            ptr_path, active_payload = active_info
            if Path(active_payload.get("run_dir", "")).resolve() == rdir:
                active_payload["status"] = "blocked_for_human"
                active_payload["updated_at"] = now_iso
                write_json_lf(ptr_path, active_payload)
        append_bus_telemetry(
            ws,
            {
                "event": "wave_gate_escalated_blocked_for_human",
                "run_id": run_id_str,
                "wave_id": target_wave_id,
                "retry_count": retry_count,
                "missing_steps": missing_steps,
                "refuted_steps": refuted_steps,
                "at": now_iso,
            },
        )

    summary = {
        "passed": False,
        "run_id": run_id_str,
        "wave_id": target_wave_id,
        "blocked_reason": blocked_reason,
        "missing_steps": missing_steps,
        "refuted_steps": refuted_steps,
        "retry_count": retry_count,
        "max_retries": max_retries,
        "retry_exhausted": retry_exhausted,
        "violations": violations,
    }
    return (3 if retry_exhausted else 2), summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic 6-check wave gate for Skill Librarian."
    )
    parser.add_argument("--run-dir", help="Path to .skill-librarian/runs/<run_id> directory.")
    parser.add_argument("--run", help="Run ID under .skill-librarian/runs/<run_id>.")
    parser.add_argument("--wave", help="Target wave_id (auto-detected from active-run.json if omitted).")
    parser.add_argument(
        "--workspace-root",
        default=".",
        help="Workspace root directory (default: current directory).",
    )
    parser.add_argument(
        "--allowed-roots",
        nargs="*",
        default=[],
        help="Additional allowed root directories for evidence files.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        help="Override maximum consecutive blocks before escalating (default: 3).",
    )
    args = parser.parse_args(argv)

    ws = Path(args.workspace_root).resolve()

    if args.run_dir:
        rdir = Path(args.run_dir)
        if not rdir.is_absolute():
            rdir = ws / rdir
    elif args.run:
        rdir = ws / ".skill-librarian" / "runs" / args.run
    else:
        active_info = find_active_run(ws)
        if active_info is None:
            print(
                json.dumps(
                    {
                        "passed": False,
                        "blocked_reason": "No --run-dir/--run provided and no active run in .skill-librarian/active-run.json",
                        "missing_steps": [],
                        "refuted_steps": [],
                        "retry_count": 0,
                        "retry_exhausted": False,
                    }
                )
            )
            return 2
        raw_rdir = Path(str(active_info[1].get("run_dir") or ""))
        rdir = raw_rdir if raw_rdir.is_absolute() else (ws / raw_rdir)

    extra_roots = [Path(p).resolve() for p in args.allowed_roots]
    exit_code, summary = evaluate_wave_gate(
        run_dir=rdir,
        wave_id=args.wave,
        workspace_root=ws,
        extra_allowed_roots=extra_roots,
        max_retries_override=args.max_retries,
    )
    print(json.dumps(summary, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
