import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / 'scripts' / 'media' / 'real_footage_pipeline.py'
_spec = importlib.util.spec_from_file_location('real_footage_pipeline', SRC)
rfp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rfp)

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg required')


@pytest.fixture()
def fixture_video(tmp_path, monkeypatch):
    monkeypatch.setenv('GSE_PIPELINE_TEST_FIXTURE', '1')
    v = tmp_path / 'fixture.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=red:s=320x240:d=3:r=25',
                    '-f', 'lavfi', '-i', 'color=c=blue:s=320x240:d=3:r=25',
                    '-filter_complex', 'concat=n=2:v=1:a=0', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(v)],
                   check=True)
    return v


def _manifest(v, **kw):
    m = {'source_type': 'test_fixture', 'rights_holder': 'unit-test', 'sha256': rfp.sha256_file(v)}
    m.update(kw)
    p = v.with_suffix('.json')
    p.write_text(json.dumps(m), encoding='utf-8')
    return p


@pytest.mark.parametrize('kw', [
    {'source_type': 'ai_generated'},
    {'source_type': 'synthetic'},
    {'note': 'rendered with Sora'},
    {'sha256': 'abc'},
    {'rights_holder': ''},
])
def test_refuses_unproven_footage(fixture_video, tmp_path, kw):
    mp = _manifest(fixture_video, **kw)
    with pytest.raises(rfp.ProvenanceError):
        rfp.run(fixture_video, mp, tmp_path / 'out', 'x')
    assert not (tmp_path / 'out' / 'clip_overlay.mp4').exists()


def test_fixture_type_rejected_without_env(fixture_video, tmp_path, monkeypatch):
    mp = _manifest(fixture_video)
    monkeypatch.delenv('GSE_PIPELINE_TEST_FIXTURE')
    with pytest.raises(rfp.ProvenanceError):
        rfp.run(fixture_video, mp, tmp_path / 'out', 'x')


def test_percent_in_overlay_rejected():
    with pytest.raises(ValueError):
        rfp.assert_overlay_text('confidence 84%')


def test_cli_exit_code_2_on_refusal(fixture_video, tmp_path):
    mp = _manifest(fixture_video, source_type='ai_generated')
    rc = rfp.main(['--video', str(fixture_video), '--manifest', str(mp), '--out', str(tmp_path / 'o'),
                   '--overlay', 'x'])
    assert rc == 2


def test_end_to_end_clip_and_overlay(fixture_video, tmp_path):
    mp = _manifest(fixture_video)
    rep = rfp.run(fixture_video, mp, tmp_path / 'out', 'Spread edge 7/100')
    clip = tmp_path / 'out' / 'clip_overlay.mp4'
    assert clip.exists() and clip.stat().st_size > 0
    assert len(rep['scenes']) == 2
    dur = float(rfp.probe(clip)['format']['duration'])
    assert 2.5 <= dur <= 3.5
    assert rep['fixture'] is True
    assert rep['steps']['provenance'] == 'ran'
    assert json.loads((tmp_path / 'out' / 'remotion_props.json').read_text())['overlay'] == 'Spread edge 7/100'
