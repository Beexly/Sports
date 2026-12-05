#!/usr/bin/env python3
"""
Three-Tier Change-Hash Gate, Targeted Slice Extractor, and Alert Triage
for Galaxy Sports Edge (Python mirror of change-hash-gate.ts).

Composes Cole-Vishkin Locally Consistent Parsing (LCP) near-duplicate
suppression from muthukrishnan_stream_integrity_and_intake_gates.py.

Pure 7-bit ASCII. Zero silent exception swallowing.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import html as html_lib
import json
import logging
import math
from pathlib import Path
import re
import sqlite3
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from intelligence.streaming.muthukrishnan_stream_integrity_and_intake_gates import (
    lcp_jaccard_similarity,
    locally_consistent_parse,
)

LOGGER = logging.getLogger(__name__)

TIER_0_IDENTICAL = "TIER_0_IDENTICAL"
TIER_1_STRUCTURED_DIFF = "TIER_1_STRUCTURED_DIFF"
TIER_2_MATERIAL_CHANGE = "TIER_2_MATERIAL_CHANGE"

_BOILERPLATE_BLOCK_RE = re.compile(
    r"<(script|style|svg|nav|footer|header|aside|noscript)\b[^>]*>.*?</\1>",
    re.IGNORECASE | re.DOTALL,
)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_TR_RE = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
_CELL_RE = re.compile(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", re.IGNORECASE | re.DOTALL)
_HEADING_HTML_RE = re.compile(r"<h([1-6])\b[^>]*>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t]+")
_MULTI_NL_RE = re.compile(r"\n{3,}")

_TIMESTAMP_KEYS = {
    "fetchedat",
    "fetched_at",
    "fetched_at_utc",
    "updatedat",
    "updated_at",
    "checkedat",
    "checked_at",
    "timestamp",
    "last_updated",
    "generated_at",
    "dt",
    "pubdate",
    "capturedat",
    "captured_at",
}
_LINE_KEY_RE = re.compile(r"(spread|total|over_under|overunder|line|handicap|points)", re.IGNORECASE)
_PRICE_KEY_RE = re.compile(r"(price|odds|vig|moneyline|_ml$|home_ml|away_ml)", re.IGNORECASE)
_STATUS_KEY_RE = re.compile(r"(status|injury_status|report_status|practice_status|designation)", re.IGNORECASE)
_STARTER_KEY_RE = re.compile(r"(qb1|starter|depth_rank|depthrank|pos_rank)", re.IGNORECASE)
_WIND_KEY_RE = re.compile(r"wind", re.IGNORECASE)
_ALERT_KEY_RE = re.compile(r"(alert|headline|title|newreports|new_reports)", re.IGNORECASE)
_MATERIAL_STATUS_RE = re.compile(r"\b(out|doubtful|ir|injured reserve|inactive|suspended)\b", re.IGNORECASE)
_PRACTICE_SQUAD_RE = re.compile(
    r"\b(practice squad|ps elevation|signed to practice squad|waived from practice squad|minor tick|timestamp jitter)\b",
    re.IGNORECASE,
)
_STARTER_TEXT_RE = re.compile(r"\b(qb1|starting qb|starter|bellcow|wr1|rb1|te1)\b", re.IGNORECASE)
_OFFICIAL_INACTIVE_RE = re.compile(
    r"\b(official inactives|inactive list|ruled out|placed on ir|injured reserve)\b",
    re.IGNORECASE,
)


def stable_dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str)


def sha256_hex(data: Any) -> str:
    if isinstance(data, (bytes, bytearray)):
        raw = bytes(data)
    elif isinstance(data, str):
        raw = data.encode("utf-8")
    else:
        raw = stable_dumps(data).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, int(math.ceil(len(text) / 4.0)))


def _strip_html_tags(fragment: str) -> str:
    no_tags = _TAG_RE.sub(" ", fragment)
    unescaped = html_lib.unescape(no_tags)
    return _WS_RE.sub(" ", unescaped).strip()


def _select_json_paths(obj: Any, selectors: Sequence[str]) -> Any:
    if not isinstance(obj, Mapping) or not selectors:
        return obj
    selected: Dict[str, Any] = {}
    for sel in selectors:
        parts = [p for p in sel.split(".") if p]
        cur: Any = obj
        ok = True
        for part in parts:
            if isinstance(cur, Mapping) and part in cur:
                cur = cur[part]
            else:
                ok = False
                break
        if ok:
            selected[sel] = cur
    return selected if selected else obj


def _filter_json_by_terms(obj: Any, terms_lower: List[str]) -> Any:
    if not terms_lower:
        return obj
    if isinstance(obj, list):
        kept = [item for item in obj if any(t in stable_dumps(item).lower() for t in terms_lower)]
        return kept if kept else obj[:10]
    if isinstance(obj, Mapping):
        out: Dict[str, Any] = {}
        for k, v in obj.items():
            if isinstance(v, list):
                kept_list = [item for item in v if any(t in stable_dumps(item).lower() for t in terms_lower)]
                if kept_list:
                    out[str(k)] = kept_list
            elif any(t in str(k).lower() or t in stable_dumps(v).lower() for t in terms_lower):
                out[str(k)] = v
        return out if out else obj
    return obj


def _truncate_to_token_budget(text: str, max_context_tokens: int) -> str:
    if max_context_tokens <= 0:
        return ""
    max_allowed_tokens = max(1, (max_context_tokens // 2) - 1)
    max_chars = max_allowed_tokens * 4
    if len(text) <= max_chars:
        return text
    clipped = text[:max_chars]
    last_nl = clipped.rfind("\n")
    if last_nl > max_chars // 2:
        clipped = clipped[:last_nl]
    return clipped.rstrip()


def extract_targeted_slice(
    raw_payload: Any,
    entity_terms: Optional[Sequence[str]] = None,
    json_selectors: Optional[Sequence[str]] = None,
    max_context_tokens: int = 16000,
) -> Dict[str, Any]:
    """
    Strip HTML/nav/script boilerplate and extract only targeted rows/JSON
    subtrees matching entity_terms, strictly below 50% of max_context_tokens.
    """
    terms_lower = [str(t).strip().lower() for t in (entity_terms or ()) if str(t).strip()]
    selectors = [str(s).strip() for s in (json_selectors or ()) if str(s).strip()]

    if isinstance(raw_payload, (dict, list)):
        raw_str = stable_dumps(raw_payload)
        parsed_json: Any = raw_payload
    else:
        raw_str = str(raw_payload or "")
        parsed_json = None
        stripped = raw_str.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                parsed_json = json.loads(stripped)
            except ValueError:
                parsed_json = None

    raw_bytes = len(raw_str.encode("utf-8"))
    raw_tokens_est = _estimate_tokens(raw_str)

    slice_json: Any = None
    if parsed_json is not None:
        targeted = _select_json_paths(parsed_json, selectors) if selectors else parsed_json
        targeted = _filter_json_by_terms(targeted, terms_lower)
        slice_json = targeted
        slice_text = json.dumps(targeted, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    else:
        cleaned = _COMMENT_RE.sub(" ", raw_str)
        cleaned = _BOILERPLATE_BLOCK_RE.sub("\n", cleaned)

        rows_out: List[str] = []
        for h_match in _HEADING_HTML_RE.finditer(cleaned):
            level = int(h_match.group(1))
            htext = _strip_html_tags(h_match.group(2))
            if htext:
                rows_out.append(f"{'#' * level} {htext}")

        table_rows: List[str] = []
        for tr_match in _TR_RE.finditer(cleaned):
            cells = [_strip_html_tags(c) for c in _CELL_RE.findall(tr_match.group(1))]
            cells = [c for c in cells if c]
            if cells:
                table_rows.append(" | ".join(cells))

        plain_text = _TAG_RE.sub("\n", cleaned)
        plain_text = html_lib.unescape(plain_text)
        lines = [_WS_RE.sub(" ", ln).strip() for ln in plain_text.splitlines()]
        lines = [ln for ln in lines if ln]

        combined_lines: List[str] = []
        seen_lines = set()
        for ln in table_rows + lines:
            if ln not in seen_lines:
                seen_lines.add(ln)
                combined_lines.append(ln)

        if terms_lower:
            matched: List[str] = []
            last_heading: Optional[str] = None
            for ln in combined_lines:
                if ln.startswith("#"):
                    last_heading = ln
                    continue
                low = ln.lower()
                if any(t in low for t in terms_lower):
                    if last_heading and last_heading not in matched:
                        matched.append(last_heading)
                    matched.append(ln)
            if matched:
                slice_text = "\n".join(matched)
            else:
                slice_text = "\n".join(combined_lines[:25])
        else:
            slice_text = "\n".join(combined_lines)

        slice_text = _MULTI_NL_RE.sub("\n\n", slice_text).strip()
        slice_json = {"lines": slice_text.splitlines()} if slice_text else {"lines": []}

    slice_text = _truncate_to_token_budget(slice_text, max_context_tokens)
    if parsed_json is not None and len(slice_text.encode("utf-8")) < len(stable_dumps(slice_json).encode("utf-8")):
        slice_json = {"truncated_slice_text": slice_text}

    slice_bytes = len(slice_text.encode("utf-8"))
    slice_tokens_est = _estimate_tokens(slice_text)
    utilization_ratio = (slice_tokens_est / float(max_context_tokens)) if max_context_tokens > 0 else 0.0
    byte_reduction_ratio = (1.0 - (slice_bytes / float(raw_bytes))) if raw_bytes > 0 else 0.0
    token_reduction_ratio = (1.0 - (slice_tokens_est / float(raw_tokens_est))) if raw_tokens_est > 0 else 0.0

    return {
        "slice_text": slice_text,
        "slice_json": slice_json,
        "slice_sha256": sha256_hex(slice_json if slice_json is not None else slice_text),
        "raw_bytes": raw_bytes,
        "slice_bytes": slice_bytes,
        "raw_tokens_est": raw_tokens_est,
        "slice_tokens_est": slice_tokens_est,
        "byte_reduction_ratio": round(byte_reduction_ratio, 6),
        "token_reduction_ratio": round(token_reduction_ratio, 6),
        "utilization_ratio": round(utilization_ratio, 6),
        "within_budget": utilization_ratio < 0.50,
    }


def compute_structured_diff(
    before: Any,
    after: Any,
    prefix: str = "",
    max_diffs: int = 64,
) -> List[Dict[str, Any]]:
    diffs: List[Dict[str, Any]] = []

    def _walk(a: Any, b: Any, path: str) -> None:
        if len(diffs) >= max_diffs:
            return
        if a == b:
            return
        if isinstance(a, list) and isinstance(b, list):
            for idx in range(max(len(a), len(b))):
                if len(diffs) >= max_diffs:
                    break
                va = a[idx] if idx < len(a) else None
                vb = b[idx] if idx < len(b) else None
                _walk(va, vb, f"{path}[{idx}]")
            return
        if isinstance(a, Mapping) and isinstance(b, Mapping):
            keys = sorted(set(a.keys()) | set(b.keys()), key=lambda x: str(x))
            for k in keys:
                if len(diffs) >= max_diffs:
                    break
                nxt = f"{path}.{k}" if path else str(k)
                _walk(a.get(k), b.get(k), nxt)
            return
        diffs.append({"path": path or "$", "before": a, "after": b})

    _walk(before, after, prefix)
    return diffs


def _leaf_key(path: str) -> str:
    last = path.split(".")[-1]
    return re.sub(r"\[\d+\]$", "", last)


def default_material_diff_predicate(
    prev_slice: Any,
    next_slice: Any,
    diffs: Sequence[Mapping[str, Any]],
    is_first_seen: bool,
) -> bool:
    if is_first_seen:
        if next_slice is None:
            return False
        if isinstance(next_slice, str):
            return bool(next_slice.strip())
        if isinstance(next_slice, (list, dict)):
            return len(next_slice) > 0
        return True

    for d in diffs:
        path = str(d.get("path") or "")
        key = _leaf_key(path)
        if key.lower() in _TIMESTAMP_KEYS:
            continue
        before = d.get("before")
        after = d.get("after")
        if isinstance(before, (int, float)) and isinstance(after, (int, float)) and not isinstance(before, bool) and not isinstance(after, bool):
            delta = abs(float(after) - float(before))
            if _PRICE_KEY_RE.search(key):
                if delta >= 15.0:
                    return True
                continue
            if _LINE_KEY_RE.search(key):
                if delta >= 0.5:
                    return True
                continue
            if _WIND_KEY_RE.search(key) and float(after) >= 15.0:
                return True
        if _STATUS_KEY_RE.search(key) and _MATERIAL_STATUS_RE.search(str(after or "")):
            return True
        if _STARTER_KEY_RE.search(key):
            return True
        if _WIND_KEY_RE.search(key):
            try:
                if float(after) >= 15.0:
                    return True
            except (TypeError, ValueError):
                LOGGER.debug("Non-numeric wind field value ignored: %r", after)
        if _ALERT_KEY_RE.search(key) and str(after or "").strip():
            return True
        after_str = str(after or "")
        if _MATERIAL_STATUS_RE.search(after_str) and not _MATERIAL_STATUS_RE.search(str(before or "")):
            return True
        if re.search(r"\bqb1\b", path, re.IGNORECASE) or re.search(r"\bqb1\b", after_str, re.IGNORECASE):
            return True
        if before is None and after is not None:
            return True
    return False


class IntakeChangeHashGate:
    """
    Three-Tier Change-Hash Gate backed by SQLite, JSON cursor file, or in-memory store.
    Keyed by (source, entity_id). Integrates Cole-Vishkin LCP near-duplicate suppression.
    """

    def __init__(
        self,
        cursor_path: Optional[str | Path] = None,
        lcp_similarity_threshold: float = 0.72,
    ) -> None:
        self.lcp_similarity_threshold = float(lcp_similarity_threshold)
        self.cursor_path = Path(cursor_path) if cursor_path is not None else None
        self._memory_store: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self._mode = "memory"
        if self.cursor_path is not None:
            if self.cursor_path.suffix.lower() == ".json":
                self._mode = "json"
                self._load_json_store()
            else:
                self._mode = "sqlite"
                self._init_sqlite()

    def _init_sqlite(self) -> None:
        if self.cursor_path is None:
            raise ValueError("cursor_path is required for sqlite mode")
        self.cursor_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.cursor_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS source_ingest_cursors (
                    source TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    etag TEXT,
                    last_modified TEXT,
                    raw_sha256 TEXT NOT NULL,
                    slice_sha256 TEXT,
                    last_material_sha256 TEXT,
                    last_slice_json TEXT,
                    last_slice_text TEXT,
                    last_tier TEXT NOT NULL,
                    hit_count INTEGER NOT NULL DEFAULT 0,
                    checked_at TEXT NOT NULL,
                    PRIMARY KEY (source, entity_id)
                )
                """
            )
            conn.commit()

    def _load_json_store(self) -> None:
        if self.cursor_path is None:
            raise ValueError("cursor_path is required for json mode")
        if not self.cursor_path.is_file():
            return
        try:
            raw = json.loads(self.cursor_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key, val in raw.items():
                    if "::" in key and isinstance(val, dict):
                        src, ent = key.split("::", 1)
                        self._memory_store[(src, ent)] = val
        except (OSError, ValueError) as exc:
            LOGGER.warning("Failed to load JSON cursor file %s: %s", self.cursor_path, exc)

    def _save_json_store(self) -> None:
        if self.cursor_path is None:
            raise ValueError("cursor_path is required for json mode")
        self.cursor_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {f"{src}::{ent}": val for (src, ent), val in self._memory_store.items()}
        tmp = self.cursor_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        tmp.replace(self.cursor_path)

    def get_cursor(self, source: str, entity_id: str) -> Optional[Dict[str, Any]]:
        if self._mode == "sqlite":
            if self.cursor_path is None:
                raise ValueError("cursor_path is required for sqlite mode")
            with sqlite3.connect(str(self.cursor_path)) as conn:
                row = conn.execute(
                    """
                    SELECT source, entity_id, etag, last_modified, raw_sha256,
                           slice_sha256, last_material_sha256, last_slice_json,
                           last_slice_text, last_tier, hit_count, checked_at
                    FROM source_ingest_cursors
                    WHERE source = ? AND entity_id = ?
                    """,
                    (source, entity_id),
                ).fetchone()
            if not row:
                return None
            return {
                "source": row[0],
                "entity_id": row[1],
                "etag": row[2],
                "last_modified": row[3],
                "raw_sha256": row[4],
                "slice_sha256": row[5],
                "last_material_sha256": row[6],
                "last_slice_json": json.loads(row[7]) if row[7] else None,
                "last_slice_text": row[8] or "",
                "last_tier": row[9],
                "hit_count": int(row[10]),
                "checked_at": row[11],
            }
        return self._memory_store.get((source, entity_id))

    def set_cursor(self, record: Dict[str, Any]) -> None:
        if self._mode == "sqlite":
            if self.cursor_path is None:
                raise ValueError("cursor_path is required for sqlite mode")
            with sqlite3.connect(str(self.cursor_path)) as conn:
                conn.execute(
                    """
                    INSERT INTO source_ingest_cursors (
                        source, entity_id, etag, last_modified, raw_sha256,
                        slice_sha256, last_material_sha256, last_slice_json,
                        last_slice_text, last_tier, hit_count, checked_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source, entity_id) DO UPDATE SET
                        etag = excluded.etag,
                        last_modified = excluded.last_modified,
                        raw_sha256 = excluded.raw_sha256,
                        slice_sha256 = excluded.slice_sha256,
                        last_material_sha256 = excluded.last_material_sha256,
                        last_slice_json = excluded.last_slice_json,
                        last_slice_text = excluded.last_slice_text,
                        last_tier = excluded.last_tier,
                        hit_count = excluded.hit_count,
                        checked_at = excluded.checked_at
                    """,
                    (
                        record["source"],
                        record["entity_id"],
                        record.get("etag"),
                        record.get("last_modified"),
                        record["raw_sha256"],
                        record.get("slice_sha256"),
                        record.get("last_material_sha256"),
                        stable_dumps(record.get("last_slice_json"))
                        if record.get("last_slice_json") is not None
                        else None,
                        record.get("last_slice_text") or "",
                        record["last_tier"],
                        int(record.get("hit_count", 0)),
                        record["checked_at"],
                    ),
                )
                conn.commit()
            return
        self._memory_store[(record["source"], record["entity_id"])] = record
        if self._mode == "json":
            self._save_json_store()

    def evaluate(
        self,
        source: str,
        entity_id: str,
        raw_payload: Any,
        etag: Optional[str] = None,
        last_modified: Optional[str] = None,
        http_status: Optional[int] = None,
        slice_extractor: Optional[Callable[[Any], Any]] = None,
        material_diff_predicate: Optional[
            Callable[[Any, Any, Sequence[Mapping[str, Any]], bool], bool]
        ] = None,
        entity_terms: Optional[Sequence[str]] = None,
        max_context_tokens: int = 16000,
    ) -> Dict[str, Any]:
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        prev = self.get_cursor(source, entity_id)
        raw_sha = prev["raw_sha256"] if (http_status == 304 and prev) else sha256_hex(raw_payload)

        # Tier 0: HTTP 304 or exact raw SHA-256 match
        if http_status == 304 or (prev is not None and raw_sha == prev["raw_sha256"]):
            hit_count = int(prev.get("hit_count", 0)) + 1 if prev else 1
            self.set_cursor(
                {
                    "source": source,
                    "entity_id": entity_id,
                    "etag": etag or (prev.get("etag") if prev else None),
                    "last_modified": last_modified or (prev.get("last_modified") if prev else None),
                    "raw_sha256": raw_sha,
                    "slice_sha256": prev.get("slice_sha256") if prev else None,
                    "last_material_sha256": prev.get("last_material_sha256") if prev else None,
                    "last_slice_json": prev.get("last_slice_json") if prev else None,
                    "last_slice_text": prev.get("last_slice_text") if prev else "",
                    "last_tier": TIER_0_IDENTICAL,
                    "hit_count": hit_count,
                    "checked_at": now_iso,
                }
            )
            return {
                "tier": TIER_0_IDENTICAL,
                "source": source,
                "entity_id": entity_id,
                "parsed": False,
                "db_write_required": False,
                "deterministic_update_only": False,
                "escalate_to_model": False,
                "llm_calls": 0,
                "raw_sha256": raw_sha,
                "slice_sha256": prev.get("slice_sha256") if prev else None,
                "slice_json": None,
                "slice_text": "",
                "diffs": [],
                "lcp_similarity": 1.0,
                "near_duplicate_suppressed": False,
                "hit_count": hit_count,
                "reason": "http_304_not_modified" if http_status == 304 else "raw_sha256_identical",
            }

        if slice_extractor is not None:
            next_slice = slice_extractor(raw_payload)
            slice_text = (
                next_slice if isinstance(next_slice, str) else stable_dumps(next_slice)
            )
            slice_sha = sha256_hex(next_slice)
            slice_meta = {
                "slice_text": slice_text,
                "slice_json": next_slice,
                "slice_sha256": slice_sha,
                "slice_tokens_est": _estimate_tokens(slice_text),
                "utilization_ratio": round(
                    _estimate_tokens(slice_text) / float(max(1, max_context_tokens)), 6
                ),
                "within_budget": _estimate_tokens(slice_text) < 0.50 * max_context_tokens,
            }
        else:
            slice_meta = extract_targeted_slice(
                raw_payload,
                entity_terms=entity_terms,
                max_context_tokens=max_context_tokens,
            )
            next_slice = slice_meta["slice_json"]
            slice_text = slice_meta["slice_text"]
            slice_sha = slice_meta["slice_sha256"]

        # Tier 1: raw changed, canonical slice SHA-256 identical
        if prev is not None and prev.get("slice_sha256") and slice_sha == prev["slice_sha256"]:
            hit_count = int(prev.get("hit_count", 0)) + 1
            self.set_cursor(
                {
                    "source": source,
                    "entity_id": entity_id,
                    "etag": etag or prev.get("etag"),
                    "last_modified": last_modified or prev.get("last_modified"),
                    "raw_sha256": raw_sha,
                    "slice_sha256": slice_sha,
                    "last_material_sha256": prev.get("last_material_sha256"),
                    "last_slice_json": next_slice,
                    "last_slice_text": slice_text,
                    "last_tier": TIER_1_STRUCTURED_DIFF,
                    "hit_count": hit_count,
                    "checked_at": now_iso,
                }
            )
            return {
                "tier": TIER_1_STRUCTURED_DIFF,
                "source": source,
                "entity_id": entity_id,
                "parsed": True,
                "db_write_required": False,
                "deterministic_update_only": False,
                "escalate_to_model": False,
                "llm_calls": 0,
                "raw_sha256": raw_sha,
                "slice_sha256": slice_sha,
                "slice_json": next_slice,
                "slice_text": slice_text,
                "slice_meta": slice_meta,
                "diffs": [],
                "lcp_similarity": 1.0,
                "near_duplicate_suppressed": False,
                "hit_count": hit_count,
                "reason": "slice_sha256_identical",
            }

        prev_slice = prev.get("last_slice_json") if prev else None
        prev_text = prev.get("last_slice_text", "") if prev else ""
        diffs = compute_structured_diff(prev_slice, next_slice)
        is_first_seen = prev is None

        # Cole-Vishkin LCP near-duplicate check when text is present
        lcp_sim = 0.0
        if prev_text and slice_text:
            _ = locally_consistent_parse(slice_text)
            lcp_sim = lcp_jaccard_similarity(prev_text, slice_text)

        predicate = material_diff_predicate or default_material_diff_predicate
        is_material = predicate(prev_slice, next_slice, diffs, is_first_seen)

        # Suppress text-only near-duplicate escalation when LCP Jaccard >= threshold
        # unless a hard numeric/status/starter/wind delta also occurred.
        has_hard_numeric_or_status_delta = any(
            (
                _STATUS_KEY_RE.search(_leaf_key(str(d.get("path") or "")))
                and _MATERIAL_STATUS_RE.search(str(d.get("after") or ""))
            )
            or (
                _MATERIAL_STATUS_RE.search(str(d.get("after") or ""))
                and not _MATERIAL_STATUS_RE.search(str(d.get("before") or ""))
            )
            or _STARTER_KEY_RE.search(_leaf_key(str(d.get("path") or "")))
            or (
                isinstance(d.get("before"), (int, float))
                and isinstance(d.get("after"), (int, float))
                and not isinstance(d.get("before"), bool)
                and not isinstance(d.get("after"), bool)
                and (
                    (_PRICE_KEY_RE.search(_leaf_key(str(d.get("path") or ""))) and abs(float(d["after"]) - float(d["before"])) >= 15.0)
                    or (not _PRICE_KEY_RE.search(_leaf_key(str(d.get("path") or ""))) and _LINE_KEY_RE.search(_leaf_key(str(d.get("path") or ""))) and abs(float(d["after"]) - float(d["before"])) >= 0.5)
                    or (_WIND_KEY_RE.search(_leaf_key(str(d.get("path") or ""))) and float(d["after"]) >= 15.0)
                )
            )
            for d in diffs
        )
        near_dup_suppressed = (
            not is_first_seen
            and lcp_sim >= self.lcp_similarity_threshold
            and not has_hard_numeric_or_status_delta
        )

        if is_material and not near_dup_suppressed:
            self.set_cursor(
                {
                    "source": source,
                    "entity_id": entity_id,
                    "etag": etag or (prev.get("etag") if prev else None),
                    "last_modified": last_modified or (prev.get("last_modified") if prev else None),
                    "raw_sha256": raw_sha,
                    "slice_sha256": slice_sha,
                    "last_material_sha256": slice_sha,
                    "last_slice_json": next_slice,
                    "last_slice_text": slice_text,
                    "last_tier": TIER_2_MATERIAL_CHANGE,
                    "hit_count": 0,
                    "checked_at": now_iso,
                }
            )
            return {
                "tier": TIER_2_MATERIAL_CHANGE,
                "source": source,
                "entity_id": entity_id,
                "parsed": True,
                "db_write_required": True,
                "deterministic_update_only": False,
                "escalate_to_model": True,
                "llm_calls": 0,
                "raw_sha256": raw_sha,
                "slice_sha256": slice_sha,
                "slice_json": next_slice,
                "slice_text": slice_text,
                "slice_meta": slice_meta,
                "diffs": diffs,
                "lcp_similarity": round(lcp_sim, 4),
                "near_duplicate_suppressed": False,
                "hit_count": 0,
                "reason": "first_seen_material_baseline" if is_first_seen else "material_diff_detected",
            }

        hit_count = (int(prev.get("hit_count", 0)) + 1) if prev else 1
        self.set_cursor(
            {
                "source": source,
                "entity_id": entity_id,
                "etag": etag or (prev.get("etag") if prev else None),
                "last_modified": last_modified or (prev.get("last_modified") if prev else None),
                "raw_sha256": raw_sha,
                "slice_sha256": slice_sha,
                "last_material_sha256": prev.get("last_material_sha256") if prev else None,
                "last_slice_json": next_slice,
                "last_slice_text": slice_text,
                "last_tier": TIER_1_STRUCTURED_DIFF,
                "hit_count": hit_count,
                "checked_at": now_iso,
            }
        )
        return {
            "tier": TIER_1_STRUCTURED_DIFF,
            "source": source,
            "entity_id": entity_id,
            "parsed": True,
            "db_write_required": not near_dup_suppressed,
            "deterministic_update_only": True,
            "escalate_to_model": False,
            "llm_calls": 0,
            "raw_sha256": raw_sha,
            "slice_sha256": slice_sha,
            "slice_json": next_slice,
            "slice_text": slice_text,
            "slice_meta": slice_meta,
            "diffs": diffs,
            "lcp_similarity": round(lcp_sim, 4),
            "near_duplicate_suppressed": near_dup_suppressed,
            "hit_count": hit_count,
            "reason": "lcp_near_duplicate_suppressed" if near_dup_suppressed else "minor_non_material_diff",
        }


def triage_material_alert(
    gate_result: Mapping[str, Any],
    slice_result: Optional[Mapping[str, Any]] = None,
    alert_item: Optional[Mapping[str, Any]] = None,
    max_context_tokens: int = 16000,
) -> Dict[str, Any]:
    """
    Deterministic + cheap-triage decision gate returning FIRE_UPDATE | LOG_ONLY | IGNORE.
    """
    item = dict(alert_item or {})
    slice_meta = dict(slice_result or gate_result.get("slice_meta") or {})
    slice_text = str(slice_meta.get("slice_text") or gate_result.get("slice_text") or "")
    slice_tokens = int(slice_meta.get("slice_tokens_est") or _estimate_tokens(slice_text))
    util_ratio = float(
        slice_meta.get("utilization_ratio")
        or (slice_tokens / float(max(1, max_context_tokens)))
    )

    tier = str(gate_result.get("tier") or TIER_0_IDENTICAL)
    if tier == TIER_0_IDENTICAL or bool(gate_result.get("near_duplicate_suppressed")) or bool(item.get("is_near_duplicate")):
        return {
            "decision": "IGNORE",
            "tier_used": "deterministic",
            "reason": "identical_or_lcp_near_duplicate",
            "slice_tokens": slice_tokens,
            "context_utilization_ratio": round(util_ratio, 6),
        }

    if tier == TIER_1_STRUCTURED_DIFF and not bool(gate_result.get("escalate_to_model")):
        return {
            "decision": "LOG_ONLY",
            "tier_used": "deterministic",
            "reason": str(gate_result.get("reason") or "tier_1_minor_diff"),
            "slice_tokens": slice_tokens,
            "context_utilization_ratio": round(util_ratio, 6),
        }

    headline = f"{item.get('headline', '')} {item.get('title', '')} {slice_text[:400]}".strip()
    is_starter_context = bool(
        item.get("is_starter")
        or _STARTER_TEXT_RE.search(headline)
        or str(item.get("role") or "").upper() in {"QB1", "RB1", "WR1", "TE1"}
    )

    if _PRACTICE_SQUAD_RE.search(headline) and not is_starter_context and not item.get("official_inactive_release"):
        return {
            "decision": "LOG_ONLY",
            "tier_used": "deterministic",
            "reason": "practice_squad_or_minor_roster_note",
            "slice_tokens": slice_tokens,
            "context_utilization_ratio": round(util_ratio, 6),
        }

    status_val = str(item.get("status") or "")
    try:
        line_delta = abs(float(item.get("line_delta") or 0.0))
    except (TypeError, ValueError):
        line_delta = 0.0
    try:
        wind_mph = float(item.get("wind_mph") or 0.0)
    except (TypeError, ValueError):
        wind_mph = 0.0

    if (
        bool(item.get("official_inactive_release"))
        or _OFFICIAL_INACTIVE_RE.search(headline)
        or (is_starter_context and _MATERIAL_STATUS_RE.search(f"{status_val} {headline}"))
        or line_delta >= 0.5
        or wind_mph >= 15.0
    ):
        return {
            "decision": "FIRE_UPDATE",
            "tier_used": "deterministic",
            "reason": "high_impact_deterministic_trigger",
            "slice_tokens": slice_tokens,
            "context_utilization_ratio": round(util_ratio, 6),
        }

    # Check structured diffs from gate_result
    for d in gate_result.get("diffs") or ():
        path = str(d.get("path") or "")
        key = _leaf_key(path)
        after = d.get("after")
        before = d.get("before")
        if _STATUS_KEY_RE.search(key) and _MATERIAL_STATUS_RE.search(str(after or "")):
            return {
                "decision": "FIRE_UPDATE",
                "tier_used": "deterministic",
                "reason": "material_status_flip_in_diff",
                "slice_tokens": slice_tokens,
                "context_utilization_ratio": round(util_ratio, 6),
            }
        if isinstance(before, (int, float)) and isinstance(after, (int, float)):
            if not _PRICE_KEY_RE.search(key) and _LINE_KEY_RE.search(key) and abs(float(after) - float(before)) >= 0.5:
                return {
                    "decision": "FIRE_UPDATE",
                    "tier_used": "deterministic",
                    "reason": "material_line_move_in_diff",
                    "slice_tokens": slice_tokens,
                    "context_utilization_ratio": round(util_ratio, 6),
                }
            if _WIND_KEY_RE.search(key) and float(after) >= 15.0:
                return {
                    "decision": "FIRE_UPDATE",
                    "tier_used": "deterministic",
                    "reason": "material_wind_threshold_in_diff",
                    "slice_tokens": slice_tokens,
                    "context_utilization_ratio": round(util_ratio, 6),
                }

    classifier_fn = item.get("classifier_fn")
    if callable(classifier_fn):
        verdict = classifier_fn(slice_text)
        dec = str(verdict.get("decision") or "LOG_ONLY").upper()
        if dec not in {"FIRE_UPDATE", "LOG_ONLY", "IGNORE"}:
            dec = "LOG_ONLY"
        return {
            "decision": dec,
            "tier_used": "cheap_classifier",
            "reason": str(verdict.get("reason") or "cheap_classifier_verdict"),
            "slice_tokens": slice_tokens,
            "context_utilization_ratio": round(util_ratio, 6),
        }

    return {
        "decision": "LOG_ONLY",
        "tier_used": "deterministic",
        "reason": "ambiguous_tier2_safe_log_only",
        "slice_tokens": slice_tokens,
        "context_utilization_ratio": round(util_ratio, 6),
    }
