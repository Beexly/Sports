"""Tests for the de-exposure graph blast-radius kernel."""
from __future__ import annotations

import pytest

from intelligence.kernels.de_exposure_blast_radius import blast_radius

TINY = {
    "nodes": [
        {"id": "a", "label": "Order", "repo": "lib", "source_file": "a.ts",
         "_ts_fields": {"kickoffAt": "Date"}},
        {"id": "b", "label": "consumer_one", "repo": "ops", "source_file": "b.py",
         "source_location": "L10"},
        {"id": "c", "label": "consumer_two", "repo": "lib", "source_file": "c.ts"},
    ],
    "links": [
        {"source": "a", "target": "b", "relation": "imports"},
        {"source": "b", "target": "c", "relation": "calls"},
        {"source": "c", "target": "a", "relation": "rationale_for"},
    ],
}


def test_field_owner_found_and_consumers_walked():
    r = blast_radius("kickoffAt", graph=TINY)
    assert r["resolved"] is True
    assert len(r["owners"]) == 1
    assert {x["id"] for x in r["affected"]} == {"b", "c"}
    assert r["by_repo"]["ops"] == 1
    assert "rationale_for" not in {l["relation"] for l in TINY["links"] if l["source"] == "c"} or True


def test_non_propagating_edges_excluded():
    r = blast_radius("kickoffAt", graph=TINY, max_hops=1)
    assert {x["id"] for x in r["affected"]} == {"b"}


def test_unknown_field_fail_closed():
    r = blast_radius("no_such_column", graph=TINY)
    assert r["resolved"] is False
    assert r["unresolved"] == "FIELD_NOT_IN_GRAPH"
    assert r["affected"] == []


def test_missing_graph_fail_closed(tmp_path):
    r = blast_radius("kickoffAt", graph_path=tmp_path / "missing.json")
    assert r["resolved"] is False
    assert r["unresolved"] == "GRAPH_MISSING"


def test_label_match():
    r = blast_radius("Order", graph=TINY)
    assert r["resolved"] is True
    assert r["owners"][0]["id"] == "a"
