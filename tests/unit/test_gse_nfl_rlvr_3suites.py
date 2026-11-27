"""Tests for GSE 3-Suite Verifiable NFL RLVR dataset builder and outputs."""
from __future__ import annotations

import json
from pathlib import Path

from scripts.build_gse_nfl_rlvr_3suites import shin_devig_two_way

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_shin_devig_sum_to_one() -> None:
    for oa, ob in [(-110, -110), (-155, 130), (-250, 200), (None, None)]:
        pa, pb, vig, _ = shin_devig_two_way(oa, ob)
        assert abs((pa + pb) - 1.0) <= 1e-4
        assert vig >= 0.0


def test_rlvr_3suites_splits_ascii_and_chronology() -> None:
    out_dir = REPO_ROOT / "data/rlvr"
    manifest = json.loads((out_dir / "gse_nfl_rlvr_3suites_manifest.json").read_text(encoding="utf-8"))
    assert manifest["pure_7bit_ascii"] is True
    assert manifest["suite_stats"]["suite_c"]["clarusc64_null_dropped"] == 80
    assert manifest["suite_stats"]["suite_c"]["clarusc64_labeled_kept"] == 80

    for sp in ("train", "val", "test"):
        fp = out_dir / f"gse_nfl_rlvr_{sp}.jsonl"
        assert fp.is_file()
        assert fp.stat().st_size < 25 * 1024 * 1024
        raw = fp.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in raw), f"Non-ASCII in {fp}"
        rows = [json.loads(l) for l in raw.splitlines() if l.strip()]
        assert len(rows) > 0
        suites_seen = set()
        for r in rows:
            assert set(r.keys()) == {"data_source", "prompt", "ability", "reward_model", "extra_info"}
            gt = r["reward_model"]["ground_truth"]
            suites_seen.add(gt["suite"])
            season = r["extra_info"].get("season")
            if gt["suite"] in ("suite_a_4th_down", "suite_b_market_residual"):
                if sp == "train":
                    assert season <= 2022
                elif sp == "val":
                    assert season == 2023
                else:
                    assert season >= 2024
            if gt["suite"] == "suite_c_coherence":
                assert gt["ground_truth_label"] in ("coherent", "incoherent")
        assert len(suites_seen) == 4
