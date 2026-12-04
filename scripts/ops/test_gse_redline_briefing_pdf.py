"""Verification suite for GSE visual 1-page matchup guide batch, social manifest, and active-week logic."""

from __future__ import annotations

from datetime import date
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

OPS_DIR = Path(__file__).resolve().parent
REPO_ROOT = OPS_DIR.parent.parent
SPECIMEN_DIR = REPO_ROOT / "reports" / "redline-briefings" / "specimen"
WEEK13_DIR = REPO_ROOT / "reports" / "redline-briefings" / "week13"

if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

from generate_gse_game_blueprint import CLINICAL_BAN_RE, build_all_team_metrics, build_game_packet  # noqa: E402
from generate_gse_redline_briefing_pdf import (  # noqa: E402
    FORBIDDEN_EDITORIAL_PHRASES,
    JARGON_FIREWALL_RE,
    RAW_NOISE_Z_RE,
    _visible_html_text,
    encode_qr_matrix,
    encode_qr_v3m_matrix,
    render_batch_items,
    render_redline_html,
    resolve_active_week,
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


def _collect_html_files() -> list[Path]:
    w13 = sorted(WEEK13_DIR.glob("2026_13_*_redline_briefing.html"))
    return w13 if len(w13) == 14 else sorted(SPECIMEN_DIR.glob("2026_13_*_redline_briefing.html"))


def _collect_pdf_files() -> list[Path]:
    w13 = sorted(WEEK13_DIR.glob("2026_13_*_redline_briefing.pdf"))
    return w13 if len(w13) == 14 else sorted(SPECIMEN_DIR.glob("2026_13_*_redline_briefing.pdf"))


def test_resolve_active_week_auto_selection() -> None:
    sched = [
        {"week": 12, "game_type": "REG", "gameday": "2026-11-29", "home_score": 24},
        {"week": 13, "game_type": "REG", "gameday": "2026-12-03", "home_score": None},
        {"week": 14, "game_type": "REG", "gameday": "2026-12-10", "home_score": None},
    ]
    assert resolve_active_week(sched, today=date(2026, 12, 2)) == 13
    assert resolve_active_week(sched, today=date(2026, 12, 20)) == 13
    sched[1]["home_score"] = 21
    assert resolve_active_week(sched, today=date(2026, 12, 8)) == 14


def test_all_week13_html_purity_typography_and_visual_charts() -> None:
    html_files = _collect_html_files()
    assert len(html_files) == 14, f"Expected all 14 Week 13 HTML files in {WEEK13_DIR}, got {len(html_files)}"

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
        )
        for required in required_phrases:
            assert required in raw, f"Missing {required!r} in {html_path.name}"

        if html_path.name.startswith("2026_13_DAL_SEA"):
            for spec_req in (
                "Outside Right",
                "Dodged 4",
                "faces <b>SEA 4th rush (20.8%)</b>",
                "faces <b>DAL 22nd rush (15.2%)</b>",
            ):
                assert spec_req in raw, f"Missing DAL_SEA detail {spec_req!r}"

        assert "v3 edition" not in raw.lower()
        assert "middot; v3" not in raw.lower()

        if html_path.name.startswith("2026_13_KC_LA"):
            assert "Series since 2010: KC leads 3 to 1" in raw
            assert "Scan for Galaxy Sports Edge member access" in raw
            assert "crowd noise" not in raw.lower()
            assert "soft outside run lanes" not in raw.lower()

        if html_path.name.startswith("2026_13_HOU_PIT"):
            assert "Scan for Galaxy Sports Edge member access" in raw
            assert "Match: BUF" not in raw
            assert 'text-anchor="end" paint-order="stroke"' in raw
            assert 'cy="23"' in raw and 'cy="44"' in raw

        visible = _visible_html_text(raw)
        assert "--" not in visible, f"Double hyphen leaked into visible prose of {html_path.name}"
        assert not CLINICAL_BAN_RE.search(visible), f"Clean-room hit in {html_path.name}"
        assert not JARGON_FIREWALL_RE.search(visible), f"Jargon hit in {html_path.name}"
        assert not RAW_NOISE_Z_RE.search(visible), f"Raw noise z-score leaked into {html_path.name}"

        low = visible.lower()
        for banned in FORBIDDEN_EDITORIAL_PHRASES:
            assert banned not in low, f"Forbidden phrase {banned!r} found in {html_path.name}"

    kc_raw = (WEEK13_DIR / "2026_13_KC_LA_redline_briefing.html").read_text(encoding="utf-8")
    hou_raw = (WEEK13_DIR / "2026_13_HOU_PIT_redline_briefing.html").read_text(encoding="utf-8")
    kc_cards = re.findall(r'<div class="ang-p">(.*?)</div>', kc_raw, flags=re.DOTALL)
    hou_cards = re.findall(r'<div class="ang-p">(.*?)</div>', hou_raw, flags=re.DOTALL)
    assert len(kc_cards) == 4 and len(hou_cards) == 4
    for idx in range(4):
        assert kc_cards[idx] != hou_cards[idx], f"Bottom card {idx} was identical between KC@LA and HOU@PIT"


def test_all_week13_pdfs_exact_one_page() -> None:
    pdf_files = _collect_pdf_files()
    assert len(pdf_files) == 14, f"Expected 14 Week 13 PDFs in {WEEK13_DIR}, got {len(pdf_files)}"

    for pdf_path in pdf_files:
        data = pdf_path.read_bytes()
        assert len(data) > 45_000, f"Too small: {pdf_path.name} ({len(data)}B)"
        pages = len(PdfReader(io.BytesIO(data)).pages)
        assert pages == 1, f"{pdf_path.name} has {pages} pages (expected exact 1)"


def test_all_week13_pngs_and_social_manifest_fail_closed() -> None:
    p1s = sorted(WEEK13_DIR.glob("2026_13_*_redline_page1.png"))
    sxs = sorted(WEEK13_DIR.glob("2026_13_*_social_x_16x9.png"))
    assert len(p1s) == 14
    assert len(sxs) == 14
    assert list(WEEK13_DIR.glob("*_redline_page2.png")) == []

    for p1 in p1s:
        with Image.open(p1) as img:
            assert img.size == (1632, 2112), f"{p1.name} size={img.size}, expected (1632, 2112)"
    for sx in sxs:
        with Image.open(sx) as img:
            assert img.size == (1200, 675), f"{sx.name} size={img.size}, expected (1200, 675)"

    void1 = _max_empty_band_ratio(WEEK13_DIR / "2026_13_DAL_SEA_redline_page1.png", 0.06, 0.94)
    assert void1 <= 0.12, f"Page 1 has oversized empty band above footer: {void1:.3f}"

    manifest_p = WEEK13_DIR / "social_manifest.json"
    assert manifest_p.is_file()
    manifest = json.loads(manifest_p.read_text(encoding="ascii"))
    assert manifest["count"] == 14
    assert manifest["publish_gate"]["mute_bot"] is True
    assert manifest["publish_gate"]["draft_only"] is True
    assert manifest["publish_gate"]["muse_x_publish_approved"] is False

    for g in manifest["games"]:
        root_cap = g["x_root_caption"]
        assert not re.search(r"https?://|\.com\b|galaxysportsedge", root_cap, flags=re.IGNORECASE), root_cap
        assert not JARGON_FIREWALL_RE.search(root_cap), root_cap
        assert not CLINICAL_BAN_RE.search(root_cap), root_cap
        assert "galaxysportsedge.com/packages" in g["x_reply_cta"]
        assert "utm_source=x" in g["x_reply_cta"]
        assert "utm_medium=social" in g["x_reply_cta"]
        assert "utm_campaign=" in g["x_reply_cta"]
        assert len(g["reel_storyboard"]) == 4


def test_optional_qr_badge_decodes_and_stays_single_page(tmp_path: Path) -> None:
    import cv2
    import numpy as np

    short_url = "https://www.galaxysportsedge.com/packages"
    utm_url = "https://galaxysportsedge.com/packages?utm_source=guide-qr&utm_medium=qr&utm_campaign=w13-kc-la-tnf"
    for candidate in (short_url, utm_url):
        mat = encode_qr_matrix(candidate)
        n = len(mat)
        arr = np.full((n + 8, n + 8), 255, dtype=np.uint8)
        for r in range(n):
            for c in range(n):
                if mat[r][c]:
                    arr[r + 4, c + 4] = 0
        big = cv2.resize(arr, ((n + 8) * 8, (n + 8) * 8), interpolation=cv2.INTER_NEAREST)
        decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(big)
        assert decoded == candidate

    assert len(encode_qr_v3m_matrix(short_url)) == 29

    ctx = build_all_team_metrics()
    g = next(item for item in ctx["sched_2026"] if item["game_id"] == "2026_13_DAL_SEA")
    pkt = build_game_packet(g, ctx)

    html_default = render_redline_html(pkt, with_qr=False)
    assert "Scan for Galaxy Sports Edge member access" not in html_default

    html_qr = render_redline_html(pkt, with_qr=True)
    assert "Scan for Galaxy Sports Edge member access" in html_qr
    html_p = tmp_path / "dal_sea_qr.html"
    pdf_p = tmp_path / "dal_sea_qr.pdf"
    html_p.write_text(html_qr, encoding="utf-8")
    res = render_batch_items([{"gid": "2026_13_DAL_SEA", "html_path": html_p, "pdf_path": pdf_p}])
    assert len(res) == 1
    assert res[0]["scrollH"] <= res[0]["clientH"] + 1
    assert len(PdfReader(io.BytesIO(pdf_p.read_bytes())).pages) == 1

