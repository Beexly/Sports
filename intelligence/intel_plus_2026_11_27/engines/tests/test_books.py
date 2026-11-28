"""Tests for Phase 2 engines: WAF table shape, BetUS parser, Caesars offer typing, Underdog cookie parse."""
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import betus
import caesars_break
import underdog_pickem
import waf_bypass

RAW = '''<div class="row"><div class="visitor">New York Giants</div><div>|261|</div>
<span class="line">+4.5 -110</span><a id="x_lnkBetVisitorSpread" class="bet-link"></a>
<div class="home">Pittsburgh Steelers</div><div>|261|</div>
<span class="line">-4.5 -110</span><a id="y_lnkBetHomeSpread"></a>
<span>O </span>|41 |<span> -110</span><a id="z_lnkBetOver"></a>'''

TAB = {"competitions": [{"events": [{
    "name": "Denver Broncos at Pittsburgh Steelers",
    "startTime": "2026-11-27T20:00:00Z",
    "keyMarketGroups": [{"markets": [
        {"type": "two-way-handicap", "line": 4.5, "selections": [
            {"name": "|Denver Broncos|", "price": {"a": -114}}]},
        {"type": "total-points", "line": 37.0, "selections": [
            {"name": "|Over|", "price": {"a": -110}}]},
        {"type": "moneyline", "selections": [{"name": "|Home|", "price": {"a": 120}}]},
    ]}]}]}]}


def test_waf_table_has_all_books():
    assert set(waf_bypass.BOOKS) == {"fanduel", "draftkings", "caesars", "betus", "underdog", "kalshi", "covers"}
    for b in waf_bypass.BOOKS.values():
        assert b["wall"] and b["technique"] and b["curl"]


def test_waf_every_book_has_a_test_tuple():
    for b in waf_bypass.BOOKS.values():
        assert len(b["test"]) == 3


def test_betus_parse_extracts_sides():
    rows = betus.parse(RAW, "nfl")
    kinds = {r[1] for r in rows}
    assert "spread" in kinds and "total" in kinds
    assert any(r[4] == "-110" for r in rows)


def test_betus_events_have_no_pipe_noise():
    for ev, *_ in betus.parse(RAW, "nfl"):
        assert "|" not in ev


def test_caesars_offers_typed_by_market_type():
    ev = TAB["competitions"][0]["events"][0]
    got = list(caesars_break.offers(ev))
    assert {g[0] for g in got} == {"spread", "total", "ml"}
    assert got[0][1] == "Denver Broncos"          # pipes stripped
    assert got[0][3] == -114


def test_caesars_uses_market_line_not_name():
    ev = TAB["competitions"][0]["events"][0]
    spread = [g for g in caesars_break.offers(ev) if g[0] == "spread"][0]
    assert spread[2] == 4.5


def test_underdog_cookie_parser_handles_netscape_and_pair():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("# Netscape HTTP Cookie File\n.underdog\tTRUE\t/\tTRUE\t0\t__ssid\tabc\n")
        f.write("plain=1\n")
        p = pathlib.Path(f.name)
    hdr = underdog_pickem.cookie_header(p)
    assert "__ssid=abc" in hdr and "plain=1" in hdr


def test_underdog_empty_file_returns_empty():
    with tempfile.NamedTemporaryFile("w", delete=False) as f:
        f.write("")
        p = pathlib.Path(f.name)
    assert underdog_pickem.cookie_header(p) == ""


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
