"""Tests for SkeleTrack v2 TrackEval (HOTA/MOTA/IDF1) benchmark & architecture doctrine."""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "intelligence" / "vision"))
import trackeval_benchmark as tb  # noqa: E402


def test_skeletrack_architecture_and_trackeval_metrics(tmp_path: pathlib.Path) -> None:
    arch = tb.verify_skeletrack_architecture()
    assert arch["compliant"] is True
    assert arch["zero_botsort"] is True

    out = tmp_path / "trackeval.json"
    rep = tb.run_benchmark(out_json=out)
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["homography_roundtrip_err_m"] < 0.01
    assert len(data["plays"]) >= 2
    for fname, metrics in data["plays"].items():
        assert metrics["HOTA"] > 0.90, f"low HOTA on {fname}: {metrics}"
        assert metrics["MOTA"] > 0.90
        assert metrics["IDF1"] > 0.90
