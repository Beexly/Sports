"""Verification suite for GSE visual 1-page matchup guide specimen (v2)."""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

OPS_DIR = Path(__file__).resolve().parent
REPO_ROOT = OPS_DIR.parent.parent
SPECIMEN_DIR = REPO_ROOT / "reports" / "redline-briefings" / "specimen"

if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

from generate_gse_game_blueprint import CLINICAL_BAN_RE  # noqa: E402
from generate_gse_redline_briefing_pdf import (  # noqa: E402
    FORBIDDEN_EDITORIAL_PHRASES,
    JARGON_FIREWALL_RE,
    RAW_NOISE_Z_RE,
    _visible_html_text,
)


def _max_empty_band_ratio(png_path: Path, x_lo_frac: float = 0.06, x_hi_frac: float = 0.94) -> float:
    """Measure longest contiguous vertical band of uniform background pixels above footer (55%-92% Y)."""
    with Image.open(png_path) as raw:
        img = raw.convert("RGB")
    w, h = img.size
    x0 = int(w * x_lo_frac)
    x1 = int(w * x_hi_frac)
    y_start = int(h * 0.55)
    y_end = int(h * 0.92)
    pix = img.load()

    max_run = 0
    cur_run = 0
    for y in range(y_start, y_end):
        ref = pix[x0, y]
        uniform = True
        for x in range(x0 + 4, x1, 4):
            r, g, b = pix[x, y]
            if abs(r - ref[0]) > 4 or abs(g - ref[1]) > 4 or abs(b - ref[2]) > 4:
                uniform = False
                break
        if uniform:
            cur_run += 1
            if cur_run > max_run:
                max_run = cur_run
        else:
            cur_run = 0
    return max_run / float(h)


def test_specimen_html_purity_typography_and_visual_charts() -> None:
    html_files = sorted(SPECIMEN_DIR.glob("2026_13_*_redline_briefing.html"))
    assert len(html_files) >= 1, f"No specimen HTML generated in {SPECIMEN_DIR}"

    for html_path in html_files:
        raw = html_path.read_text(encoding="utf-8")
        assert "\u2014" not in raw and "\u2013" not in raw
        assert all(ord(ch) < 128 for ch in raw), f"Non-ASCII char in {html_path.name}"
        assert "&amp;deg;" not in raw, f"Double-escaped degree entity in {html_path.name}"
        assert "galaxysportsedge.com/packages" in raw
        assert "Page 1 of 1" in raw

        # Typography floor: CSS >= 11.0px everywhere; SVG text >= 10.5px everywhere
        style_m = re.search(r"<style[^>]*>(.*?)</style>", raw, flags=re.DOTALL | re.IGNORECASE)
        assert style_m is not None
        css_sizes = [float(s) for s in re.findall(r"font-size:\s*([0-9]+(?:\.[0-9]+)?)px", style_m.group(1))]
        assert css_sizes and min(css_sizes) >= 11.0, f"Small CSS font detected in {html_path.name}: min={min(css_sizes)}"

        svg_sizes = [float(s) for s in re.findall(r'font-size="([0-9]+(?:\.[0-9]+)?)"', raw)]
        assert svg_sizes and min(svg_sizes) >= 10.5, f"Small SVG font detected in {html_path.name}: min={min(svg_sizes)}"

        # Embedded visual charts & diagrams (>= 6 visual SVGs plus crown logo)
        svg_count = len(re.findall(r"<svg\b", raw, flags=re.IGNORECASE))
        assert svg_count >= 7, f"Expected >= 6 visual charts + logo (<svg>), got {svg_count}"

        required_phrases = (
            "1st Quarter &amp; 1st Half",
            "Player Stats (Props)",
            "Safer Alternate Numbers",
            "Taking Early Cashouts",
            "50 = NFL avg",
            "nearest defender",
            "0 = predictable",
            "Outside Right",
            "Dodged 4",
            "faces <b>SEA 4th rush (20.8%)</b>",
            "faces <b>DAL 22nd rush (15.2%)</b>",
        )
        for required in required_phrases:
            assert required in raw, f"Missing {required!r} in {html_path.name}"

        visible = _visible_html_text(raw)
        assert "--" not in visible, f"Double hyphen leaked into visible prose of {html_path.name}"
        assert not CLINICAL_BAN_RE.search(visible), f"Clean-room hit in {html_path.name}"
        assert not JARGON_FIREWALL_RE.search(visible), f"Jargon hit in {html_path.name}"
        assert not RAW_NOISE_Z_RE.search(visible), f"Raw noise z-score leaked into {html_path.name}"

        low = visible.lower()
        for banned in FORBIDDEN_EDITORIAL_PHRASES:
            assert banned not in low, f"Forbidden phrase {banned!r} found in {html_path.name}"


def test_specimen_pdf_exact_one_page() -> None:
    pdf_files = sorted(SPECIMEN_DIR.glob("2026_13_*_redline_briefing.pdf"))
    assert len(pdf_files) >= 1, f"No specimen PDFs found in {SPECIMEN_DIR}"

    for pdf_path in pdf_files:
        data = pdf_path.read_bytes()
        assert len(data) > 45_000, f"Too small: {pdf_path.name} ({len(data)}B)"
        pages = len(PdfReader(io.BytesIO(data)).pages)
        assert pages == 1, f"{pdf_path.name} has {pages} pages (expected exact 1)"


def test_specimen_png_dimensions_and_zero_dead_void() -> None:
    p1 = SPECIMEN_DIR / "2026_13_DAL_SEA_redline_page1.png"
    p2 = SPECIMEN_DIR / "2026_13_DAL_SEA_redline_page2.png"
    assert p1.exists(), f"Missing specimen PNG {p1}"
    assert not p2.exists(), f"Stale Page 2 PNG must not exist for 1-page design: {p2}"
    with Image.open(p1) as img:
        assert img.size == (1632, 2112), f"{p1.name} size={img.size}, expected (1632, 2112)"

    void1 = _max_empty_band_ratio(p1, 0.06, 0.94)
    assert void1 <= 0.12, f"Page 1 has oversized empty band above footer: {void1:.3f}"
