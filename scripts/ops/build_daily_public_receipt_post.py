"""Generate guardrail-clean, paywall-safe daily X public receipt drafts.

Strict DRAFT-ONLY generator: never calls any X/social API and fails closed if
any generated post contains banned pipeline math jargon, voided legacy
records, paywall pick leaks, confidence percentages, non-ASCII characters, or
exceeds 280 characters.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

for _pk in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
    os.environ.pop(_pk, None)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = Path(__file__).resolve().parent
for _p in (str(_OPS_DIR), str(_REPO_ROOT / "src"), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_SEALED_SLATE_PATH = (
    _REPO_ROOT / "apps" / "web" / "lib" / "slate" / "current-sealed-slate.json"
)

_BANNED_JARGON_RE = re.compile(
    r"\b(?:sinkhorn|jev|cholesky|romano(?:\s+cqr)?|cqr|optimal\s+transport|tau_hat|"
    r"fwl|james-stein|venn-abers|smoothece|hmnn|dropconnect|copula|10-layer\s+autonomous)\b"
    r"|10,000\s*worlds|22,750,000",
    re.IGNORECASE,
)

_VOIDED_LEGACY_RE = re.compile(
    r"62-23-1|31-11|14-6|16-5|47-19-1|72\.9%",
    re.IGNORECASE,
)

_WX_UNIT_LA = r"(?!\s*(?:mph|km/h|kts|in\b|inches\b|mm\b|cm\b|f\b|c\b|deg\b))"

_PAYWALL_LEAK_RE = re.compile(
    rf"\b(?:over|under)\s+\d+(?:\.\d+)?\b{_WX_UNIT_LA}"
    r"|\bml\s*[+-]\d{1,4}\b"
    rf"|(?:(?<!\w)|(?<=[A-Za-z]))[+-]\d{{1,4}}(?:\.\d+)?\b{_WX_UNIT_LA}"
    rf"|\b\d{{1,3}}\.5\b{_WX_UNIT_LA}"
    rf"|\bo/u\s*\d+(?:\.\d+)?\b{_WX_UNIT_LA}"
    rf"|\b[ou]\s*\d{{1,3}}(?:\.\d+)?\b{_WX_UNIT_LA}"
    r"|\b(?:higher|lower|more|less)\b(?:\s+\w+){0,3}\s+\d+(?:\.\d+)?\b"
    r"|\b\d+(?:\.\d+)?(?:\s+\w+){0,3}\s+(?:higher|lower|more|less)\b"
    r"|\b(?:hammer|tail|fade|free\s+pick|lock(?:ed|s)?|guaranteed|"
    r"sharp\s+money|smart\s+money|ai[- ]picks?)\b"
    r"|(?<!\w)[+-]?\d+(?:\.\d+)?\s*u(?:nits?)?\b"
    r"|(?<![\d-])\b\d{1,3}-\d{1,3}(?:-\d{1,2})?\b"
    r"(?!(?:-\d|\s*(?:mph|km/h|kts|in\b|inches\b|mm\b|cm\b|f\b|c\b|deg\b)))",
    re.IGNORECASE,
)

_CONFIDENCE_PCT_RE = re.compile(r"\bconfidence[:\s]+\d{1,3}%", re.IGNORECASE)
_ANY_PCT_RE = re.compile(r"\d+(?:\.\d+)?%")


def lint_public_post_text(text: str) -> list[str]:
    """Return a list of public copy / paywall violations (empty list means clean)."""
    violations: list[str] = []
    if not isinstance(text, str) or not text.strip():
        return ["EMPTY_POST"]
    if not text.isascii():
        violations.append("NON_ASCII_CHARACTER_FOUND")
    if len(text) > 280:
        violations.append(f"EXCEEDS_280_CHARS({len(text)})")
    if _BANNED_JARGON_RE.search(text):
        violations.append("BANNED_INTERNAL_MATH_JARGON")
    if _VOIDED_LEGACY_RE.search(text):
        violations.append("VOIDED_LEGACY_RECORD_REFERENCE")
    if _PAYWALL_LEAK_RE.search(text):
        violations.append("PAYWALL_PICK_OR_HYPE_LEAK")
    if _CONFIDENCE_PCT_RE.search(text):
        violations.append("CONFIDENCE_AS_PERCENTAGE_BANNED")
    if _ANY_PCT_RE.search(text):
        violations.append("PERCENTAGE_BANNED")
    return violations


def _sanitize_ascii_note(raw: str) -> str:
    s = (
        str(raw or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    return s.encode("ascii", "ignore").decode("ascii").strip()


def _summarize_scanner_report(scanner_report: Mapping[str, Any] | None) -> str:
    if not scanner_report:
        return "Live two-sided price check active on NFL + NBA open prop boards."
    sports = scanner_report.get("sports") or {}
    parts: list[str] = []
    for sp in ("NFL", "NBA"):
        blk = sports.get(sp)
        if not isinstance(blk, Mapping):
            continue
        pin_cnt = int(blk.get("pinnacle_props_count") or 0)
        matched = int(blk.get("matched_edges_count") or 0)
        if pin_cnt > 0 or matched > 0:
            parts.append(
                f"{sp}: {pin_cnt} two-sided sharp lines scanned, {matched} pick'em price gaps"
            )
    if not parts:
        return "Live two-sided price check active on NFL + NBA open prop boards."
    return "; ".join(parts) + "."


def build_daily_receipt_draft(
    slate_summary: Mapping[str, Any],
    *,
    scanner_summary: Mapping[str, Any] | None = None,
    weather_notes: Sequence[str] | None = None,
    generated_utc: str | None = None,
) -> dict[str, Any]:
    """Build a fail-closed 3-post draft thread that never leaks paid picks."""
    counts = slate_summary.get("counts") or {}
    week = int(slate_summary.get("week") or 13)
    evaluated = int(counts.get("evaluated") or 0)
    publish_count = int(counts.get("publish") or 0)
    pass_count = int(counts.get("pass") or 0)
    abstain_count = int(counts.get("abstain") or 0)
    markets_scanned = int(counts.get("total_markets_scanned") or 0)

    if publish_count == 0:
        post_1 = (
            f"Week {week} board check: {markets_scanned:,} two-sided markets scanned across "
            f"{evaluated} matchup reviews ({abstain_count} held, {pass_count} passed). "
            f"Zero forced tickets when sportsbook numbers already priced out the edge."
        )
    else:
        post_1 = (
            f"Week {week} release is live for members: {publish_count} official plays "
            f"cleared five pregame checks out of {markets_scanned:,} scanned markets "
            f"({pass_count} passed to protect bankroll). Full reasoning inside."
        )

    scanner_line = _summarize_scanner_report(scanner_summary)
    cleaned_wx = [_sanitize_ascii_note(n) for n in (weather_notes or ()) if _sanitize_ascii_note(n)]
    if cleaned_wx:
        wx_text = " | ".join(cleaned_wx[:2])
        post_2 = f"Public matchup & environment pulse: {wx_text}. {scanner_line}"
    else:
        post_2 = (
            f"Live market tool pulse: {scanner_line} Updated injury inactives and "
            f"stadium weather environments run before every kickoff."
        )

    post_3 = (
        "Free $0 War Room + live matchup breakdowns are open now. "
        "Want daily live price-gap alerts and DK DFS tools 24/7? "
        "Pro ($39/mo): https://www.galaxysportsedge.com/packages"
    )

    raw_posts = [post_1, post_2, post_3]
    posts_out: list[dict[str, Any]] = []
    for idx, raw_txt in enumerate(raw_posts, start=1):
        txt = _sanitize_ascii_note(raw_txt)
        violations = lint_public_post_text(txt)
        if violations:
            raise ValueError(f"Generated post {idx} failed public guardrail lint: {violations}")
        posts_out.append({"index": idx, "text": txt, "char_count": len(txt)})

    return {
        "schema": "gse-daily-public-receipt-draft-v1",
        "mode": "draft_only",
        "publish_allowed": False,
        "generated_utc": generated_utc or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "week": week,
        "lint_passed": True,
        "posts": posts_out,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint to generate draft-only public receipt posts."""
    parser = argparse.ArgumentParser(
        description="Build draft-only daily public X receipt posts."
    )
    parser.add_argument("--slate", type=Path, default=DEFAULT_SEALED_SLATE_PATH)
    parser.add_argument("--scanner-json", type=Path, default=None)
    parser.add_argument(
        "--live", action="store_true", help="Pull live scanner counts (counts only)."
    )
    parser.add_argument("--weather-note", action="append", default=[])
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    slate_doc = json.loads(args.slate.read_text(encoding="utf-8"))
    scanner_doc: Mapping[str, Any] | None = None
    if args.scanner_json is not None:
        scanner_doc = json.loads(args.scanner_json.read_text(encoding="utf-8"))
    elif args.live:
        from live_sharp_pickem_scanner import run_scan

        scanner_doc = run_scan(sport="both", upcoming_only=False)

    draft = build_daily_receipt_draft(
        slate_doc,
        scanner_summary=scanner_doc,
        weather_notes=args.weather_note,
    )

    for p in draft["posts"]:
        print(f"[POST {p['index']} | {p['char_count']}/280 chars] {p['text']}")

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(draft, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
