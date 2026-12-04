"""Clean-room Phase P1 data spine helpers for roster canonicalization and DuckDB ingest."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

import duckdb

_SUFFIX_TOKENS: frozenset[str] = frozenset({"jr", "sr", "ii", "iii", "iv", "v"})
_PUNCT_RE = re.compile(r"[^a-z0-9\s]+")
_SPACE_RE = re.compile(r"\s+")

_UPSERT_PLAYER_SQL = """
INSERT INTO dim_player (
    player_id,
    gsis_id,
    full_name,
    first_name,
    last_name,
    pos,
    college,
    class_yr,
    height_in,
    weight_lb,
    birth_date,
    jersey
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (player_id) DO UPDATE SET
    gsis_id = EXCLUDED.gsis_id,
    full_name = EXCLUDED.full_name,
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    pos = EXCLUDED.pos,
    college = EXCLUDED.college,
    class_yr = EXCLUDED.class_yr,
    height_in = EXCLUDED.height_in,
    weight_lb = EXCLUDED.weight_lb,
    birth_date = EXCLUDED.birth_date,
    jersey = EXCLUDED.jersey
"""

_UPSERT_XREF_SQL = """
INSERT INTO player_id_xref (player_id, source, source_id)
VALUES (?, ?, ?)
ON CONFLICT (player_id, source) DO UPDATE SET
    source_id = EXCLUDED.source_id
"""


def _require_text(val: str, field_name: str) -> str:
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return val.strip()


@dataclass(frozen=True)
class CanonicalPlayerInput:
    """Canonical roster entry conforming to the Phase P0 ``dim_player`` schema."""

    player_id: str
    full_name: str
    pos: str
    team: str = ""
    gsis_id: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    college: str | None = None
    class_yr: int | None = None
    height_in: int | None = None
    weight_lb: int | None = None
    birth_date: str | None = None
    jersey: int | None = None

    def __post_init__(self) -> None:
        """Validate canonical identity strings and normalize position and team."""
        object.__setattr__(self, "player_id", _require_text(self.player_id, "player_id"))
        object.__setattr__(self, "full_name", _require_text(self.full_name, "full_name"))
        object.__setattr__(self, "pos", _require_text(self.pos, "pos").upper())
        object.__setattr__(self, "team", self.team.strip().upper())


@dataclass(frozen=True)
class ExternalPlayerRecord:
    """External feed player record prior to canonical cross-reference resolution."""

    source_id: str
    full_name: str
    pos: str
    team: str = ""

    def __post_init__(self) -> None:
        """Validate external identifier, display name, and position."""
        object.__setattr__(self, "source_id", _require_text(self.source_id, "source_id"))
        object.__setattr__(self, "full_name", _require_text(self.full_name, "full_name"))
        object.__setattr__(self, "pos", _require_text(self.pos, "pos").upper())
        object.__setattr__(self, "team", self.team.strip().upper())


@dataclass(frozen=True)
class XrefCoverageReport:
    """Acceptance summary for Phase P1 roster cross-reference coverage (>= 95%)."""

    total_active: int
    matched_count: int
    coverage_pct: float
    meets_p1_gate: bool
    missing_player_ids: tuple[str, ...]


def normalize_player_name(name: str) -> str:
    """Normalize player display names by stripping punctuation and generational suffixes."""
    cleaned = _require_text(name, "name").lower()
    cleaned = _PUNCT_RE.sub(" ", cleaned)
    tokens = [tok for tok in _SPACE_RE.split(cleaned.strip()) if tok]
    while len(tokens) > 1 and tokens[-1] in _SUFFIX_TOKENS:
        tokens.pop()
    return " ".join(tokens)


def resolve_player_xrefs(
    primary_roster: Sequence[CanonicalPlayerInput],
    external_records: Sequence[ExternalPlayerRecord],
    source_name: str,
) -> tuple[list[tuple[str, str, str]], XrefCoverageReport]:
    """Match external player records to canonical IDs and enforce coverage >= 95%."""
    src = _require_text(source_name, "source_name").lower()
    if len(primary_roster) == 0:
        raise ValueError("primary_roster must be non-empty")

    by_exact: dict[tuple[str, str, str], CanonicalPlayerInput] = {}
    by_name_pos_buckets: dict[tuple[str, str], list[CanonicalPlayerInput]] = {}
    seen_canonical: set[str] = set()

    for player in primary_roster:
        if player.player_id in seen_canonical:
            raise ValueError(f"Duplicate canonical player_id: {player.player_id}")
        seen_canonical.add(player.player_id)
        norm_name = normalize_player_name(player.full_name)
        exact_key = (norm_name, player.pos, player.team)
        if exact_key in by_exact:
            raise ValueError(f"Ambiguous primary roster key {exact_key}")
        by_exact[exact_key] = player
        by_name_pos_buckets.setdefault((norm_name, player.pos), []).append(player)

    seen_ext_ids: set[str] = set()
    claimed_canonical: dict[str, str] = {}
    xrefs: list[tuple[str, str, str]] = []

    for ext in external_records:
        if ext.source_id in seen_ext_ids:
            raise ValueError(f"Duplicate external source_id {ext.source_id} for {src}")
        seen_ext_ids.add(ext.source_id)

        norm_name = normalize_player_name(ext.full_name)
        match = by_exact.get((norm_name, ext.pos, ext.team))
        if match is None:
            candidates = by_name_pos_buckets.get((norm_name, ext.pos), [])
            if len(candidates) == 1:
                match = candidates[0]

        if match is None:
            continue

        if match.player_id in claimed_canonical:
            raise ValueError(
                f"Multiple {src} records match canonical player {match.player_id}"
            )
        claimed_canonical[match.player_id] = ext.source_id
        xrefs.append((match.player_id, src, ext.source_id))

    xrefs.sort(key=lambda row: row[0])
    missing = tuple(
        p.player_id for p in primary_roster if p.player_id not in claimed_canonical
    )
    total = len(primary_roster)
    matched = len(xrefs)
    coverage_pct = round((matched / float(total)) * 100.0, 2)
    report = XrefCoverageReport(
        total_active=total,
        matched_count=matched,
        coverage_pct=coverage_pct,
        meets_p1_gate=(coverage_pct >= 95.0),
        missing_player_ids=missing,
    )
    return xrefs, report


def ingest_roster_and_xrefs(
    conn: duckdb.DuckDBPyConnection,
    players: Sequence[CanonicalPlayerInput],
    xrefs: Sequence[tuple[str, str, str]],
) -> tuple[int, int]:
    """Transactionally upsert canonical roster records and xref rows into DuckDB."""
    player_rows = [
        (
            p.player_id,
            p.gsis_id,
            p.full_name,
            p.first_name,
            p.last_name,
            p.pos,
            p.college,
            p.class_yr,
            p.height_in,
            p.weight_lb,
            p.birth_date,
            p.jersey,
        )
        for p in players
    ]
    xref_rows = [(pid, src, sid) for pid, src, sid in xrefs]

    conn.begin()
    try:
        if player_rows:
            conn.executemany(_UPSERT_PLAYER_SQL, player_rows)
        if xref_rows:
            conn.executemany(_UPSERT_XREF_SQL, xref_rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return len(player_rows), len(xref_rows)
