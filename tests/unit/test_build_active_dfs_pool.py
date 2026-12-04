"""Unit tests for scripts/ops/build_active_dfs_pool.py and compiled Week 13 JSON."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts" / "ops") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts" / "ops"))

import build_active_dfs_pool as builder  # noqa: E402


def test_normalizers_and_status_helpers() -> None:
    assert builder.norm_team("WSH") == "WAS"
    assert builder.norm_team("JAC") == "JAX"
    assert builder.norm_team("LA") == "LAR"
    assert builder.norm_name_key("C.J. Stroud (45182986)") == "cj stroud"
    assert builder.norm_name_key("Jaxon Smith-Njigba") == "jaxon smith njigba"
    assert builder.norm_name_key("James Cook III") == "james cook"
    assert builder.parse_oprk("31st") == 31
    assert builder.parse_oprk("7th") == 7
    assert builder.map_status("None", "matthew golden", "GB", set(), set(), False) == "S"
    q_set = {("matthew golden", "GB")}
    assert builder.map_status("None", "matthew golden", "GB", set(), q_set, False) == "Q"
    assert builder.map_status("OUT", "stefon diggs", "WAS", set(), set(), False) == "O"


def test_compiled_active_dk_pool_artifact() -> None:
    web_path = ROOT / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"
    data_path = ROOT / "data" / "dfs" / "week13_dk_salaries_active.json"
    s0_path = ROOT / "data" / "published" / "stage0_truth_active.json"

    assert web_path.exists()
    assert data_path.exists()
    assert s0_path.exists()

    raw_bytes = web_path.read_bytes()
    raw_bytes.decode("ascii")  # pure 7-bit ASCII check
    assert b"\r\n" not in raw_bytes

    payload = json.loads(raw_bytes.decode("ascii"))
    assert payload["season"] == 2026
    assert payload["week"] == 13
    assert payload["ownershipModel"] == "qre-band-modeled"
    assert len(payload["slates"]) == 20
    assert len(payload["games"]) == 14

    by_name = {p["name"]: p for p in payload["players"]}
    assert by_name["Matthew Golden"]["salary"] == 7000
    assert by_name["Khalil Shakir"]["salary"] == 4600
    assert by_name["Xavier Hutchinson"]["salary"] == 3900

    dsts = [p for p in payload["players"] if p["pos"] == "DST"]
    assert len(dsts) == 32
    active_dsts = [d for d in dsts if d["status"] == "S"]
    bye_dsts = {d["team"] for d in dsts if d["status"] == "BYE"}
    tnf_dsts = {d["team"] for d in dsts if d["status"] == "TNF"}
    assert len(active_dsts) == 26
    assert bye_dsts == {"BAL", "IND", "LV", "NYJ"}
    assert tnf_dsts == {"KC", "LAR"}

    for p in payload["players"]:
        assert p["floor"] <= p["median"] <= p["p85"] <= p["p95"] <= p["ceiling"]

    s0 = json.loads(s0_path.read_text(encoding="ascii"))
    assert s0["season"] == 2026
    assert s0["week"] == 13
