import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import gse_zero_cost_gates as g  # noqa: E402


# ---- paid_pick_leak_guard
@pytest.mark.parametrize("text,rule", [
    ("Official play: TB -3.5 for 2 units", "LEAK-01-official-ticket"),
    ("Best bet is Over 44.5 tonight", "LEAK-01-official-ticket"),
    ("Take CAR +3.5 here", "LEAK-01-official-ticket"),
    ("Size it at 1.5u on the dog", "LEAK-02-unit-sizing"),
    ("Confidence: 84%", "LEAK-03-confidence-percent"),
    ("84% confidence on the side", "LEAK-03-confidence-percent"),
    ("Kelly says half", "LEAK-04-staking-math"),
    ('<a href="https://sportsbook.draftkings.com/promo">bet now</a>', "LEAK-05-affiliate-link"),
    ("We went 62-23-1 last year", "LEAK-07-voided-ledger"),
])
def test_leak_rules_fire(text, rule):
    v = g.paid_pick_leak_guard(text)
    assert not v.ok and rule in {f["rule"] for f in v.findings}


@pytest.mark.parametrize("text", [
    "TB's offense lost its left tackle, so the pass pocket collapses on third down. Confidence 84/100.",
    "Wind 5.3 mph, outdoor. Model projects a one-score game.",
    "Record since the rebuild: 3-1 on graded plays.",           # does not match any voided ledger
    "Week 14 recap: the defense allowed 19 points in 2 quarters.",
])
def test_clean_copy_passes(text):
    assert g.paid_pick_leak_guard(text).ok


def test_leak_json_paid_keys_and_nested():
    v = g.paid_pick_leak_guard({"game": "CAR@TB", "analysis": {"official_plays": [{"side": "TB"}]}})
    assert not v.ok and any(f["rule"] == "LEAK-06-paid-key-in-public-payload" for f in v.findings)
    assert g.paid_pick_leak_guard({"game": "CAR@TB", "official_plays": []}).ok  # empty = nothing leaked


def test_voided_ledger_not_matched_inside_larger_numbers():
    assert g.paid_pick_leak_guard("scores 116-5 and 14-60").ok


# ---- real_footage_qa_gate
def _clip(tmp_path, data=b"\x00\x01notreallyavideo"):
    p = tmp_path / "c.mp4"; p.write_bytes(data); return p


def _man(p, **kw):
    m = {"source_kind": "own_capture", "source_ref": "game-2026-11-30-sideline-cam", "synthetic": False,
         "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    m.update(kw); return m


def test_footage_ok_with_valid_manifest(tmp_path):
    p = _clip(tmp_path); assert g.real_footage_qa_gate(p, _man(p)).ok


def test_footage_fail_closed_cases(tmp_path):
    p = _clip(tmp_path)
    assert g.real_footage_qa_gate(p, None).findings[0]["rule"] == "FOOT-01-no-manifest"
    for kw, rule in [({"source_kind": "ai_generated"}, "FOOT-02-source-kind-not-allowed"),
                     ({"source_ref": ""}, "FOOT-03-no-source-ref"), ({"sha256": "0" * 64}, "FOOT-04-sha256-mismatch"),
                     ({"synthetic": None}, "FOOT-05-synthetic-flag-not-explicit-false"),
                     ({"synthetic": True}, "FOOT-05-synthetic-flag-not-explicit-false"),
                     ({"tool": "Sora 2 export"}, "FOOT-06-generator-marker"), ({"tool": "Wava.ai"}, "FOOT-06-generator-marker")]:
        v = g.real_footage_qa_gate(p, _man(p, **kw))
        assert not v.ok and rule in {f["rule"] for f in v.findings}, kw
    assert not g.real_footage_qa_gate(tmp_path / "nope.mp4", {}).ok


def test_footage_generator_marker_in_real_container_metadata(tmp_path):
    ff = subprocess.run(["ffmpeg", "-version"], capture_output=True)
    if ff.returncode != 0:
        pytest.skip("ffmpeg unavailable")
    p = tmp_path / "t.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=64x64:d=1", "-metadata", "comment=made with Runway Gen-3",
                    "-pix_fmt", "yuv420p", str(p)], check=True)
    v = g.real_footage_qa_gate(p, _man(p))
    assert not v.ok and any(f["rule"] == "FOOT-06-generator-marker" and f["marker"] == "runway" for f in v.findings)
    q = tmp_path / "ok.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=1", "-pix_fmt", "yuv420p", str(q)], check=True)
    assert g.real_footage_qa_gate(q, _man(q)).ok


# ---- parlay_mri_slip_bbox_crop
def _slip(tmp_path, legs=4, W=540, row_h=110, gap=26):
    from PIL import Image, ImageDraw
    H = 80 + legs * (row_h + gap)
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 60], fill="black")
    y = 80
    for i in range(legs):
        d.rectangle([12, y, W - 12, y + row_h], outline="black", width=2)
        d.text((30, y + 20), f"LEG {i + 1}  TB -3.5  -110", fill="black"); d.text((30, y + 55), "Panthers @ Buccaneers", fill="black")
        y += row_h + gap
    p = tmp_path / "slip.png"; im.save(p); return p


@pytest.mark.parametrize("legs", [2, 4, 6])
def test_slip_crop_finds_each_leg(tmp_path, legs):
    p = _slip(tmp_path, legs)
    r = g.parlay_mri_slip_bbox_crop(p, tmp_path / "out")
    leg_boxes = r["boxes_xywh"]
    assert len(leg_boxes) == legs, r
    assert len(r["crops"]) == r["n_legs"] and all(Path(c).stat().st_size > 200 for c in r["crops"])
    ys = [b[1] for b in leg_boxes]; assert ys == sorted(ys)


def test_slip_crop_rejects_unreadable(tmp_path):
    bad = tmp_path / "x.png"; bad.write_bytes(b"not an image")
    with pytest.raises(ValueError):
        g.parlay_mri_slip_bbox_crop(bad)


def test_slip_crop_divider_only_layout(tmp_path):
    from PIL import Image, ImageDraw
    W, legs, row_h = 540, 5, 100
    im = Image.new("RGB", (W, 40 + legs * row_h), "white"); d = ImageDraw.Draw(im)
    d.line([0, 20, W, 20], fill="black", width=2)
    for i in range(legs):
        y = 20 + i * row_h
        d.text((20, y + 25), f"Leg {i + 1}: Over 44.5 Total Points", fill="black"); d.text((20, y + 55), "-115", fill="black")
        d.line([0, y + row_h, W, y + row_h], fill="black", width=2)
    p = tmp_path / "div.png"; im.save(p)
    assert g.parlay_mri_slip_bbox_crop(p)["n_legs"] == legs
