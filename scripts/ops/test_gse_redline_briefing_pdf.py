"""Verification suite for GSE FIELD Redline 2-page matchup briefing PDFs & PNGs."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image

OPS_DIR = Path(__file__).resolve().parent
REPO_ROOT = OPS_DIR.parent.parent
WEEK13_REDLINE_DIR = REPO_ROOT / "reports" / "redline-briefings" / "week13"

if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

from generate_gse_game_blueprint import CLINICAL_BAN_RE  # noqa: E402
from generate_gse_redline_briefing_pdf import JARGON_FIREWALL_RE  # noqa: E402

FLAGSHIP_IDS = ("2026_13_KC_LA", "2026_13_HOU_PIT", "2026_13_BUF_NE")


def _visible_html_text(raw_html: str) -> str:
    no_style = re.sub(r"<style[^>]*>.*?</style>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", " ", no_style)
    return re.sub(r"\s+", " ", no_tags).strip()


def _pdf_page_count(pdf_bytes: bytes) -> int:
    try:
        import io

        import pypdf  # type: ignore[import-not-found]

        return len(pypdf.PdfReader(io.BytesIO(pdf_bytes)).pages)
    except Exception:
        return len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf_bytes))


def test_week13_redline_html_firewalls_and_value_education() -> None:
    html_files = sorted(WEEK13_REDLINE_DIR.glob("2026_13_*_redline_briefing.html"))
    assert len(html_files) == 14, f"Expected 14 Redline HTML files, found {len(html_files)}"

    for html_path in html_files:
        raw = html_path.read_text(encoding="utf-8")
        assert "\u2014" not in raw and "\u2013" not in raw
        assert all(ord(ch) < 128 for ch in raw), f"Non-ASCII char in {html_path.name}"
        assert "&amp;deg;" not in raw, f"Double-escaped degree entity in {html_path.name}"
        assert "galaxysportsedge.com/packages" in raw
        assert "5 THINGS NO OTHER COMPANY CHECKS FOR THIS GAME" in raw.upper()
        assert "BEYOND THE SPREAD: 4 SMARTER WAYS TO PLAY THIS MATCHUP" in raw.upper()
        for required in ("1st Quarter", "Player Props", "Alt Lines", "Smart Small Cashouts"):
            assert required in raw, f"Missing {required!r} in {html_path.name}"

        visible = _visible_html_text(raw)
        assert not CLINICAL_BAN_RE.search(visible), f"Clinical hit in {html_path.name}"
        assert not JARGON_FIREWALL_RE.search(visible), f"Jargon hit in {html_path.name}"


def test_week13_redline_pdfs_are_exact_two_pages() -> None:
    pdf_files = sorted(WEEK13_REDLINE_DIR.glob("2026_13_*_redline_briefing.pdf"))
    assert len(pdf_files) == 14, f"Expected 14 Redline PDFs, found {len(pdf_files)}"

    for pdf_path in pdf_files:
        data = pdf_path.read_bytes()
        assert len(data) > 50_000, f"Suspiciously small PDF {pdf_path.name}: {len(data)}B"
        pages = _pdf_page_count(data)
        assert pages == 2, f"{pdf_path.name} rendered {pages} pages instead of exact 2 pages"


def test_flagship_redline_page_png_dimensions() -> None:
    for gid in FLAGSHIP_IDS:
        for page_num in (1, 2):
            png_path = WEEK13_REDLINE_DIR / f"{gid}_redline_page{page_num}.png"
            assert png_path.exists(), f"Missing PNG {png_path}"
            with Image.open(png_path) as img:
                assert img.width == 1632, f"{png_path.name} width={img.width}, expected 1632"
                assert img.height == 2112, f"{png_path.name} height={img.height}, expected 2112"
