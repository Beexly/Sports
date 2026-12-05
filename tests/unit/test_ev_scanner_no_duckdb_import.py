"""Regression tests ensuring live EV publisher imports cleanly without duckdb installed."""

from __future__ import annotations

import importlib
import sys

import pytest


def test_ev_scanner_and_intake_gate_import_without_duckdb(monkeypatch: pytest.MonkeyPatch) -> None:
    """Block duckdb import and confirm intake gate + EV scanner still import cleanly."""
    for mod_name in list(sys.modules):
        if mod_name == "duckdb" or mod_name.startswith(
            (
                "duckdb.",
                "intelligence.streaming.",
                "scripts.ops.gse_ev_pickem_scanner",
            )
        ):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)

    monkeypatch.setitem(sys.modules, "duckdb", None)

    gate_mod = importlib.import_module("intelligence.streaming.intake_change_hash_gate")
    assert hasattr(gate_mod, "IntakeChangeHashGate")

    scanner_mod = importlib.import_module("scripts.ops.gse_ev_pickem_scanner")
    assert hasattr(scanner_mod, "run_live_scan")
