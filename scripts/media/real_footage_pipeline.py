#!/usr/bin/env python3
'''Real-footage clip-and-overlay pipeline (Tier-1 Phase 3).

Fail-closed: refuses any source whose provenance manifest is missing, mismatched, or
labelled synthetic / AI-generated (Real-Footage Doctrine). Steps that need an optional
tool (auto-editor, whisperx, remotion) are reported as skipped/not_run, never faked.

Usage: python scripts/media/real_footage_pipeline.py --video in.mp4 --manifest in.json --out out_dir --overlay text
'''
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ALLOWED_SOURCE_TYPES = {'owned_capture', 'licensed_broadcast', 'public_domain', 'rights_cleared_highlight'}
BLOCKED_TOKENS = ('synthetic', 'ai_generated', 'ai-generated', 'generative', 'diffusion',
                  'sora', 'veo', 'runway', 'wava', 'deepfake')
FONT_CANDIDATES = ('C:/Windows/Fonts/arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')


class ProvenanceError(ValueError):
    '''Raised when footage cannot be proven real and rights-cleared.'''


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)


def assert_real_footage(manifest, video):
    allowed = set(ALLOWED_SOURCE_TYPES)
    if os.environ.get('GSE_PIPELINE_TEST_FIXTURE') == '1':
        allowed.add('test_fixture')  # unit-test fixtures only; never publishable
    st = str(manifest.get('source_type', '')).strip().lower()
    if st not in allowed:
        raise ProvenanceError('source_type %r not in allowed set' % st)
    if not str(manifest.get('rights_holder', '')).strip():
        raise ProvenanceError('rights_holder missing')
    for s in _strings(manifest):
        low = s.lower()
        for tok in BLOCKED_TOKENS:
            if tok in low:
                raise ProvenanceError('blocked token %r in manifest' % tok)
    want = str(manifest.get('sha256', '')).lower()
    if not want or want != sha256_file(video):
        raise ProvenanceError('sha256 missing or does not match video')


def assert_overlay_text(text):
    if '%' in text:
        raise ValueError('overlay text may not contain a percent sign (confidence is integer XX/100)')


def probe(video):
    out = subprocess.run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', str(video)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def detect_scenes(video, threshold=27.0):
    from scenedetect import ContentDetector, detect
    scenes = detect(str(video), ContentDetector(threshold=threshold))
    return [(a.seconds, b.seconds) for a, b in scenes]


def pick_clip(scenes, total, max_len=8.0):
    if not scenes:
        return 0.0, min(total, max_len)
    best = max(scenes, key=lambda s: s[1] - s[0])
    return best[0], min(best[1], best[0] + max_len)


def _font():
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return f.replace(':', chr(92) + ':')
    raise FileNotFoundError('no usable font for drawtext overlay')


def cut_and_overlay(video, start, end, out, text):
    assert_overlay_text(text)
    tf = out.with_suffix('.overlay.txt')
    tf.write_text(text, encoding='utf-8')
    tfp = tf.resolve().as_posix().replace(':', chr(92) + ':')
    q = chr(39)
    vf = ('drawtext=fontfile=' + q + _font() + q + ':textfile=' + q + tfp + q +
          ':fontcolor=white:fontsize=24:box=1:boxcolor=black@0.6:x=16:y=h-th-16')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '%.3f' % start, '-i', str(video),
                    '-t', '%.3f' % (end - start), '-vf', vf, '-an', '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p', str(out)], check=True)


def tool_status():
    return {t: bool(shutil.which(t)) for t in ('ffmpeg', 'auto-editor', 'whisperx', 'remotion')}


def run(video, manifest_path, out_dir, overlay):
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    assert_real_footage(manifest, video)  # fail closed before any processing
    out_dir.mkdir(parents=True, exist_ok=True)
    total = float(probe(video)['format']['duration'])
    scenes = detect_scenes(video)
    start, end = pick_clip(scenes, total)
    clip = out_dir / 'clip_overlay.mp4'
    cut_and_overlay(video, start, end, clip, overlay)
    tools = tool_status()
    steps = {
        'provenance': 'ran',
        'scene_detect': 'ran',
        'ffmpeg_cut_overlay': 'ran',
        'auto_editor_trim': 'not_run' if tools['auto-editor'] else 'skipped_unavailable',
        'whisperx_captions': 'not_run' if tools['whisperx'] else 'skipped_unavailable',
        'remotion_render': 'not_run' if tools['remotion'] else 'skipped_unavailable',
    }
    props = {'clip': clip.name, 'overlay': overlay, 'start_s': start, 'end_s': end,
             'source_sha256': manifest['sha256']}
    (out_dir / 'remotion_props.json').write_text(json.dumps(props, indent=2), encoding='utf-8')
    report = {'steps': steps, 'tools': tools, 'scenes': scenes, 'clip': [start, end],
              'fixture': manifest.get('source_type') == 'test_fixture',
              'output_sha256': sha256_file(clip)}
    (out_dir / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--video', required=True, type=Path)
    ap.add_argument('--manifest', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--overlay', required=True)
    a = ap.parse_args(argv)
    try:
        rep = run(a.video, a.manifest, a.out, a.overlay)
    except ProvenanceError as e:
        print('REFUSED: %s' % e, file=sys.stderr)
        return 2
    print(json.dumps(rep['steps'], indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
