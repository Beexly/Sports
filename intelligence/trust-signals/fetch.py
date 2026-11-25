# Provenance: x-intake-registry.md monitoring spec - "What to check: each account's recent
# posts (last N since previous check) via the X API or a mirror fallback chain
# (twstalker -> xstalk -> instalker). X direct fetch is blocked from this environment."
# Verified in deep/c05/verified-claims.md Sec. 2.
# Honesty: challenges.md C4 - no working X client ships. The seam is the deliverable:
# production needs an X-accessible environment (X API key or Garrett's session).

"""Source fetch seam.

Production fetching needs an X-accessible environment (X API key, Garrett's browser
session, or a working mirror). This module defines the seam - SourceFetcher ABC -
plus FixtureFetcher for tests and offline development. MirrorFetcher documents the
fallback chain; it is a stub until mirror access is verified from the runtime env.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from .models import RawItem, SourceRecord


class SourceFetcher(ABC):
    """Fetch raw items for a source since a timestamp."""

    @abstractmethod
    def fetch_since(self, source: SourceRecord, since: datetime) -> list[RawItem]:
        ...


class FixtureFetcher(SourceFetcher):
    """In-memory fetcher for tests / offline runs."""

    def __init__(self, items: list[RawItem] | None = None):
        self._items = items or []

    def add(self, item: RawItem) -> None:
        self._items.append(item)

    def fetch_since(self, source: SourceRecord, since: datetime) -> list[RawItem]:
        return [
            i for i in self._items
            if i.source_handle == source.handle and i.observed_at >= since
        ]


class MirrorFetcher(SourceFetcher):
    """Offline-resilient mirror & landed sweep-corpus JSONL fallback chain.

    Reads matching handle items from landed sweep-ingestion JSONL deltas when
    present on disk (marking mirror/corpus-recovered rows with SINGLE_SOURCE
    provenance), or returns an empty list with no network crash when offline.
    """

    MIRRORS = ("twstalker", "xstalk", "instalker", "local_sweep_corpus")

    def __init__(self, corpus_dir: object = None):
        from pathlib import Path

        research_root = Path(__file__).resolve().parents[2] / "docs" / "data-sources" / "research"
        if corpus_dir is not None:
            self._corpus_dirs = [Path(corpus_dir)]
        else:
            self._corpus_dirs = [
                research_root / "2026-11-14" / "sweep-ingestion",
                research_root / "2026-11-25",
            ]

    def fetch_since(self, source: SourceRecord, since: datetime) -> list[RawItem]:
        import json
        from datetime import timezone

        existing_dirs = [d for d in self._corpus_dirs if d.exists()]
        if not existing_dirs:
            return []
        target = source.handle.lstrip("@").lower()
        since_utc = since if since.tzinfo is not None else since.replace(tzinfo=timezone.utc)
        now_utc = datetime.now(timezone.utc)
        by_key: dict[str, RawItem] = {}

        for cdir in existing_dirs:
            for jf in sorted(cdir.glob("*.jsonl")):
                for line in jf.read_text(encoding="utf-8", errors="ignore").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    author = str(rec.get("author") or rec.get("handle") or "").lstrip("@").lower()
                    ikey = str(rec.get("item_key") or "")
                    if author != target and f"@{target}" not in ikey.lower():
                        continue
                    rdate = str(rec.get("run_date") or "2026-11-14")[:10]
                    try:
                        obs = datetime.fromisoformat(f"{rdate}T12:00:00+00:00")
                    except ValueError:
                        obs = since_utc
                    if obs < since_utc:
                        continue
                    pid = str(rec.get("id") or rec.get("item_key") or "") or None
                    txt = str(rec.get("title") or rec.get("summary") or rec.get("text") or ikey)
                    url = str(rec.get("url") or "") or None
                    supersedes = str(rec.get("supersedes_item_key") or "")
                    if supersedes and supersedes in by_key:
                        del by_key[supersedes]
                    dedup_key = ikey or (pid or txt)
                    by_key[dedup_key] = RawItem(
                        source_handle=source.handle,
                        post_id=pid,
                        raw_text=txt,
                        url=url,
                        observed_at=obs,
                        fetched_at=now_utc,
                        provenance_gap="SINGLE_SOURCE:local_sweep_corpus",
                    )
        return list(by_key.values())

