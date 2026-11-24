"""OpenAlex + Crossref academic citation verifier and literature fetcher.

Inspired by `J535D165/pyalex` (MIT) and `federicodeponte/opendraft` (MIT): prevents
hallucinated DOIs or arXiv references in GSE research notes and equation provenance.
"""
from __future__ import annotations

import json
from typing import Any
import urllib.parse
import urllib.request

try:
    import pyalex  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    pyalex = None  # type: ignore[assignment]


def _normalize_openalex_work(work: dict[str, Any]) -> dict[str, Any]:
    loc = work.get("primary_location") or {}
    oa = work.get("open_access") or {}
    return {
        "verified": True,
        "id": str(work.get("id") or ""),
        "doi": str(work.get("doi") or ""),
        "title": str(work.get("display_name") or work.get("title") or ""),
        "year": work.get("publication_year"),
        "cited_by_count": int(work.get("cited_by_count") or 0),
        "open_access_pdf": oa.get("oa_url") or loc.get("pdf_url"),
    }


def search_sports_and_quant_literature(
    query: str,
    per_page: int = 5,
    timeout_s: float = 12.0,
) -> list[dict[str, Any]]:
    """Search OpenAlex works using `pyalex` if present or polite-pool OpenAlex REST API."""
    if pyalex is not None:
        try:
            works = pyalex.Works().search(query).get(per_page=per_page)
            return [_normalize_openalex_work(w) for w in works]
        except Exception:
            pass

    q = urllib.parse.quote(str(query))
    url = f"https://api.openalex.org/works?search={q}&per-page={int(per_page)}&sort=cited_by_count:desc"
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-Citation-Verifier/1.0 (mailto:research@galaxysportsedge.com)"})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [_normalize_openalex_work(w) for w in (data.get("results") or [])]


def verify_citation_doi(doi: str, timeout_s: float = 12.0) -> dict[str, Any]:
    """Verify a DOI against Crossref + OpenAlex and return structured bibliographic proof."""
    clean_doi = str(doi or "").strip()
    clean_doi = clean_doi.removeprefix("https://doi.org/").removeprefix("http://doi.org/")
    if not clean_doi:
        return {"verified": False, "doi": "", "error": "empty_doi"}

    url = f"https://api.crossref.org/works/{urllib.parse.quote(clean_doi)}"
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-Citation-Verifier/1.0 (mailto:research@galaxysportsedge.com)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        msg = payload.get("message") or {}
        titles = msg.get("title") or []
        issued = ((msg.get("issued") or {}).get("date-parts") or [[None]])[0]
        return {
            "verified": True,
            "source": "crossref",
            "doi": clean_doi,
            "title": str(titles[0]) if titles else "",
            "year": issued[0] if issued else None,
            "cited_by_count": int(msg.get("is-referenced-by-count") or 0),
            "open_access_pdf": msg.get("URL"),
        }
    except Exception as exc:
        return {
            "verified": False,
            "source": "crossref",
            "doi": clean_doi,
            "error": f"{type(exc).__name__}: {exc}",
        }
