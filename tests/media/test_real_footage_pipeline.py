"""Tests for fail-closed Real-Footage Doctrine media pipeline (uses real ffmpeg)."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "media"))
import real_footage_pipeline as pipe  # noqa: E402


def _make_1s_mp4(dst: pathlib.Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("ffmpeg not installed")
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=1:size=320x240:rate=15",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(dst),
        ],
        check=True,
    )


def test_real_footage_pipeline_executes_ffmpeg_and_refuses_synthetic(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "fixture.mp4"
    _make_1s_mp4(src)
    digest = pipe.sha256_file(src)

    bad_manifest = tmp_path / "bad.json"
    bad_manifest.write_text(
        json.dumps({"source_type": "cosmos_synthetic", "rights_holder": "none", "sha256": digest}),
        encoding="utf-8",
    )
    assert pipe.main(["--video", str(src), "--manifest", str(bad_manifest), "--out", str(tmp_path / "bad_out"), "--overlay", "GSE Edge"]) == 2

    # Stress-sim paths must also be refused
    stress_dir = tmp_path / "vision" / "stress_sim"
    stress_dir.mkdir(parents=True)
    stress_vid = stress_dir / "sim.mp4"
    stress_vid.write_bytes(src.read_bytes())
    ok_manifest = tmp_path / "ok.json"
    ok_manifest.write_text(
        json.dumps({"source_type": "test_fixture", "rights_holder": "unit-test", "sha256": digest}),
        encoding="utf-8",
    )
    monkeypatch.setenv("GSE_PIPELINE_TEST_FIXTURE", "1")
    with pytest.raises(pipe.ProvenanceError):
        pipe.assert_real_footage(json.loads(ok_manifest.read_text(encoding="utf-8")), stress_vid)

    # Percent-sign overlay text fails closed
    with pytest.raises(ValueError):
        pipe.assert_overlay_text("Confidence 78%")

    out_dir = tmp_path / "out"
    rc = pipe.main(["--video", str(src), "--manifest", str(ok_manifest), "--out", str(out_dir), "--overlay", "GSE Score 72/100"])
    assert rc == 0
    assert (out_dir / "clip_overlay.mp4").exists()
    rep = json.loads((out_dir / "report.json").read_text(encoding="utf-8"))
    assert rep["steps"]["ffmpeg_cut_overlay"] == "ran"
