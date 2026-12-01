"""The board refresh must never clobber Pinnacle-merged two-sided prices back to 0/N priced."""
from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
for p in (str(REPO), str(REPO / "scripts/ops")):
    if p not in sys.path:
        sys.path.insert(0, p)
apb = importlib.import_module("scripts.ops.autonomous_pregame_board")


def test_dk_rebuild_without_pinnacle_snapshot_fails_closed(monkeypatch):
    monkeypatch.setattr(apb, "_latest_pinnacle_snapshot", lambda tag: None)
    with pytest.raises(RuntimeError, match="refusing unpriced board"):
        apb._merge_live_pinnacle_into_board("data/engine/week12_car_tb_dk_live_board.json", "CAR", "TB")


def test_dk_rebuild_always_chains_pinnacle_merge_with_drop_unpriced(monkeypatch):
    snap = REPO / "data/engine/x_pinnacle_360_pricecheck_test.json"
    monkeypatch.setattr(apb, "_latest_pinnacle_snapshot", lambda tag: snap)
    seen = []

    def fake_run(argv, **kw):
        seen.append(argv)
        return subprocess.CompletedProcess(argv, 0, "merged 47/47\n", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    out = apb._merge_live_pinnacle_into_board("data/engine/b.json", "CAR", "TB")
    assert out == "data/engine/b.json"
    argv = seen[0]
    assert argv[1].endswith("merge_pinnacle_prices_into_board.py") and "--drop-unpriced" in argv
    assert argv[argv.index("--tag") + 1] == "CAR@TB"


def test_failed_merge_raises_instead_of_returning_unpriced_board(monkeypatch):
    monkeypatch.setattr(apb, "_latest_pinnacle_snapshot", lambda tag: REPO / "data/engine/s.json")
    monkeypatch.setattr(subprocess, "run", lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "", "boom"))
    with pytest.raises(RuntimeError, match="Pinnacle merge failed"):
        apb._merge_live_pinnacle_into_board("data/engine/b.json", "CAR", "TB")


def test_bundle_for_a_different_matchup_is_rejected(tmp_path, monkeypatch):
    b = tmp_path / "b.json"
    b.write_text(json.dumps({"matchup": "JAX@BAL"}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="bundle matchup"):
        apb.execute_game({"away": "CAR", "home": "TB", "week": 12}, with_gates=True, bundle_path=str(b))
