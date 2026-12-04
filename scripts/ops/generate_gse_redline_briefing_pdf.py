"""Galaxy Sports Edge Editorial 1-Page Matchup Guide PDF & PNG Generator."""

from __future__ import annotations

import argparse
import base64
from datetime import date
import hashlib
import html
import json
import math
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any, Sequence

OPS_DIR = Path(__file__).resolve().parent
WT = OPS_DIR.parent.parent
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

_TEAM_LOGO_CACHE: dict[str, str] = {}
_ESPN_LOGO_ABBR: dict[str, str] = {"LA": "lar", "LAR": "lar", "WAS": "wsh", "WSH": "wsh", "JAC": "jax", "JAX": "jax"}


def _team_logo_data_uri(abbr: str) -> str:
    """Return cached base64 PNG data URI for official NFL team logo."""
    ab = str(abbr or "").strip().upper()
    if not ab:
        return ""
    if ab in _TEAM_LOGO_CACHE:
        return _TEAM_LOGO_CACHE[ab]
    cache_dir = WT / "data" / "assets" / "team_logos"
    cache_path = cache_dir / f"{ab}.png"
    raw_bytes = b""
    if cache_path.is_file() and cache_path.stat().st_size > 1000:
        raw_bytes = cache_path.read_bytes()
    else:
        slug = _ESPN_LOGO_ABBR.get(ab, ab.lower())
        url = f"https://a.espncdn.com/i/teamlogos/nfl/500/{slug}.png"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GSE-Logo/1.0)"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_bytes = resp.read()
            if len(raw_bytes) > 1000:
                cache_dir.mkdir(parents=True, exist_ok=True)
                cache_path.write_bytes(raw_bytes)
        except Exception:
            raw_bytes = b""
    uri = f"data:image/png;base64,{base64.b64encode(raw_bytes).decode('ascii')}" if len(raw_bytes) > 1000 else ""
    _TEAM_LOGO_CACHE[ab] = uri
    return uri


def _short_last_name(name: str) -> str:
    """Return last name while skipping trailing generational suffixes like Jr., Sr., II, III, IV."""
    parts = [p for p in str(name or "").strip().split() if p]
    while len(parts) > 1 and parts[-1].rstrip(".,").upper() in {"JR", "SR", "II", "III", "IV", "V"}:
        parts.pop()
    return parts[-1] if parts else ""


def _render_team_badge(abbr: str, col: str, *, css_class: str = "badge", tag: str = "div") -> str:
    """Render official NFL team logo inside a crisp framed badge, falling back to text if offline."""
    uri = _team_logo_data_uri(abbr)
    if uri:
        return (
            f'<{tag} class="{css_class} has-logo" style="border-color:rgba(255,255,255,0.92);box-shadow:0 0 0 2px {col}, 0 4px 12px rgba(0,0,0,0.42);">'
            f'<img class="badge-logo" src="{uri}" alt="{html.escape(abbr)}" />'
            f'</{tag}>'
        )
    return f'<{tag} class="{css_class}" style="background:{col};">{html.escape(abbr)}</{tag}>'

from generate_gse_game_blueprint import (  # noqa: E402
    CLINICAL_BAN_RE,
    TEAM_META,
    build_all_team_metrics,
    build_game_packet,
    clean_ascii,
    ordinal,
)

# Banned voided_nov_5_batch legacy strings - never cite
JARGON_FIREWALL_RE = re.compile(
    r"\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|sinkhorn|cholesky|romano|smece|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|log-?odds",
    re.IGNORECASE,
)

RAW_NOISE_Z_RE = re.compile(r"[+-]\d+\.\d{2}\s+noise", re.IGNORECASE)

FORBIDDEN_EDITORIAL_PHRASES: tuple[str, ...] = (
    "field redline matchup briefing",
    "zero jargon",
    "ground & clock control",
    "grind pace",
    "real 2026 tracking, weather & lineup data",
    "no other company checks",
    "turn page for smart value angles",
    "smart value playbook",
    "plain-english matchup map",
    "simple scale",
    "angle 01",
    "angle 02",
    "angle 03",
    "angle 04",
    "battle 1",
    "battle 2",
    "battle 3",
    "open room",
    "noise rating",
    "nflfastr",
    "ftn charting",
    "trench protection",
    "half-point hook",
    "backdoor scores",
)

PLAIN_LANE_NAMES: dict[str, str] = {
    "L Edge": "Outside Left",
    "L Tackle": "Left Tackle",
    "L Guard": "Left Guard",
    "Middle": "Up the Middle",
    "R Guard": "Right Guard",
    "R Tackle": "Right Tackle",
    "R Edge": "Outside Right",
}

NAVY_AWAY = "#16324F"
EMBER_HOME = "#B33D22"
EMERALD_RUN = "#0B6B46"
INK = "#0E1320"
SLATE = "#2C3545"
MUTED = "#4B5563"
HAIR = "#E2E5EB"
PAPER = "#FFFFFF"
SURFACE = "#F8F9FB"
HALO = "#FFFFFF"


def _hex_to_rgb(hex_col: str) -> tuple[int, int, int]:
    h = hex_col.strip().lstrip("#")
    if len(h) != 6:
        return (22, 50, 79)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _darken_for_white(hex_col: str, max_lum: float = 0.23) -> str:
    r, g, b = _hex_to_rgb(hex_col)
    for _ in range(12):
        lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
        if lum <= max_lum:
            break
        r = int(r * 0.84)
        g = int(g * 0.84)
        b = int(b * 0.84)
    return f"#{r:02X}{g:02X}{b:02X}"


def _rgb_dist(c1: str, c2: str) -> float:
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return math.sqrt((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2)


def _resolve_team_colors(aw: str, hm: str) -> tuple[str, str]:
    aw_meta = TEAM_META.get(aw, (NAVY_AWAY, EMBER_HOME, aw))
    hm_meta = TEAM_META.get(hm, (EMBER_HOME, NAVY_AWAY, hm))
    aw_pri = _darken_for_white(aw_meta[0])
    aw_sec = _darken_for_white(aw_meta[1])
    hm_pri = _darken_for_white(hm_meta[0])
    hm_sec = _darken_for_white(hm_meta[1])

    if _rgb_dist(aw_pri, hm_pri) >= 120.0:
        return aw_pri, hm_pri
    if _rgb_dist(aw_pri, hm_sec) >= 120.0:
        return aw_pri, hm_sec
    if _rgb_dist(aw_sec, hm_pri) >= 120.0:
        return aw_sec, hm_pri
    return aw_pri, EMBER_HOME


def _whoop_badge_colors(score: int, *, invert: bool = False) -> tuple[str, str, str]:
    """Return (bg_hex, fg_hex, label) using calm 3-band WHOOP color grammar."""
    if not invert:
        if score >= 75:
            return ("#DCFCE7", "#166534", "STRONG")
        if score >= 55:
            return ("#FEF3C7", "#92400E", "AVERAGE")
        return ("#FEE2E2", "#991B1B", "TOUGH")
    if score >= 65:
        return ("#FEE2E2", "#991B1B", "HIGH RISK")
    if score >= 45:
        return ("#FEF3C7", "#92400E", "BALANCED")
    return ("#DCFCE7", "#166534", "STEADY")


def _slate_window_tag(pkt: dict[str, Any]) -> str:
    dl = str(pkt.get("date_line") or "").lower()
    wk = int(pkt.get("week") or 13)
    if "december 3" in dl or "8:15 pm" in dl and "kc" in str(pkt.get("away", "")).lower():
        return f"THURSDAY NIGHT FOOTBALL &middot; WEEK {wk}"
    if "8:20 pm" in dl:
        return f"SUNDAY NIGHT FOOTBALL &middot; WEEK {wk}"
    if "december 7" in dl:
        return f"MONDAY NIGHT FOOTBALL &middot; WEEK {wk}"
    return f"WEEK {wk} NFL MATCHUP BRIEF"


def _visible_html_text(raw_html: str) -> str:
    no_style = re.sub(r"<style[^>]*>.*?</style>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", " ", no_style)
    return re.sub(r"\s+", " ", no_tags).strip()


def _assert_clean_text(raw_html: str, context: str) -> str:
    cleaned = clean_ascii(raw_html)
    if "&amp;deg;" in cleaned:
        raise ValueError(f"Double-escaped degree entity in {context}")
    visible = _visible_html_text(cleaned)
    if CLINICAL_BAN_RE.search(visible):
        raise ValueError(f"Clean-room violation in {context}")
    if JARGON_FIREWALL_RE.search(visible):
        raise ValueError(f"Jargon violation in {context}")
    if RAW_NOISE_Z_RE.search(visible):
        raise ValueError(f"Raw noise z-score leaked into {context}")
    if " -- " in visible or "--" in visible:
        raise ValueError(f"Double hyphen found in visible copy for {context}")
    low = visible.lower()
    for phrase in FORBIDDEN_EDITORIAL_PHRASES:
        if phrase in low:
            raise ValueError(f"Forbidden editorial buzzword {phrase!r} in {context}")
    return cleaned


def _gse_crown_mark_svg() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36" width="24" height="24" aria-label="Galaxy Sports Edge">'
        '<rect x="1" y="1" width="34" height="34" rx="7" fill="#12141A" stroke="#23262E" stroke-width="1.4"/>'
        '<path d="M8 22 A11 11 0 1 1 26 22" fill="none" stroke="#EDE8E0" stroke-width="2.3" stroke-linecap="round"/>'
        '<line x1="7" y1="26" x2="29" y2="10" stroke="#FF4D2E" stroke-width="2.5" stroke-linecap="round"/>'
        '<circle cx="18" cy="18" r="3" fill="#FF4D2E"/>'
        "</svg>"
    )


def _qr_gf_tables() -> tuple[list[int], list[int]]:
    exp = [1] * 512
    log = [0] * 256
    x = 1
    for i in range(1, 255):
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
        exp[i] = x
        log[x] = i
    for i in range(255, 512):
        exp[i] = exp[i - 255]
    return exp, log


_QR_EXP, _QR_LOG = _qr_gf_tables()


def _qr_rs_ecc(data: list[int], nsym: int = 26) -> list[int]:
    gen = [1]
    for i in range(nsym):
        nxt = [0] * (len(gen) + 1)
        root = _QR_EXP[i]
        for j, g in enumerate(gen):
            nxt[j] ^= g
            if g != 0:
                nxt[j + 1] ^= _QR_EXP[_QR_LOG[g] + _QR_LOG[root]]
        gen = nxt
    rem = list(data) + [0] * nsym
    for i in range(len(data)):
        coef = rem[i]
        if coef != 0:
            lcoef = _QR_LOG[coef]
            for j in range(1, len(gen)):
                if gen[j] != 0:
                    rem[i + j] ^= _QR_EXP[lcoef + _QR_LOG[gen[j]]]
    return rem[len(data) :]


def _qr_format_bits(mask: int) -> int:
    data = (0b00 << 3) | (mask & 7)  # ECC Level M = 00
    d = data << 10
    for shift in range(4, -1, -1):
        if d & (1 << (shift + 10)):
            d ^= 0x537 << shift
    return ((data << 10) | d) ^ 0x5412


_QR_M_SPECS: tuple[tuple[int, int, int, int, int, int, int], ...] = (
    # (version, size, align_center, blocks, data_per_block, ecc_per_block, max_bytes)
    (3, 29, 22, 1, 44, 26, 42),
    (5, 37, 30, 2, 43, 24, 84),
    (6, 41, 34, 4, 27, 16, 106),
)


def _encode_qr_m_with_spec(
    raw: bytes,
    *,
    version: int,
    n: int,
    align_c: int,
    blocks: int,
    data_per_block: int,
    ecc_per_block: int,
    max_bytes: int,
) -> list[list[int]]:
    if len(raw) > max_bytes:
        raise ValueError(f"QR Version {version}-M capacity is {max_bytes} bytes, got {len(raw)}")

    total_data_cw = blocks * data_per_block
    bits: list[int] = []
    for val, width in ((0b0100, 4), (len(raw), 8)):
        for s in range(width - 1, -1, -1):
            bits.append((val >> s) & 1)
    for b in raw:
        for s in range(7, -1, -1):
            bits.append((b >> s) & 1)
    bits.extend([0] * min(4, total_data_cw * 8 - len(bits)))
    while len(bits) % 8 != 0:
        bits.append(0)
    data_cw = [sum(bits[i + j] << (7 - j) for j in range(8)) for i in range(0, len(bits), 8)]
    pad_cycle = (0xEC, 0x11)
    idx = 0
    while len(data_cw) < total_data_cw:
        data_cw.append(pad_cycle[idx & 1])
        idx += 1

    data_blocks = [
        data_cw[b * data_per_block : (b + 1) * data_per_block] for b in range(blocks)
    ]
    ecc_blocks = [_qr_rs_ecc(blk, ecc_per_block) for blk in data_blocks]
    full_cw: list[int] = []
    for i in range(data_per_block):
        for blk in data_blocks:
            full_cw.append(blk[i])
    for i in range(ecc_per_block):
        for eblk in ecc_blocks:
            full_cw.append(eblk[i])
    stream = [(cw >> s) & 1 for cw in full_cw for s in range(7, -1, -1)]

    base = [[-1] * n for _ in range(n)]
    reserved = [[False] * n for _ in range(n)]

    def set_fn(r: int, c: int, v: int) -> None:
        base[r][c] = v
        reserved[r][c] = True

    def place_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < n and 0 <= c < n:
                    inside = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_ring = inside and (
                        dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_fn(r, c, 1 if on_ring else 0)

    place_finder(0, 0)
    place_finder(0, n - 7)
    place_finder(n - 7, 0)

    for dr in range(-2, 3):
        for dc in range(-2, 3):
            set_fn(align_c + dr, align_c + dc, 1 if max(abs(dr), abs(dc)) in (0, 2) else 0)

    for i in range(8, n - 8):
        val = 1 if i % 2 == 0 else 0
        if not reserved[6][i]:
            set_fn(6, i, val)
        if not reserved[i][6]:
            set_fn(i, 6, val)

    set_fn(4 * version + 9, 8, 1)  # dark module
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(8):
        reserved[8][n - 1 - i] = True
    for i in range(7):
        reserved[n - 1 - i][8] = True

    s_idx = 0
    up = True
    col = n - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if up else range(n)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    bit = stream[s_idx] if s_idx < len(stream) else 0
                    s_idx += 1
                    base[r][c] = bit
        up = not up
        col -= 2

    mask_fns = (
        lambda r, c: (r + c) % 2 == 0,
        lambda r, c: r % 2 == 0,
        lambda r, c: c % 3 == 0,
        lambda r, c: (r + c) % 3 == 0,
        lambda r, c: ((r // 2) + (c // 3)) % 2 == 0,
        lambda r, c: ((r * c) % 2) + ((r * c) % 3) == 0,
        lambda r, c: (((r * c) % 2) + ((r * c) % 3)) % 2 == 0,
        lambda r, c: (((r + c) % 2) + ((r * c) % 3)) % 2 == 0,
    )

    def apply_fmt(mat: list[list[int]], m: int) -> None:
        fmt = _qr_format_bits(m)
        tl_coords = [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]
        br_coords = [(n - 1 - i, 8) for i in range(7)] + [(8, n - 8 + i) for i in range(8)]
        for k in range(15):
            b = (fmt >> (14 - k)) & 1
            r1, c1 = tl_coords[k]
            r2, c2 = br_coords[k]
            mat[r1][c1] = b
            mat[r2][c2] = b

    def penalty(mat: list[list[int]]) -> int:
        score = 0
        for line in mat + [[mat[r][c] for r in range(n)] for c in range(n)]:
            run = 1
            for i in range(1, n):
                if line[i] == line[i - 1]:
                    run += 1
                else:
                    if run >= 5:
                        score += 3 + (run - 5)
                    run = 1
            if run >= 5:
                score += 3 + (run - 5)
        for r in range(n - 1):
            for c in range(n - 1):
                if mat[r][c] == mat[r + 1][c] == mat[r][c + 1] == mat[r + 1][c + 1]:
                    score += 3
        p1, p2 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0], [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
        for line in mat + [[mat[r][c] for r in range(n)] for c in range(n)]:
            for i in range(n - 10):
                seg = line[i : i + 11]
                if seg == p1 or seg == p2:
                    score += 40
        dark = sum(sum(row) for row in mat)
        pct = abs((dark * 100) / (n * n) - 50.0)
        score += int(pct // 5) * 10
        return score

    best_mat: list[list[int]] | None = None
    best_score = 10**9
    for m_idx, fn in enumerate(mask_fns):
        cand = [
            [base[r][c] ^ (1 if (not reserved[r][c] and fn(r, c)) else 0) for c in range(n)]
            for r in range(n)
        ]
        apply_fmt(cand, m_idx)
        sc = penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand
    return best_mat if best_mat is not None else base


def encode_qr_matrix(payload: str) -> list[list[int]]:
    """Pure-stdlib ISO/IEC 18004 Level-M QR encoder (auto-selects V3-M <=42B, V5-M <=84B, V6-M <=106B)."""
    raw = payload.encode("utf-8")
    for version, n, align_c, blocks, data_per_block, ecc_per_block, max_bytes in _QR_M_SPECS:
        if len(raw) <= max_bytes:
            return _encode_qr_m_with_spec(
                raw,
                version=version,
                n=n,
                align_c=align_c,
                blocks=blocks,
                data_per_block=data_per_block,
                ecc_per_block=ecc_per_block,
                max_bytes=max_bytes,
            )
    raise ValueError(f"QR encoder max capacity is 106 bytes (V6-M), got {len(raw)}")


def encode_qr_v3m_matrix(payload: str) -> list[list[int]]:
    """Pure-stdlib ISO/IEC 18004 Version 3-M (29x29) QR matrix encoder for URLs up to 42 bytes."""
    raw = payload.encode("utf-8")
    return _encode_qr_m_with_spec(
        raw,
        version=3,
        n=29,
        align_c=22,
        blocks=1,
        data_per_block=44,
        ecc_per_block=26,
        max_bytes=42,
    )


def render_qr_svg(payload: str = "https://www.galaxysportsedge.com/packages", size_px: int = 46) -> str:
    """Render compact scannable ISO/IEC 18004 QR SVG badge with 4-module quiet zone."""
    mat = encode_qr_matrix(payload)
    n = len(mat)
    rects = "".join(f"M{c},{r}h1v1h-1z" for r in range(n) for c in range(n) if mat[r][c])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 {n + 8} {n + 8}" '
        f'width="{size_px}" height="{size_px}" shape-rendering="crispEdges" role="img" '
        f'aria-label="Scan for Galaxy Sports Edge member access">'
        f'<rect x="-4" y="-4" width="{n + 8}" height="{n + 8}" fill="#FFFFFF"/>'
        f'<path d="{rects}" fill="#08090C"/>'
        f"</svg>"
    )


def _best_trench_lane(trench: dict[str, Any]) -> dict[str, Any]:
    lanes = trench.get("lanes") or []
    target = str(trench.get("target_lane") or "")
    for ln in lanes:
        lbl = str(ln.get("label") or ln.get("lane") or "")
        if lbl and target.startswith(lbl):
            return ln
    if lanes:
        return max(lanes, key=lambda ln: int(ln.get("def_rank") or 16) - int(ln.get("off_rank") or 16))
    return {"label": "Middle", "off_ypc": 4.2, "off_rank": 16, "def_rank": 16}


def _board_metric(board: list[dict[str, Any]], label_substr: str) -> dict[str, Any]:
    for row in board:
        if label_substr.lower() in str(row.get("label", "")).lower():
            return row
    return {"atk_val": "-", "atk_rank": 16, "def_val": "-", "def_rank": 16}


def _clean_injury_names(items: list[dict[str, Any]]) -> str:
    if not items:
        return "None listed"
    return ", ".join(f"{it['name']} ({it['pos']})" for it in items[:2])


def _normalize_record(rec_str: str) -> str:
    return str(rec_str or "").replace("2026: ", "").strip()


def _editorial_lead(pkt: dict[str, Any], h1_pts: float, h2_pts: float) -> str:
    wx = pkt["weather"]
    he = pkt["hidden_edges"]
    cs = int(pkt["chaos"]["score"])
    aw = pkt["away"]
    hm = pkt["home"]
    aw_name = pkt["away_name"]
    hm_name = pkt["home_name"]
    aw_best = _best_trench_lane(pkt["away_trench"])
    aw_plain = PLAIN_LANE_NAMES.get(str(aw_best.get("label") or "Middle"), "Middle")
    aw_ypc = float(aw_best.get("off_ypc") or 4.2)
    crowd_z = float(he.get("crowd_z") or 0.0)
    aw_cap = float((he.get("away_paid") or {}).get("on_field_pct") or 100.0)
    hm_cap = float((he.get("home_paid") or {}).get("on_field_pct") or 100.0)

    if not wx["is_dome"] and (int(wx["precip_max_pct"]) >= 50 or float(wx["wind_avg_mph"]) >= 14):
        wind_mph = float(wx["wind_avg_mph"])
        rain_pct = int(wx["precip_max_pct"])
        return (
            f"Rain ({rain_pct}%) and {wind_mph:.0f} mph wind trim deep throws and long kicks before {aw_name} at {hm_name}. "
            f"Teams average {h1_pts:.1f} first-half pts, making early drives, {aw} {aw_plain} runs, and safer player stats better than late chases."
        )
    if cs >= 65:
        cap_note = (
            f"{hm} is down to {hm_cap:.0f}% healthy roster cap"
            if hm_cap <= 78 and hm_cap <= aw_cap
            else (f"{aw} is down to {aw_cap:.0f}% healthy roster cap" if aw_cap <= 78 else f"{aw} hits {aw_plain} at {aw_ypc:.1f} yds/carry")
        )
        return (
            f"High swing risk ({cs}/100) puts turnover luck and {cap_note} center stage for {aw_name} at {hm_name}. "
            f"Safer alternate lines, player stats, and early cashouts beat sweating a late bounce."
        )

    details: list[str] = []
    if wx["is_dome"]:
        details.append("fast indoor footing")
    else:
        details.append("calm outdoor air")
    if crowd_z >= 0.8:
        details.append(f"loud {str(he.get('crowd_stadium') or 'home')} crowd noise")
    details.append(f"{aw}'s {aw_ypc:.1f} y/c {aw_plain} run gap")
    if min(aw_cap, hm_cap) <= 75:
        low_team, low_cap = (hm, hm_cap) if hm_cap <= aw_cap else (aw, aw_cap)
        details.append(f"{low_team}'s {low_cap:.0f}% healthy cap")
    else:
        details.append("player stat props")

    joined = ", ".join(details[:-1]) + f", and {details[-1]}"
    return (
        f"The {aw_name} ({pkt['away_off_grade']}/100 offense) face the {hm_name}'s {pkt['home_def_grade']}/100 defense. "
        f"With {joined}, sharper angles live in quarters and player stats than a tight full-game spread."
    )


def _svg_surprise_gauge(score: int, label: str, accent_col: str = EMBER_HOME) -> str:
    score_clamped = max(0, min(100, int(score)))
    cx, cy, r = 110.0, 60.0, 46.0

    def pt(pct: float, rad: float) -> tuple[float, float]:
        ang = math.pi * (1.0 - pct / 100.0)
        return cx + rad * math.cos(ang), cy - rad * math.sin(ang)

    x0, y0 = pt(0, r)
    x1, y1 = pt(44, r)
    x2, y2 = pt(64, r)
    x3, y3 = pt(100, r)
    nx, ny = pt(score_clamped, r - 8.5)
    dotx, doty = pt(score_clamped, r)

    return (
        f'<svg viewBox="0 0 220 76" width="100%" height="60" role="img" aria-label="Late-Game Surprise Risk Gauge {score_clamped} out of 100">'
        f'<path d="M {x0:.1f} {y0:.1f} A {r} {r} 0 0 1 {x1:.1f} {y1:.1f}" fill="none" stroke="#16A34A" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M {x1:.1f} {y1:.1f} A {r} {r} 0 0 1 {x2:.1f} {y2:.1f}" fill="none" stroke="#D97706" stroke-width="8"/>'
        f'<path d="M {x2:.1f} {y2:.1f} A {r} {r} 0 0 1 {x3:.1f} {y3:.1f}" fill="none" stroke="#DC2626" stroke-width="8" stroke-linecap="round"/>'
        f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.2" fill="{INK}"/>'
        f'<circle cx="{dotx:.1f}" cy="{doty:.1f}" r="4.4" fill="#FFFFFF" stroke="{INK}" stroke-width="2.2"/>'
        f'<text x="48" y="71" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">0</text>'
        f'<text x="172" y="71" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">100</text>'
        f'<text x="110" y="73" font-size="10.8" font-weight="800" fill="{accent_col}" text-anchor="middle">{html.escape(label.upper())}</text>'
        f"</svg>"
    )


def _svg_payroll_donuts(aw: str, aw_pct: float, hm: str, hm_pct: float, aw_col: str = NAVY_AWAY, hm_col: str = EMBER_HOME) -> str:
    r = 20.5
    circ = 2.0 * math.pi * r
    aw_dash = max(0.0, min(100.0, aw_pct)) / 100.0 * circ
    hm_dash = max(0.0, min(100.0, hm_pct)) / 100.0 * circ
    return (
        f'<svg viewBox="0 0 240 68" width="100%" height="56" role="img" aria-label="Healthy Roster Value {html.escape(aw)} {aw_pct:.0f}% vs {html.escape(hm)} {hm_pct:.0f}%">'
        f'<g transform="translate(58,26)">'
        f'<circle r="{r}" fill="none" stroke="#E5E7EB" stroke-width="5.8"/>'
        f'<circle r="{r}" fill="none" stroke="{aw_col}" stroke-width="5.8" stroke-dasharray="{aw_dash:.1f} {circ:.1f}" stroke-linecap="round" transform="rotate(-90)"/>'
        f'<text y="4.5" font-size="13" font-weight="800" fill="{INK}" text-anchor="middle">{aw_pct:.0f}%</text>'
        f'</g>'
        f'<text x="58" y="62" font-size="11" font-weight="800" fill="{aw_col}" text-anchor="middle">{html.escape(aw)} Active</text>'
        f'<g transform="translate(182,26)">'
        f'<circle r="{r}" fill="none" stroke="#E5E7EB" stroke-width="5.8"/>'
        f'<circle r="{r}" fill="none" stroke="{hm_col}" stroke-width="5.8" stroke-dasharray="{hm_dash:.1f} {circ:.1f}" stroke-linecap="round" transform="rotate(-90)"/>'
        f'<text y="4.5" font-size="13" font-weight="800" fill="{INK}" text-anchor="middle">{hm_pct:.0f}%</text>'
        f'</g>'
        f'<text x="182" y="62" font-size="11" font-weight="800" fill="{hm_col}" text-anchor="middle">{html.escape(hm)} Active</text>'
        f"</svg>"
    )


def _svg_crowd_sound_bars(crowd_z: float, hm_col: str = EMBER_HOME) -> tuple[str, str]:
    if crowd_z >= 1.5:
        lit = 5
        lbl = "Top-5 Loudest Stadium"
    elif crowd_z >= 0.8:
        lit = 4
        lbl = "Loud Home Crowd"
    elif crowd_z >= 0.1:
        lit = 3
        lbl = "Moderate Home Noise"
    else:
        lit = 2
        lbl = "Normal Stadium Volume"

    heights = [11, 17, 23, 29, 36]
    bars = []
    for idx, bh in enumerate(heights):
        x = 6 + idx * 16
        y = 40 - bh
        col = hm_col if idx < lit else "#E2E5EB"
        bars.append(f'<rect x="{x}" y="{y}" width="11" height="{bh}" rx="2.5" fill="{col}"/>')
    svg = (
        f'<svg viewBox="0 0 88 42" width="72" height="34" role="img" aria-label="Crowd volume {lit} of 5 bars">'
        f'{"".join(bars)}'
        f"</svg>"
    )
    return svg, lbl


def _svg_strength_mirror(aw: str, hm: str, rows: list[tuple[str, int, int]], aw_col: str = NAVY_AWAY, hm_col: str = EMBER_HOME) -> str:
    x0 = 104.0
    w = 216.0
    x_mid = x0 + w * 0.50
    row_h = 30.0
    top_pad = 15.0
    svg_h = int(top_pad + len(rows) * row_h + 6)

    elems = [
        f'<text x="{x0:.0f}" y="11" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">0</text>',
        f'<text x="{x_mid:.0f}" y="11" font-size="10.5" font-weight="800" fill="{INK}" text-anchor="middle">50 (NFL Avg)</text>',
        f'<text x="{x0 + w:.0f}" y="11" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">100</text>',
        f'<line x1="{x_mid:.1f}" y1="14" x2="{x_mid:.1f}" y2="{svg_h - 4}" stroke="#9CA3AF" stroke-width="1.3" stroke-dasharray="3 3"/>',
    ]
    for i, (label, lv, rv) in enumerate(rows):
        y = top_pad + i * row_h
        lw = max(8.0, w * min(100, max(0, lv)) / 100.0)
        rw = max(8.0, w * min(100, max(0, rv)) / 100.0)
        elems.append(f'<text x="0" y="{y + 16:.1f}" font-size="11.5" font-weight="800" fill="{INK}">{html.escape(label)}</text>')
        elems.append(f'<rect x="{x0:.1f}" y="{y + 2:.1f}" width="{w:.1f}" height="8.5" rx="4" fill="#EEF0F4"/>')
        elems.append(f'<rect x="{x0:.1f}" y="{y + 2:.1f}" width="{lw:.1f}" height="8.5" rx="4" fill="{aw_col}"/>')
        elems.append(f'<text x="{x0 + lw + 5:.1f}" y="{y + 9.5:.1f}" font-size="10.8" font-weight="800" fill="{aw_col}">{lv}</text>')
        elems.append(f'<rect x="{x0:.1f}" y="{y + 14:.1f}" width="{w:.1f}" height="8.5" rx="4" fill="#EEF0F4"/>')
        elems.append(f'<rect x="{x0:.1f}" y="{y + 14:.1f}" width="{rw:.1f}" height="8.5" rx="4" fill="{hm_col}"/>')
        elems.append(f'<text x="{x0 + rw + 5:.1f}" y="{y + 21.5:.1f}" font-size="10.8" font-weight="800" fill="{hm_col}">{rv}</text>')

    return (
        f'<svg viewBox="0 0 356 {svg_h}" width="100%" height="{svg_h - 6}" role="img" aria-label="Team Ratings 0 to 100 vs 50 NFL Average">'
        f'{"".join(elems)}'
        f"</svg>"
    )


def _svg_quarter_rhythm(aw: str, hm: str, q: dict[str, Any], aw_col: str = NAVY_AWAY, hm_col: str = EMBER_HOME) -> tuple[str, float, float, int]:
    aw_q = [float(x) for x in q["away_scored"]]
    hm_q = [float(x) for x in q["home_scored"]]
    totals = [round(aw_q[i] + hm_q[i], 1) for i in range(4)]
    h1_pts = round(totals[0] + totals[1], 1)
    h2_pts = round(totals[2] + totals[3], 1)
    hot_idx = max(range(4), key=lambda i: totals[i])

    max_tot = max(17.5, max(totals) * 1.15)
    base_y = 110.0
    chart_h = 86.0
    col_xs = [36, 110, 184, 258]
    bw = 46.0
    q_names = ["Q1", "Q2", "Q3", "Q4"]

    elems = [
        f'<line x1="20" y1="{base_y:.1f}" x2="322" y2="{base_y:.1f}" stroke="{HAIR}" stroke-width="1.2"/>',
    ]
    for i in range(4):
        x = float(col_xs[i])
        tot_h = totals[i] / max_tot * chart_h
        aw_h = aw_q[i] / max_tot * chart_h
        hm_h = max(0.0, tot_h - aw_h)

        hm_y = base_y - hm_h
        aw_y = hm_y - aw_h
        top_y = aw_y

        if i == hot_idx:
            elems.append(f'<rect x="{x - 5:.1f}" y="2" width="{bw + 10:.1f}" height="124" rx="6" fill="#FFF3F0" stroke="#F8C6BA" stroke-width="1"/>')

        elems.append(f'<rect x="{x:.1f}" y="{aw_y:.1f}" width="{bw:.1f}" height="{max(4.0, aw_h):.1f}" rx="2" fill="{aw_col}"/>')
        elems.append(f'<rect x="{x:.1f}" y="{hm_y:.1f}" width="{bw:.1f}" height="{max(4.0, hm_h):.1f}" fill="{hm_col}"/>')

        if aw_h >= 11:
            elems.append(f'<text x="{x + bw / 2:.1f}" y="{aw_y + aw_h / 2 + 3.8:.1f}" font-size="10.5" font-weight="700" fill="#FFFFFF" text-anchor="middle">{aw_q[i]:.1f}</text>')
        if hm_h >= 11:
            elems.append(f'<text x="{x + bw / 2:.1f}" y="{hm_y + hm_h / 2 + 3.8:.1f}" font-size="10.5" font-weight="700" fill="#FFFFFF" text-anchor="middle">{hm_q[i]:.1f}</text>')

        peak_tag = " PEAK" if i == hot_idx else ""
        tot_col = "#C8371E" if i == hot_idx else INK
        elems.append(f'<text x="{x + bw / 2:.1f}" y="{max(15.0, top_y - 5):.1f}" font-size="11.5" font-weight="800" fill="{tot_col}" text-anchor="middle">{totals[i]:.1f}{peak_tag}</text>')
        elems.append(f'<text x="{x + bw / 2:.1f}" y="123" font-size="11.5" font-weight="800" fill="{tot_col}" text-anchor="middle">{q_names[i]}</text>')

    svg = (
        f'<svg viewBox="0 0 340 130" width="100%" height="120" role="img" aria-label="Combined Average Points by Quarter {html.escape(aw)} and {html.escape(hm)}">'
        f'{"".join(elems)}'
        f"</svg>"
    )
    return svg, h1_pts, h2_pts, hot_idx


def _svg_run_scrimmage_map(aw: str, hm: str, aw_tr: dict[str, Any], hm_tr: dict[str, Any], aw_col: str = NAVY_AWAY, hm_col: str = EMBER_HOME) -> str:
    aw_best = _best_trench_lane(aw_tr)
    hm_best = _best_trench_lane(hm_tr)
    aw_raw = str(aw_best.get("label") or aw_best.get("lane") or "Middle")
    hm_raw = str(hm_best.get("label") or hm_best.get("lane") or "Middle")
    aw_plain = PLAIN_LANE_NAMES.get(aw_raw, aw_raw)
    hm_plain = PLAIN_LANE_NAMES.get(hm_raw, hm_raw)

    lane_x = {
        "L Edge": 36,
        "L Tackle": 88,
        "L Guard": 130,
        "Middle": 170,
        "R Guard": 210,
        "R Tackle": 252,
        "R Edge": 304,
    }
    ax_x = lane_x.get(aw_raw, 170)
    hx_x = lane_x.get(hm_raw, 170)
    if ax_x == hx_x:
        ax_x -= 12
        hx_x += 12

    ol_nodes = [("Out L", 36), ("LT", 88), ("LG", 130), ("C", 170), ("RG", 210), ("RT", 252), ("Out R", 304)]
    nodes_svg = []
    for lbl, nx in ol_nodes:
        is_lineman = lbl in {"LT", "LG", "C", "RG", "RT"}
        if is_lineman:
            nodes_svg.append(f'<rect x="{nx - 15}" y="39" width="30" height="19" rx="4" fill="#FFFFFF" stroke="{EMERALD_RUN}" stroke-width="1.3"/>')
            nodes_svg.append(f'<text x="{nx}" y="52" font-size="10.5" font-weight="800" fill="{INK}" text-anchor="middle">{lbl}</text>')
        else:
            nodes_svg.append(f'<text x="{nx}" y="52" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">{lbl}</text>')

    aw_anchor = "end" if ax_x > 240 else ("start" if ax_x < 90 else "middle")
    hm_anchor = "end" if hm_x_check(hx_x) else ("start" if hx_x < 90 else "middle")

    return (
        f'<svg viewBox="0 0 340 96" width="100%" height="84" role="img" aria-label="Weakest Run-Defense Gaps">'
        f'<rect x="4" y="28" width="332" height="38" rx="6" fill="#EDF7F1" stroke="#BFE1CE"/>'
        f'<line x1="16" y1="47" x2="324" y2="47" stroke="#A7D4BB" stroke-dasharray="4 3"/>'
        f'{"".join(nodes_svg)}'
        f'<line x1="{ax_x}" y1="22" x2="{ax_x}" y2="38" stroke="{aw_col}" stroke-width="2.6" stroke-linecap="round"/>'
        f'<polygon points="{ax_x - 5},33 {ax_x + 5},33 {ax_x},40" fill="{aw_col}"/>'
        f'<text x="{ax_x}" y="14" font-size="11" font-weight="800" fill="{aw_col}" text-anchor="{aw_anchor}">{html.escape(aw)}: {html.escape(aw_plain)} ({aw_best["off_ypc"]:.1f} y/c, {ordinal(int(aw_best["off_rank"]))} vs {ordinal(int(aw_best["def_rank"]))})</text>'
        f'<line x1="{hx_x}" y1="72" x2="{hx_x}" y2="57" stroke="{hm_col}" stroke-width="2.6" stroke-linecap="round"/>'
        f'<polygon points="{hx_x - 5},62 {hx_x + 5},62 {hx_x},55" fill="{hm_col}"/>'
        f'<text x="{hx_x}" y="89" font-size="11" font-weight="800" fill="{hm_col}" text-anchor="{hm_anchor}">{html.escape(hm)}: {html.escape(hm_plain)} ({hm_best["off_ypc"]:.1f} y/c, {ordinal(int(hm_best["off_rank"]))} vs {ordinal(int(hm_best["def_rank"]))})</text>'
        f"</svg>"
    )


def hm_x_check(hx_x: int) -> bool:
    return hx_x > 240


def _svg_cushion_ruler(aw: str, hm: str, aw_pr: dict[str, Any], hm_pr: dict[str, Any], aw_col: str = NAVY_AWAY, hm_col: str = EMBER_HOME) -> str:
    x0, x1 = 44.0, 326.0
    w = x1 - x0

    def x_for(yds: float) -> float:
        return x0 + max(0.0, min(4.0, yds)) / 4.0 * w

    def place_label(yds: float) -> tuple[float, str]:
        x_val = x_for(yds)
        if (1.65 <= yds <= 2.95) or yds >= 3.35:
            return x_val - 9.0, "end"
        return x_val + 9.0, "start"

    x_avg = x_for(2.8)
    aw_sep = float(aw_pr["wr_sep"])
    hm_sep = float(hm_pr["wr_sep"])
    x_aw = x_for(aw_sep)
    x_hm = x_for(hm_sep)

    aw_last = _short_last_name(str(aw_pr["wr_name"]))
    hm_last = _short_last_name(str(hm_pr["wr_name"]))
    aw_tx, aw_anchor = place_label(aw_sep)
    hm_tx, hm_anchor = place_label(hm_sep)

    ticks = []
    for yv in (0, 1, 2, 3, 4):
        tx = x_for(float(yv))
        ticks.append(f'<line x1="{tx:.1f}" y1="54" x2="{tx:.1f}" y2="60" stroke="{MUTED}" stroke-width="1.1"/>')
        ticks.append(f'<text x="{tx:.1f}" y="71" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">{yv} yd</text>')

    return (
        f'<svg viewBox="0 0 364 74" width="100%" height="58" role="img" aria-label="Receiver Cushion Yard Ruler">'
        f'<line x1="{x0:.1f}" y1="57" x2="{x1:.1f}" y2="57" stroke="{INK}" stroke-width="1.5"/>'
        f'{"".join(ticks)}'
        f'<line x1="{x_avg:.1f}" y1="13" x2="{x_avg:.1f}" y2="57" stroke="{MUTED}" stroke-width="1.3" stroke-dasharray="3 2"/>'
        f'<text x="{x_avg:.1f}" y="10" font-size="10.5" font-weight="700" fill="{MUTED}" text-anchor="middle">2.8 NFL Avg</text>'
        f'<line x1="{x0:.1f}" y1="23" x2="{x_aw:.1f}" y2="23" stroke="#D1D5DB" stroke-width="2"/>'
        f'<circle cx="{x_aw:.1f}" cy="23" r="4.8" fill="{aw_col}"/>'
        f'<text x="{aw_tx:.1f}" y="26.5" font-size="11" font-weight="800" fill="{aw_col}" text-anchor="{aw_anchor}" paint-order="stroke" stroke="{HALO}" stroke-width="4" stroke-linejoin="round">{html.escape(aw_last)} {aw_sep:.1f}y</text>'
        f'<line x1="{x0:.1f}" y1="44" x2="{x_hm:.1f}" y2="44" stroke="#D1D5DB" stroke-width="2"/>'
        f'<circle cx="{x_hm:.1f}" cy="44" r="4.8" fill="{hm_col}"/>'
        f'<text x="{hm_tx:.1f}" y="47.5" font-size="11" font-weight="800" fill="{hm_col}" text-anchor="{hm_anchor}" paint-order="stroke" stroke="{HALO}" stroke-width="4" stroke-linejoin="round">{html.escape(hm_last)} {hm_sep:.1f}y</text>'
        f"</svg>"
    )


def _utm_campaign_slug(pkt: dict[str, Any]) -> str:
    aw = str(pkt.get("away") or "").lower()
    hm = str(pkt.get("home") or "").lower()
    week = int(pkt.get("week") or 13)
    slot = _slate_window_tag(pkt).upper()
    suffix = ""
    if "THURSDAY" in slot:
        suffix = "-tnf"
    elif "SUNDAY NIGHT" in slot:
        suffix = "-snf"
    elif "MONDAY" in slot:
        suffix = "-mnf"
    return f"w{week}-{aw}-{hm}{suffix}"


def _svg_luck_gap_plot(aw: str, hm: str, lk: dict[str, Any], aw_col: str = NAVY_AWAY, hm_col: str = EMBER_HOME) -> str:
    aw_iw, aw_i = int(lk["away_int_worthy"]), int(lk["away_ints"])
    hm_iw, hm_i = int(lk["home_int_worthy"]), int(lk["home_ints"])
    max_v = max(16, aw_iw + 2, hm_iw + 2)
    x0, x1 = 42.0, 178.0
    w = x1 - x0

    def px(v: int) -> float:
        return x0 + max(0, v) / max_v * w

    aw_gap = aw_iw - aw_i
    hm_gap = hm_iw - hm_i
    aw_note = f"Dodged {aw_gap}" if aw_gap >= 2 else ("Unlucky" if aw_gap <= -2 else "On pace")
    hm_note = f"Dodged {hm_gap}" if hm_gap >= 2 else ("Unlucky" if hm_gap <= -2 else "On pace")

    return (
        f'<svg viewBox="0 0 364 48" width="100%" height="44" role="img" aria-label="Turnover Luck Almost-Picked vs Actual Interceptions">'
        f'<text x="0" y="15" font-size="11.5" font-weight="800" fill="{aw_col}">{html.escape(aw)}</text>'
        f'<line x1="{x0:.1f}" y1="11" x2="{x1:.1f}" y2="11" stroke="#E5E7EB" stroke-width="2"/>'
        f'<line x1="{px(aw_i):.1f}" y1="11" x2="{px(aw_iw):.1f}" y2="11" stroke="{aw_col}" stroke-width="3"/>'
        f'<circle cx="{px(aw_i):.1f}" cy="11" r="4.8" fill="{aw_col}"/>'
        f'<circle cx="{px(aw_iw):.1f}" cy="11" r="4.8" fill="#FFFFFF" stroke="{aw_col}" stroke-width="2.2"/>'
        f'<text x="188" y="15" font-size="11" font-weight="800" fill="{INK}">{aw_i} INTs vs {aw_iw} close ({aw_note})</text>'
        f'<text x="0" y="38" font-size="11.5" font-weight="800" fill="{hm_col}">{html.escape(hm)}</text>'
        f'<line x1="{x0:.1f}" y1="34" x2="{x1:.1f}" y2="34" stroke="#E5E7EB" stroke-width="2"/>'
        f'<line x1="{px(hm_i):.1f}" y1="34" x2="{px(hm_iw):.1f}" y2="34" stroke="{hm_col}" stroke-width="3"/>'
        f'<circle cx="{px(hm_i):.1f}" cy="34" r="4.8" fill="{hm_col}"/>'
        f'<circle cx="{px(hm_iw):.1f}" cy="34" r="4.8" fill="#FFFFFF" stroke="{hm_col}" stroke-width="2.2"/>'
        f'<text x="188" y="38" font-size="11" font-weight="800" fill="{INK}">{hm_i} INTs vs {hm_iw} close ({hm_note})</text>'
        f"</svg>"
    )


def render_redline_html(pkt: dict[str, Any], *, with_qr: bool = True) -> str:
    aw = pkt["away"]
    hm = pkt["home"]
    aw_name = pkt["away_name"]
    hm_name = pkt["home_name"]
    aw_col, hm_col = _resolve_team_colors(aw, hm)
    wx = pkt["weather"]
    he = pkt["hidden_edges"]
    q = pkt["quarters"]
    st = pkt["special_teams"]
    aw_pr = pkt["away_pass_rush"]
    hm_pr = pkt["home_pass_rush"]
    aw_tr = pkt["away_trench"]
    hm_tr = pkt["home_trench"]
    lk = pkt["luck"]
    ac = he["away_clock"]
    hc = he["home_clock"]

    aw_3d = _board_metric(pkt["away_atk_board"], "3rd-Down")
    aw_rz = _board_metric(pkt["away_atk_board"], "Red-Zone")
    hm_3d = _board_metric(pkt["home_atk_board"], "3rd-Down")
    hm_rz = _board_metric(pkt["home_atk_board"], "Red-Zone")

    # Quarter Rhythm Chart
    q_svg, h1_pts, h2_pts, hot_idx = _svg_quarter_rhythm(aw, hm, q, aw_col=aw_col, hm_col=hm_col)
    q_labels = ["Q1", "Q2", "Q3", "Q4"]
    q_comb_peak = round(float(q["away_scored"][hot_idx]) + float(q["home_scored"][hot_idx]), 1)

    # Surprise Risk Gauge + WHOOP Tricolor Verdict Pill
    cs = int(pkt["chaos"]["score"])
    risk_bg, risk_fg, risk_badge = _whoop_badge_colors(cs, invert=True)
    vol_label = "High Swing" if cs >= 65 else ("Balanced" if cs >= 45 else "Steady Script")
    gauge_svg = _svg_surprise_gauge(cs, vol_label, accent_col=risk_fg)

    # Healthy Payroll Donut Rings
    ap = he["away_paid"]
    hp = he["home_paid"]
    donuts_svg = _svg_payroll_donuts(aw, float(ap["on_field_pct"]), hm, float(hp["on_field_pct"]), aw_col=aw_col, hm_col=hm_col)
    aw_inj = _clean_injury_names(pkt["injuries"]["away"])
    hm_inj = _clean_injury_names(pkt["injuries"]["home"])

    # Crowd Sound Wave + Weather
    sound_svg, crowd_label = _svg_crowd_sound_bars(float(he["crowd_z"]), hm_col=hm_col)
    crowd_note = (
        f"{html.escape(str(he['crowd_stadium']))} forces silent snap timing on 3rd down."
        if float(he["crowd_z"]) >= 0.1
        else f"{html.escape(str(he['crowd_stadium']))} keeps snap counts audible on 3rd down."
    )
    hrs = wx.get("hours") or []
    t0 = int(hrs[0]["temp_f"]) if hrs else int(round(wx["temp_avg_f"]))
    stadium_clean = html.escape(str(he["crowd_stadium"]))
    if wx["is_dome"]:
        roof_note = "Roof closed" if "RETRACTABLE" in str(wx.get("roof_label", "")).upper() else "Indoor stadium"
        wx_subtitle = f"{roof_note} &middot; Calm 70&deg;F"
        wx_pill = f"{roof_note} &middot; 70&deg;F &middot; Zero Wind"
        wx_twin_line = "Climate-controlled turf keeps kicking clean."
    else:
        wind_mph = float(wx["wind_avg_mph"])
        rain_pct = int(wx["precip_max_pct"])
        wx_subtitle = f"Outdoors: {t0}&deg;F &middot; {wind_mph:.0f} mph wind &middot; {rain_pct}% rain"
        wx_drag = "Dry, calm air" if (wind_mph < 8.0 and rain_pct < 30) else f"{rain_pct}% rain chance"
        wx_pill = f"{t0}&deg;F &middot; {wind_mph:.0f} mph wind &middot; {wx_drag}"
        if rain_pct >= 50 and wind_mph >= 10:
            wx_twin_line = f"Wet turf and {wind_mph:.0f} mph wind trim deep passes and long kicks."
        elif wind_mph >= 12:
            wx_twin_line = f"{wind_mph:.0f} mph wind pushes long kicks and deep throws off line."
        elif rain_pct >= 40:
            wx_twin_line = f"{rain_pct}% rain risk raises wet-ball fumbles and trims deep shots."
        else:
            wx_twin_line = "Dry outdoor footing keeps passing and kicking steady."

    # Team Strength & Clock IQ Mirror Chart
    strength_rows = [
        ("Offense", int(pkt["away_off_grade"]), int(pkt["home_off_grade"])),
        ("Defense", int(pkt["away_def_grade"]), int(pkt["home_def_grade"])),
        ("Special Teams", int(st["away_grade"]), int(st["home_grade"])),
        ("2-Min Clock IQ", int(ac["iq"]), int(hc["iq"])),
    ]
    mirror_svg = _svg_strength_mirror(aw, hm, strength_rows, aw_col=aw_col, hm_col=hm_col)

    # Scrimmage Map + Cushion Ruler + Turnover Luck Dot Plot
    scrimmage_svg = _svg_run_scrimmage_map(aw, hm, aw_tr, hm_tr, aw_col=aw_col, hm_col=hm_col)
    cushion_svg = _svg_cushion_ruler(aw, hm, aw_pr, hm_pr, aw_col=aw_col, hm_col=hm_col)
    luck_svg = _svg_luck_gap_plot(aw, hm, lk, aw_col=aw_col, hm_col=hm_col)

    aw_rz_val = float(str(aw_rz["atk_val"]).rstrip("%") or 55)
    hm_rz_val = float(str(hm_rz["atk_val"]).rstrip("%") or 55)

    # Corrected Pass-Rush Attribution + WHOOP Blitz Grade Pills
    hm_rush_pct = float(aw_pr["press_pct"])
    hm_rush_rk = int(aw_pr["press_rank"])
    aw_rush_pct = float(hm_pr["press_pct"])
    aw_rush_rk = int(hm_pr["press_rank"])
    aw_bp_bg, aw_bp_fg, _ = _whoop_badge_colors(int(aw_pr["qb_blitz_grade"]), invert=False)
    hm_bp_bg, hm_bp_fg, _ = _whoop_badge_colors(int(hm_pr["qb_blitz_grade"]), invert=False)

    # Four Non-Spread Angles (game-specific 2x2 plain-English cards)
    q1_aw = float(q["away_scored"][0])
    q1_hm = float(q["home_scored"][0])
    fast_team = aw if q1_aw >= q1_hm + 0.5 else (hm if q1_hm >= q1_aw + 0.5 else "Neither team")
    pace_clause = (
        "wet turf slows late rhythm"
        if (not wx["is_dome"] and int(wx["precip_max_pct"]) >= 50)
        else ("fast turf favors clean early drives" if wx["is_dome"] else "scripted early drives bring cleaner footing")
    )
    p1q_text = (
        f"Teams combine for <b>{h1_pts:.1f} first-half pts</b> vs. {h2_pts:.1f} after halftime "
        f"(Q1: {html.escape(aw)} {q1_aw:.1f} vs. {html.escape(hm)} {q1_hm:.1f}). "
        f"{html.escape(fast_team)} starts faster in Q1, and {pace_clause}."
    )

    aw_best_tr = _best_trench_lane(aw_tr)
    hm_best_tr = _best_trench_lane(hm_tr)
    aw_gap_lbl = PLAIN_LANE_NAMES.get(str(aw_best_tr.get("label") or "Middle"), "Middle")
    hm_gap_lbl = PLAIN_LANE_NAMES.get(str(hm_best_tr.get("label") or "Middle"), "Middle")
    aw_gap_edge = int(aw_best_tr.get("def_rank") or 16) - int(aw_best_tr.get("off_rank") or 16)
    hm_gap_edge = int(hm_best_tr.get("def_rank") or 16) - int(hm_best_tr.get("off_rank") or 16)
    if aw_gap_edge >= hm_gap_edge:
        run_tm, run_lbl, run_ypc = aw, aw_gap_lbl, float(aw_best_tr.get("off_ypc") or 4.2)
    else:
        run_tm, run_lbl, run_ypc = hm, hm_gap_lbl, float(hm_best_tr.get("off_ypc") or 4.2)
    if int(hm_pr["qb_blitz_grade"]) <= int(aw_pr["qb_blitz_grade"]) and int(hm_pr["qb_blitz_grade"]) <= 55:
        qb_note = f"{_short_last_name(hm_pr['qb_name'])} ({hm_pr['qb_blitz_grade']}/100 vs blitz) also sees {aw}'s {ordinal(aw_rush_rk)} rush"
    elif int(aw_pr["qb_blitz_grade"]) <= 55:
        qb_note = f"{_short_last_name(aw_pr['qb_name'])} ({aw_pr['qb_blitz_grade']}/100 vs blitz) also sees {hm}'s {ordinal(hm_rush_rk)} rush"
    else:
        qb_note = f"{run_tm} carries behind {run_lbl} ({run_ypc:.1f} y/c) target a top rushing lane"
    prop_text = (
        f"Active lead targets: <b>{html.escape(aw_pr['wr_name'])}</b> ({aw_pr['wr_sep']:.1f}y clear of nearest defender) "
        f"and <b>{html.escape(hm_pr['wr_name'])}</b> ({hm_pr['wr_sep']:.1f}y clear). "
        f"{html.escape(qb_note)}."
    )

    aw_pct_v = float(ap["on_field_pct"])
    hm_pct_v = float(hp["on_field_pct"])
    if not wx["is_dome"] and int(wx["precip_max_pct"]) >= 50:
        alt_why = f"{int(wx['precip_max_pct'])}% rain and {float(wx['wind_avg_mph']):.0f} mph wind can flip field-goal range"
    elif min(aw_pct_v, hm_pct_v) <= 75:
        thin_tm = hm if hm_pct_v <= aw_pct_v else aw
        thin_pct = min(aw_pct_v, hm_pct_v)
        alt_why = f"{thin_tm} sits at {thin_pct:.0f}% active roster cap, raising late-game swing risk"
    else:
        alt_why = "scoring margin is tight and one flag or kick can swing a close spread"
    alt_text = (
        f"With <b>{cs}/100 swing risk</b>, {html.escape(alt_why)}. "
        f"Buying an easier alternate cushion protects a sharp read from one late kick."
    )

    aw_luck_gap = int(lk["away_int_worthy"]) - int(lk["away_ints"])
    hm_luck_gap = int(lk["home_int_worthy"]) - int(lk["home_ints"])
    if aw_luck_gap >= hm_luck_gap and aw_luck_gap >= 2:
        luck_bit = f"{aw} dodged {aw_luck_gap} close picks"
    elif hm_luck_gap >= 2:
        luck_bit = f"{hm} dodged {hm_luck_gap} close picks"
    else:
        luck_bit = f"two-minute clock IQ favors {hm if int(hc['iq']) >= int(ac['iq']) else aw} ({max(int(ac['iq']), int(hc['iq']))})"
    cash_text = (
        f"Combined scoring peaks in <b>{q_labels[hot_idx]} ({q_comb_peak:.1f} avg)</b>, and {html.escape(luck_bit)}. "
        f"Taking an early partial profit once green avoids trusting fourth-quarter bounces."
    )

    lead_para = _editorial_lead(pkt, h1_pts, h2_pts)
    logo_svg = _gse_crown_mark_svg()
    slate_tag = _slate_window_tag(pkt)
    campaign_slug = _utm_campaign_slug(pkt)
    qr_url = f"https://galaxysportsedge.com/packages?utm_source=guide-qr&utm_medium=qr&utm_campaign={campaign_slug}"
    qr_badge_html = (
        f'<div class="cta-qr-box">{render_qr_svg(qr_url, size_px=46)}'
        f'<span class="cta-qr-lbl">Scan Live<br/>Board</span></div>'
        if with_qr
        else ""
    )
    date_parts = str(pkt["date_line"]).split("|")
    clean_date = "  &middot;  ".join(p.strip() for p in date_parts[:3]) if len(date_parts) >= 3 else str(pkt["date_line"])

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Galaxy Sports Edge | {html.escape(aw)} at {html.escape(hm)} Matchup Guide</title>
<style>
  @page {{ size: 8.5in 11in; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: #EEF2F7;
    color: {INK};
    font-family: 'Segoe UI', 'Calibri', system-ui, -apple-system, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .sheet-page {{
    width: 816px;
    height: 1056px;
    overflow: hidden;
    background: #EEF2F7;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* Split Team-Color Editorial Header (Broadcast Scorebug) */
  .split-stripe {{
    height: 5px;
    width: 100%;
    background: linear-gradient(90deg, {aw_col} 0%, {aw_col} 50%, {hm_col} 50%, {hm_col} 100%);
  }}
  .crown {{
    background: #090C12;
    color: #F3F4F6;
    padding: 7px 20px 8px;
    border-bottom: 1px solid #1F2430;
  }}
  .crown-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 5px;
    border-bottom: 1px solid #1E2330;
  }}
  .crown-brand {{ display: flex; align-items: center; gap: 9px; }}
  .crown-name {{ font-size: 11.5px; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; color: #F9FAFB; }}
  .crown-sub {{ font-size: 11px; color: #9CA3AF; font-weight: 600; letter-spacing: 0.04em; }}
  .crown-date {{ font-size: 11px; color: #D1D5DB; font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }}
  .scorebug {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-top: 7px;
  }}
  .sb-side {{
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }}
  .sb-side.home {{ justify-content: flex-end; text-align: right; }}
  .team-badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 42px;
    height: 36px;
    padding: 0 7px;
    border-radius: 6px;
    border: 1px solid rgba(255,255,255,0.22);
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 16px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: 0.04em;
    flex-shrink: 0;
  }}
  .team-badge.has-logo {{
    width: 42px;
    min-width: 42px;
    height: 42px;
    padding: 3px;
    border-radius: 9px;
    background: radial-gradient(circle at 50% 45%, #FFFFFF 70%, #E2E8F0 100%);
    overflow: hidden;
  }}
  .badge-logo {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .sb-name {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 19px;
    font-weight: 800;
    line-height: 1.05;
    text-transform: uppercase;
    color: #FFFFFF;
    letter-spacing: 0.01em;
    white-space: nowrap;
  }}
  .sb-rec {{
    font-size: 11px;
    color: #9CA3AF;
    font-weight: 600;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }}
  .sb-mid {{
    display: flex;
    flex-direction: column;
    align-items: center;
    flex-shrink: 0;
  }}
  .sb-at {{
    background: #1C2230;
    color: #FF5A3C;
    border: 1px solid #2D3548;
    border-radius: 999px;
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.08em;
  }}
  .sb-venue {{
    font-size: 11px;
    color: #D1D5DB;
    font-weight: 600;
    margin-top: 3px;
    white-space: nowrap;
  }}

  /* Calm Separated Card Canvas */
  .sheet-body {{
    flex: 1;
    padding: 5px 20px 4px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 4px;
    min-height: 0;
  }}

  /* 5-Second Read Banner */
  .lead-banner {{
    background: #FFFDF9;
    border: 1px solid #D9E2EC;
    border-left: 4px solid {aw_col};
    border-radius: 7px;
    padding: 4px 10px;
  }}
  .lead-text {{
    font-size: 12.1px;
    line-height: 1.3;
    color: {INK};
    font-weight: 500;
  }}
  .lead-tag {{
    display: inline-block;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {aw_col};
    margin-right: 7px;
  }}

  /* Floating Card Primitives & Soft Zone Shading */
  .kpi-strip {{
    display: grid;
    grid-template-columns: 1.05fr 1.08fr 1.03fr;
    gap: 7px;
  }}
  .strip-col, .col-left, .col-right {{
    background: #FFFFFF;
    border: 1px solid #D8E0EB;
    border-radius: 7px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    padding: 0;
  }}
  .card-bar {{
    padding: 3px 9px;
    border-bottom: 1px solid #E6ECF4;
    background: #F6F8FB;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 5px;
  }}
  .card-bar.tint-amber {{ background: #FFF8EB; border-bottom-color: #F4E4C3; }}
  .card-bar.tint-slate {{ background: #F2F6FC; border-bottom-color: #DCE5F2; }}
  .card-bar.tint-sky {{ background: #EFF7FF; border-bottom-color: #D2E6FA; }}
  .card-bar.tint-green {{ background: #ECF8F1; border-bottom-color: #CDEBD8; }}
  .card-bar.tint-indigo {{ background: #EEF3FE; border-bottom-color: #D3E0FB; }}
  .card-pad {{
    padding: 3px 9px 4px;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  .v-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 5px;
  }}
  .v-ttl {{
    font-size: 11.4px;
    font-weight: 800;
    color: {INK};
    text-transform: uppercase;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }}
  .kpi-pair {{ display: flex; align-items: center; gap: 5px; flex-shrink: 0; }}
  .v-kpi {{
    font-size: 15.5px;
    font-weight: 800;
    color: {INK};
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .whoop-pill {{
    font-size: 11px;
    font-weight: 800;
    padding: 1px 6px;
    border-radius: 999px;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }}
  .v-key {{
    font-size: 11.1px;
    line-height: 1.28;
    color: {SLATE};
  }}
  .v-key b {{ color: {INK}; }}
  .crowd-wrap {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 2px 0;
  }}
  .crowd-lbl {{
    font-size: 12.6px;
    font-weight: 800;
    color: {INK};
    line-height: 1.16;
  }}
  .wx-pill {{
    background: #F4F8FD;
    border: 1px solid #D6E4F5;
    border-radius: 4px;
    padding: 3px 8px;
    font-size: 11.2px;
    font-weight: 700;
    color: {INK};
    margin-top: 2px;
  }}

  /* Band 2 & Band 3: Separate Floating 2-Column Chart & Field Cards */
  .charts-row, .field-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 7px;
  }}

  .legend-pills {{
    display: flex;
    gap: 10px;
    font-size: 11px;
    font-weight: 800;
  }}
  .lg-aw {{ color: {aw_col}; }}
  .lg-hm {{ color: {hm_col}; }}

  .rz-bar-row {{
    display: grid;
    grid-template-columns: 38px 1fr 142px;
    align-items: center;
    gap: 8px;
    margin-top: 2px;
    font-size: 11.2px;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .rz-track {{ height: 8.5px; background: #ECEFF4; border-radius: 999px; overflow: hidden; }}
  .rz-fill {{ height: 100%; border-radius: 999px; }}
  .qb-line {{
    font-size: 11.2px;
    line-height: 1.32;
    color: {SLATE};
    margin-bottom: 2px;
    font-variant-numeric: tabular-nums;
  }}
  .qb-line b {{ color: {INK}; }}
  .blitz-pill {{
    display: inline-block;
    font-size: 11px;
    font-weight: 800;
    padding: 0 5px;
    border-radius: 4px;
  }}

  /* Band 4: Soft Pastel-Tinted 2x2 Action Cards */
  .angles-box {{ padding-top: 0; }}
  .sec-bar {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 4px;
    padding: 0 2px;
  }}
  .sec-title {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 14.5px;
    font-weight: 800;
    color: {INK};
    text-transform: uppercase;
    letter-spacing: 0.02em;
  }}
  .sec-sub {{ font-size: 11.1px; color: {MUTED}; }}
  .angles-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px 8px;
  }}
  .ang-card {{
    background: #FFFFFF;
    border: 1px solid #D8E0EB;
    border-top: 3px solid {aw_col};
    border-radius: 7px;
    padding: 3px 9px 4px;
  }}
  .ang-q1 {{ background: #F2F7FF; border-color: #D0E1FC; border-top-color: #2563EB; }}
  .ang-prop {{ background: #FFF9EE; border-color: #F6E0B5; border-top-color: #D97706; }}
  .ang-alt {{ background: #F0FAF4; border-color: #C6EAD4; border-top-color: #16A34A; }}
  .ang-cash {{ background: #F6F3FF; border-color: #DDD2FE; border-top-color: #7C3AED; }}
  .ang-h {{ font-size: 12px; font-weight: 800; color: {INK}; margin-bottom: 2px; }}
  .ang-p {{ font-size: 11.2px; line-height: 1.28; color: {SLATE}; }}
  .ang-p b {{ color: {INK}; }}

  /* Bottom Conversion Footer */
  .cta-obsidian {{
    background: #090C12;
    border-top: 3px solid {hm_col};
    padding: 5px 20px 5px;
    color: #F3F4F6;
  }}
  .cta-row {{ display: flex; justify-content: space-between; align-items: center; gap: 14px; }}
  .cta-title {{ font-size: 12.2px; font-weight: 700; color: #FFFFFF; }}
  .cta-sub {{ font-size: 11px; color: #9CA3AF; margin-top: 1px; }}
  .cta-actions {{ display: flex; align-items: center; gap: 10px; }}
  .cta-qr-box {{
    display: flex;
    align-items: center;
    gap: 7px;
    background: #141923;
    border: 1px solid #2A3242;
    border-radius: 5px;
    padding: 3px 8px 3px 3px;
  }}
  .cta-qr-lbl {{
    font-size: 11px;
    font-weight: 700;
    color: #F3F4F6;
    line-height: 1.12;
    white-space: nowrap;
  }}
  .cta-btn {{
    background: #FF4D2E;
    color: #090C12;
    font-size: 11.2px;
    font-weight: 800;
    letter-spacing: 0.04em;
    padding: 8px 14px;
    border-radius: 5px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .cta-foot {{
    margin-top: 5px;
    padding-top: 4px;
    border-top: 1px solid #1E2330;
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: #9CA3AF;
  }}
</style>
</head>
<body>

<section class="sheet-page">
  <div class="split-stripe"></div>
  <div class="crown">
    <div class="crown-top">
      <div class="crown-brand">
        {logo_svg}
        <div>
          <div class="crown-name">Galaxy Sports Edge</div>
          <div class="crown-sub">{slate_tag}</div>
        </div>
      </div>
      <div class="crown-date">
        <div>{clean_date}</div>
        <div>{html.escape(pkt['h2h'])}</div>
      </div>
    </div>
    <div class="scorebug">
      <div class="sb-side">
        {_render_team_badge(aw, aw_col, css_class="team-badge", tag="span")}
        <div>
          <div class="sb-name">{html.escape(aw_name)}</div>
          <div class="sb-rec">{html.escape(_normalize_record(pkt['away_record']))} &middot; Off {pkt['away_off_grade']} / Def {pkt['away_def_grade']}</div>
        </div>
      </div>
      <div class="sb-mid">
        <span class="sb-at">AT</span>
        <span class="sb-venue">{stadium_clean} &middot; {wx_subtitle}</span>
      </div>
      <div class="sb-side home">
        <div>
          <div class="sb-name">{html.escape(hm_name)}</div>
          <div class="sb-rec">{html.escape(_normalize_record(pkt['home_record']))} &middot; Off {pkt['home_off_grade']} / Def {pkt['home_def_grade']}</div>
        </div>
        {_render_team_badge(hm, hm_col, css_class="team-badge", tag="span")}
      </div>
    </div>
  </div>

  <div class="sheet-body">
    <div class="lead-banner">
      <div class="lead-text"><span class="lead-tag">5-Second Read</span>{html.escape(lead_para)}</div>
    </div>

    <div class="kpi-strip">
      <div class="strip-col">
        <div class="card-bar tint-amber">
          <span class="v-ttl">Surprise Risk</span>
          <span class="kpi-pair"><span class="whoop-pill" style="background:{risk_bg};color:{risk_fg}">{risk_badge}</span><span class="v-kpi">{cs}/100</span></span>
        </div>
        <div class="card-pad">
          {gauge_svg}
          <div class="v-key"><b>0 = predictable</b> &middot; 100 = wild swing risk from weather, turnovers, or injuries.</div>
        </div>
      </div>

      <div class="strip-col">
        <div class="card-bar tint-slate">
          <span class="v-ttl">Healthy Roster Value</span>
          <span class="v-key">Cap on field</span>
        </div>
        <div class="card-pad">
          {donuts_svg}
          <div class="v-key"><b>{html.escape(aw)} Out:</b> {html.escape(aw_inj)}<br/><b>{html.escape(hm)} Out:</b> {html.escape(hm_inj)}</div>
        </div>
      </div>

      <div class="strip-col">
        <div class="card-bar tint-sky">
          <span class="v-ttl">Crowd &amp; Weather</span>
        </div>
        <div class="card-pad">
          <div class="crowd-wrap">
            {sound_svg}
            <div>
              <div class="crowd-lbl">{html.escape(crowd_label)}</div>
              <div class="v-key">{crowd_note}</div>
            </div>
          </div>
          <div class="wx-pill">{wx_pill}</div>
          <div class="v-key" style="margin-top:2px">{wx_twin_line}</div>
        </div>
      </div>
    </div>

    <div class="charts-row">
      <div class="col-left">
        <div class="card-bar">
          <span class="v-ttl">Team Ratings vs. NFL Average</span>
          <span class="legend-pills"><span class="lg-aw">&#9632; {html.escape(aw)}</span><span class="lg-hm">&#9632; {html.escape(hm)}</span></span>
        </div>
        <div class="card-pad">
          <div class="v-key" style="margin-bottom:2px"><b>50 = NFL avg</b> &middot; 75+ = playoff level &middot; 85+ = elite top-5 (Clock IQ = final 2 mins).</div>
          {mirror_svg}
        </div>
      </div>

      <div class="col-right">
        <div class="card-bar">
          <span class="v-ttl">Scoring Rhythm by Quarter</span>
          <span class="legend-pills"><span class="lg-aw">&#9632; {html.escape(aw)}</span><span class="lg-hm">&#9632; {html.escape(hm)}</span></span>
        </div>
        <div class="card-pad">
          {q_svg}
          <div class="v-key"><b>First half avg: {h1_pts:.1f} pts</b> &middot; Second half avg: {h2_pts:.1f} pts ({q_labels[hot_idx]} peaks at {q_comb_peak:.1f})</div>
        </div>
      </div>
    </div>

    <div class="field-row">
      <div class="col-left">
        <div class="card-bar tint-green">
          <span class="v-ttl">Run-Game Gaps &amp; Inside the 20</span>
        </div>
        <div class="card-pad">
          <div class="v-key" style="margin-bottom:1px">Arrows mark where each run game targets the softest run-defense lane.</div>
          {scrimmage_svg}
          <div class="v-key" style="margin-top:2px"><b>Inside-20 TD Rate</b> (TDs instead of field goals) &amp; 3rd Downs:</div>
          <div class="rz-bar-row">
            <b style="color:{aw_col}">{html.escape(aw)}</b>
            <div class="rz-track"><div class="rz-fill" style="width:{min(100.0, aw_rz_val):.1f}%;background:{aw_col}"></div></div>
            <span><b>{html.escape(str(aw_rz['atk_val']))}</b> ({ordinal(int(aw_rz['atk_rank']))}) &middot; {html.escape(str(aw_3d['atk_val']))} 3D</span>
          </div>
          <div class="rz-bar-row">
            <b style="color:{hm_col}">{html.escape(hm)}</b>
            <div class="rz-track"><div class="rz-fill" style="width:{min(100.0, hm_rz_val):.1f}%;background:{hm_col}"></div></div>
            <span><b>{html.escape(str(hm_rz['atk_val']))}</b> ({ordinal(int(hm_rz['atk_rank']))}) &middot; {html.escape(str(hm_3d['atk_val']))} 3D</span>
          </div>
        </div>
      </div>

      <div class="col-right">
        <div class="card-bar tint-indigo">
          <span class="v-ttl">Pass Rush, Receiver Cushion &amp; Luck</span>
        </div>
        <div class="card-pad">
          <div>
            <div class="qb-line"><b style="color:{aw_col}">{html.escape(aw_pr['qb_name'])} ({html.escape(aw)}):</b> <span class="blitz-pill" style="background:{aw_bp_bg};color:{aw_bp_fg}">{aw_pr['qb_blitz_grade']}/100 vs blitz</span> &middot; {aw_pr['off_sack_pct']}% sacks ({ordinal(aw_pr['off_sack_rank'])}) &middot; faces <b>{html.escape(hm)} {ordinal(hm_rush_rk)} rush ({hm_rush_pct:.1f}%)</b></div>
            <div class="qb-line"><b style="color:{hm_col}">{html.escape(hm_pr['qb_name'])} ({html.escape(hm)}):</b> <span class="blitz-pill" style="background:{hm_bp_bg};color:{hm_bp_fg}">{hm_pr['qb_blitz_grade']}/100 vs blitz</span> &middot; {hm_pr['off_sack_pct']}% sacks ({ordinal(hm_pr['off_sack_rank'])}) &middot; faces <b>{html.escape(aw)} {ordinal(aw_rush_rk)} rush ({aw_rush_pct:.1f}%)</b></div>
          </div>
          <div class="v-key" style="margin-top:1px"><b>Receiver Cushion</b> (yards from nearest defender on catches; ~2.8 is NFL avg):</div>
          {cushion_svg}
          <div class="v-key"><b>Turnover Luck Gap</b> (solid = Actual INTs &middot; ring = Almost-Picked passes; drops {lk['away_drop_pct']}% / {lk['home_drop_pct']}%):</div>
          {luck_svg}
        </div>
      </div>
    </div>

    <div class="angles-box">
      <div class="sec-bar">
        <div class="sec-title">Beyond the Point Spread: Four Clearer Angles</div>
        <div class="sec-sub">Better ways to bet quarters, player stats, alternate cushions, and early cashouts</div>
      </div>
      <div class="angles-grid">
        <div class="ang-card ang-q1">
          <div class="ang-h">1st Quarter &amp; 1st Half</div>
          <div class="ang-p">{p1q_text}</div>
        </div>
        <div class="ang-card ang-prop">
          <div class="ang-h">Player Stats (Props)</div>
          <div class="ang-p">{prop_text}</div>
        </div>
        <div class="ang-card ang-alt">
          <div class="ang-h">Safer Alternate Numbers</div>
          <div class="ang-p">{alt_text}</div>
        </div>
        <div class="ang-card ang-cash">
          <div class="ang-h">Taking Early Cashouts</div>
          <div class="ang-p">{cash_text}</div>
        </div>
      </div>
    </div>
  </div>

  <div class="cta-obsidian">
    <div class="cta-row">
      <div>
        <div class="cta-title">Member Access for {html.escape(aw)} at {html.escape(hm)}: Official Picks, 1Q/1H Positions &amp; Player Props</div>
        <div class="cta-sub">Public matchup preview only. Official verified sides, totals, player props, and correlated parlays remain member-gated.</div>
      </div>
      <div class="cta-actions">
        {qr_badge_html}
        <div class="cta-btn">galaxysportsedge.com/packages</div>
      </div>
    </div>
    <div class="cta-foot">
      <span>Galaxy Sports Edge &middot; 2026 NFL Tracking &amp; Live Stadium Weather (Through Week {pkt['max_week']})</span>
      <span>Page 1 of 1</span>
    </div>
  </div>
</section>

</body>
</html>"""
    return _assert_clean_text(doc, pkt["game_id"])


def render_option_b_glance_html(
    pkt: dict[str, Any],
    *,
    with_qr: bool = True,
    fresh_dossier: dict[str, Any] | None = None,
    layout_variant: str = "default",
) -> str:
    """Option B-Pro v2 -- Broadcast-Master 1-Page Glance Card (dense zero-waste layout, quotable angles, leak-clean)."""
    aw = str(pkt["away"])
    hm = str(pkt["home"])
    aw_name = str(pkt["away_name"])
    hm_name = str(pkt["home_name"])
    aw_col, hm_col = _resolve_team_colors(aw, hm)
    wx = pkt["weather"]
    he = pkt["hidden_edges"]
    q = pkt["quarters"]
    aw_pr = pkt["away_pass_rush"]
    hm_pr = pkt["home_pass_rush"]
    aw_tr = pkt["away_trench"]
    hm_tr = pkt["home_trench"]
    lk = pkt["luck"]
    ap = he["away_paid"]
    hp = he["home_paid"]
    ac = he["away_clock"]
    hc = he["home_clock"]

    def _hex_rgba(hx: str, alpha: float) -> str:
        s = hx.strip().lstrip("#")
        if len(s) != 6:
            return f"rgba(30,58,138,{alpha:.2f})"
        return f"rgba({int(s[0:2], 16)},{int(s[2:4], 16)},{int(s[4:6], 16)},{alpha:.2f})"

    # Ensure crisp contrast when two reddish/brown teams meet (e.g., CIN vs CLE)
    def _rgb_dist(h1: str, h2: str) -> float:
        a, b = h1.strip().lstrip("#"), h2.strip().lstrip("#")
        if len(a) != 6 or len(b) != 6:
            return 255.0
        return sum((int(a[i : i + 2], 16) - int(b[i : i + 2], 16)) ** 2 for i in (0, 2, 4)) ** 0.5

    if _rgb_dist(aw_col, hm_col) < 95.0:
        if aw == "CIN":
            aw_col = "#18181B"
        elif hm == "CIN":
            hm_col = "#18181B"
        else:
            hm_col = "#0F172A" if aw_col != "#0F172A" else "#1D4ED8"

    cs = int(pkt["chaos"]["score"])
    risk_badge = "HIGH RISK" if cs >= 65 else ("BALANCED" if cs >= 45 else "STEADY")
    vol_label = "High Swing" if cs >= 65 else ("Balanced" if cs >= 45 else "Steady Script")

    # Injuries & active rosters (preserve full Stage 0 IR/Out pool + merge any fresh_dossier summary items)
    def _merge_inj_list(pkt_list: list[dict[str, Any]], dos_list: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
        out_tups: list[tuple[str, str, str]] = []
        seen: set[str] = set()
        for x in pkt_list:
            nm = str(x.get("name") or "").strip()
            nk = nm.lower()
            if nm and nk not in seen:
                seen.add(nk)
                out_tups.append((nm, str(x.get("pos") or "UNK"), str(x.get("status") or "Q")))
        for x in dos_list:
            nm = str(x.get("name") or "").strip()
            nk = nm.lower()
            if nm and nk not in seen:
                seen.add(nk)
                out_tups.append((nm, str(x.get("pos") or "UNK"), str(x.get("status") or "Q")))
        return out_tups

    dos_espn = ((fresh_dossier or {}).get("wednesday_health") or {}).get("espn_summary_injuries") or {}
    raw_aw_inj = _merge_inj_list(list(pkt["injuries"].get("away") or []), list(dos_espn.get(aw) or []))
    raw_hm_inj = _merge_inj_list(list(pkt["injuries"].get("home") or []), list(dos_espn.get(hm) or []))

    def _fmt_inj_pill(name: str, pos: str, status: str) -> str:
        st_u = status.strip().upper()
        if "OUT" in st_u:
            tag, bg, fg = "OUT", "#FEE2E2", "#B91C1C"
        elif "DOUBT" in st_u or st_u == "D":
            tag, bg, fg = "DBT", "#FFEDD5", "#9A3412"
        elif "INJURED" in st_u or st_u == "IR" or "RES" in st_u:
            tag, bg, fg = "IR", "#E2E8F0", "#334155"
        else:
            tag, bg, fg = "Q", "#FEF3C7", "#92400E"
        return (
            f'<li><span class="st-pill" style="background:{bg};color:{fg};">{tag}</span>'
            f'<span class="inj-txt"><b>{html.escape(name)}</b> <span class="inj-pos">({html.escape(pos)})</span></span></li>'
        )

    aw_inj_html = "".join(_fmt_inj_pill(n, p, s) for n, p, s in raw_aw_inj[:4]) or '<li><span class="inj-txt">Clean active core</span></li>'
    hm_inj_html = "".join(_fmt_inj_pill(n, p, s) for n, p, s in raw_hm_inj[:4]) or '<li><span class="inj-txt">Clean active core</span></li>'

    ol_positions = {"G", "OG", "OT", "T", "C", "OL"}
    aw_out_raw = [(n, p, s) for n, p, s in raw_aw_inj if p.upper() in ol_positions and ("OUT" in s.upper() or "IR" in s.upper() or "RES" in s.upper())]
    hm_out_raw = [(n, p, s) for n, p, s in raw_hm_inj if p.upper() in ol_positions and ("OUT" in s.upper() or "IR" in s.upper() or "RES" in s.upper())]

    def _pick_seam_ol(ol_list: list[tuple[str, str, str]], lane: str) -> str:
        if not ol_list:
            return ""
        interior_pref = {"G", "OG", "C", "OL"} if ("Guard" in lane or "Middle" in lane) else {"OT", "T", "OL"}
        ranked = sorted(ol_list, key=lambda item: (0 if item[1].upper() in interior_pref else 1))
        n, p, _ = ranked[0]
        return f"{_short_last_name(n)} ({p})"

    # Pass rates & CORRECTED defensive pass rush attribution (away_pass_rush holds home def vs away!)
    aw_pass_pct = int(round(56.0 + (pkt["away_off_grade"] - 80) * 0.25))
    hm_pass_pct = int(round(56.0 + (pkt["home_off_grade"] - 80) * 0.25))
    if fresh_dossier:
        spine = fresh_dossier.get("jev_full_game_spine") or {}
        pr_map = spine.get("team_pass_rate") or {}
        if aw in pr_map:
            aw_pass_pct = int(round(float(pr_map[aw]) * 100.0))
        if hm in pr_map:
            hm_pass_pct = int(round(float(pr_map[hm]) * 100.0))

    hm_def_press = float(aw_pr["press_pct"])
    hm_def_rk = int(aw_pr["press_rank"])
    aw_def_press = float(hm_pr["press_pct"])
    aw_def_rk = int(hm_pr["press_rank"])
    aw_qb = str(aw_pr["qb_name"])
    hm_qb = str(hm_pr["qb_name"])
    aw_qb_last = _short_last_name(aw_qb)
    hm_qb_last = _short_last_name(hm_qb)
    aw_ttt = float(aw_pr["ttt"])
    hm_ttt = float(hm_pr["ttt"])
    aw_ttt_txt = f"{aw_ttt:.2f}s" if aw_ttt > 0.05 else "1st start"
    hm_ttt_txt = f"{hm_ttt:.2f}s" if hm_ttt > 0.05 else "1st start"
    aw_blitz_g = int(aw_pr["qb_blitz_grade"])
    hm_blitz_g = int(hm_pr["qb_blitz_grade"])
    aw_off_sack = float(aw_pr["off_sack_pct"])
    hm_off_sack = float(hm_pr["off_sack_pct"])

    # Money-down & unit efficiency from atk boards
    aw_rz = _board_metric(pkt["away_atk_board"], "Red-Zone")
    hm_rz = _board_metric(pkt["home_atk_board"], "Red-Zone")
    aw_3d = _board_metric(pkt["away_atk_board"], "3rd-Down")
    hm_3d = _board_metric(pkt["home_atk_board"], "3rd-Down")
    aw_sched = _board_metric(pkt["away_atk_board"], "On Schedule")
    hm_sched = _board_metric(pkt["home_atk_board"], "On Schedule")
    aw_ppd = _board_metric(pkt["away_atk_board"], "Points / Drive")
    hm_ppd = _board_metric(pkt["home_atk_board"], "Points / Drive")
    aw_ypa = _board_metric(pkt["away_atk_board"], "Throwing Yards")
    hm_ypa = _board_metric(pkt["home_atk_board"], "Throwing Yards")
    aw_rz_val = str(aw_rz.get("atk_val") or "-")
    hm_rz_val = str(hm_rz.get("atk_val") or "-")
    aw_3d_val = str(aw_3d.get("atk_val") or "-")
    hm_3d_val = str(hm_3d.get("atk_val") or "-")
    aw_sched_val = str(aw_sched.get("atk_val") or "-")
    hm_sched_val = str(hm_sched.get("atk_val") or "-")
    aw_ppd_val = str(aw_ppd.get("atk_val") or "-")
    hm_ppd_val = str(hm_ppd.get("atk_val") or "-")
    aw_ypa_val = str(aw_ypa.get("atk_val") or "-")
    hm_ypa_val = str(hm_ypa.get("atk_val") or "-")

    # Weather & center hero urgency chip
    is_dome = bool(wx.get("is_dome"))
    rain_pct = int(wx.get("precip_max_pct") or 0)
    wind_mph = float(wx.get("wind_avg_mph") or 0.0)
    temp_f = int(round(float(wx.get("temp_avg_f") or 70.0)))
    is_storm = (not is_dome) and (rain_pct >= 50 or wind_mph >= 12.0)
    stadium_clean = html.escape(str(he["crowd_stadium"]))
    if is_dome:
        wx_pill = "Indoor 70&deg;F &middot; Calm"
        hero_wx_badge = "INDOOR 70&deg;F &middot; ZERO WIND"
        hero_wx_cls = "wx-calm"
    elif is_storm:
        wx_pill = f"{temp_f}&deg;F &middot; {wind_mph:.0f} mph wind &middot; {rain_pct}% rain"
        hero_wx_badge = f"{rain_pct}% RAIN &middot; {wind_mph:.0f} MPH WIND"
        hero_wx_cls = "wx-storm"
    else:
        wx_pill = f"{temp_f}&deg;F &middot; {wind_mph:.0f} mph wind &middot; {rain_pct}% rain"
        hero_wx_badge = f"{temp_f}&deg;F &middot; {wind_mph:.0f} MPH WIND &middot; DRY"
        hero_wx_cls = "wx-calm"

    # Team cap rings (side-by-side aligned cards above absences)
    aw_cap_pct = float(ap["on_field_pct"])
    hm_cap_pct = float(hp["on_field_pct"])
    aw_ir_m = float(ap.get("ir_cap_m") or 0.0)
    hm_ir_m = float(hp.get("ir_cap_m") or 0.0)

    def _cap_ring_svg(pct: float, col: str) -> str:
        r = 18.0
        circ = 2.0 * math.pi * r
        dash = max(0.0, min(100.0, pct)) / 100.0 * circ
        return (
            f'<svg viewBox="0 0 46 46" width="46" height="46" style="flex-shrink:0;" role="img" aria-label="{pct:.0f}% Active Cap">'
            f'<circle cx="23" cy="23" r="{r}" fill="none" stroke="#E2E8F0" stroke-width="5"/>'
            f'<circle cx="23" cy="23" r="{r}" fill="none" stroke="{col}" stroke-width="5" stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round" transform="rotate(-90 23 23)"/>'
            f'<text x="23" y="26.5" font-size="11.5" font-weight="900" fill="{INK}" text-anchor="middle">{pct:.0f}%</text>'
            f"</svg>"
        )

    aw_ring_svg = _cap_ring_svg(aw_cap_pct, aw_col)
    hm_ring_svg = _cap_ring_svg(hm_cap_pct, hm_col)

    # Team-stacked 4-quarter scoring share SVG (% shares only -- zero total-points leak)
    aw_qs = [float(q["away_scored"][i]) for i in range(4)]
    hm_qs = [float(q["home_scored"][i]) for i in range(4)]
    q_totals = [aw_qs[i] + hm_qs[i] for i in range(4)]
    q_sum = max(sum(q_totals), 1.0)
    q_pcts = [int(round(v / q_sum * 100.0)) for v in q_totals]
    q_pcts[-1] += 100 - sum(q_pcts)
    h1_pts = q_totals[0] + q_totals[1]
    h2_pts = q_totals[2] + q_totals[3]
    h1_pct = int(round(h1_pts / max(h1_pts + h2_pts, 1.0) * 100.0))
    h2_pct = 100 - h1_pct
    q_labels = ["Q1", "Q2", "Q3", "Q4"]
    hot_idx = max(range(4), key=lambda i: q_totals[i])
    max_qp = max(q_pcts) if q_pcts else 30

    qbars = []
    for i, qp in enumerate(q_pcts):
        bx = 18 + i * 74
        total_h = max(8, int(round((qp / max(max_qp, 1)) * 42.0)))
        aw_share = aw_qs[i] / max(q_totals[i], 0.1)
        aw_h = max(3, min(total_h - 3, int(round(total_h * aw_share))))
        hm_h = total_h - aw_h
        y_top = 56 - total_h
        y_aw = y_top + hm_h
        is_peak = i == hot_idx
        lbl_col = "#B91C1C" if is_peak else "#334155"
        lbl_txt = f"{q_labels[i]} PEAK" if is_peak else q_labels[i]
        peak_box = (
            f'<rect x="{bx - 4}" y="{max(2, y_top - 14)}" width="52" height="{total_h + 16}" rx="5" fill="rgba(200,30,43,0.06)" stroke="#C81E2B" stroke-width="1.2"/>'
            if is_peak
            else ""
        )
        qbars.append(
            f"{peak_box}"
            f'<rect x="{bx}" y="{y_top}" width="44" height="{hm_h}" rx="3" fill="{hm_col}"/>'
            f'<rect x="{bx}" y="{y_aw}" width="44" height="{aw_h}" rx="3" fill="{aw_col}"/>'
            f'<line x1="{bx}" y1="{y_aw}" x2="{bx + 44}" y2="{y_aw}" stroke="#FFFFFF" stroke-width="1.2"/>'
            f'<text x="{bx + 22}" y="{max(10, y_top - 4)}" font-size="9.5" font-weight="900" fill="{lbl_col}" text-anchor="middle">{qp}%</text>'
            f'<text x="{bx + 22}" y="70" font-size="9" font-weight="900" fill="{lbl_col}" text-anchor="middle">{lbl_txt}</text>'
        )
    q_svg = (
        '<svg viewBox="0 0 314 75" width="100%" height="78" role="img" aria-label="Quarter Scoring Tempo Share">'
        '<line x1="10" y1="56" x2="304" y2="56" stroke="#CBD5E1" stroke-width="1.2"/>'
        f'{"".join(qbars)}</svg>'
    )

    # Trench seams + OL injury check + turf LOS SVG
    aw_best_tr = _best_trench_lane(aw_tr)
    hm_best_tr = _best_trench_lane(hm_tr)
    aw_raw_lane = str(aw_best_tr.get("label") or aw_best_tr.get("lane") or "Middle")
    hm_raw_lane = str(hm_best_tr.get("label") or hm_best_tr.get("lane") or "Middle")
    short_lanes = {"L Edge": "Out Left", "L Tackle": "L Tackle", "L Guard": "L Guard", "Middle": "Middle", "R Guard": "R Guard", "R Tackle": "R Tackle", "R Edge": "Out Right"}
    aw_gap_short = short_lanes.get(aw_raw_lane, "Middle")
    hm_gap_short = short_lanes.get(hm_raw_lane, "Middle")
    aw_gap_plain = PLAIN_LANE_NAMES.get(aw_raw_lane, "Middle")
    hm_gap_plain = PLAIN_LANE_NAMES.get(hm_raw_lane, "Middle")
    aw_ypc = float(aw_best_tr.get("off_ypc") or 4.2)
    hm_ypc = float(hm_best_tr.get("off_ypc") or 4.2)
    aw_def_lane_rk = int(aw_best_tr.get("def_rank") or 16)
    hm_def_lane_rk = int(hm_best_tr.get("def_rank") or 16)

    lane_map = {"L Edge": "LT", "L Tackle": "LT", "L Guard": "LG", "Middle": "C", "R Guard": "RG", "R Tackle": "RT", "R Edge": "RT"}
    aw_ol_node = lane_map.get(aw_raw_lane, "RG")
    hm_ol_node = lane_map.get(hm_raw_lane, "LG")
    ol_cells = []
    ol_arrows = []
    for idx, node in enumerate(["LT", "LG", "C", "RG", "RT"]):
        nx = 12 + idx * 44
        cx = nx + 19
        if node == aw_ol_node and node == hm_ol_node:
            fill, bdr, tc = "#C81E2B", "#090F22", "#FFFFFF"
        elif node == aw_ol_node:
            fill, bdr, tc = aw_col, aw_col, "#FFFFFF"
        elif node == hm_ol_node:
            fill, bdr, tc = hm_col, hm_col, "#FFFFFF"
        else:
            fill, bdr, tc = "#FFFFFF", "#CBD5E1", "#334155"
        ol_cells.append(
            f'<rect x="{nx}" y="17" width="38" height="24" rx="5" fill="{fill}" stroke="{bdr}" stroke-width="1.5"/>'
            f'<text x="{cx}" y="33" font-size="10.5" font-weight="900" fill="{tc}" text-anchor="middle">{node}</text>'
        )
        if node == aw_ol_node:
            ol_arrows.append(f'<text x="{cx}" y="12" font-size="9" font-weight="900" fill="{aw_col}" text-anchor="middle">{html.escape(aw)} {aw_ypc:.1f}</text>')
        if node == hm_ol_node:
            ol_arrows.append(f'<text x="{cx}" y="53" font-size="9" font-weight="900" fill="{hm_col}" text-anchor="middle">{html.escape(hm)} {hm_ypc:.1f}</text>')

    trench_svg = (
        '<svg viewBox="0 0 236 58" width="100%" height="66" role="img" aria-label="Offensive Line Best Run Seams">'
        '<rect x="4" y="14" width="228" height="30" rx="6" fill="#F1F5F9" stroke="#E2E8F0" stroke-width="1"/>'
        '<line x1="8" y1="29" x2="228" y2="29" stroke="#94A3B8" stroke-width="1" stroke-dasharray="3 3"/>'
        f'{"".join(ol_cells)}{"".join(ol_arrows)}</svg>'
    )

    # Dedicated native-width Receiver Separation SVG (generous vertical track clearance + zero clipping)
    aw_wr = str(aw_pr["wr_name"])
    hm_wr = str(hm_pr["wr_name"])
    aw_wr_short = _short_last_name(aw_wr)
    hm_wr_short = _short_last_name(hm_wr)
    aw_sep = float(aw_pr["wr_sep"])
    hm_sep = float(hm_pr["wr_sep"])
    aw_sep_d = aw_sep - 2.8
    hm_sep_d = hm_sep - 2.8

    def _sep_x(yds: float) -> float:
        return 18.0 + max(0.0, min(4.3, yds)) / 4.3 * 198.0

    sx_avg = _sep_x(2.8)
    sx_aw = _sep_x(aw_sep)
    sx_hm = _sep_x(hm_sep)
    aw_anchor = "end" if aw_sep >= 2.2 else "start"
    hm_anchor = "end" if hm_sep >= 2.2 else "start"
    aw_lx = sx_aw - 7 if aw_anchor == "end" else sx_aw + 7
    hm_lx = sx_hm - 7 if hm_anchor == "end" else sx_hm + 7
    ticks_svg = "".join(
        f'<line x1="{_sep_x(float(t)):.1f}" y1="70" x2="{_sep_x(float(t)):.1f}" y2="75" stroke="#94A3B8" stroke-width="1"/>'
        f'<text x="{_sep_x(float(t)):.1f}" y="84" font-size="9.5" font-weight="700" fill="#475569" text-anchor="middle">{t}y</text>'
        for t in range(5)
    )
    sep_native_svg = (
        '<svg viewBox="0 0 236 88" width="100%" height="88" role="img" aria-label="Receiver Separation at Throw">'
        f'<rect x="{sx_avg:.1f}" y="14" width="{224.0 - sx_avg:.1f}" height="58" rx="4" fill="rgba(22,163,74,0.08)"/>'
        f'<line x1="{sx_avg:.1f}" y1="14" x2="{sx_avg:.1f}" y2="72" stroke="#64748B" stroke-width="1.2" stroke-dasharray="3 3"/>'
        f'<text x="{sx_avg:.1f}" y="10" font-size="8.8" font-weight="800" fill="#475569" text-anchor="middle">2.8y NFL Avg</text>'
        f'<line x1="18" y1="33" x2="216" y2="33" stroke="#E2E8F0" stroke-width="2"/>'
        f'<line x1="18" y1="33" x2="{sx_aw:.1f}" y2="33" stroke="{aw_col}" stroke-width="3.5" stroke-linecap="round"/>'
        f'<circle cx="{sx_aw:.1f}" cy="33" r="4.5" fill="{aw_col}" stroke="#FFFFFF" stroke-width="1.5"/>'
        f'<text x="{aw_lx:.1f}" y="25" font-size="9.8" font-weight="900" fill="{aw_col}" text-anchor="{aw_anchor}" paint-order="stroke" stroke="#FFFFFF" stroke-width="4">{html.escape(aw_wr_short)} {aw_sep:.1f}y ({aw_sep_d:+.1f})</text>'
        f'<line x1="18" y1="59" x2="216" y2="59" stroke="#E2E8F0" stroke-width="2"/>'
        f'<line x1="18" y1="59" x2="{sx_hm:.1f}" y2="59" stroke="{hm_col}" stroke-width="3.5" stroke-linecap="round"/>'
        f'<circle cx="{sx_hm:.1f}" cy="59" r="4.5" fill="{hm_col}" stroke="#FFFFFF" stroke-width="1.5"/>'
        f'<text x="{hm_lx:.1f}" y="51" font-size="9.8" font-weight="900" fill="{hm_col}" text-anchor="{hm_anchor}" paint-order="stroke" stroke="#FFFFFF" stroke-width="4">{html.escape(hm_wr_short)} {hm_sep:.1f}y ({hm_sep_d:+.1f})</text>'
        f'<line x1="18" y1="72" x2="218" y2="72" stroke="#94A3B8" stroke-width="1"/>{ticks_svg}</svg>'
    )

    aw_drop = float(lk.get("away_drop_pct") or 3.5)
    hm_drop = float(lk.get("home_drop_pct") or 3.5)

    # Luck & Coach Clock IQ metrics
    aw_iw, aw_ints = int(lk["away_int_worthy"]), int(lk["away_ints"])
    hm_iw, hm_ints = int(lk["home_int_worthy"]), int(lk["home_ints"])
    aw_luck_gap = aw_iw - aw_ints
    hm_luck_gap = hm_iw - hm_ints
    aw_coach = _short_last_name(str(ac.get("coach") or aw))
    hm_coach = _short_last_name(str(hc.get("coach") or hm))
    aw_iq, aw_iq_rk = int(ac["iq"]), int(ac.get("rank") or 16)
    hm_iq, hm_iq_rk = int(hc["iq"]), int(hc.get("rank") or 16)

    aw_seam_ol = _pick_seam_ol(aw_out_raw, aw_raw_lane)
    hm_seam_ol = _pick_seam_ol(hm_out_raw, hm_raw_lane)

    # Dynamic best run edge (do NOT showcase weak 3.3 y/c lanes over 5.6 y/c mismatches!)
    aw_run_score = (int(aw_best_tr.get("def_rank") or 16) - int(aw_best_tr.get("off_rank") or 16)) + (6 if aw_ypc >= 4.8 else 0)
    hm_run_score = (int(hm_best_tr.get("def_rank") or 16) - int(hm_best_tr.get("off_rank") or 16)) + (6 if hm_ypc >= 4.8 else 0)
    if aw_run_score >= hm_run_score:
        top_run_tm, top_run_gap, top_run_ypc, top_run_def_rk, top_run_opp, top_run_ol = aw, aw_gap_plain, aw_ypc, aw_def_lane_rk, hm, aw_seam_ol
    else:
        top_run_tm, top_run_gap, top_run_ypc, top_run_def_rk, top_run_opp, top_run_ol = hm, hm_gap_plain, hm_ypc, hm_def_lane_rk, aw, hm_seam_ol

    ol_warn_txt = f" with OL {top_run_ol} out" if top_run_ol else ""
    aw_off_g = int(pkt["away_off_grade"])
    aw_def_g = int(pkt["away_def_grade"])
    hm_off_g = int(pkt["home_off_grade"])
    hm_def_g = int(pkt["home_def_grade"])
    turf_intro = "Fast indoor tracking" if is_dome else "Dry field footing"

    # Sharp 5-Second Read (100% weather/film/injury responsive, zero filler or double parens)
    if is_storm:
        lead_para = (
            f"{rain_pct}% rain and {wind_mph:.0f} mph wind test footing and deep timing in {aw} at {hm}. "
            f"Look to {top_run_tm} running {top_run_gap} ({top_run_ypc:.1f} y/c vs #{top_run_def_rk} {top_run_opp} front{ol_warn_txt}) "
            f"and {q_labels[hot_idx]} ({q_pcts[hot_idx]}% scoring share) as ball security and red-zone finishes decide this matchup."
        )
    elif max(aw_sep_d, hm_sep_d) >= 0.7:
        best_wr, best_wr_tm, best_sep, best_d = (
            (aw_wr, aw, aw_sep, aw_sep_d) if aw_sep_d >= hm_sep_d else (hm_wr, hm, hm_sep, hm_sep_d)
        )
        lead_para = (
            f"{turf_intro} favors clean timing as {best_wr} ({best_wr_tm}) creates {best_sep:.1f} yds clear "
            f"({best_d:+.1f}y vs NFL avg). {top_run_tm} owns a {top_run_ypc:.1f} y/c {top_run_gap} crease vs #{top_run_def_rk} {top_run_opp}{ol_warn_txt}, "
            f"setting up a {q_labels[hot_idx]} scoring spike."
        )
    else:
        lead_para = (
            f"{aw_name} ({aw_off_g} OFF / {aw_def_g} DEF) meets {hm_name} ({hm_off_g} OFF / {hm_def_g} DEF) with {top_run_tm} pushing "
            f"{top_run_gap} ({top_run_ypc:.1f} y/c vs #{top_run_def_rk}{ol_warn_txt}). Watch {aw_qb_last} ({aw_blitz_g}/100) and "
            f"{hm_qb_last} ({hm_blitz_g}/100 vs blitz) navigate third downs."
        )

    # Bottom 3 Quotable Game-Day Callout Tiles (0 pick/line leaks, pure ASCII, zero --)
    if max(aw_sep_d, hm_sep_d) >= 0.65 and not (top_run_ypc >= 5.2 and top_run_def_rk >= 26):
        bwr, btm, bsep, bd = (aw_wr, aw, aw_sep, aw_sep_d) if aw_sep_d >= hm_sep_d else (hm_wr, hm, hm_sep, hm_sep_d)
        tile1_h = f"{bwr} Gets {bsep:.1f}y Clear"
        tile1_p = f"{btm}'s top target runs {bd:+.1f}y above NFL avg; {top_run_tm} attacks #{top_run_def_rk} {top_run_gap} ({top_run_ypc:.1f} y/c{ol_warn_txt})."
    else:
        tile1_h = f"{top_run_tm} {top_run_gap} Seam ({top_run_ypc:.1f} y/c)"
        tile1_p = f"{top_run_tm} hits #{top_run_def_rk} {top_run_opp} run defense{ol_warn_txt}. Red-zone TDs: {aw} {aw_rz_val} vs {hm} {hm_rz_val}."

    # Tile 2: Pocket Duel (corrected rush rank!)
    aw_edge_score = hm_def_press - aw_blitz_g * 0.12
    hm_edge_score = aw_def_press - hm_blitz_g * 0.12
    if aw_edge_score >= hm_edge_score:
        tile2_h = f"{aw_qb_last} ({aw_ttt_txt}) vs {hm} Rush"
        tile2_p = f"{aw_qb} grades {aw_blitz_g}/100 vs blitz ({aw_off_sack:.1f}% sacks) facing {hm}'s #{hm_def_rk} rush ({hm_def_press:.1f}% pressure)."
    else:
        tile2_h = f"{hm_qb_last} ({hm_ttt_txt}) vs {aw} Rush"
        tile2_p = f"{hm_qb} grades {hm_blitz_g}/100 vs blitz ({hm_off_sack:.1f}% sacks) facing {aw}'s #{aw_def_rk} rush ({aw_def_press:.1f}% pressure)."

    # Tile 3: Hidden Swing (cascade: Storm Weather -> Luck Gap -> Thin Cap -> Coach IQ)
    if is_storm:
        tile3_h = f"{rain_pct}% Rain & {wind_mph:.0f} mph Wind Alert"
        thin_tm = aw if aw_cap_pct <= hm_cap_pct else hm
        thin_cap = min(aw_cap_pct, hm_cap_pct)
        tile3_p = f"Wet turf trims deep timing and long FGs; {thin_tm} fields only {thin_cap:.0f}% active cap into {q_labels[hot_idx]} peak."
    elif max(aw_luck_gap, hm_luck_gap) >= 4:
        lk_tm, lk_g, lk_i, lk_w = (aw, aw_luck_gap, aw_ints, aw_iw) if aw_luck_gap >= hm_luck_gap else (hm, hm_luck_gap, hm_ints, hm_iw)
        tile3_h = f"{lk_tm} Dodged {lk_g} Near-Picks"
        tile3_p = f"{lk_tm} threw {lk_i} INTs on {lk_w} risky passes; {hm_coach} leads {aw_coach} {hm_iq} vs {aw_iq} in 2-min IQ." if hm_iq >= aw_iq else f"{lk_tm} threw {lk_i} INTs on {lk_w} risky passes; {aw_coach} leads {hm_coach} {aw_iq} vs {hm_iq} in 2-min IQ."
    elif min(aw_cap_pct, hm_cap_pct) <= 78.0:
        thin_tm, thin_cap, thin_ir = (aw, aw_cap_pct, aw_ir_m) if aw_cap_pct <= hm_cap_pct else (hm, hm_cap_pct, hm_ir_m)
        tile3_h = f"{thin_tm} Roster Stretched ({thin_cap:.0f}%)"
        tile3_p = f"{thin_tm} sits on ${thin_ir:.1f}M IR cap; late depth gets tested after {q_labels[hot_idx]} ({q_pcts[hot_idx]}% share)."
    else:
        win_c, lose_c, win_q, lose_q, win_rk = (hm_coach, aw_coach, hm_iq, aw_iq, hm_iq_rk) if hm_iq >= aw_iq else (aw_coach, hm_coach, aw_iq, hm_iq, aw_iq_rk)
        tile3_h = f"2-Min Clock IQ: {win_c} {win_q} (#{win_rk})"
        tile3_p = f"{win_c} ({win_q}/100) edges {lose_c} ({lose_q}/100) late; drop rates sit at {aw} {aw_drop:.1f}% vs {hm} {hm_drop:.1f}%."

    campaign_slug = _utm_campaign_slug(pkt)
    qr_url = f"https://galaxysportsedge.com/packages?utm_source=guide-qr&utm_medium=qr&utm_campaign={campaign_slug}"
    qr_badge_html = (
        f'<div class="qr-box">{render_qr_svg(qr_url, size_px=76)}'
        f'<div class="qr-lbl">Scan Live<br/>Board</div></div>'
        if with_qr
        else ""
    )
    date_parts = str(pkt["date_line"]).split("|")
    clean_date = " &middot; ".join(p.strip() for p in date_parts[:3]) if len(date_parts) >= 3 else str(pkt["date_line"])
    slate_tag_clean = " &middot; ".join(
        html.escape(part.strip())
        for part in _slate_window_tag(pkt).replace("&middot;", "|").split("|")
        if part.strip()
    )
    logo_svg = _gse_crown_mark_svg()
    aw_rec = _normalize_record(str(pkt["away_record"]))
    hm_rec = _normalize_record(str(pkt["home_record"]))
    h2h_short = str(pkt["h2h"]).replace("Series since 2010: ", "")

    aw_luck_bg = "#FFF5F5" if aw_luck_gap >= 3 else "#F8FAFC"
    hm_luck_bg = "#FFF5F5" if hm_luck_gap >= 3 else "#F8FAFC"
    aw_ol_note = f" &middot; {html.escape(aw)} out: {html.escape(aw_seam_ol)}" if aw_seam_ol else ""
    hm_ol_note = f" &middot; {html.escape(hm)} out: {html.escape(hm_seam_ol)}" if hm_seam_ol else ""
    trench_foot = f"RZ TD%: <b>{html.escape(aw)} {html.escape(aw_rz_val)}</b> vs <b>{html.escape(hm)} {html.escape(hm_rz_val)}</b>{aw_ol_note}{hm_ol_note}"

    is_w14_dense = layout_variant == "week14-dense"
    dense_css = (
        """
  .w14-dense-strip {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 7px;
    margin: 0 14px;
  }
  .w14-kpi {
    background: #0F172A;
    color: #F8FAFC;
    border-radius: 7px;
    border-top: 2px solid #C81E2B;
    padding: 5px 7px;
    text-align: center;
  }
  .w14-kpi-lbl { font-size: 8px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: #94A3B8; }
  .w14-kpi-val { font-size: 10px; font-weight: 900; color: #FFFFFF; margin-top: 2px; white-space: nowrap; }
  .card-body { padding: 9px 12px; gap: 6px; }
  .g-body-wrap { padding: 8px 10px; gap: 5px; }
  .angle-tile { padding: 7px 10px; }
  .footer { padding: 9px 14px; }
"""
        if is_w14_dense
        else ""
    )
    dense_strip_html = (
        f"""  <div class="w14-dense-strip">
    <div class="w14-kpi"><div class="w14-kpi-lbl">Red Zone TD</div><div class="w14-kpi-val">{html.escape(aw)} {html.escape(aw_rz_val)} / {html.escape(hm)} {html.escape(hm_rz_val)}</div></div>
    <div class="w14-kpi"><div class="w14-kpi-lbl">3rd Down Conv</div><div class="w14-kpi-val">{html.escape(aw)} {html.escape(aw_3d_val)} / {html.escape(hm)} {html.escape(hm_3d_val)}</div></div>
    <div class="w14-kpi"><div class="w14-kpi-lbl">Pts / Drive</div><div class="w14-kpi-val">{html.escape(aw)} {html.escape(aw_ppd_val)} / {html.escape(hm)} {html.escape(hm_ppd_val)}</div></div>
    <div class="w14-kpi"><div class="w14-kpi-lbl">Pass Yds / Att</div><div class="w14-kpi-val">{html.escape(aw)} {html.escape(aw_ypa_val)} / {html.escape(hm)} {html.escape(hm_ypa_val)}</div></div>
    <div class="w14-kpi"><div class="w14-kpi-lbl">Pass Pressure</div><div class="w14-kpi-val">{aw_def_press:.1f}% vs {hm_def_press:.1f}%</div></div>
    <div class="w14-kpi"><div class="w14-kpi-lbl">Drop Rate</div><div class="w14-kpi-val">{aw_drop:.1f}% vs {hm_drop:.1f}%</div></div>
  </div>\n"""
        if is_w14_dense
        else ""
    )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Galaxy Sports Edge | {html.escape(aw)} at {html.escape(hm)} Broadcast Glance Card</title>
<style>
  @page {{ size: 8.5in 11in; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: #EEF2F7;
    color: {INK};
    font-family: 'Segoe UI', 'Calibri', system-ui, -apple-system, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .sheet-page {{
    width: 816px;
    height: 1056px;
    background: #EEF2F7;
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 0 0 11px 0;
    overflow: hidden;
  }}
  .hero-shell {{
    background: radial-gradient(circle at 12% 38%, {_hex_rgba(aw_col, 0.24)} 0%, transparent 40%),
                radial-gradient(circle at 88% 38%, {_hex_rgba(hm_col, 0.24)} 0%, transparent 40%),
                linear-gradient(135deg, #090F22 0%, #132247 100%);
    color: #F8FAFC;
    border-bottom: 3px solid #C81E2B;
    box-shadow: 0 4px 14px rgba(9, 15, 34, 0.18);
  }}
  .top-stripe {{
    height: 5px;
    background: linear-gradient(90deg, {aw_col} 0%, {aw_col} 49.5%, #F8FAFC 50%, {hm_col} 50.5%, {hm_col} 100%);
  }}
  .hdr-in {{ padding: 10px 16px 12px 16px; }}
  .hdr-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 9px;
    gap: 8px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 9.8px;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: #CBD5E1;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .hdr-pill {{
    background: rgba(255, 255, 255, 0.09);
    border: 1px solid rgba(148, 163, 184, 0.35);
    border-radius: 999px;
    padding: 3px 9px;
    font-size: 9.2px;
    font-weight: 700;
    color: #E2E8F0;
    white-space: nowrap;
  }}
  .match-row {{
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
  }}
  .team-box {{
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }}
  .team-box.home {{ justify-content: flex-end; text-align: right; }}
  .badge {{
    width: 44px;
    height: 44px;
    border-radius: 10px;
    border: 2px solid rgba(255,255,255,0.85);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #FFFFFF;
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-weight: 900;
    font-size: 17px;
    letter-spacing: 0.04em;
    flex-shrink: 0;
    box-shadow: 0 3px 10px rgba(0,0,0,0.3);
  }}
  .badge.has-logo {{
    width: 48px;
    height: 48px;
    border-radius: 11px;
    border: 2.5px solid rgba(255,255,255,0.92);
    background: radial-gradient(circle at 50% 45%, #FFFFFF 68%, #E2E8F0 100%);
    padding: 3px;
    overflow: hidden;
  }}
  .badge-logo {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .tname {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 21px;
    font-weight: 900;
    color: #FFFFFF;
    line-height: 1.04;
    text-transform: uppercase;
    letter-spacing: 0.01em;
    white-space: nowrap;
  }}
  .tsub {{
    font-size: 10px;
    font-weight: 700;
    color: #93C5FD;
    margin-top: 2px;
  }}
  .grade-row {{
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 3px;
    font-size: 9.5px;
    font-weight: 700;
    color: #CBD5E1;
  }}
  .gbar-wrap {{
    width: 38px;
    height: 5px;
    background: rgba(255,255,255,0.16);
    border-radius: 99px;
    overflow: hidden;
    display: inline-block;
  }}
  .gbar-fill {{ display: block; height: 100%; border-radius: 99px; }}
  .hero-mid {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    min-width: 158px;
  }}
  .mid-pills {{ display: flex; align-items: center; gap: 5px; }}
  .vs {{
    font-size: 10.5px;
    font-weight: 900;
    color: #FFFFFF;
    background: #C81E2B;
    border: 1px solid #EF4444;
    padding: 2.5px 8px;
    border-radius: 99px;
    letter-spacing: 0.08em;
  }}
  .wx-chip {{
    font-size: 9.2px;
    font-weight: 900;
    padding: 2.5px 8px;
    border-radius: 99px;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .wx-storm {{ background: #C81E2B; color: #FFFFFF; border: 1px solid #FCA5A5; }}
  .wx-calm {{ background: rgba(255,255,255,0.11); color: #E2E8F0; border: 1px solid rgba(148,163,184,0.35); }}
  .h2h-tag {{ font-size: 9.5px; font-weight: 700; color: #CBD5E1; }}
  .five-sec {{
    background: rgba(255, 255, 255, 0.07);
    border-left: 4px solid #C81E2B;
    border-radius: 7px;
    padding: 7px 11px;
    font-size: 11.4px;
    line-height: 1.38;
    color: #F1F5F9;
  }}
  .five-lbl {{
    font-size: 8.8px;
    font-weight: 900;
    letter-spacing: 0.14em;
    color: #F87171;
    text-transform: uppercase;
    margin-bottom: 2px;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 11px;
    margin: 0 14px;
  }}
  .card {{
    background: #FFFFFF;
    border-radius: 10px;
    border: 1px solid #CBD5E1;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
    display: flex;
    flex-direction: column;
  }}
  .ribbon {{
    padding: 8px 13px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: #FFFFFF;
  }}
  .rib-navy {{ background: linear-gradient(90deg, #0B132B 0%, #162A54 100%); border-bottom: 3px solid #C81E2B; }}
  .rib-film {{ background: linear-gradient(90deg, #0B132B 0%, #162A54 100%); border-left: 4px solid #C81E2B; border-bottom: 1px solid #1E325C; }}
  .rib-num {{
    background: #C81E2B;
    color: #FFFFFF;
    font-size: 9px;
    font-weight: 900;
    padding: 1.5px 6px;
    border-radius: 4px;
    letter-spacing: 0.06em;
  }}
  .rib-title {{
    font-size: 10.5px;
    font-weight: 900;
    letter-spacing: 0.09em;
    text-transform: uppercase;
  }}
  .rib-pill {{
    border-radius: 999px;
    padding: 2.5px 9px;
    font-size: 9.2px;
    font-weight: 800;
    white-space: nowrap;
  }}
  .card-body {{ padding: 11px 13px; display: flex; flex-direction: column; justify-content: space-between; gap: 8px; flex: 1; }}
  .eff-strip {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 7px;
    padding: 6px 9px;
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 6px;
    text-align: center;
  }}
  .eff-cell {{ font-size: 9px; color: #475569; font-weight: 700; line-height: 1.25; white-space: nowrap; }}
  .eff-cell b {{ color: #0F172A; font-size: 9.3px; display: block; margin-top: 1px; white-space: nowrap; }}
  .cap-pair {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }}
  .cap-card {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 7px 8px;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .cap-meta {{ min-width: 0; }}
  .cap-tm {{ font-size: 10.8px; font-weight: 900; line-height: 1.15; }}
  .cap-ir {{ font-size: 9.6px; font-weight: 700; color: #334155; margin-top: 1px; }}
  .cap-md {{ font-size: 9px; font-weight: 800; color: #64748B; margin-top: 1px; }}
  .inj-split {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    padding-top: 7px;
    border-top: 1px dashed #CBD5E1;
  }}
  .inj-col-h {{ font-size: 9.5px; font-weight: 900; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px; }}
  .inj-ul {{ list-style: none; font-size: 10.6px; line-height: 1.34; color: #1E293B; }}
  .inj-ul li {{
    display: flex;
    align-items: center;
    gap: 5px;
    margin-bottom: 4px;
  }}
  .st-pill {{
    font-size: 8.2px;
    font-weight: 900;
    padding: 1.5px 4.5px;
    border-radius: 4px;
    flex-shrink: 0;
    letter-spacing: 0.04em;
  }}
  .inj-pos {{ color: #64748B; font-size: 9.2px; font-weight: 600; }}
  .duel-box {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 7px 10px;
  }}
  .duel-top {{
    display: flex;
    justify-content: space-between;
    font-size: 10.2px;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 5px;
  }}
  .track-row {{
    display: grid;
    grid-template-columns: 32px 1fr 64px;
    align-items: center;
    gap: 6px;
    margin-top: 3px;
    font-size: 9.4px;
    font-weight: 700;
    color: #334155;
  }}
  .track-bg {{
    position: relative;
    height: 7px;
    background: #E2E8F0;
    border-radius: 99px;
    overflow: hidden;
  }}
  .track-fill {{ display: block; height: 100%; border-radius: 99px; }}
  .track-tick {{
    position: absolute;
    top: 0;
    bottom: 0;
    width: 1.5px;
    background: #64748B;
  }}
  .qb-strip {{
    margin-top: 5px;
    padding-top: 4px;
    border-top: 1px dashed #CBD5E1;
    font-size: 9.3px;
    font-weight: 700;
    color: #334155;
    display: flex;
    justify-content: space-between;
    gap: 6px;
  }}
  .q-box {{
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 6px 9px 3px 9px;
  }}
  .q-hdr {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 9.8px;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 2px;
  }}
  .split-tag {{
    background: #FEF2F2;
    color: #B91C1C;
    border: 1px solid #FECACA;
    padding: 1.5px 7px;
    border-radius: 99px;
    font-size: 9px;
    font-weight: 800;
  }}
  .grid-3 {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 11px;
    margin: 0 14px;
  }}
  .glance {{
    background: #FFFFFF;
    border-radius: 10px;
    border: 1px solid #CBD5E1;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
    display: flex;
    flex-direction: column;
  }}
  .g-body-wrap {{ padding: 10px 11px; display: flex; flex-direction: column; justify-content: space-between; gap: 7px; flex: 1; background: #FFFFFF; }}
  .g-big {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 13.5px;
    font-weight: 900;
    color: #0F172A;
    margin-bottom: 4px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .g-body {{ font-size: 10.3px; line-height: 1.42; color: #334155; padding-top: 5px; border-top: 1px dashed #E2E8F0; }}
  .luck-row {{ display: flex; gap: 7px; margin-bottom: 7px; }}
  .luck-pill {{
    flex: 1;
    border-radius: 7px;
    padding: 6px 6px;
    text-align: center;
    border: 1px solid #FECACA;
  }}
  .luck-num {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 20px;
    font-weight: 900;
    color: #B91C1C;
    line-height: 1.05;
  }}
  .luck-lbl {{ font-size: 8.5px; font-weight: 800; color: #7F1D1D; text-transform: uppercase; margin-top: 1px; }}
  .luck-sub {{ font-size: 8.8px; font-weight: 700; color: #475569; margin-top: 1px; }}
  .iq-row {{ margin-top: 6px; font-size: 9.8px; font-weight: 700; color: #334155; }}
  .iq-bar-bg {{ position: relative; height: 6px; background: #E2E8F0; border-radius: 99px; overflow: hidden; margin-top: 2px; }}
  .angles-band {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 11px;
    margin: 0 14px;
    flex: 1;
  }}
  .angle-tile {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-left: 4px solid #C81E2B;
    border-radius: 9px;
    padding: 9px 11px;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
    display: flex;
    flex-direction: column;
    justify-content: center;
  }}
  .ang-tag {{
    font-size: 8.8px;
    font-weight: 900;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #B91C1C;
    margin-bottom: 3px;
  }}
  .ang-ttl {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 13.5px;
    font-weight: 900;
    color: #0F172A;
    margin-bottom: 4px;
    line-height: 1.15;
  }}
  .ang-copy {{ font-size: 10.4px; line-height: 1.4; color: #334155; }}
  .footer {{
    background: linear-gradient(135deg, #090F22 0%, #132247 100%);
    color: #F8FAFC;
    margin: 0 14px;
    padding: 11px 16px;
    border-radius: 10px;
    border: 1px solid #1E325C;
    border-top: 3px solid #C81E2B;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }}
  .ft-title {{ font-size: 12.2px; font-weight: 900; color: #FFFFFF; white-space: nowrap; }}
  .ft-sub {{ font-size: 10px; color: #CBD5E1; margin-top: 3px; line-height: 1.38; }}
  .ft-right {{ display: flex; align-items: center; gap: 10px; flex-shrink: 0; }}
  .qr-box {{
    background: #141923;
    border: 1px solid #2A3242;
    border-radius: 7px;
    padding: 4px 9px 4px 4px;
    display: flex;
    align-items: center;
    gap: 7px;
  }}
  .qr-box svg {{ display: block; flex-shrink: 0; border-radius: 3px; }}
  .qr-lbl {{ font-size: 9px; font-weight: 800; color: #F8FAFC; text-transform: uppercase; line-height: 1.15; }}
  .ft-btn {{
    background: #FF4D2E;
    color: #090C12;
    font-weight: 900;
    font-size: 11.2px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding: 11px 14px;
    border-radius: 7px;
    white-space: nowrap;
  }}
{dense_css}</style>
</head>
<body>
<section class="sheet-page">
  <div class="hero-shell">
    <div class="top-stripe"></div>
    <div class="hdr-in">
      <div class="hdr-top">
        <div class="brand">{logo_svg}<span>Galaxy Sports Edge &middot; {slate_tag_clean}</span></div>
        <div class="hdr-pill">{clean_date} &middot; {stadium_clean} ({wx_pill})</div>
      </div>
      <div class="match-row">
        <div class="team-box">
          {_render_team_badge(aw, aw_col, css_class="badge", tag="div")}
          <div>
            <div class="tname">{html.escape(aw_name)}</div>
            <div class="tsub">{html.escape(aw_rec)} &middot; {html.escape(aw_qb)} ({aw_ttt_txt})</div>
            <div class="grade-row">
              <span>OFF {aw_off_g}</span><span class="gbar-wrap"><span class="gbar-fill" style="width:{aw_off_g}%;background:#EF4444;"></span></span>
              <span>DEF {aw_def_g}</span><span class="gbar-wrap"><span class="gbar-fill" style="width:{aw_def_g}%;background:#93C5FD;"></span></span>
            </div>
          </div>
        </div>
        <div class="hero-mid">
          <div class="mid-pills">
            <span class="vs">AT</span>
            <span class="wx-chip {hero_wx_cls}">{hero_wx_badge}</span>
          </div>
          <div class="h2h-tag">{html.escape(h2h_short)}</div>
        </div>
        <div class="team-box home">
          <div>
            <div class="tname">{html.escape(hm_name)}</div>
            <div class="tsub">{html.escape(hm_rec)} &middot; {html.escape(hm_qb)} ({hm_ttt_txt})</div>
            <div class="grade-row" style="justify-content:flex-end;">
              <span>OFF {hm_off_g}</span><span class="gbar-wrap"><span class="gbar-fill" style="width:{hm_off_g}%;background:#EF4444;"></span></span>
              <span>DEF {hm_def_g}</span><span class="gbar-wrap"><span class="gbar-fill" style="width:{hm_def_g}%;background:#93C5FD;"></span></span>
            </div>
          </div>
          {_render_team_badge(hm, hm_col, css_class="badge", tag="div")}
        </div>
      </div>
      <div class="five-sec">
        <div class="five-lbl">5-Second Read</div>
        <div>{html.escape(lead_para)}</div>
      </div>
    </div>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="ribbon rib-navy">
        <span class="rib-title">Health &amp; Active Cap</span>
        <span class="rib-pill" style="background:#C81E2B;color:#FFFFFF;border:1px solid rgba(255,255,255,0.28);">{html.escape(risk_badge)} &middot; {cs}/100 Swing Risk</span>
      </div>
      <div class="card-body">
        <div class="cap-pair">
          <div class="cap-card" style="border-top:3px solid {aw_col};">
            {aw_ring_svg}
            <div class="cap-meta">
              <div class="cap-tm" style="color:{aw_col};">{html.escape(aw)} Active Cap</div>
              <div class="cap-ir">${aw_ir_m:.1f}M on IR</div>
              <div class="cap-md">RZ {html.escape(aw_rz_val)} &middot; 3D {html.escape(aw_3d_val)}</div>
            </div>
          </div>
          <div class="cap-card" style="border-top:3px solid {hm_col};">
            {hm_ring_svg}
            <div class="cap-meta">
              <div class="cap-tm" style="color:{hm_col};">{html.escape(hm)} Active Cap</div>
              <div class="cap-ir">${hm_ir_m:.1f}M on IR</div>
              <div class="cap-md">RZ {html.escape(hm_rz_val)} &middot; 3D {html.escape(hm_3d_val)}</div>
            </div>
          </div>
        </div>
        <div class="eff-strip">
          <div class="eff-cell">ON SCHEDULE<b>{html.escape(aw)} {html.escape(aw_sched_val)} / {html.escape(hm)} {html.escape(hm_sched_val)}</b></div>
          <div class="eff-cell">YARDS / THROW<b>{html.escape(aw)} {html.escape(aw_ypa_val)} / {html.escape(hm)} {html.escape(hm_ypa_val)}</b></div>
          <div class="eff-cell">PTS / DRIVE<b>{html.escape(aw)} {html.escape(aw_ppd_val)} / {html.escape(hm)} {html.escape(hm_ppd_val)}</b></div>
        </div>
        <div class="inj-split">
          <div>
            <div class="inj-col-h" style="color:{aw_col};">{html.escape(aw)} Key Absences</div>
            <ul class="inj-ul">{aw_inj_html}</ul>
          </div>
          <div>
            <div class="inj-col-h" style="color:{hm_col};">{html.escape(hm)} Key Absences</div>
            <ul class="inj-ul">{hm_inj_html}</ul>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="ribbon rib-navy">
        <span class="rib-title">Game Flow, Pocket &amp; Tempo</span>
        <span class="rib-pill" style="background:rgba(255,255,255,0.14);color:#F8FAFC;border:1px solid rgba(255,255,255,0.3);">{html.escape(vol_label)}</span>
      </div>
      <div class="card-body">
        <div class="duel-box">
          <div class="duel-top">
            <span>Pass Call Tilt</span>
            <span style="color:#475569;font-size:9.3px;">Share of Plays (50% tick)</span>
          </div>
          <div class="track-row">
            <span style="color:{aw_col};font-weight:900;">{html.escape(aw)}</span>
            <div class="track-bg"><span class="track-fill" style="width:{aw_pass_pct}%;background:{aw_col};"></span><span class="track-tick" style="left:50%;"></span></div>
            <span style="text-align:right;color:{aw_col};font-weight:900;">{aw_pass_pct}% Pass</span>
          </div>
          <div class="track-row">
            <span style="color:{hm_col};font-weight:900;">{html.escape(hm)}</span>
            <div class="track-bg"><span class="track-fill" style="width:{hm_pass_pct}%;background:{hm_col};"></span><span class="track-tick" style="left:50%;"></span></div>
            <span style="text-align:right;color:{hm_col};font-weight:900;">{hm_pass_pct}% Pass</span>
          </div>
        </div>
        <div class="duel-box">
          <div class="duel-top">
            <span>Defensive Pass Rush &amp; QB Answer</span>
            <span style="color:#475569;font-size:9.3px;">Pressure Rate &amp; Rank</span>
          </div>
          <div class="track-row">
            <span style="color:{aw_col};font-weight:900;">{html.escape(aw)} D</span>
            <div class="track-bg"><span class="track-fill" style="width:{min(100, int(round(aw_def_press / 26.0 * 100)))}%;background:{aw_col};"></span><span class="track-tick" style="left:58%;"></span></div>
            <span style="text-align:right;color:{aw_col};font-weight:900;">{aw_def_press:.1f}% (#{aw_def_rk})</span>
          </div>
          <div class="track-row">
            <span style="color:{hm_col};font-weight:900;">{html.escape(hm)} D</span>
            <div class="track-bg"><span class="track-fill" style="width:{min(100, int(round(hm_def_press / 26.0 * 100)))}%;background:{hm_col};"></span><span class="track-tick" style="left:58%;"></span></div>
            <span style="text-align:right;color:{hm_col};font-weight:900;">{hm_def_press:.1f}% (#{hm_def_rk})</span>
          </div>
          <div class="qb-strip">
            <span><b>{html.escape(aw_qb_last)}:</b> {aw_blitz_g}/100 vs blitz ({aw_off_sack:.1f}% sack)</span>
            <span><b>{html.escape(hm_qb_last)}:</b> {hm_blitz_g}/100 ({hm_off_sack:.1f}% sack)</span>
          </div>
        </div>
        <div class="q-box">
          <div class="q-hdr">
            <span>Quarter Tempo Share ({q_labels[hot_idx]} Peak)</span>
            <span class="split-tag">{h1_pct}% H1 / {h2_pct}% H2 Split</span>
          </div>
          {q_svg}
        </div>
      </div>
    </div>
  </div>

  <div class="grid-3">
    <div class="glance">
      <div class="ribbon rib-film"><span class="rib-title">Trench &amp; Run Lanes</span><span class="rib-num">01</span></div>
      <div class="g-body-wrap">
        <div>
          <div class="g-big">{html.escape(aw)} {html.escape(aw_gap_short)} / {html.escape(hm)} {html.escape(hm_gap_short)}</div>
          {trench_svg}
        </div>
        <div class="g-body">
          <b style="color:{aw_col};">{html.escape(aw)} {html.escape(aw_gap_short)}:</b> {aw_ypc:.1f} y/c vs #{aw_def_lane_rk} &middot; <b style="color:{hm_col};">{html.escape(hm)} {html.escape(hm_gap_short)}:</b> {hm_ypc:.1f} y/c vs #{hm_def_lane_rk}.<br/>
          {trench_foot}
        </div>
      </div>
    </div>

    <div class="glance">
      <div class="ribbon rib-film"><span class="rib-title">Receiver Separation</span><span class="rib-num">02</span></div>
      <div class="g-body-wrap">
        <div>
          <div class="g-big">{html.escape(aw_wr_short)} vs {html.escape(hm_wr_short)} Cushion</div>
          {sep_native_svg}
        </div>
        <div class="g-body">
          Target separation vs 2.8y NFL average.<br/>
          <b>Drops:</b> {html.escape(aw)} {aw_drop:.1f}% vs {html.escape(hm)} {hm_drop:.1f}% &middot; <b>Release:</b> {aw_ttt_txt} vs {hm_ttt_txt}
        </div>
      </div>
    </div>

    <div class="glance">
      <div class="ribbon rib-film"><span class="rib-title">Turnover Luck &amp; Clock IQ</span><span class="rib-num">03</span></div>
      <div class="g-body-wrap">
        <div>
          <div class="luck-row">
            <div class="luck-pill" style="background:{aw_luck_bg};border-top:3px solid {aw_col};">
              <div class="luck-num">{aw_luck_gap:+d}</div>
              <div class="luck-lbl">{html.escape(aw)} Luck Gap</div>
              <div class="luck-sub">{aw_ints} INT / {aw_iw} risky</div>
            </div>
            <div class="luck-pill" style="background:{hm_luck_bg};border-top:3px solid {hm_col};">
              <div class="luck-num">{hm_luck_gap:+d}</div>
              <div class="luck-lbl">{html.escape(hm)} Luck Gap</div>
              <div class="luck-sub">{hm_ints} INT / {hm_iw} risky</div>
            </div>
          </div>
          <div class="iq-row">
            <div style="display:flex;justify-content:space-between;"><span><b>{html.escape(aw)} {html.escape(aw_coach)}</b> 2-Min IQ (#{aw_iq_rk})</span><span>{aw_iq}/100</span></div>
            <div class="iq-bar-bg"><span class="track-fill" style="width:{aw_iq}%;background:{aw_col};"></span><span class="track-tick" style="left:50%;"></span></div>
          </div>
          <div class="iq-row">
            <div style="display:flex;justify-content:space-between;"><span><b>{html.escape(hm)} {html.escape(hm_coach)}</b> 2-Min IQ (#{hm_iq_rk})</span><span>{hm_iq}/100</span></div>
            <div class="iq-bar-bg"><span class="track-fill" style="width:{hm_iq}%;background:{hm_col};"></span><span class="track-tick" style="left:50%;"></span></div>
          </div>
        </div>
        <div class="g-body">
          Near-picks dodged swing fast; late-clock edges decide close 4Q scripts.
        </div>
      </div>
    </div>
  </div>

{dense_strip_html}  <div class="angles-band">
    <div class="angle-tile">
      <div class="ang-tag">Game-Day Angle &middot; Film Mismatch</div>
      <div class="ang-ttl">{html.escape(tile1_h)}</div>
      <div class="ang-copy">{html.escape(tile1_p)}</div>
    </div>
    <div class="angle-tile">
      <div class="ang-tag">Game-Day Angle &middot; Pocket Duel</div>
      <div class="ang-ttl">{html.escape(tile2_h)}</div>
      <div class="ang-copy">{html.escape(tile2_p)}</div>
    </div>
    <div class="angle-tile">
      <div class="ang-tag">Game-Day Angle &middot; Hidden Swing</div>
      <div class="ang-ttl">{html.escape(tile3_h)}</div>
      <div class="ang-copy">{html.escape(tile3_p)}</div>
    </div>
  </div>

  <div class="footer">
    <div>
      <div class="ft-title">Member Portal: {html.escape(aw)} at {html.escape(hm)} &middot; Official Plays, 1Q/1H &amp; Props</div>
      <div class="ft-sub">Public matchup preview only &middot; Film edges mapped. Scan to unlock official plays, player props &amp; kickoff injury pivots.</div>
    </div>
    <div class="ft-right">
      {qr_badge_html}
      <div class="ft-btn">galaxysportsedge.com/packages</div>
    </div>
  </div>
</section>
</body>
</html>"""
    return _assert_clean_text(doc, pkt["game_id"])


def resolve_active_week(sched_2026: list[dict[str, Any]], today: date | None = None) -> int:
    """Resolve the active upcoming or unplayed NFL regular-season week (fallback: max week)."""
    ref = today or date.today()
    ref_iso = ref.isoformat()
    reg_games = [
        g for g in sched_2026
        if str(g.get("game_type") or "REG").upper() == "REG" and int(g.get("week") or 0) > 0
    ]
    if not reg_games:
        return 13
    upcoming = [
        int(g["week"])
        for g in reg_games
        if (str(g.get("gameday") or "") >= ref_iso) or (g.get("home_score") is None)
    ]
    if upcoming:
        return min(upcoming)
    return max(int(g["week"]) for g in reg_games)


def _sha256_file(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def render_social_x_card_html(pkt: dict[str, Any]) -> str:
    """Render a zero-clipping 1200x675 16:9 X/Twitter broadcast card from pkt (zero pick leaks)."""
    aw = pkt["away"]
    hm = pkt["home"]
    aw_name = pkt["away_name"]
    hm_name = pkt["home_name"]
    aw_col, hm_col = _resolve_team_colors(aw, hm)
    wx = pkt["weather"]
    he = pkt["hidden_edges"]
    q = pkt["quarters"]

    q_totals = [round(float(q["away_scored"][i]) + float(q["home_scored"][i]), 1) for i in range(4)]
    h1_pts = round(q_totals[0] + q_totals[1], 1)
    h2_pts = round(q_totals[2] + q_totals[3], 1)
    lead_para = _editorial_lead(pkt, h1_pts, h2_pts)

    cs = int(pkt["chaos"]["score"])
    risk_bg, risk_fg, risk_badge = _whoop_badge_colors(cs, invert=True)
    vol_label = "High Swing" if cs >= 65 else ("Balanced" if cs >= 45 else "Steady Script")
    gauge_svg = _svg_surprise_gauge(cs, vol_label, accent_col=risk_fg)

    ap = he["away_paid"]
    hp = he["home_paid"]
    donuts_svg = _svg_payroll_donuts(aw, float(ap["on_field_pct"]), hm, float(hp["on_field_pct"]), aw_col=aw_col, hm_col=hm_col)
    aw_inj = _clean_injury_names(pkt["injuries"]["away"])
    hm_inj = _clean_injury_names(pkt["injuries"]["home"])

    sound_svg, crowd_label = _svg_crowd_sound_bars(float(he["crowd_z"]), hm_col=hm_col)
    hrs = wx.get("hours") or []
    t0 = int(hrs[0]["temp_f"]) if hrs else int(round(wx["temp_avg_f"]))
    stadium_clean = html.escape(str(he["crowd_stadium"]))
    if wx["is_dome"]:
        roof_note = "Roof closed" if "RETRACTABLE" in str(wx.get("roof_label", "")).upper() else "Indoor stadium"
        wx_subtitle = f"{roof_note} &middot; Calm 70&deg;F"
        wx_pill = f"{roof_note} &middot; 70&deg;F &middot; Zero Wind"
    else:
        wind_mph = float(wx["wind_avg_mph"])
        rain_pct = int(wx["precip_max_pct"])
        wx_subtitle = f"Outdoors: {t0}&deg;F &middot; {wind_mph:.0f} mph wind &middot; {rain_pct}% rain"
        wx_pill = f"{t0}&deg;F &middot; {wind_mph:.0f} mph wind &middot; {rain_pct}% rain"

    aw_best = _best_trench_lane(pkt["away_trench"])
    hm_best = _best_trench_lane(pkt["home_trench"])
    aw_plain = PLAIN_LANE_NAMES.get(str(aw_best.get("label") or "Middle"), "Middle")
    hm_plain = PLAIN_LANE_NAMES.get(str(hm_best.get("label") or "Middle"), "Middle")

    logo_svg = _gse_crown_mark_svg()
    slate_tag = _slate_window_tag(pkt)
    date_parts = str(pkt["date_line"]).split("|")
    clean_date = "  &middot;  ".join(p.strip() for p in date_parts[:3]) if len(date_parts) >= 3 else str(pkt["date_line"])

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>GSE Week {pkt['week']} Card | {html.escape(aw)} at {html.escape(hm)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1200px;
    height: 675px;
    overflow: hidden;
    background: {PAPER};
    color: {INK};
    font-family: 'Segoe UI', 'Calibri', system-ui, sans-serif;
  }}
  .social-card {{
    width: 1200px;
    height: 675px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    background: {PAPER};
  }}
  .split-stripe {{
    height: 6px;
    width: 100%;
    background: linear-gradient(90deg, {aw_col} 0%, {aw_col} 50%, {hm_col} 50%, {hm_col} 100%);
  }}
  .crown {{
    background: #090C12;
    color: #F3F4F6;
    padding: 14px 34px 14px;
    border-bottom: 1px solid #1E2330;
  }}
  .crown-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 8px;
    border-bottom: 1px solid #1E2330;
  }}
  .crown-brand {{ display: flex; align-items: center; gap: 10px; }}
  .crown-name {{ font-size: 13px; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; }}
  .crown-sub {{ font-size: 12px; color: #9CA3AF; font-weight: 600; }}
  .crown-date {{ font-size: 12.5px; color: #D1D5DB; font-weight: 600; text-align: right; }}
  .scorebug {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 10px;
    gap: 14px;
  }}
  .sb-side {{ display: flex; align-items: center; gap: 12px; }}
  .sb-side.home {{ text-align: right; }}
  .team-badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 56px;
    height: 46px;
    padding: 0 10px;
    border-radius: 7px;
    border: 1px solid rgba(255,255,255,0.22);
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 22px;
    font-weight: 800;
    color: #FFFFFF;
  }}
  .team-badge.has-logo {{
    width: 56px;
    min-width: 56px;
    height: 56px;
    padding: 4px;
    border-radius: 12px;
    background: radial-gradient(circle at 50% 45%, #FFFFFF 70%, #E2E8F0 100%);
    overflow: hidden;
  }}
  .badge-logo {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .sb-name {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Segoe UI', sans-serif;
    font-size: 28px;
    font-weight: 800;
    text-transform: uppercase;
    line-height: 1.04;
    color: #FFFFFF;
  }}
  .sb-rec {{ font-size: 13px; color: #9CA3AF; font-weight: 600; margin-top: 2px; }}
  .sb-mid {{ text-align: center; }}
  .sb-at {{
    display: inline-block;
    background: #1C2230;
    color: #FF5A3C;
    border: 1px solid #2D3548;
    border-radius: 999px;
    padding: 3px 12px;
    font-size: 13px;
    font-weight: 800;
  }}
  .sb-venue {{ font-size: 13px; color: #D1D5DB; margin-top: 4px; font-weight: 600; }}
  .card-body {{
    flex: 1;
    padding: 16px 34px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .lead-banner {{
    background: {SURFACE};
    border: 1px solid {HAIR};
    border-left: 5px solid {aw_col};
    border-radius: 6px;
    padding: 10px 16px;
  }}
  .lead-text {{ font-size: 16.5px; line-height: 1.36; color: {INK}; font-weight: 500; }}
  .lead-tag {{
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {aw_col};
    margin-right: 10px;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: 1fr 1.15fr 1.05fr;
    border-top: 1px solid {HAIR};
    border-bottom: 1px solid {HAIR};
    padding: 12px 0;
  }}
  .strip-col {{
    padding: 0 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .strip-col:first-child {{ padding-left: 0; }}
  .strip-col:last-child {{ padding-right: 0; }}
  .strip-col + .strip-col {{ border-left: 1px solid {HAIR}; }}
  .v-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }}
  .v-ttl {{ font-size: 14px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em; color: {INK}; }}
  .v-kpi {{ font-size: 20px; font-weight: 800; color: {INK}; }}
  .whoop-pill {{ font-size: 12px; font-weight: 800; padding: 2px 8px; border-radius: 999px; }}
  .v-key {{ font-size: 13px; line-height: 1.34; color: {SLATE}; }}
  .crowd-wrap {{ display: flex; align-items: center; gap: 12px; margin: 6px 0; }}
  .crowd-lbl {{ font-size: 15px; font-weight: 800; color: {INK}; }}
  .wx-pill {{
    background: {SURFACE};
    border: 1px solid {HAIR};
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 13px;
    font-weight: 700;
    color: {INK};
  }}
  .trench-strip {{
    background: #EDF7F1;
    border: 1px solid #BFE1CE;
    border-radius: 6px;
    padding: 10px 16px;
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    color: {INK};
    font-weight: 600;
  }}
  .cta-obsidian {{
    background: #090C12;
    border-top: 3px solid {hm_col};
    padding: 13px 34px;
    color: #F3F4F6;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .cta-title {{ font-size: 15px; font-weight: 700; }}
  .cta-pill {{
    background: #FF4D2E;
    color: #090C12;
    font-size: 12.5px;
    font-weight: 800;
    padding: 8px 14px;
    border-radius: 5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
</style>
</head>
<body>
<section class="social-card">
  <div class="split-stripe"></div>
  <div class="crown">
    <div class="crown-top">
      <div class="crown-brand">
        {logo_svg}
        <div>
          <div class="crown-name">Galaxy Sports Edge</div>
          <div class="crown-sub">{slate_tag}</div>
        </div>
      </div>
      <div class="crown-date">{clean_date} &middot; {html.escape(pkt['h2h'])}</div>
    </div>
    <div class="scorebug">
      <div class="sb-side">
        {_render_team_badge(aw, aw_col, css_class="team-badge", tag="span")}
        <div>
          <div class="sb-name">{html.escape(aw_name)}</div>
          <div class="sb-rec">{html.escape(_normalize_record(pkt['away_record']))} &middot; Off {pkt['away_off_grade']} / Def {pkt['away_def_grade']}</div>
        </div>
      </div>
      <div class="sb-mid">
        <span class="sb-at">AT</span>
        <div class="sb-venue">{stadium_clean} &middot; {wx_subtitle}</div>
      </div>
      <div class="sb-side home">
        <div>
          <div class="sb-name">{html.escape(hm_name)}</div>
          <div class="sb-rec">{html.escape(_normalize_record(pkt['home_record']))} &middot; Off {pkt['home_off_grade']} / Def {pkt['home_def_grade']}</div>
        </div>
        {_render_team_badge(hm, hm_col, css_class="team-badge", tag="span")}
      </div>
    </div>
  </div>
  <div class="card-body">
    <div class="lead-banner">
      <div class="lead-text"><span class="lead-tag">60-Sec Setup</span>{html.escape(lead_para)}</div>
    </div>
    <div class="kpi-strip">
      <div class="strip-col">
        <div class="v-head"><span class="v-ttl">Surprise Risk</span><span><span class="whoop-pill" style="background:{risk_bg};color:{risk_fg};margin-right:6px">{risk_badge}</span><span class="v-kpi">{cs}/100</span></span></div>
        {gauge_svg}
        <div class="v-key"><b>0 = predictable</b> &middot; 100 = wild swing risk.</div>
      </div>
      <div class="strip-col">
        <div class="v-head"><span class="v-ttl">Healthy Roster Value</span><span class="v-key">Cap active</span></div>
        {donuts_svg}
        <div class="v-key"><b>{html.escape(aw)} Out:</b> {html.escape(aw_inj)} &middot; <b>{html.escape(hm)} Out:</b> {html.escape(hm_inj)}</div>
      </div>
      <div class="strip-col">
        <div class="v-head"><span class="v-ttl">Crowd &amp; Weather</span></div>
        <div class="crowd-wrap">{sound_svg}<div><div class="crowd-lbl">{html.escape(crowd_label)}</div><div class="v-key">{stadium_clean}</div></div></div>
        <div class="wx-pill">{wx_pill}</div>
      </div>
    </div>
    <div class="trench-strip">
      <span><b>Softest Run Lanes:</b> {html.escape(aw)} hits {html.escape(aw_plain)} ({aw_best['off_ypc']:.1f} y/c) &middot; {html.escape(hm)} hits {html.escape(hm_plain)} ({hm_best['off_ypc']:.1f} y/c)</span>
      <span><b>Ratings (50=Avg):</b> {html.escape(aw)} {pkt['away_off_grade']}/{pkt['away_def_grade']} &middot; {html.escape(hm)} {pkt['home_off_grade']}/{pkt['home_def_grade']}</span>
    </div>
  </div>
  <div class="cta-obsidian">
    <div class="cta-title">Public Game Preview Only &middot; Official Picks, 1Q/1H Plays &amp; Props Stay Member-Gated</div>
    <div class="cta-pill">Full 1-Page PDF + Access in Reply</div>
  </div>
</section>
</body>
</html>"""
    return _assert_clean_text(doc, f"{pkt['game_id']}:social_x")


def build_social_entry(
    pkt: dict[str, Any],
    *,
    week: int,
    pdf_path: Path | None,
    page1_path: Path | None,
    social_x_path: Path | None,
) -> dict[str, Any]:
    """Build paywall-safe social manifest payload (strictly zero root external URLs)."""
    aw = pkt["away"]
    hm = pkt["home"]
    aw_name = pkt["away_name"]
    hm_name = pkt["home_name"]
    cs = int(pkt["chaos"]["score"])
    wx = pkt["weather"]
    he = pkt["hidden_edges"]
    q = pkt["quarters"]
    lk = pkt["luck"]

    q_totals = [round(float(q["away_scored"][i]) + float(q["home_scored"][i]), 1) for i in range(4)]
    h1_pts = round(q_totals[0] + q_totals[1], 1)
    hot_idx = max(range(4), key=lambda i: q_totals[i])
    q_labels = ["Q1", "Q2", "Q3", "Q4"]

    aw_best = _best_trench_lane(pkt["away_trench"])
    aw_plain = PLAIN_LANE_NAMES.get(str(aw_best.get("label") or "Middle"), "Middle")
    aw_gap = int(lk["away_int_worthy"]) - int(lk["away_ints"])
    hm_gap = int(lk["home_int_worthy"]) - int(lk["home_ints"])
    luck_note = (
        f"{aw} dodged {aw_gap} close calls on picks"
        if aw_gap >= hm_gap and aw_gap >= 2
        else (f"{hm} dodged {hm_gap} close calls on picks" if hm_gap >= 2 else f"First half averages {h1_pts:.1f} combined pts")
    )
    wx_short = (
        "Indoors, calm 70 F"
        if wx["is_dome"]
        else f"{float(wx['wind_avg_mph']):.0f} mph wind, {int(wx['precip_max_pct'])}% rain risk"
    )
    wx_ig = (
        "indoors in calm 70 F weather"
        if wx["is_dome"]
        else f"{float(wx['wind_avg_mph']):.0f} mph wind and {int(wx['precip_max_pct'])}% rain risk"
    )

    x_root_lines = [
        clean_ascii(f"NFL Week {week}: {aw_name} at {hm_name}"),
        clean_ascii(
            f"Surprise Risk: {cs}/100 | {wx_short} | Healthy cap: {aw} {float(he['away_paid']['on_field_pct']):.0f}% vs {hm} {float(he['home_paid']['on_field_pct']):.0f}%."
        ),
        clean_ascii(f"Quiet mismatch: {aw} run game eyes {aw_plain} ({aw_best['off_ypc']:.1f} y/c) and {luck_note}."),
    ]
    x_root_caption = "\n".join(x_root_lines)
    if re.search(r"https?://|\.com\b|galaxysportsedge", x_root_caption, flags=re.IGNORECASE):
        raise ValueError(f"Root X caption cannot contain external links: {pkt['game_id']}")

    campaign_slug = _utm_campaign_slug({**pkt, "week": int(week)})
    x_reply_cta = clean_ascii(
        f"Full Week {week} visual matchup cards + member-verified 1Q/1H positions and player props: "
        f"https://www.galaxysportsedge.com/packages?utm_source=x&utm_medium=social&utm_campaign={campaign_slug}"
    )
    ig_lines = [
        clean_ascii(f"{aw_name} at {hm_name} (Week {week} Visual Matchup Guide)"),
        clean_ascii(
            f"Surprise Risk sits at {cs}/100 ({wx_ig}). "
            f"Scoring rhythm peaks in {q_labels[hot_idx]} ({q_totals[hot_idx]:.1f} combined pts), "
            f"and {aw}'s ground game targets {aw_plain} ({aw_best['off_ypc']:.1f} y/c). "
            f"Link in bio for full member card."
        ),
    ]
    ig_caption = "\n".join(ig_lines)
    reel_storyboard = [
        clean_ascii(f"0-3s Hook: {aw} at {hm} has a {cs}/100 Surprise Risk rating this week."),
        clean_ascii(
            f"3-12s Context: {wx_short} plus healthy active cap ({aw} {float(he['away_paid']['on_field_pct']):.0f}% vs {hm} {float(he['home_paid']['on_field_pct']):.0f}%)."
        ),
        clean_ascii(f"12-26s Film Angle: Softest run lane goes {aw_plain} at {aw_best['off_ypc']:.1f} yds/carry; {luck_note}."),
        clean_ascii("26-35s Member CTA: Tap galaxysportsedge packages link in bio for verified 1Q/1H plays and player props."),
    ]
    for cap_text in (x_root_caption, ig_caption, *reel_storyboard):
        if JARGON_FIREWALL_RE.search(cap_text) or CLINICAL_BAN_RE.search(cap_text):
            raise ValueError(f"Caption firewall hit in {pkt['game_id']}")

    date_parts = str(pkt["date_line"]).split("|")
    kickoff_label = clean_ascii(" | ".join(p.strip() for p in date_parts[:2]))
    return {
        "game_id": str(pkt["game_id"]),
        "week": int(week),
        "matchup": f"{aw} @ {hm}",
        "away": aw,
        "home": hm,
        "kickoff_label": kickoff_label,
        "chaos_score": cs,
        "pdf_file": pdf_path.name if pdf_path else None,
        "page1_png": page1_path.name if page1_path else None,
        "social_x_png": social_x_path.name if social_x_path else None,
        "pdf_sha256": _sha256_file(pdf_path),
        "page1_png_sha256": _sha256_file(page1_path),
        "social_x_png_sha256": _sha256_file(social_x_path),
        "x_root_caption": x_root_caption,
        "x_reply_cta": x_reply_cta,
        "ig_caption": ig_caption,
        "reel_storyboard": reel_storyboard,
        "publish_gate": {
            "mute_bot": True,
            "draft_only": True,
            "muse_x_publish_approved": False,
            "requires_owner_flip": True,
        },
    }


def _launch_chromium(playwright_obj: Any) -> Any:
    chrome_candidates = [
        None,
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    browser = None
    last_err = None
    for exe in chrome_candidates:
        try:
            if exe is None:
                browser = playwright_obj.chromium.launch(headless=True)
            elif Path(exe).is_file():
                browser = playwright_obj.chromium.launch(headless=True, executable_path=exe)
            if browser is not None:
                return browser
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Could not launch Chromium/Chrome/Edge: {last_err}")


def render_batch_items(items: Sequence[dict[str, Any]]) -> list[dict[str, int]]:
    """Render PDF + Retina Page 1 PNG + optional 1200x675 X PNG using a single browser session."""
    if not items:
        return []
    from playwright.sync_api import sync_playwright

    out_metrics: list[dict[str, int]] = []
    with sync_playwright() as p:
        browser = _launch_chromium(p)
        try:
            page = browser.new_page(viewport={"width": 816, "height": 1056}, device_scale_factor=2)
            social_page = None
            for it in items:
                html_path = Path(it["html_path"])
                pdf_path = Path(it["pdf_path"])
                page1_png = Path(it["page1_png"]) if it.get("page1_png") else None
                social_x_html = Path(it["social_x_html"]) if it.get("social_x_html") else None
                social_x_png = Path(it["social_x_png"]) if it.get("social_x_png") else None

                page.goto(html_path.resolve().as_uri(), wait_until="load")
                page.wait_for_timeout(120)

                metrics = page.evaluate(
                    "() => { const el = document.querySelector('.sheet-page'); "
                    "const body = document.querySelector('.sheet-body'); "
                    "return { scrollH: Math.ceil(el.scrollHeight), clientH: Math.ceil(el.clientHeight), "
                    "bodyScrollH: body ? Math.ceil(body.scrollHeight) : 0, bodyClientH: body ? Math.ceil(body.clientHeight) : 0 }; }"
                )
                if metrics["scrollH"] > metrics["clientH"] + 1 or metrics["bodyScrollH"] > metrics["bodyClientH"] + 1:
                    raise RuntimeError(f"Single-page overflow detected in {html_path.name}: {metrics}")

                pdf_path.parent.mkdir(parents=True, exist_ok=True)
                page.pdf(
                    path=str(pdf_path),
                    format="Letter",
                    print_background=True,
                    margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                )

                if page1_png is not None:
                    page1_png.parent.mkdir(parents=True, exist_ok=True)
                    page.locator(".sheet-page").nth(0).screenshot(path=str(page1_png))
                    stale_p2 = page1_png.with_name(page1_png.name.replace("_redline_page1.png", "_redline_page2.png"))
                    if stale_p2 != page1_png and stale_p2.exists():
                        stale_p2.unlink()

                if social_x_html is not None and social_x_png is not None:
                    if social_page is None:
                        social_page = browser.new_page(viewport={"width": 1200, "height": 675}, device_scale_factor=1)
                    social_page.goto(social_x_html.resolve().as_uri(), wait_until="load")
                    social_page.wait_for_timeout(60)
                    social_x_png.parent.mkdir(parents=True, exist_ok=True)
                    social_page.locator(".social-card").nth(0).screenshot(path=str(social_x_png))

                out_metrics.append(metrics)
        finally:
            browser.close()
    return out_metrics


def render_pdf_and_pngs(
    html_path: Path,
    pdf_path: Path,
    page1_png: Path | None = None,
    social_x_html: Path | None = None,
    social_x_png: Path | None = None,
) -> dict[str, int]:
    """Single-game wrapper preserving original signature via pooled renderer."""
    res = render_batch_items(
        [
            {
                "html_path": html_path,
                "pdf_path": pdf_path,
                "page1_png": page1_png,
                "social_x_html": social_x_html,
                "social_x_png": social_x_png,
            }
        ]
    )
    return res[0]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSE Luxury Visual 1-Page Matchup Guide PDF Generator")
    ap.add_argument("--week", type=str, default="13", help="NFL week integer or 'auto'")
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--png-games", default="")
    ap.add_argument("--pdf-games", default="ALL")
    ap.add_argument("--emit-social-manifest", action="store_true")
    ap.add_argument("--social-crops", action="store_true")
    ap.add_argument("--with-qr", action="store_true", help="Include scannable QR deep-dive badge (enabled by default)")
    ap.add_argument("--no-qr", action="store_true", help="Disable scannable QR deep-dive badge in bottom CTA bar")
    ap.add_argument("--layout", choices=("editorial", "option-b"), default="editorial")
    ap.add_argument("--layout-variant", choices=("default", "week14-dense"), default="default")
    ap.add_argument("--fresh-dossier", default="", help="Optional JSON dossier for live Wednesday health/tempo overrides")
    ap.add_argument("--out-dir", default="reports/redline-briefings/specimen")
    args = ap.parse_args(argv)

    fresh_dossier = None
    if args.fresh_dossier:
        fd_path = Path(args.fresh_dossier)
        if fd_path.is_file():
            fresh_dossier = json.loads(fd_path.read_text(encoding="utf-8"))

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = WT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    ctx = build_all_team_metrics()
    if str(args.week).strip().lower() == "auto":
        target_week = resolve_active_week(ctx["sched_2026"])
    else:
        target_week = int(args.week)

    week_games = [g for g in ctx["sched_2026"] if int(g.get("week") or 0) == target_week]
    week_games.sort(key=lambda g: (str(g.get("gameday")), str(g.get("gametime") or ""), str(g.get("game_id"))))

    selected_ids = set(args.game)
    target_games = [g for g in week_games if g["game_id"] in selected_ids] if selected_ids else week_games

    png_arg = args.png_games.strip()
    png_set = {g["game_id"] for g in target_games} if png_arg.upper() == "ALL" else {x.strip() for x in png_arg.split(",") if x.strip()}
    pdf_all = args.pdf_games.strip().upper() == "ALL"
    pdf_set = {g["game_id"] for g in target_games} if pdf_all else {x.strip() for x in args.pdf_games.split(",") if x.strip()}

    prepared: list[dict[str, Any]] = []
    batch_render_queue: list[dict[str, Any]] = []
    suffix = "option_b" if args.layout == "option-b" else "redline_briefing"
    for g in target_games:
        gid = str(g["game_id"])
        pkt = build_game_packet(g, ctx)
        if args.layout == "option-b":
            html_str = render_option_b_glance_html(
                pkt,
                with_qr=not bool(args.no_qr),
                fresh_dossier=fresh_dossier,
                layout_variant=str(args.layout_variant),
            )
        else:
            html_str = render_redline_html(pkt, with_qr=not bool(args.no_qr))
        html_path = out_dir / f"{gid}_{suffix}.html"
        html_path.write_text(html_str, encoding="utf-8")

        need_render = (gid in pdf_set) or (gid in png_set) or args.social_crops
        pdf_path = (out_dir / f"{gid}_{suffix}.pdf") if need_render else None
        p1_path = (out_dir / f"{gid}_{suffix}_page1.png") if gid in png_set else None
        sx_html_path = None
        sx_png_path = None
        if args.social_crops:
            sx_html_str = render_social_x_card_html(pkt)
            sx_html_path = out_dir / f"{gid}_social_x_16x9.html"
            sx_html_path.write_text(sx_html_str, encoding="utf-8")
            sx_png_path = out_dir / f"{gid}_social_x_16x9.png"

        if need_render:
            batch_render_queue.append(
                {
                    "gid": gid,
                    "html_path": html_path,
                    "pdf_path": pdf_path,
                    "page1_png": p1_path,
                    "social_x_html": sx_html_path,
                    "social_x_png": sx_png_path,
                }
            )
        prepared.append(
            {
                "gid": gid,
                "pkt": pkt,
                "pdf_path": pdf_path,
                "p1_path": p1_path,
                "sx_png_path": sx_png_path,
            }
        )

    metrics_list = render_batch_items(batch_render_queue)
    metrics_by_gid = {
        batch_render_queue[i]["gid"]: metrics_list[i]
        for i in range(len(batch_render_queue))
    }

    summary = []
    social_entries = []
    for item in prepared:
        gid = item["gid"]
        pkt = item["pkt"]
        pdf_path = item["pdf_path"]
        p1_path = item["p1_path"]
        sx_png_path = item["sx_png_path"]

        if args.emit_social_manifest:
            social_entries.append(
                build_social_entry(
                    pkt,
                    week=target_week,
                    pdf_path=pdf_path,
                    page1_path=p1_path,
                    social_x_path=sx_png_path,
                )
            )

        summary.append(
            {
                "game_id": gid,
                "matchup": f"{pkt['away']} @ {pkt['home']}",
                "chaos": pkt["chaos"],
                "pdf": pdf_path.name if pdf_path else None,
                "pngs": [p.name for p in (p1_path, sx_png_path) if p is not None],
                "layout": metrics_by_gid.get(gid),
            }
        )

    manifest_path: str | None = None
    if args.emit_social_manifest:
        m_path = out_dir / "social_manifest.json"
        manifest_payload = {
            "schema": "gse_visual_matchup_social_manifest_v1",
            "week": target_week,
            "count": len(social_entries),
            "publish_gate": {
                "mute_bot": True,
                "draft_only": True,
                "muse_x_publish_approved": False,
                "requires_owner_flip": True,
            },
            "games": social_entries,
        }
        m_path.write_text(json.dumps(manifest_payload, indent=2, ensure_ascii=True), encoding="ascii")
        manifest_path = str(m_path)

    print(json.dumps({"week": target_week, "generated": len(summary), "social_manifest": manifest_path, "games": summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
