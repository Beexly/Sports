#!/usr/bin/env python3
"""
Cloudflare Browser Rendering + Self-Hosted Crawl4AI Scraper Utility.

Replaces canceled Firecrawl Hobby scraping across Python ops scripts:
  1. Primary: Cloudflare Browser Rendering (/browser-rendering/markdown) using
     CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID (Workers Paid plan: 10 hrs/mo).
  2. Secondary: Local Crawl4AI server (CRAWL4AI_BASE_URL) or Python crawl4ai pkg.
  3. Fallback: Direct urllib fetch with clean HTML text normalization.

Fail-closed: explicitly refuses legacy Firecrawl endpoints.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import logging
import math
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Sequence

DEFAULT_CF_ACCOUNT_ID = "46f1c1d1c65d19f3f983713b3a8ab67c"
LOGGER = logging.getLogger(__name__)

_BOILERPLATE_BLOCK_RE = re.compile(
    r"(?is)<(script|style|svg|nav|footer|header|aside|noscript)\b[^>]*>.*?</\1>"
)
_COMMENT_RE = re.compile(r"(?s)<!--.*?-->")
_TR_RE = re.compile(r"(?is)<tr\b[^>]*>(.*?)</tr>")
_CELL_RE = re.compile(r"(?is)<t[hd]\b[^>]*>(.*?)</t[hd]>")


@dataclass(frozen=True)
class CrawlOutcome:
    url: str
    backend: str
    status: int
    markdown: str
    fetched_at: str


def assert_non_firecrawl_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme}")
    if "firecrawl.dev" in (parsed.hostname or "").lower():
        raise RuntimeError(
            "Blocked legacy Firecrawl endpoint: Firecrawl Hobby subscription is canceled."
        )
    return url


def _html_to_text(raw_html: str) -> str:
    cleaned = _COMMENT_RE.sub(" ", raw_html)
    cleaned = _BOILERPLATE_BLOCK_RE.sub("\n", cleaned)
    cleaned = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|section|article)>", "\n", cleaned)
    cleaned = re.sub(r"(?i)<br\s*/?>", "\n", cleaned)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html.unescape(cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_targeted_markdown_slice(
    raw_html_or_markdown: str,
    entity_terms: Sequence[str] | None = None,
    max_context_tokens: int = 16000,
) -> dict[str, Any]:
    """
    Strip HTML boilerplate (<script>/<style>/<svg>/<nav>/<footer>/<header>/<aside>),
    extract targeted table rows and entity-matching lines, and enforce
    slice_tokens_est < 0.50 * max_context_tokens.
    """
    raw = str(raw_html_or_markdown or "")
    raw_bytes = len(raw.encode("utf-8"))
    raw_tokens_est = max(1, math.ceil(len(raw) / 4)) if raw else 0

    cleaned = _COMMENT_RE.sub(" ", raw)
    cleaned = _BOILERPLATE_BLOCK_RE.sub("\n", cleaned)

    table_rows: list[str] = []
    for tr_m in _TR_RE.finditer(cleaned):
        cells = []
        for c_m in _CELL_RE.finditer(tr_m.group(1)):
            txt = html.unescape(re.sub(r"<[^>]+>", " ", c_m.group(1)))
            txt = re.sub(r"[ \t]+", " ", txt).strip()
            if txt:
                cells.append(txt)
        if cells:
            table_rows.append(" | ".join(cells))

    plain_lines = [
        ln.strip()
        for ln in _html_to_text(cleaned).splitlines()
        if ln.strip()
    ]
    combined: list[str] = []
    seen: set[str] = set()
    for ln in table_rows + plain_lines:
        if ln not in seen:
            seen.add(ln)
            combined.append(ln)

    terms_lower = [str(t).strip().lower() for t in (entity_terms or ()) if str(t).strip()]
    if terms_lower:
        matched: list[str] = []
        last_heading: str | None = None
        for ln in combined:
            if ln.startswith("#"):
                last_heading = ln
                continue
            low = ln.lower()
            if any(term in low for term in terms_lower):
                if last_heading and last_heading not in matched:
                    matched.append(last_heading)
                matched.append(ln)
        slice_text = "\n".join(matched if matched else combined[:25])
    else:
        slice_text = "\n".join(combined)

    max_allowed_tokens = max(1, (max_context_tokens // 2) - 1) if max_context_tokens > 0 else 0
    max_chars = max_allowed_tokens * 4
    if len(slice_text) > max_chars:
        clipped = slice_text[:max_chars]
        nl_idx = clipped.rfind("\n")
        if nl_idx > max_chars // 2:
            clipped = clipped[:nl_idx]
        slice_text = clipped.rstrip()

    slice_bytes = len(slice_text.encode("utf-8"))
    slice_tokens_est = max(1, math.ceil(len(slice_text) / 4)) if slice_text else 0
    utilization_ratio = (
        round(slice_tokens_est / float(max_context_tokens), 6) if max_context_tokens > 0 else 0.0
    )
    return {
        "slice_text": slice_text,
        "slice_sha256": hashlib.sha256(slice_text.encode("utf-8")).hexdigest(),
        "raw_bytes": raw_bytes,
        "slice_bytes": slice_bytes,
        "raw_tokens_est": raw_tokens_est,
        "slice_tokens_est": slice_tokens_est,
        "byte_reduction_ratio": round(1.0 - (slice_bytes / float(raw_bytes)), 6) if raw_bytes > 0 else 0.0,
        "token_reduction_ratio": round(1.0 - (slice_tokens_est / float(raw_tokens_est)), 6) if raw_tokens_est > 0 else 0.0,
        "utilization_ratio": utilization_ratio,
        "within_budget": utilization_ratio < 0.50,
    }


def _apply_optional_slice(
    raw_content: str,
    slice_entity_terms: Sequence[str] | None,
    max_context_tokens: int,
) -> str:
    if slice_entity_terms is None:
        return raw_content
    sliced = extract_targeted_markdown_slice(
        raw_content,
        entity_terms=slice_entity_terms,
        max_context_tokens=max_context_tokens,
    )
    return str(sliced["slice_text"])


def fetch_page_markdown(
    url: str,
    timeout: int = 20,
    slice_entity_terms: Sequence[str] | None = None,
    max_context_tokens: int = 16000,
) -> CrawlOutcome:
    assert_non_firecrawl_url(url)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cf_token = (
        os.environ.get("CLOUDFLARE_API_TOKEN")
        or os.environ.get("CF_API_TOKEN")
        or ""
    ).strip()
    cf_account = (
        os.environ.get("CLOUDFLARE_BROWSER_ACCOUNT_ID")
        or os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        or DEFAULT_CF_ACCOUNT_ID
    ).strip()

    # 1. Cloudflare Browser Rendering
    if cf_token and cf_account:
        cf_url = (
            f"https://api.cloudflare.com/client/v4/accounts/"
            f"{urllib.parse.quote(cf_account, safe='')}/browser-rendering/markdown"
        )
        req = urllib.request.Request(
            cf_url,
            data=json.dumps({"url": url}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {cf_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
                md = str(body.get("result") or "").strip()
                if body.get("success") is not False and md:
                    return CrawlOutcome(
                        url=url,
                        backend="cloudflare-browser-rendering",
                        status=resp.status,
                        markdown=_apply_optional_slice(md, slice_entity_terms, max_context_tokens),
                        fetched_at=now,
                    )
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            LOGGER.warning("Cloudflare Browser Rendering fallback for %s: %s", url, exc)

    # 2. Local Crawl4AI HTTP endpoint if configured
    c4_base = (os.environ.get("CRAWL4AI_BASE_URL") or "").strip()
    if c4_base:
        endpoint = f"{c4_base.rstrip('/')}/crawl"
        req = urllib.request.Request(
            endpoint,
            data=json.dumps({"urls": [url], "priority": 5}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                first = (body.get("results") or [{}])[0]
                md = str(first.get("markdown") or first.get("cleaned_html") or "").strip()
                if md:
                    return CrawlOutcome(
                        url=url,
                        backend="crawl4ai",
                        status=resp.status,
                        markdown=_apply_optional_slice(md, slice_entity_terms, max_context_tokens),
                        fetched_at=now,
                    )
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            LOGGER.warning("Crawl4AI fallback for %s: %s", url, exc)

    # 3. Direct fetch fallback
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "GalaxySportsEdge-Crawler/2.0 (+https://www.galaxysportsedge.com)",
            "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        md = (
            _apply_optional_slice(raw, slice_entity_terms, max_context_tokens)
            if slice_entity_terms is not None
            else _html_to_text(raw)
        )
        return CrawlOutcome(
            url=url,
            backend="direct-fetch",
            status=resp.status,
            markdown=md,
            fetched_at=now,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Cloudflare Browser Rendering / Crawl4AI scraper")
    parser.add_argument("url", help="Target HTTP/HTTPS URL to fetch")
    parser.add_argument("--json", action="store_true", help="Emit JSON result")
    parser.add_argument(
        "--slice-terms",
        default="",
        help="Optional comma-separated entity terms for targeted <50% slice extraction",
    )
    args = parser.parse_args()
    terms = [t.strip() for t in args.slice_terms.split(",") if t.strip()] or None
    out = fetch_page_markdown(args.url, slice_entity_terms=terms)
    if args.json:
        print(
            json.dumps(
                {
                    "url": out.url,
                    "backend": out.backend,
                    "status": out.status,
                    "fetched_at": out.fetched_at,
                    "chars": len(out.markdown),
                },
                indent=2,
            )
        )
    else:
        print(out.markdown[:2000])


if __name__ == "__main__":
    main()

