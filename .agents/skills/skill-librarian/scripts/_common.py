#!/usr/bin/env python3
"""Shared Python 3.11+ stdlib utilities for Skill Librarian scripts and hooks.

Zero external dependencies. Enforces LF line endings on Windows 11 and POSIX,
deterministic SHA-256 canonicalization, safe YAML frontmatter parsing, path
containment, and agent-bus secret redaction.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
VALID_VERIFICATION_TYPES = frozenset({"command", "file", "workspace", "adversarial"})
VALID_STEP_STATUSES = frozenset(
    {"pending", "in_progress", "passed", "failed", "waived_by_human", "blocked_for_human"}
)

# Matches secret patterns enforced by Beexly/agent-bus/scripts/scan-secrets.sh
SECRET_REDACT_RE = re.compile(
    r"(?:sk_live_[A-Za-z0-9_]+|sk_test_[A-Za-z0-9_]+|sk-or-[A-Za-z0-9_-]+|"
    r"sk-ant-[A-Za-z0-9_-]+|sk-proj-[A-Za-z0-9_-]+|AKIA[0-9A-Z]{16}|"
    r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]+|xox[baprs]-[A-Za-z0-9-]+|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|AIza[0-9A-Za-z_-]{20,}|"
    r"xai-[A-Za-z0-9]{16,}|hf_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]+|rk_live_[A-Za-z0-9_]+)"
)


class FrontmatterError(ValueError):
    """Raised when a SKILL.md YAML frontmatter block is missing or malformed."""


class ContractValidationError(ValueError):
    """Raised when wave-contract.json violates schema or DAG invariants."""


def utc_now_floored() -> tuple[str, int]:
    """Return (ISO8601 UTC string floored to microsecond, epoch_ns).

    Flooring to the current microsecond ensures files written immediately after
    run-lock creation always satisfy ``st_mtime >= run_started_epoch`` on both
    Windows NTFS and Linux ext4/tmpfs without requiring fuzzy clock tolerances.
    """
    raw_ns = time.time_ns()
    if os.name == "nt":
        # Windows NTFS st_mtime advances on ~15.625ms interrupt ticks; step back 20ms before
        # flooring so files written immediately after run-lock creation satisfy st_mtime >= run_started_epoch.
        raw_ns = max(0, raw_ns - 20_000_000)
    floored_us = raw_ns // 1_000
    floored_ns = floored_us * 1_000
    dt = datetime.fromtimestamp(floored_us / 1_000_000, tz=timezone.utc)
    iso = dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return iso, floored_ns


def parse_iso_utc_timestamp(value: str) -> float:
    """Parse an ISO8601 timestamp into UTC POSIX seconds (raises ValueError if invalid)."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Empty timestamp")
    norm = value.strip()
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    dt = datetime.fromisoformat(norm)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).timestamp()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_json_sha256(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return sha256_bytes(encoded)


def write_json_lf(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def read_json_utf8(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def redact_bus_secrets(text: str) -> str:
    return SECRET_REDACT_RE.sub("[REDACTED]", text)


def append_bus_telemetry(workspace_root: Path, record: dict[str, Any]) -> Path | None:
    """Append a redacted LF JSONL telemetry row to bus/priors/skill_librarian_telemetry.jsonl if in agent-bus."""
    bus_dir = workspace_root / "bus"
    if not bus_dir.is_dir():
        return None
    out_path = bus_dir / "priors" / "skill_librarian_telemetry.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_line = json.dumps(record, ensure_ascii=True, separators=(",", ":"))
    safe_line = redact_bus_secrets(raw_line)
    with out_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(safe_line + "\n")
    return out_path


def to_posix_str(path: Path) -> str:
    return str(path).replace("\\", "/")


def is_within_allowed_roots(target: Path, allowed_roots: list[Path]) -> bool:
    try:
        resolved_target = target.resolve()
    except OSError:
        return False
    for root in allowed_roots:
        try:
            resolved_root = root.resolve()
            if resolved_target.is_relative_to(resolved_root):
                return True
        except (OSError, ValueError):
            continue
    return False


def split_env_roots(raw: str) -> list[str]:
    """Split SKILL_LIBRARIAN_ROOTS safely across Windows (';') and POSIX (':') without breaking C:\\ paths."""
    if not raw or not raw.strip():
        return []
    text = raw.strip()
    if ";" in text:
        parts = text.split(";")
    elif os.name == "nt":
        # On Windows, single path or comma-separated if no ';'
        parts = text.split(",") if "," in text else [text]
    else:
        parts = re.split(r"[:,]", text)
    return [p.strip() for p in parts if p.strip()]


def _unquote_yaml_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) and len(val) >= 2:
        inner = val[1:-1]
        inner = (
            inner.replace('\\"', '"')
            .replace("\\\\", "\\")
            .replace("\\n", "\n")
            .replace("\\t", "\t")
        )
        return inner
    if (val.startswith("'") and val.endswith("'")) and len(val) >= 2:
        return val[1:-1].replace("''", "'")
    # Strip trailing inline comment for unquoted scalars
    comment_idx = val.find(" #")
    if comment_idx != -1:
        val = val[:comment_idx].rstrip()
    low = val.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", val):
        try:
            return int(val)
        except ValueError:
            pass
    if re.fullmatch(r"-?\d+\.\d+", val) and not math.isnan(float(val)):
        return float(val)
    return val


def _parse_inline_list(raw: str) -> list[Any]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    items: list[Any] = []
    cur: list[str] = []
    in_quote: str | None = None
    for ch in inner:
        if in_quote:
            cur.append(ch)
            if ch == in_quote:
                in_quote = None
        elif ch in ('"', "'"):
            in_quote = ch
            cur.append(ch)
        elif ch == ",":
            items.append(_unquote_yaml_scalar("".join(cur)))
            cur = []
        else:
            cur.append(ch)
    if in_quote is not None:
        raise FrontmatterError(f"Unterminated quote in inline YAML list: {raw}")
    if cur:
        items.append(_unquote_yaml_scalar("".join(cur)))
    return items


def parse_skill_frontmatter(markdown_text: str) -> dict[str, Any]:
    """Parse YAML frontmatter from SKILL.md using Python stdlib only.

    Supports scalar key/values, quoted strings, folded/literal block scalars
    (>, >-, |, |-), inline lists, block lists, and 1-level nested mappings
    such as ``metadata:``. Raises FrontmatterError on malformed syntax.
    """
    cleaned = markdown_text.lstrip("\ufeff")
    lines = cleaned.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("SKILL.md must begin with a '---' YAML frontmatter fence on line 1")

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        stripped = lines[idx].strip()
        if stripped in ("---", "..."):
            end_idx = idx
            break
    if end_idx is None:
        raise FrontmatterError("Unterminated YAML frontmatter (missing closing '---' fence)")

    fm_lines = lines[1:end_idx]
    result: dict[str, Any] = {}
    i = 0
    n = len(fm_lines)

    while i < n:
        raw_line = fm_lines[i]
        if "\t" in raw_line.split(":", 1)[0]:
            raise FrontmatterError(f"Tab indentation is invalid in YAML frontmatter (line {i + 2})")
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent != 0:
            raise FrontmatterError(f"Unexpected indentation at top-level YAML line {i + 2}: {raw_line!r}")
        if ":" not in raw_line:
            raise FrontmatterError(f"Missing ':' in YAML frontmatter line {i + 2}: {raw_line!r}")

        key_part, val_part = raw_line.split(":", 1)
        key = key_part.strip()
        if not key or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            raise FrontmatterError(f"Invalid YAML key {key!r} on line {i + 2}")

        rhs = val_part.strip()

        # Case 1: Block scalar (|, |-, >, >-)
        if rhs in ("|", "|-", ">", ">-"):
            folded = rhs.startswith(">")
            chomp = rhs.endswith("-")
            block_lines: list[str] = []
            block_indent: int | None = None
            i += 1
            while i < n:
                bline = fm_lines[i]
                if not bline.strip():
                    block_lines.append("")
                    i += 1
                    continue
                cur_indent = len(bline) - len(bline.lstrip(" "))
                if cur_indent == 0:
                    break
                if block_indent is None:
                    block_indent = cur_indent
                block_lines.append(bline[min(cur_indent, block_indent):])
                i += 1
            if folded:
                paragraphs: list[str] = []
                buf: list[str] = []
                for bl in block_lines:
                    if bl == "":
                        if buf:
                            paragraphs.append(" ".join(buf))
                            buf = []
                        paragraphs.append("")
                    else:
                        buf.append(bl.strip())
                if buf:
                    paragraphs.append(" ".join(buf))
                text_val = "\n".join(paragraphs).strip() if chomp else ("\n".join(paragraphs).strip() + "\n").strip()
            else:
                text_val = "\n".join(block_lines)
                text_val = text_val.rstrip("\n") if chomp else text_val.strip("\n")
            result[key] = text_val
            continue

        # Case 2: Inline list [a, b]
        if rhs.startswith("["):
            if not rhs.endswith("]"):
                raise FrontmatterError(f"Unterminated inline YAML list on line {i + 2}: {rhs!r}")
            result[key] = _parse_inline_list(rhs)
            i += 1
            continue

        # Case 3: Inline mapping disallow/error on malformed braces
        if rhs.startswith("{") and not rhs.endswith("}"):
            raise FrontmatterError(f"Unterminated inline YAML mapping on line {i + 2}: {rhs!r}")

        # Case 4: Empty RHS -> nested mapping or block list on following indented lines
        if rhs == "":
            i += 1
            nested_lines: list[tuple[int, str]] = []
            while i < n:
                nline = fm_lines[i]
                nstrip = nline.strip()
                if not nstrip or nstrip.startswith("#"):
                    i += 1
                    continue
                nindent = len(nline) - len(nline.lstrip(" "))
                if nindent == 0:
                    break
                nested_lines.append((nindent, nstrip))
                i += 1

            if not nested_lines:
                result[key] = {}
                continue

            if all(item.startswith("- ") or item == "-" for _, item in nested_lines):
                items_out: list[Any] = []
                for _, item in nested_lines:
                    val_str = item[1:].strip()
                    items_out.append(_unquote_yaml_scalar(val_str))
                result[key] = items_out
            elif key != "description" and any(
                re.match(r"^[A-Za-z0-9_-]+\s*:(?:\s|$)", item) for _, item in nested_lines
            ):
                submap: dict[str, Any] = {}
                for _, item in nested_lines:
                    if ":" not in item:
                        raise FrontmatterError(f"Invalid nested YAML entry {item!r} under {key!r}")
                    sk, sv = item.split(":", 1)
                    sk_clean = sk.strip()
                    if not sk_clean:
                        raise FrontmatterError(f"Empty nested YAML key under {key!r}")
                    sv_clean = sv.strip()
                    if sv_clean.startswith("[") and sv_clean.endswith("]"):
                        submap[sk_clean] = _parse_inline_list(sv_clean)
                    else:
                        submap[sk_clean] = _unquote_yaml_scalar(sv_clean)
                result[key] = submap
            else:
                result[key] = _unquote_yaml_scalar(" ".join(item for _, item in nested_lines))
            continue

        # Case 5: Standard scalar key: value (validate balanced quotes)
        if rhs[0] in ('"', "'") and (len(rhs) < 2 or rhs[-1] != rhs[0]):
            raise FrontmatterError(f"Unterminated quoted scalar on line {i + 2}: {rhs!r}")
        result[key] = _unquote_yaml_scalar(rhs)
        i += 1

    name = result.get("name")
    desc = result.get("description")
    if not isinstance(name, str) or not name.strip():
        raise FrontmatterError("Missing required non-empty 'name' in SKILL.md frontmatter")
    if len(name) > 64 or not SKILL_NAME_RE.fullmatch(name):
        raise FrontmatterError(
            f"Invalid skill name {name!r}: must be <=64 chars lowercase letters, digits, and single hyphens"
        )
    if not isinstance(desc, str) or not desc.strip():
        raise FrontmatterError("Missing required non-empty 'description' in SKILL.md frontmatter")
    if len(desc) > 1024:
        raise FrontmatterError(f"Skill description exceeds 1024 characters ({len(desc)})")

    compat = result.get("compatibility", "")
    if compat is None:
        compat = ""
    if not isinstance(compat, str) or len(compat) > 500:
        raise FrontmatterError("'compatibility' must be a string <= 500 characters")
    result["compatibility"] = compat

    meta = result.get("metadata")
    if meta is None:
        result["metadata"] = {}
    elif not isinstance(meta, dict):
        raise FrontmatterError("'metadata' must be a key-value mapping in SKILL.md frontmatter")

    return result


def validate_and_order_wave_dag(waves: list[dict[str, Any]]) -> list[str]:
    """Validate wave IDs and dependencies, returning deterministic topological order.

    Raises ContractValidationError if waves are empty, duplicate, reference
    missing waves, or contain a dependency cycle.
    """
    if not isinstance(waves, list) or len(waves) == 0:
        raise ContractValidationError("wave-contract.json 'waves' must be a non-empty list")

    wave_ids: list[str] = []
    seen_ids: set[str] = set()
    deps_by_wave: dict[str, list[str]] = {}

    for idx, wave in enumerate(waves):
        if not isinstance(wave, dict):
            raise ContractValidationError(f"Wave at index {idx} must be a JSON object")
        wid = wave.get("wave_id")
        if not isinstance(wid, str) or not wid.strip():
            raise ContractValidationError(f"Wave at index {idx} missing non-empty string 'wave_id'")
        wid = wid.strip()
        if wid in seen_ids:
            raise ContractValidationError(f"Duplicate wave_id {wid!r} in wave-contract.json")
        seen_ids.add(wid)
        wave_ids.append(wid)

        raw_deps = wave.get("depends_on", [])
        if raw_deps is None:
            raw_deps = []
        if not isinstance(raw_deps, list) or not all(isinstance(d, str) and d.strip() for d in raw_deps):
            raise ContractValidationError(f"Wave {wid!r} 'depends_on' must be a list of wave_id strings")
        clean_deps = [d.strip() for d in raw_deps]
        if wid in clean_deps:
            raise ContractValidationError(f"Cycle detected: wave {wid!r} depends on itself")
        deps_by_wave[wid] = list(dict.fromkeys(clean_deps))

    for wid, dlist in deps_by_wave.items():
        for dep in dlist:
            if dep not in seen_ids:
                raise ContractValidationError(f"Wave {wid!r} depends on unknown wave_id {dep!r}")

    # Deterministic Kahn's topological sort preserving declared wave order when ready
    in_degree = {wid: len(deps_by_wave[wid]) for wid in wave_ids}
    dependents: dict[str, list[str]] = {wid: [] for wid in wave_ids}
    for wid, dlist in deps_by_wave.items():
        for dep in dlist:
            dependents[dep].append(wid)

    ready = [wid for wid in wave_ids if in_degree[wid] == 0]
    order: list[str] = []
    rank_index = {wid: idx for idx, wid in enumerate(wave_ids)}

    while ready:
        ready.sort(key=lambda w: rank_index[w])
        current = ready.pop(0)
        order.append(current)
        for child in dependents[current]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                ready.append(child)

    if len(order) != len(wave_ids):
        remaining = [w for w in wave_ids if w not in order]
        # Reconstruct an explicit cycle trace for clear error reporting
        visited: set[str] = set()
        stack: list[str] = []
        stack_set: set[str] = set()
        cycle_trace: list[str] = []

        def _dfs(node: str) -> bool:
            visited.add(node)
            stack.append(node)
            stack_set.add(node)
            for dep in deps_by_wave[node]:
                if dep not in visited:
                    if _dfs(dep):
                        return True
                elif dep in stack_set:
                    idx_start = stack.index(dep)
                    cycle_trace.extend(stack[idx_start:] + [dep])
                    return True
            stack.pop()
            stack_set.remove(node)
            return False

        for rem in remaining:
            if rem not in visited and _dfs(rem):
                break
        cycle_str = " -> ".join(cycle_trace) if cycle_trace else ", ".join(remaining)
        raise ContractValidationError(f"Cycle detected in wave dependency DAG: {cycle_str}")

    return order


def extract_immutable_contract_digest(contract: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    """Extract canonical immutable requirement items and compute overall SHA-256."""
    waves = contract.get("waves")
    if not isinstance(waves, list) or not waves:
        raise ContractValidationError("Contract missing non-empty 'waves' list")

    immutable_steps: list[dict[str, Any]] = []
    wave_structure: list[dict[str, Any]] = []
    seen_steps: set[str] = set()

    for wave in waves:
        if not isinstance(wave, dict):
            raise ContractValidationError("Each wave must be an object")
        wid = str(wave.get("wave_id") or "").strip()
        deps = sorted(str(d).strip() for d in (wave.get("depends_on") or []))
        wave_structure.append({"wave_id": wid, "depends_on": deps})

        steps = wave.get("steps")
        if not isinstance(steps, list) or len(steps) == 0:
            raise ContractValidationError(f"Wave {wid!r} must contain at least one step")

        for s_idx, step in enumerate(steps):
            if not isinstance(step, dict):
                raise ContractValidationError(f"Step {s_idx} in wave {wid!r} must be an object")
            step_id = str(step.get("step_id") or "").strip()
            skill_name = str(step.get("skill_name") or "").strip()
            requirement = str(step.get("requirement") or "").strip()
            vtype = str(step.get("verification_type") or "").strip()

            if not step_id:
                raise ContractValidationError(f"Wave {wid!r} step {s_idx} missing 'step_id'")
            if step_id in seen_steps:
                raise ContractValidationError(f"Duplicate step_id {step_id!r} in wave-contract.json")
            seen_steps.add(step_id)

            if not skill_name:
                raise ContractValidationError(f"Step {step_id!r} missing 'skill_name'")
            if not requirement:
                raise ContractValidationError(f"Step {step_id!r} missing 'requirement'")
            if vtype not in VALID_VERIFICATION_TYPES:
                raise ContractValidationError(
                    f"Step {step_id!r} has invalid verification_type {vtype!r}; "
                    f"must be one of {sorted(VALID_VERIFICATION_TYPES)}"
                )

            raw_cmd = step.get("command")
            norm_cmd = str(raw_cmd) if isinstance(raw_cmd, str) else None
            raw_ws_id = step.get("workspace_resource_id")
            norm_ws_id = str(raw_ws_id) if isinstance(raw_ws_id, str) else None
            raw_ws_asserts = step.get("workspace_assertions")
            if raw_ws_asserts is not None and (
                not isinstance(raw_ws_asserts, list)
                or not all(isinstance(x, str) for x in raw_ws_asserts)
            ):
                raise ContractValidationError(
                    f"Step {step_id!r} 'workspace_assertions' must be a list of strings"
                )
            norm_ws_asserts = list(raw_ws_asserts) if isinstance(raw_ws_asserts, list) else []

            core = {
                "wave_id": wid,
                "skill_name": skill_name,
                "step_id": step_id,
                "requirement": requirement,
                "verification_type": vtype,
                "command": norm_cmd,
                "workspace_resource_id": norm_ws_id,
                "workspace_assertions": norm_ws_asserts,
            }
            step_hash = canonical_json_sha256(core)
            immutable_steps.append({**core, "step_sha256": step_hash})

    overall_payload = {
        "run_id": str(contract.get("run_id") or "").strip(),
        "waves": wave_structure,
        "steps": immutable_steps,
    }
    return immutable_steps, canonical_json_sha256(overall_payload)


def compute_waiver_signature(
    run_id: str,
    step_id: str,
    waived_by: str,
    reason: str,
    secret: str | None = None,
) -> str:
    import hashlib
    import hmac

    msg = json.dumps(
        {
            "domain": "skill-librarian-human-waiver-v1",
            "run_id": run_id,
            "step_id": step_id,
            "waived_by": waived_by,
            "reason": reason,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    eff_secret = (
        secret if secret is not None else os.environ.get("SKILL_LIBRARIAN_WAIVER_SECRET", "")
    ).strip()
    if not eff_secret:
        raise ContractValidationError(
            "Human waiver signature requires non-empty SKILL_LIBRARIAN_WAIVER_SECRET"
        )
    return hmac.new(eff_secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def find_active_run(workspace_root: Path) -> tuple[Path, dict[str, Any]] | None:
    """Return (active_run_json_path, payload) if an active run exists under workspace_root."""
    ptr = workspace_root / ".skill-librarian" / "active-run.json"
    if not ptr.is_file():
        return None
    try:
        data = read_json_utf8(ptr)
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("status") not in ("active", "in_progress"):
        return None
    return ptr, data
