"""Wave 7 Step 12 — Ingestion Idempotency, Broder Shingling & Reddi Ch. 4 Schema Validation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]


def deterministic_record_key(natural_keys: Sequence[str]) -> str:
    """Stable SHA-256 primary key from canonical natural keys."""
    payload = "|".join(str(k).strip().lower() for k in natural_keys)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def upsert_idempotent_jsonl(
    records: Sequence[dict[str, Any]],
    key_fields: Sequence[str],
    out_path: str | Path,
) -> dict[str, Any]:
    """Idempotent append/upsert keyed cleanly by deterministic_record_key."""
    p = Path(out_path)
    existing: dict[str, dict[str, Any]] = {}
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            obj = json.loads(ln)
            k = obj.get("_idempotency_key") or deterministic_record_key([obj.get(f, "") for f in key_fields])
            existing[k] = obj
    inserted = 0
    deduped = 0
    for rec in records:
        k = deterministic_record_key([rec.get(f, "") for f in key_fields])
        item = dict(rec)
        item["_idempotency_key"] = k
        if k in existing:
            deduped += 1
        else:
            inserted += 1
        existing[k] = item
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for obj in existing.values():
            fh.write(json.dumps(obj) + "\n")
    return {"total": len(existing), "inserted": inserted, "deduped": deduped, "path": str(p)}


def broder_shingle_jaccard(text_a: str, text_b: str, k: int = 5) -> float:
    """Broder (1997) word/char w-shingling Jaccard similarity for near-duplicate detection."""
    ta = " ".join(text_a.lower().split())
    tb = " ".join(text_b.lower().split())
    if not ta or not tb:
        return 0.0
    if len(ta) < k or len(tb) < k:
        return 1.0 if ta == tb else 0.0
    sa = {ta[i:i+k] for i in range(len(ta) - k + 1)}
    sb = {tb[i:i+k] for i in range(len(tb) - k + 1)}
    inter = len(sa & sb)
    union = len(sa | sb)
    return round(inter / max(1, union), 4)


def reddi_validate_batch(
    rows: Sequence[dict[str, Any]],
    required_fields: Sequence[str],
    numeric_bounds: dict[str, tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Reddi Ch. 4 ingestion contract check: schema presence, non-nullability, & physical range bounds."""
    bounds = numeric_bounds or {}
    errors: list[str] = []
    for idx, r in enumerate(rows):
        for f in required_fields:
            if f not in r or r[f] is None or r[f] == "":
                errors.append(f"row={idx}: missing/null {f}")
        for col, (lo, hi) in bounds.items():
            if col in r and r[col] is not None:
                v = float(r[col])
                if not (lo <= v <= hi):
                    errors.append(f"row={idx}: {col}={v} outside [{lo}, {hi}]")
    return {"checked": len(rows), "valid": len(errors) == 0, "error_count": len(errors), "errors": errors[:20]}
