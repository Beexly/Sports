"""Automated ISO 24495-1 Readability, Cognitive-Load & Compliance Linter for GSE Matchup Guides."""

from __future__ import annotations

import argparse
import configparser
import json
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import yaml

WT = Path(__file__).resolve().parent.parent.parent
DEFAULT_WEEK13_DIR = WT / "reports" / "redline-briefings" / "week13"

# Banned voided_nov_5_batch legacy strings - never cite
JARGON_BAN_RE = re.compile(
    r"\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|yprr|adot|clv|smece|sinkhorn|cholesky|romano\s+cqr|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|open-room|chaos\s+volatility",
    re.IGNORECASE,
)
CLINICAL_BAN_RE = re.compile(
    r"\b(?:concussion|subconcussive|head\s+impact|tbi|traumatic\s+brain|cte|fda\s+21\s+cfr|866\.5830|sepsis|hospital|clinical)\b",
    re.IGNORECASE,
)
TOUT_HYPE_RE = re.compile(
    r"\b(?:guaranteed\s+winner|lock\s+of\s+the\s+century|free\s+money|can'?t\s+lose|risk-?free\s+profit)\b",
    re.IGNORECASE,
)
CSS_FONT_RE = re.compile(r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*px", re.IGNORECASE)
SVG_FONT_RE = re.compile(r"font-size\s*=\s*['\"]([0-9]+(?:\.[0-9]+)?)(?:px)?['\"]", re.IGNORECASE)


class _VisibleProseParser(HTMLParser):
    """Extract visible consumer prose outside <style>, <script>, and inline <svg> charts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self.prose_chunks: list[str] = []
        self.svg_count = 0
        self.link_count = 0
        self.style_blocks: list[str] = []
        self._in_style = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "svg":
            self.svg_count += 1
        if t == "a":
            self.link_count += 1
        if t == "style":
            self._in_style = True
            self._skip_depth += 1
        elif t in {"script", "svg"}:
            self._skip_depth += 1
        elif self._skip_depth == 0 and t in {"div", "p", "span", "h1", "h2", "h3", "li", "br"}:
            if t in {"div", "p", "h1", "h2", "h3", "li"}:
                self.prose_chunks.append(". ")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "style":
            self._in_style = False
            self._skip_depth = max(0, self._skip_depth - 1)
        elif t in {"script", "svg"}:
            self._skip_depth = max(0, self._skip_depth - 1)

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self.style_blocks.append(data)
            return
        if self._skip_depth == 0:
            self.prose_chunks.append(data)


def count_syllables(word: str) -> int:
    return _count_syllables_impl(str(word))


def _count_syllables_impl(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def compute_readability_metrics(prose: str) -> dict[str, Any]:
    """Compute Flesch-Kincaid Grade, SMOG Index, sentence length, and numeric load."""
    clean = re.sub(r"\s+", " ", prose).strip()
    words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", clean)
    numbers = re.findall(r"\b\d+(?:\.\d+)?%?\b", clean)
    sentences_raw = [s.strip() for s in re.split(r"[.!?\n]+", clean) if len(re.findall(r"[A-Za-z]+", s)) >= 2]
    sentence_count = max(1, len(sentences_raw))
    word_count = len(words)

    if word_count == 0:
        return {
            "word_count": 0,
            "sentence_count": 0,
            "avg_sentence_words": 0.0,
            "flesch_kincaid_grade": 0.0,
            "smog_grade": 0.0,
            "number_tokens": len(numbers),
            "distinct_numbers": len(set(numbers)),
        }

    syllables = sum(_count_syllables_impl(w) for w in words)
    polysyllables = sum(1 for w in words if _count_syllables_impl(w) >= 3)

    fk = 0.39 * (word_count / sentence_count) + 11.8 * (syllables / word_count) - 15.59
    smog = 1.0430 * math.sqrt(polysyllables * (30.0 / sentence_count)) + 3.1291

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "avg_sentence_words": round(word_count / sentence_count, 2),
        "flesch_kincaid_grade": round(max(0.0, fk), 2),
        "smog_grade": round(max(0.0, smog), 2),
        "number_tokens": len(numbers),
        "distinct_numbers": len(set(numbers)),
    }


def inspect_briefing_html(
    html_path: Path,
    *,
    min_css_px: float = 11.0,
    min_svg_px: float = 10.5,
    max_words: int = 750,
    max_avg_sentence_words: float = 20.0,
    max_fk_grade: float = 9.5,
) -> dict[str, Any]:
    """Audit one rendered matchup briefing HTML for readability, density, and compliance."""
    raw = html_path.read_text(encoding="utf-8")
    parser = _VisibleProseParser()
    parser.feed(raw)
    parser.close()

    prose = re.sub(r"\s+", " ", " ".join(parser.prose_chunks)).strip()
    css_text = "\n".join(parser.style_blocks)
    inline_styles = " ".join(
        m[0] or m[1]
        for m in re.findall(r'style\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', raw, flags=re.IGNORECASE)
    )
    svg_chunks = re.findall(r"<svg\b[^>]*>.*?</svg>", raw, flags=re.DOTALL | re.IGNORECASE)

    css_fonts = [float(x) for x in CSS_FONT_RE.findall(css_text + "\n" + inline_styles)]
    svg_fonts = [float(x) for chunk in svg_chunks for x in SVG_FONT_RE.findall(chunk)]
    min_css = min(css_fonts) if css_fonts else 0.0
    min_svg = min(svg_fonts) if svg_fonts else 0.0

    readability = compute_readability_metrics(prose)
    violations: list[str] = []
    warnings: list[str] = []

    if "\u2014" in raw:
        violations.append("RED: Unicode em-dash found in consumer HTML")
    non_ascii = [ch for ch in raw if ord(ch) > 127]
    if non_ascii:
        violations.append(f"RED: {len(non_ascii)} non-ASCII character(s) found")

    if CLINICAL_BAN_RE.search(prose):
        violations.append("RED: banned clean-room clinical term found in prose")
    if JARGON_BAN_RE.search(prose):
        violations.append("RED: banned quant/analytics jargon found in prose")
    if TOUT_HYPE_RE.search(prose):
        violations.append("RED: prohibited tout/gambling hype phrase found")
    if "galaxysportsedge.com/packages" not in prose.lower():
        violations.append("RED: missing paywall member gate URL (galaxysportsedge.com/packages)")
    if "public matchup preview only" not in prose.lower():
        violations.append("RED: missing non-pick preview compliance disclaimer")

    if css_fonts and min_css < min_css_px:
        violations.append(f"RED: CSS font-size {min_css}px below {min_css_px}px floor")
    if svg_fonts and min_svg < min_svg_px:
        violations.append(f"RED: SVG font-size {min_svg}px below {min_svg_px}px floor")

    if readability["word_count"] > max_words:
        warnings.append(f"YELLOW: word_count {readability['word_count']} exceeds {max_words}")
    if readability["avg_sentence_words"] > max_avg_sentence_words:
        warnings.append(
            f"YELLOW: avg_sentence_words {readability['avg_sentence_words']} exceeds {max_avg_sentence_words}"
        )
    if readability["flesch_kincaid_grade"] > max_fk_grade:
        warnings.append(
            f"YELLOW: flesch_kincaid_grade {readability['flesch_kincaid_grade']} exceeds {max_fk_grade}"
        )

    return {
        "file": html_path.name,
        "status": "GREEN" if not violations and not warnings else ("YELLOW" if not violations else "RED"),
        "passed": len(violations) == 0,
        "svg_charts": parser.svg_count,
        "cta_links": parser.link_count,
        "min_css_font_px": min_css,
        "min_svg_font_px": min_svg,
        **readability,
        "violations": violations,
        "warnings": warnings,
    }


def validate_vale_ruleset(vale_ini: Path, styles_root: Path) -> dict[str, Any]:
    """Verify .vale.ini and every YAML rule file parse cleanly with valid keys."""
    if not vale_ini.is_file():
        return {"ok": False, "error": f"Missing {vale_ini}"}
    cp = configparser.ConfigParser()
    # Vale allows top-level globals (StylesPath, MinAlertLevel) before [glob] sections.
    cp.read_string("[__global__]\n" + vale_ini.read_text(encoding="utf-8"))
    yml_files = sorted(styles_root.glob("**/*.yml"))
    if not yml_files:
        return {"ok": False, "error": f"No YAML rules under {styles_root}"}
    parsed_rules: list[str] = []
    for yml in yml_files:
        data = yaml.safe_load(yml.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "extends" not in data or "message" not in data:
            return {"ok": False, "error": f"Malformed Vale rule YAML: {yml}"}
        if data["extends"] == "existence":
            toks = data.get("tokens")
            if not isinstance(toks, list) or not toks:
                return {"ok": False, "error": f"Existence rule missing non-empty tokens list: {yml}"}
            for tok in toks:
                if not isinstance(tok, str) or not tok.strip() or "\\u" in tok:
                    return {"ok": False, "error": f"Unescaped or invalid token {tok!r} in {yml}"}
                re.compile(tok)
        elif data["extends"] == "occurrence":
            tok = data.get("token")
            if not isinstance(tok, str) or not tok.strip():
                return {"ok": False, "error": f"Occurrence rule missing token: {yml}"}
            re.compile(tok)
        parsed_rules.append(yml.name)
    return {"ok": True, "rules_validated": len(parsed_rules), "rules": parsed_rules}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSE Dad-Test Readability & Compliance Gate")
    ap.add_argument("--dir", type=Path, default=DEFAULT_WEEK13_DIR, help="Directory holding *_redline_briefing.html")
    ap.add_argument("--pattern", default="*_redline_briefing.html")
    ap.add_argument("--files", nargs="*", type=Path, default=[])
    ap.add_argument("--check-vale", action="store_true")
    args = ap.parse_args(argv)

    targets = [p for p in args.files if p.is_file()] if args.files else sorted(args.dir.glob(args.pattern))
    if not targets:
        print(json.dumps({"ok": False, "error": f"No files matched under {args.dir} ({args.pattern})"}))
        return 1

    results = [inspect_briefing_html(p) for p in targets]
    all_passed = all(r["passed"] for r in results)

    n = len(results)
    summary: dict[str, Any] = {
        "ok": all_passed,
        "files_checked": n,
        "passed_count": sum(1 for r in results if r["passed"]),
        "red_count": sum(1 for r in results if r["status"] == "RED"),
        "yellow_count": sum(1 for r in results if r["status"] == "YELLOW"),
        "green_count": sum(1 for r in results if r["status"] == "GREEN"),
        "aggregate": {
            "avg_word_count": round(sum(r["word_count"] for r in results) / n, 1),
            "avg_fk_grade": round(sum(r["flesch_kincaid_grade"] for r in results) / n, 2),
            "max_fk_grade": max(r["flesch_kincaid_grade"] for r in results),
            "avg_smog_grade": round(sum(r["smog_grade"] for r in results) / n, 2),
            "avg_sentence_words": round(sum(r["avg_sentence_words"] for r in results) / n, 2),
            "min_css_font_px": min(r["min_css_font_px"] for r in results),
            "min_svg_font_px": min(r["min_svg_font_px"] for r in results),
            "avg_svg_charts": round(sum(r["svg_charts"] for r in results) / n, 1),
        },
        "files": results,
    }
    if args.check_vale:
        summary["vale_check"] = validate_vale_ruleset(
            WT / ".vale.ini", WT / "docs" / "ops" / "vale-plain-language"
        )
        if not summary["vale_check"]["ok"]:
            summary["ok"] = False

    print(json.dumps(summary, indent=2, ensure_ascii=True))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
