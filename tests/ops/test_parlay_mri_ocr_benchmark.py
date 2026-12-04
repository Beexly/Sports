"""Tests for /parlay-mri OCR benchmark (Valen crop + Tinker gate + local OCR subprocess)."""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "ops"))
import parlay_mri_ocr_benchmark as bench  # noqa: E402


def test_parlay_mri_ocr_benchmark_saves_receipt(tmp_path: pathlib.Path, monkeypatch) -> None:
    monkeypatch.delenv("TINKER_API_KEY", raising=False)
    out = tmp_path / "parlay_bench.json"
    rep = bench.run_benchmark(out_json=out)
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["tinker_status"] == "skipped_no_tinker_key"
    assert data["valen_crop"]["mode"] in {"local_fallback", "remote"}
    assert data["image_bytes"] > 0
    assert data["cropped_image_bytes"] > 0
    assert data["cropped_image_bytes"] < data["image_bytes"]
    assert len(data["crop_box_px"]) == 4
    assert data["local_ocr"]["engine"] in {"paddleocr", "rapidocr"}
    assert data["token_recall"] >= 0.80
    assert data["leg_first_word_recall"] >= 0.75
    assert rep["expected_legs"] == list(bench.SAMPLE_LEGS)
