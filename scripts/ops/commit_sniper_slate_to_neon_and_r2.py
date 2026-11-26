"""Pre-kickoff deterministic Merkle leaf/root builder for Neon picks/receipts & Cloudflare R2."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence


def _parse_utc(ts: str) -> datetime:
    s = str(ts).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_canonical_payload(pick: Mapping[str, Any]) -> str:
    """Build single-line pipe-delimited canonical payload matching ledger receipt format."""
    fields = [
        str(pick.get("gameId") or pick.get("matchup") or ""),
        str(pick.get("market") or ""),
        str(pick.get("selection") or pick.get("recommended") or ""),
        str(pick.get("lockLine") if pick.get("lockLine") is not None else pick.get("line", "")),
        str(pick.get("lockPrice") if pick.get("lockPrice") is not None else pick.get("american_odds", "")),
        str(pick.get("grade") or pick.get("tier") or "STRONG_PLAY"),
        str(pick.get("kickoff_utc") or ""),
    ]
    return "|".join(fields)


def compute_pick_content_hash(pick_id: str, payload: Mapping[str, Any] | str) -> str:
    """Compute sha256('leaf:' + pickId + ':' + canonical) matching /record ledger verification."""
    canon = payload if isinstance(payload, str) else compute_canonical_payload(payload)
    msg = f"leaf:{pick_id}:{canon}".encode("utf-8")
    return hashlib.sha256(msg).hexdigest()


def _merkle_root(leaf_hashes: Sequence[str]) -> str:
    if not leaf_hashes:
        return hashlib.sha256(b"empty-slate").hexdigest()
    layer = list(leaf_hashes)
    while len(layer) > 1:
        nxt: list[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else layer[i]
            nxt.append(hashlib.sha256(f"node:{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def build_merkle_slate_commitment(
    sniper_plays: Sequence[Mapping[str, Any]],
    frozen_at_utc: str,
    slate_key: str = "nfl_sniper_card",
) -> dict[str, Any]:
    """Verify strictly pre-kickoff freeze times and generate Merkle tree commitment + SQL bundle."""
    frozen_dt = _parse_utc(frozen_at_utc)
    leaves: list[dict[str, Any]] = []
    leaf_hashes: list[str] = []

    for idx, p in enumerate(sniper_plays):
        pick_id = str(p.get("pickId") or p.get("id") or f"{slate_key}_{idx + 1}")
        kick_raw = p.get("kickoff_utc")
        if kick_raw:
            kick_dt = _parse_utc(str(kick_raw))
            if frozen_dt >= kick_dt:
                raise ValueError(
                    f"Pre-kickoff violation on {pick_id}: frozen_at ({frozen_at_utc}) >= kickoff ({kick_raw})."
                )
        canon = compute_canonical_payload(p)
        chash = compute_pick_content_hash(pick_id, canon)
        leaf_hashes.append(chash)
        leaves.append(
            {
                "pickId": pick_id,
                "canonicalPayload": canon,
                "contentHash": chash,
                "frozenAt": frozen_at_utc,
                "kickoffAt": kick_raw,
                "grade": str(p.get("grade") or "STRONG_PLAY"),
            }
        )

    root = _merkle_root(leaf_hashes)
    return {
        "schema": "gse_merkle_slate_commitment_v1",
        "slateKey": slate_key,
        "frozenAtUtc": frozen_at_utc,
        "committed_count": len(leaves),
        "merkle_root": root,
        "leaves": leaves,
        "targets": {
            "neon_configured": bool(os.environ.get("DATABASE_URL", "").strip()),
            "r2_configured": bool(os.environ.get("CLOUDFLARE_R2_BUCKET", "").strip()),
        },
    }


def write_commitment_bundle(
    sniper_plays: Sequence[Mapping[str, Any]],
    frozen_at_utc: str,
    out_path: Path,
    slate_key: str = "nfl_sniper_card",
) -> dict[str, Any]:
    bundle = build_merkle_slate_commitment(sniper_plays, frozen_at_utc, slate_key=slate_key)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return bundle


def publish_commitment_bundle(
    sniper_plays: Sequence[Mapping[str, Any]],
    frozen_at_utc: str,
    out_path: Path,
    *,
    slate_key: str = "nfl_sniper_card",
    upload_cloud: bool = True,
) -> dict[str, Any]:
    """Write Merkle slate commitment and mirror to GCS/R2 cloud artifact bus."""
    from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud

    bundle = write_commitment_bundle(sniper_plays, frozen_at_utc, out_path, slate_key=slate_key)
    if upload_cloud:
        bundle["cloud_bus"] = publish_artifact_to_cloud(out_path, out_path.name)
    return bundle
