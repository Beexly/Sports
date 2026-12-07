"""Salted Merkle slate commitment v2 (cross-language parity with salted-merkle.ts)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import re
import secrets
from typing import Any, Dict, List, Mapping, Optional, Sequence

SALTED_MERKLE_SCHEMA_V2 = "gse_merkle_slate_commitment_v2"
LEGACY_MERKLE_SCHEMA_V1 = "gse_merkle_slate_commitment_v1"
_SALT_HEX_RE = re.compile(r"^[0-9a-f]{32,}$")
_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


def _parse_utc(ts: str) -> datetime:
    s = str(ts).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_scalar(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        if val.is_integer():
            return str(int(val))
        return str(val)
    return str(val)


def normalize_salt_hex(salt_hex: Any) -> str:
    if not isinstance(salt_hex, str):
        raise ValueError("Salted Merkle leaf requires hex string salt (>= 32 hex chars).")
    cleaned = salt_hex.strip().lower()
    if not _SALT_HEX_RE.match(cleaned):
        raise ValueError(
            "Invalid Merkle leaf salt: must be at least 32 lowercase/uppercase hex characters (128 bits)."
        )
    return cleaned


def generate_leaf_salt_hex(num_bytes: int = 16) -> str:
    if num_bytes < 16:
        raise ValueError("Salt entropy must be at least 16 bytes (128 bits).")
    return secrets.token_hex(num_bytes)


def resolve_pick_id(pick: Mapping[str, Any], fallback_idx: Optional[int] = None, slate_key: str = "nfl_sniper_card") -> str:
    raw = pick.get("pickId") or pick.get("id")
    if raw is not None and str(raw).strip():
        return str(raw).strip()
    if fallback_idx is not None:
        return f"{slate_key}_{fallback_idx + 1}"
    return ""


def canonicalize_pick_payload(pick: Mapping[str, Any]) -> str:
    """Build pipe-delimited canonical payload matching commit_sniper_slate_to_neon_and_r2.py."""
    game_id = str(pick.get("gameId") or pick.get("matchup") or "")
    market = str(pick.get("market") or "")
    selection = str(pick.get("selection") or pick.get("recommended") or "")
    raw_line = pick.get("lockLine") if pick.get("lockLine") is not None else pick.get("line")
    raw_odds = (
        pick.get("lockPrice")
        if pick.get("lockPrice") is not None
        else (
            pick.get("americanOdds")
            if pick.get("americanOdds") is not None
            else pick.get("american_odds")
        )
    )
    grade = str(pick.get("grade") or pick.get("tier") or "STRONG_PLAY")
    kickoff = str(pick.get("kickoff_utc") or pick.get("kickoffUtc") or pick.get("kickoffAt") or "")
    return "|".join(
        [
            game_id,
            market,
            selection,
            _format_scalar(raw_line),
            _format_scalar(raw_odds),
            grade,
            kickoff,
        ]
    )


def compute_v1_leaf_hash(pick_id: str, canonical_payload: str | Mapping[str, Any]) -> str:
    canon = (
        canonical_payload
        if isinstance(canonical_payload, str)
        else canonicalize_pick_payload(canonical_payload)
    )
    return hashlib.sha256(f"leaf:{pick_id}:{canon}".encode("utf-8")).hexdigest()


def compute_salted_leaf_hash(
    pick_id: str,
    salt_hex: str,
    canonical_payload: str | Mapping[str, Any],
) -> str:
    if not str(pick_id or "").strip():
        raise ValueError("pick_id is required for salted Merkle leaf hash.")
    norm_salt = normalize_salt_hex(salt_hex)
    canon = (
        canonical_payload
        if isinstance(canonical_payload, str)
        else canonicalize_pick_payload(canonical_payload)
    )
    return hashlib.sha256(f"leaf_v2:{pick_id}:{norm_salt}:{canon}".encode("utf-8")).hexdigest()


def compute_merkle_root(leaf_hashes: Sequence[str]) -> str:
    if not leaf_hashes:
        return hashlib.sha256(b"empty-slate").hexdigest()
    layer = [str(h).strip().lower() for h in leaf_hashes]
    while len(layer) > 1:
        nxt: List[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else layer[i]
            nxt.append(hashlib.sha256(f"node:{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def build_public_salted_commitment(
    sniper_plays: Sequence[Mapping[str, Any]],
    salts: Mapping[str, str],
    frozen_at_utc: str,
    slate_key: str = "nfl_sniper_card",
) -> Dict[str, Any]:
    """Build selection-free, payload-free, salt-free public Merkle commitment v2."""
    frozen_dt = _parse_utc(frozen_at_utc)
    leaves: List[Dict[str, Any]] = []
    leaf_hashes: List[str] = []

    for idx, play in enumerate(sniper_plays):
        pick_id = resolve_pick_id(play, fallback_idx=idx, slate_key=slate_key)
        kick_raw = play.get("kickoff_utc") or play.get("kickoffUtc") or play.get("kickoffAt")
        if kick_raw:
            kick_dt = _parse_utc(str(kick_raw))
            if frozen_dt >= kick_dt:
                raise ValueError(
                    f"Pre-kickoff violation on {pick_id}: frozen_at ({frozen_at_utc}) >= kickoff ({kick_raw})."
                )
        if pick_id not in salts:
            raise ValueError(f"Missing per-pick salt for {pick_id}.")
        canon = canonicalize_pick_payload(play)
        chash = compute_salted_leaf_hash(pick_id, salts[pick_id], canon)
        leaf_hashes.append(chash)
        leaves.append(
            {
                "pickId": pick_id,
                "contentHash": chash,
                "frozenAt": frozen_at_utc,
                "kickoffAt": str(kick_raw) if kick_raw else None,
                "grade": str(play.get("grade") or play.get("tier") or "STRONG_PLAY"),
            }
        )

    root = compute_merkle_root(leaf_hashes)
    return {
        "schema": SALTED_MERKLE_SCHEMA_V2,
        "slateKey": slate_key,
        "frozenAtUtc": frozen_at_utc,
        "committed_count": len(leaves),
        "merkle_root": root,
        "leaves": leaves,
    }


def verify_salted_merkle_commitment(
    commitment: Mapping[str, Any],
    plays: Sequence[Mapping[str, Any]],
    salts: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """Verify v2 salted commitment (or legacy v1) against delivered plays fail-closed."""
    schema = str(commitment.get("schema") or "").strip()
    if schema not in (SALTED_MERKLE_SCHEMA_V2, LEGACY_MERKLE_SCHEMA_V1):
        return {"valid": False, "reason": f"UNSUPPORTED_SCHEMA:{schema or 'MISSING'}"}

    raw_root = str(commitment.get("merkle_root") or "").strip().lower()
    if not _SHA256_HEX_RE.match(raw_root):
        return {"valid": False, "reason": "INVALID_MERKLE_ROOT_FORMAT"}

    leaves = commitment.get("leaves")
    if not isinstance(leaves, list) or len(leaves) == 0:
        return {"valid": False, "reason": "EMPTY_COMMITMENT_LEAVES"}

    committed_count = commitment.get("committed_count")
    if committed_count is not None and int(committed_count) != len(leaves):
        return {"valid": False, "reason": "COMMITTED_COUNT_MISMATCH"}

    if len(plays) != len(leaves):
        return {"valid": False, "reason": f"PLAY_COUNT_MISMATCH:{len(plays)}!={len(leaves)}"}

    plays_by_id: Dict[str, Mapping[str, Any]] = {}
    for p in plays:
        pid = resolve_pick_id(p)
        if not pid:
            return {"valid": False, "reason": "PLAY_MISSING_PICK_ID"}
        if pid in plays_by_id:
            return {"valid": False, "reason": f"DUPLICATE_PLAY_PICK_ID:{pid}"}
        plays_by_id[pid] = p

    leaf_hashes: List[str] = []
    for leaf in leaves:
        if not isinstance(leaf, Mapping):
            return {"valid": False, "reason": "MALFORMED_LEAF"}
        pid = str(leaf.get("pickId") or "").strip()
        expected_hash = str(leaf.get("contentHash") or "").strip().lower()
        if not pid or not _SHA256_HEX_RE.match(expected_hash):
            return {"valid": False, "reason": f"INVALID_LEAF_ENTRY:{pid}"}
        play = plays_by_id.get(pid)
        if play is None:
            return {"valid": False, "reason": f"MISSING_PLAY_FOR_LEAF:{pid}"}
        canon = canonicalize_pick_payload(play)

        if schema == SALTED_MERKLE_SCHEMA_V2:
            if not isinstance(salts, Mapping) or pid not in salts:
                return {"valid": False, "reason": f"MISSING_SALT:{pid}"}
            try:
                actual_hash = compute_salted_leaf_hash(pid, salts[pid], canon)
            except ValueError as exc:
                return {"valid": False, "reason": f"INVALID_SALT:{pid}:{exc}"}
        else:
            stored_canon = leaf.get("canonicalPayload")
            if isinstance(stored_canon, str) and stored_canon != canon:
                return {"valid": False, "reason": f"CANONICAL_PAYLOAD_MISMATCH:{pid}"}
            actual_hash = compute_v1_leaf_hash(pid, canon)

        if actual_hash != expected_hash:
            return {"valid": False, "reason": f"LEAF_HASH_MISMATCH:{pid}"}
        leaf_hashes.append(actual_hash)

    computed_root = compute_merkle_root(leaf_hashes)
    if computed_root != raw_root:
        return {"valid": False, "reason": "MERKLE_ROOT_MISMATCH"}

    return {"valid": True, "schema": schema, "merkle_root": computed_root, "committed_count": len(leaves)}
