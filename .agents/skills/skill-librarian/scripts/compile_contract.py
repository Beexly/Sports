#!/usr/bin/env python3
"""Stage 2 (Plan & Compile Contract): Validate wave-contract.json and emit run-lock.json.

Validates non-empty waves, unique step_ids, valid verification_type values
(command|file|workspace|adversarial), and an acyclic wave dependency DAG.
Locks SHA-256 digests of every referenced SKILL.md and canonical immutable
requirement fields into .skill-librarian/runs/<run_id>/run-lock.json.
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
    compute_waiver_signature,
    extract_immutable_contract_digest,
    read_json_utf8,
    sha256_file,
    to_posix_str,
    utc_now_floored,
    validate_and_order_wave_dag,
    write_json_lf,
)
from index_skills import build_skills_index  # noqa: E402


def _resolve_skill_md_paths(
    contract: dict[str, Any],
    *,
    workspace_root: Path,
    skills_index_path: Path | None = None,
    extra_roots: list[str | Path] | None = None,
) -> dict[str, dict[str, str]]:
    referenced_skills: set[str] = set()
    for wave in contract.get("waves", []):
        for step in wave.get("steps", []):
            referenced_skills.add(str(step["skill_name"]).strip())

    explicit_map: dict[str, str] = {}
    raw_skill_paths = contract.get("skill_paths")
    if isinstance(raw_skill_paths, dict):
        for k, v in raw_skill_paths.items():
            if isinstance(k, str) and isinstance(v, str) and v.strip():
                explicit_map[k.strip()] = v.strip()

    index_map: dict[str, str] = {}
    idx_candidate = skills_index_path or (workspace_root / ".skill-librarian" / "skills-index.json")
    if idx_candidate.is_file():
        try:
            idx_data = read_json_utf8(idx_candidate)
            for item in idx_data.get("skills", []):
                if isinstance(item, dict) and item.get("name") and item.get("skill_md_path"):
                    index_map[str(item["name"])] = str(item["skill_md_path"])
        except Exception:
            pass

    missing_from_known = [s for s in sorted(referenced_skills) if s not in explicit_map and s not in index_map]
    if missing_from_known:
        live_idx = build_skills_index(workspace_root=workspace_root, extra_roots=extra_roots)
        for item in live_idx.get("skills", []):
            index_map.setdefault(str(item["name"]), str(item["skill_md_path"]))

    skill_hashes: dict[str, dict[str, str]] = {}
    for sname in sorted(referenced_skills):
        raw_p = explicit_map.get(sname) or index_map.get(sname)
        if not raw_p:
            raise ContractValidationError(
                f"Referenced skill {sname!r} is not installed in skills-index.json or configured roots"
            )
        p = Path(raw_p).expanduser()
        if not p.is_absolute():
            p = (workspace_root / p).resolve()
        else:
            p = p.resolve()
        if not p.is_file():
            raise ContractValidationError(f"SKILL.md for skill {sname!r} does not exist at {to_posix_str(p)}")
        skill_hashes[sname] = {
            "skill_md_path": to_posix_str(p),
            "sha256": sha256_file(p),
        }

    return skill_hashes


def compile_wave_contract(
    contract_path: Path,
    *,
    workspace_root: Path | None = None,
    skills_index_path: Path | None = None,
    extra_skill_roots: list[str | Path] | None = None,
    lock_output_path: Path | None = None,
    activate: bool = True,
    human_waivers: dict[str, dict[str, str]] | None = None,
    allow_relock: bool = False,
    waiver_secret: str | None = None,
) -> dict[str, Any]:
    """Validate wave-contract.json and write run-lock.json (+ active-run.json if activate=True)."""
    contract_file = contract_path.resolve()
    if not contract_file.is_file():
        raise ContractValidationError(f"wave-contract.json not found at {to_posix_str(contract_file)}")

    ws = (workspace_root or Path.cwd()).resolve()
    try:
        contract = read_json_utf8(contract_file)
    except Exception as exc:
        raise ContractValidationError(f"Failed to parse wave-contract.json: {exc}") from exc

    if not isinstance(contract, dict):
        raise ContractValidationError("wave-contract.json root must be a JSON object")

    run_id = str(contract.get("run_id") or "").strip()
    if not run_id:
        raise ContractValidationError("wave-contract.json missing non-empty 'run_id'")

    objective = str(contract.get("objective") or "").strip()
    if not objective:
        raise ContractValidationError("wave-contract.json missing non-empty 'objective'")

    topo_order = validate_and_order_wave_dag(contract.get("waves", []))
    immutable_steps, contract_sha256 = extract_immutable_contract_digest(contract)
    skill_hashes = _resolve_skill_md_paths(
        contract,
        workspace_root=ws,
        skills_index_path=skills_index_path,
        extra_roots=extra_skill_roots,
    )

    run_started_at, run_started_ns = utc_now_floored()
    if "max_retries" in contract and contract["max_retries"] is not None:
        raw_mr = contract["max_retries"]
        if isinstance(raw_mr, bool) or not isinstance(raw_mr, int):
            raise ContractValidationError(
                f"'max_retries' must be an integer between 1 and 10, got {raw_mr!r}"
            )
        max_retries = raw_mr
    else:
        max_retries = 3
    if max_retries < 1 or max_retries > 10:
        raise ContractValidationError(f"'max_retries' must be between 1 and 10, got {max_retries}")

    signed_waivers: dict[str, dict[str, str]] = {}
    if human_waivers:
        for step_id, winfo in human_waivers.items():
            waived_by = str(winfo.get("waived_by") or "human").strip()
            reason = str(winfo.get("reason") or "").strip()
            if not reason:
                raise ContractValidationError(f"Waiver for step {step_id!r} requires a non-empty reason")
            signed_waivers[step_id] = {
                "waived_by": waived_by,
                "reason": reason,
                "waived_at": run_started_at,
                "signature_sha256": compute_waiver_signature(
                    run_id, step_id, waived_by, reason, secret=waiver_secret
                ),
            }

    lock_file = (lock_output_path or (contract_file.parent / "run-lock.json")).resolve()
    if lock_file.is_file() and not allow_relock:
        raise ContractValidationError(
            f"Refusing to overwrite existing run-lock.json at {to_posix_str(lock_file)} without explicit --allow-relock"
        )
    lock_payload: dict[str, Any] = {
        "schema_version": 1,
        "run_id": run_id,
        "run_started_at": run_started_at,
        "run_started_epoch_ns": run_started_ns,
        "contract_path": to_posix_str(contract_file),
        "topological_wave_order": topo_order,
        "skill_hashes": skill_hashes,
        "immutable_steps": immutable_steps,
        "contract_immutable_sha256": contract_sha256,
        "human_waivers": signed_waivers,
        "max_retries": max_retries,
    }
    write_json_lf(lock_file, lock_payload)

    if activate:
        active_ptr = ws / ".skill-librarian" / "active-run.json"
        active_payload = {
            "schema_version": 1,
            "run_id": run_id,
            "run_dir": to_posix_str(contract_file.parent),
            "contract_path": to_posix_str(contract_file),
            "lock_path": to_posix_str(lock_file),
            "active_wave": topo_order[0],
            "status": "active",
            "project": str(contract.get("project") or "general"),
            "updated_at": run_started_at,
        }
        write_json_lf(active_ptr, active_payload)

    return lock_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate wave-contract.json and write immutable run-lock.json."
    )
    parser.add_argument(
        "--contract",
        help="Path to wave-contract.json (optional if --run-dir is provided).",
    )
    parser.add_argument(
        "--run-dir",
        help="Run directory containing wave-contract.json.",
    )
    parser.add_argument(
        "--skills-index",
        help="Optional path to skills-index.json.",
    )
    parser.add_argument(
        "--roots",
        nargs="*",
        default=[],
        help="Optional extra skill roots for resolving SKILL.md paths.",
    )
    parser.add_argument(
        "--workspace-root",
        default=".",
        help="Workspace root directory (default: current directory).",
    )
    parser.add_argument(
        "--no-activate",
        action="store_true",
        help="Do not update .skill-librarian/active-run.json.",
    )
    parser.add_argument(
        "--allow-relock",
        action="store_true",
        help="Allow overwriting an existing run-lock.json when explicitly re-compiling.",
    )
    parser.add_argument(
        "--waive",
        action="append",
        default=[],
        help="Sign an explicit human waiver formatted as step_id:waived_by:reason (repeatable; requires SKILL_LIBRARIAN_WAIVER_SECRET).",
    )
    args = parser.parse_args(argv)

    ws = Path(args.workspace_root).resolve()
    if args.contract:
        cpath = Path(args.contract)
        if not cpath.is_absolute():
            cpath = ws / cpath
    elif args.run_dir:
        rdir = Path(args.run_dir)
        if not rdir.is_absolute():
            rdir = ws / rdir
        cpath = rdir / "wave-contract.json"
    else:
        print("error: must supply --contract or --run-dir", file=sys.stderr)
        return 2

    sidx = Path(args.skills_index) if args.skills_index else None
    if sidx is not None and not sidx.is_absolute():
        sidx = ws / sidx

    waivers_dict: dict[str, dict[str, str]] = {}
    if args.waive:
        import os

        if not os.environ.get("SKILL_LIBRARIAN_WAIVER_SECRET", "").strip():
            print(
                json.dumps(
                    {
                        "compiled": False,
                        "error": "CLI --waive requires non-empty SKILL_LIBRARIAN_WAIVER_SECRET environment variable",
                    }
                ),
                file=sys.stderr,
            )
            return 2
    for w_spec in args.waive:
        parts = str(w_spec).split(":", 2)
        if len(parts) != 3 or not all(p.strip() for p in parts):
            print(
                json.dumps({"compiled": False, "error": f"Invalid --waive {w_spec!r}; expected step_id:waived_by:reason"}),
                file=sys.stderr,
            )
            return 2
        waivers_dict[parts[0].strip()] = {"waived_by": parts[1].strip(), "reason": parts[2].strip()}

    try:
        lock = compile_wave_contract(
            cpath,
            workspace_root=ws,
            skills_index_path=sidx,
            extra_skill_roots=args.roots,
            activate=not args.no_activate,
            human_waivers=waivers_dict or None,
            allow_relock=bool(args.allow_relock),
        )
    except ContractValidationError as exc:
        print(json.dumps({"compiled": False, "error": str(exc)}), file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "compiled": True,
                "run_id": lock["run_id"],
                "run_started_at": lock["run_started_at"],
                "waves": lock["topological_wave_order"],
                "step_count": len(lock["immutable_steps"]),
                "contract_immutable_sha256": lock["contract_immutable_sha256"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
