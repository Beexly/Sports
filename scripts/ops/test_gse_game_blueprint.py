"""Verification suite for GSE zero-jargon game intelligence blueprints."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from PIL import Image

OPS_DIR = Path(__file__).resolve().parent
REPO_ROOT = OPS_DIR.parent.parent
WEEK13_DIR = REPO_ROOT / "reports" / "game-blueprints" / "week13"

if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

from generate_gse_game_blueprint import CLINICAL_BAN_RE, clean_ascii  # noqa: E402

JARGON_PATTERNS = [
    re.compile(r"\bepa\b", re.IGNORECASE),
    re.compile(r"\bcpoe\b", re.IGNORECASE),
    re.compile(r"\bryoe\b", re.IGNORECASE),
    re.compile(r"\byacoe\b", re.IGNORECASE),
    re.compile(r"\bproe\b", re.IGNORECASE),
    re.compile(r"\bdvoa\b", re.IGNORECASE),
    re.compile(r"\bsinkhorn\b", re.IGNORECASE),
    re.compile(r"venn-?abers", re.IGNORECASE),
    re.compile(r"\bcholesky\b", re.IGNORECASE),
    re.compile(r"\bromano\b", re.IGNORECASE),
    re.compile(r"\bsmece\b", re.IGNORECASE),
    re.compile(r"\btau_hat\b", re.IGNORECASE),
    re.compile(r"\bjev\b", re.IGNORECASE),
    re.compile(r"10,000\s+worlds", re.IGNORECASE),
    re.compile(r"log-?odds", re.IGNORECASE),
    re.compile(r"\b(?:62-23-1|31-11|14-6|16-5|72\.9%)\b", re.IGNORECASE),
    re.compile(r"\bwin\s*rate\s*\d+(?:\.\d+)?%", re.IGNORECASE),
]

FLAGSHIP_PNGS = [
    "2026_13_KC_LA_blueprint.png",
    "2026_13_HOU_PIT_blueprint.png",
    "2026_13_BUF_NE_blueprint.png",
]


def _visible_html_text(raw_html: str) -> str:
    no_style = re.sub(r"<style[^>]*>.*?</style>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", " ", no_style)
    return re.sub(r"\s+", " ", no_tags).strip()


def _iter_json_strings(obj: object):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for val in obj.values():
            yield from _iter_json_strings(val)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_json_strings(item)


def test_clean_ascii_replaces_dashes() -> None:
    sample = "A\u2014B\u2013C"
    cleaned = clean_ascii(sample)
    assert "\u2014" not in cleaned
    assert "\u2013" not in cleaned
    assert all(ord(ch) < 128 for ch in cleaned)


def test_week13_file_counts_and_ascii_and_firewall() -> None:
    html_files = sorted(WEEK13_DIR.glob("2026_13_*_blueprint.html"))
    json_files = sorted(WEEK13_DIR.glob("2026_13_*_blueprint.json"))
    assert len(html_files) == 14, f"Expected 14 HTML blueprints, found {len(html_files)}"
    assert len(json_files) == 14, f"Expected 14 JSON blueprints, found {len(json_files)}"

    for html_path in html_files:
        raw_html = html_path.read_text(encoding="utf-8")
        assert "\u2014" not in raw_html and "\u2013" not in raw_html
        assert all(ord(ch) < 128 for ch in raw_html), f"Non-ASCII char in {html_path.name}"
        assert "galaxysportsedge.com/packages" in raw_html
        visible = _visible_html_text(raw_html)
        assert not CLINICAL_BAN_RE.search(visible), f"Clinical term in {html_path.name}"
        for pat in JARGON_PATTERNS:
            match = pat.search(visible)
            assert match is None, f"Jargon {match.group(0)!r} found in {html_path.name}"

    for json_path in json_files:
        raw_json = json_path.read_text(encoding="utf-8")
        assert "\u2014" not in raw_json and "\u2013" not in raw_json
        assert all(ord(ch) < 128 for ch in raw_json), f"Non-ASCII char in {json_path.name}"
        payload = json.loads(raw_json)
        for text in _iter_json_strings(payload):
            assert not CLINICAL_BAN_RE.search(text), f"Clinical term in {json_path.name}: {text}"
            for pat in JARGON_PATTERNS:
                match = pat.search(text)
                assert match is None, f"Jargon {match.group(0)!r} in {json_path.name}: {text}"


def test_week13_ranks_and_grades_bounds() -> None:
    json_files = sorted(WEEK13_DIR.glob("2026_13_*_blueprint.json"))
    assert len(json_files) == 14

    for json_path in json_files:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        chaos = data["chaos"]
        assert isinstance(chaos["score"], int) and 0 <= chaos["score"] <= 100

        for grade_key in ("away_off_grade", "away_def_grade", "home_off_grade", "home_def_grade"):
            val = data[grade_key]
            assert isinstance(val, int) and 0 <= val <= 100, f"{json_path.name} {grade_key}={val}"

        for clock_key in ("away_clock", "home_clock"):
            clk = data["hidden_edges"][clock_key]
            assert isinstance(clk["iq"], int) and 0 <= clk["iq"] <= 100
            assert isinstance(clk["rank"], int) and 1 <= clk["rank"] <= 32

        st = data["special_teams"]
        for g_key in ("away_grade", "home_grade"):
            assert isinstance(st[g_key], int) and 0 <= st[g_key] <= 100
        for r_key in ("away_rank", "home_rank"):
            assert isinstance(st[r_key], int) and 1 <= st[r_key] <= 32

        for board_key in ("away_atk_board", "home_atk_board"):
            board = data[board_key]
            assert len(board) == 8
            for row in board:
                for rank_key in ("atk_rank", "def_rank"):
                    rval = row[rank_key]
                    assert isinstance(rval, int) and 1 <= rval <= 32, (
                        f"{json_path.name} {board_key}.{row['label']}.{rank_key}={rval}"
                    )


def test_week13_weather_and_retractable_and_night_hours() -> None:
    kc_la = json.loads((WEEK13_DIR / "2026_13_KC_LA_blueprint.json").read_text(encoding="utf-8"))
    assert kc_la["weather"]["is_dome"] is True

    det_atl = json.loads((WEEK13_DIR / "2026_13_DET_ATL_blueprint.json").read_text(encoding="utf-8"))
    assert det_atl["weather"]["is_dome"] is True
    assert det_atl["archetype"] != "WEATHER GRIND"

    hou_pit = json.loads((WEEK13_DIR / "2026_13_HOU_PIT_blueprint.json").read_text(encoding="utf-8"))
    hours = [h["label"] for h in hou_pit["weather"]["hours"]]
    assert len(hours) == 5
    assert len(set(hours)) == 5, f"Duplicate night window hour labels: {hours}"
    assert "12AM" in hours


def test_flagship_png_retina_width() -> None:
    for png_name in FLAGSHIP_PNGS:
        png_path = WEEK13_DIR / png_name
        assert png_path.exists(), f"Missing PNG {png_path}"
        with Image.open(png_path) as img:
            assert img.width == 2200, f"{png_name} width={img.width}, expected 2200"
            assert img.height > 1000


def test_blueprint_generator_has_no_hardcoded_windows_paths() -> None:
    src = (OPS_DIR / "generate_gse_game_blueprint.py").read_text(encoding="utf-8")
    assert r"C:\Users\Garrett" not in src
    assert "antigravity-full-rollout-2026-12-01" not in src


def test_blueprint_fallback_stadiums_covers_all_teams(monkeypatch) -> None:
    import generate_gse_game_blueprint as gen

    fallback = gen._build_fallback_stadiums()
    assert len(fallback) >= 32
    assert fallback["DET"].is_dome is True
    assert fallback["BUF"].is_dome is False
    assert fallback["LA"].stadium == "SoFi Stadium"

    monkeypatch.setattr(gen, "NFL_STADIUMS", fallback)
    dome_weather = gen.fetch_hourly_weather("MIN", "2026-12-06", "16:25", "dome")
    assert dome_weather["is_dome"] is True
    assert dome_weather["status"] == "DOME_ZERO_WEATHER"
    no_coords = gen.fetch_hourly_weather("UNKNOWN", "2026-12-06", "13:00", "outdoors")
    assert no_coords["status"] == "NO_COORDS"
