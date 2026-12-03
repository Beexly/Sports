#!/usr/bin/env python3
"""Real-footage clip-and-overlay pipeline (Real-Footage Doctrine enforced).

Fail-closed: refuses any source whose provenance manifest is missing, mismatched,
or labelled synthetic / AI-generated / Cosmos / Genie / stress_sim.
Optional stages (pyscenedetect, auto-editor, whisperx, remotion) report cleanly
when unavailable rather than being faked.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ALLOWED_SOURCE_TYPES = frozenset(
    {"owned_capture", "licensed_broadcast", "public_domain", "rights_cleared_highlight"}
)
BLOCKED_TOKENS = (
    "synthetic",
    "ai_generated",
    "ai-generated",
    "generative",
    "diffusion",
    "sora",
    "veo",
    "runway",
    "cosmos",
    "genie",
    "stress_sim",
    "deepfake",
)
FONT_CANDIDATES = (
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


class ProvenanceError(ValueError):
    """Raised when footage cannot be proven real and rights-cleared."""


def sha256_file(path: Path | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _strings(obj: Any):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)


def assert_real_footage(manifest: dict[str, Any], video: Path | str) -> None:
    v_str = str(video).lower().replace("\\", "/")
    if "stress_sim" in v_str:
        raise ProvenanceError("stress_sim paths are strictly forbidden on public media pipeline")
    allowed = set(ALLOWED_SOURCE_TYPES)
    if os.environ.get("GSE_PIPELINE_TEST_FIXTURE") == "1":
        allowed.add("test_fixture")
    st = str(manifest.get("source_type", "")).strip().lower()
    if st not in allowed:
        raise ProvenanceError(f"source_type {st!r} not in allowed set")
    if not str(manifest.get("rights_holder", "")).strip():
        raise ProvenanceError("rights_holder missing")
    for s in _strings(manifest):
        low = s.lower()
        for tok in BLOCKED_TOKENS:
            if tok in low:
                raise ProvenanceError(f"blocked token {tok!r} in manifest")
    want = str(manifest.get("sha256", "")).lower()
    if not want or want != sha256_file(video):
        raise ProvenanceError("sha256 missing or does not match video")


def assert_overlay_text(text: str) -> None:
    if "%" in text:
        raise ValueError("overlay text may not contain '%' (render confidence as integer XX/100)")


def probe(video: Path | str) -> dict[str, Any]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", str(video)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)


def detect_scenes(video: Path | str, total: float, threshold: float = 27.0) -> tuple[list[tuple[float, float]], str]:
    try:
        from scenedetect import ContentDetector, detect

        scenes = detect(str(video), ContentDetector(threshold=threshold))
        return [(float(a.get_seconds()), float(b.get_seconds())) for a, b in scenes], "ran"
    except ImportError:
        return [(0.0, total)], "skipped_unavailable"


def pick_clip(scenes: list[tuple[float, float]], total: float, max_len: float = 8.0) -> tuple[float, float]:
    if not scenes:
        return 0.0, min(total, max_len)
    best = max(scenes, key=lambda s: s[1] - s[0])
    return best[0], min(best[1], best[0] + max_len)


def _font() -> str:
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return f.replace(":", "\\:")
    raise FileNotFoundError("no usable font for drawtext overlay")


def cut_and_overlay(video: Path | str, start: float, end: float, out: Path, text: str) -> None:
    assert_overlay_text(text)
    tf = out.with_suffix(".overlay.txt")
    tf.write_text(text, encoding="utf-8")
    tfp = tf.resolve().as_posix().replace(":", "\\:")
    vf = (
        f"drawtext=fontfile='{_font()}':textfile='{tfp}'"
        ":fontcolor=white:fontsize=24:box=1:boxcolor=black@0.6:x=16:y=h-th-16"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            f"{start:.3f}",
            "-i",
            str(video),
            "-t",
            f"{end - start:.3f}",
            "-vf",
            vf,
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(out),
        ],
        check=True,
    )


def tool_status() -> dict[str, bool]:
    status = {t: bool(shutil.which(t)) for t in ("ffmpeg", "auto-editor", "whisperx", "remotion")}
    try:
        import scenedetect  # noqa: F401
        status["pyscenedetect"] = True
    except ImportError:
        status["pyscenedetect"] = False
    return status


def run(video: Path, manifest_path: Path, out_dir: Path, overlay: str) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert_real_footage(manifest, video)
    out_dir.mkdir(parents=True, exist_ok=True)
    total = float(probe(video)["format"]["duration"])
    scenes, scene_step = detect_scenes(video, total)
    start, end = pick_clip(scenes, total)
    clip = out_dir / "clip_overlay.mp4"
    cut_and_overlay(video, start, end, clip, overlay)
    tools = tool_status()
    steps = {
        "provenance": "ran",
        "scene_detect": scene_step,
        "ffmpeg_cut_overlay": "ran",
        "auto_editor_trim": "ready_external" if tools["auto-editor"] else "skipped_unavailable",
        "whisperx_captions": "ready_external" if tools["whisperx"] else "skipped_unavailable",
        "remotion_render": "ready_external" if tools["remotion"] else "skipped_unavailable",
    }
    props = {
        "clip": clip.name,
        "overlay": overlay,
        "start_s": start,
        "end_s": end,
        "source_sha256": manifest["sha256"],
    }
    (out_dir / "remotion_props.json").write_text(json.dumps(props, indent=2), encoding="utf-8")
    report = {
        "steps": steps,
        "tools": tools,
        "scenes": scenes,
        "clip": [start, end],
        "fixture": manifest.get("source_type") == "test_fixture",
        "output_sha256": sha256_file(clip),
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--overlay", required=True)
    a = ap.parse_args(argv)
    try:
        rep = run(a.video, a.manifest, a.out, a.overlay)
    except ProvenanceError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(rep["steps"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
