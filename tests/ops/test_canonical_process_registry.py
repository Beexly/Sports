"""The canonical process registry must cover every scripts/ops file and every PROC must be real."""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REG = json.loads((REPO / "data/ops/canonical_process_registry.json").read_text(encoding="utf-8"))
LABELS = {"CANONICAL", "SUPPORTING", "LEGACY_DEPRECATED", "ONE_OFF_ARCHIVE"}


def test_all_nine_procs_defined_with_required_fields():
    assert list(REG["processes"]) == [f"PROC-0{i}" for i in range(9)]
    for pid, p in REG["processes"].items():
        for f in ("name", "owner", "scripts", "inputs", "outputs", "failure_modes", "hard_gates"):
            assert p.get(f), f"{pid} missing {f}"


def test_every_canonical_script_exists_on_disk():
    for pid, p in REG["processes"].items():
        for s in p["scripts"]:
            assert (REPO / "scripts/ops" / s).is_file(), f"{pid}: {s} does not exist"


def test_every_ops_script_has_exactly_one_valid_label():
    on_disk = {p.relative_to(REPO / "scripts/ops").as_posix() for p in (REPO / "scripts/ops").rglob("*")
               if p.is_file() and "__pycache__" not in p.parts and "node_modules" not in p.parts
               and p.suffix in {".py", ".ts", ".mjs", ".cjs", ".js", ".sh", ".bak"}}
    assert on_disk == set(REG["script_labels"]), sorted(on_disk ^ set(REG["script_labels"]))[:10]
    assert {v["label"] for v in REG["script_labels"].values()} <= LABELS
    assert sum(REG["script_label_counts"].values()) == len(on_disk)


def test_runner_is_canonical_and_legacy_builders_are_not():
    L = REG["script_labels"]
    assert L["run_pregame_one_command.py"]["label"] == "CANONICAL"
    assert L["build_week12_sunday_jev_spines.py"]["label"] == "LEGACY_DEPRECATED"
    assert L["build_jev_spine_for_game.py"]["label"] == "CANONICAL"


def test_one_command_matches_runner_cli():
    assert "run_pregame_one_command.py --away <AWAY> --home <HOME> --week <W>" in REG["one_command"]
    assert (REPO / REG["doc"]).is_file()
