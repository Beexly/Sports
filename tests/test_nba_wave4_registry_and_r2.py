"""Wave 4 tests: NBA module accountability registration, 215/215 equation provenance, and R2 mirror."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.master_module_accountability_registry import (  # noqa: E402
    NBA_WAVE0_3_MODULES,
    build_master_module_accountability_ledger,
)
from scripts.ops.master_module_accountability_registry import (  # noqa: E402
    NBA_WAVE0_3_MODULES as CLI_NBA_WAVE0_3_MODULES,
)
from scripts.ops.publish_nba_slate_to_neon import (  # noqa: E402
    upload_nba_slate_r2_mirror,
)

EXPECTED_WAVE0_3_MODULES = (
    "scripts/ops/sync_nba_live_cup_and_boxscores.py",
    "intelligence/nba/nba_hmnn_venn_abers_and_csp.py",
    "intelligence/nba/nba_trap_and_gravity_firewalls.py",
    "intelligence/nba/nba_360_multi_venue_spine.py",
    "intelligence/nba/nba_sgp_and_portfolio_kelly.py",
)

EXPECTED_TEST_PROVENANCE = (
    "test_nba_26_layers.py",
    "test_nba_wave1_80rules_and_spatial.py",
    "test_nba_wave2_calibration_and_fwl.py",
    "test_nba_wave2_trap_firewalls.py",
    "test_nba_wave3_360_venues_and_flex_dp.py",
    "test_nba_wave3_sgp_and_portfolio_kelly.py",
)


def test_wave0_3_nba_modules_registered_in_accountability_registry() -> None:
    assert tuple(NBA_WAVE0_3_MODULES) == EXPECTED_WAVE0_3_MODULES
    assert tuple(CLI_NBA_WAVE0_3_MODULES) == EXPECTED_WAVE0_3_MODULES

    ledger = build_master_module_accountability_ledger(REPO_ROOT, write_path=None)
    assert ledger["unclassified_modules"] == 0
    assert ledger["syntax_errors_count"] == 0
    assert ledger["nba_wave0_3_count"] == 5
    assert ledger["nba_wave0_3_all_ok"] is True

    reg_by_path = {r["path"]: r for r in ledger["nba_wave0_3_registered_modules"]}
    for rel in EXPECTED_WAVE0_3_MODULES:
        assert rel in reg_by_path
        assert reg_by_path[rel]["exists"] is True
        assert reg_by_path[rel]["syntax_ok"] is True

    mod_by_path = {m["path"]: m for m in ledger["modules"]}
    for rel in EXPECTED_WAVE0_3_MODULES[1:]:
        assert rel in mod_by_path
        assert mod_by_path[rel]["lane"] == "LANE_2_CONNECTED_WORKFLOW_AND_JEV_SIM"
        assert mod_by_path[rel]["reachable_connected"] is True


def test_nba_213_equation_registry_215_of_215_provenance() -> None:
    reg_path = REPO_ROOT / "data" / "engine" / "nba" / "nba_213_equation_registry.json"
    assert reg_path.is_file()
    doc = json.loads(reg_path.read_text(encoding="ascii"))

    assert doc["total_equations"] == 215
    assert doc["wired_count"] == 215
    assert doc["unwired_count"] == 0
    assert len(doc["equations"]) == 215

    seen_tests = set()
    for eq in doc["equations"]:
        assert eq["wired"] is True
        assert (REPO_ROOT / eq["module"]).is_file()
        assert (REPO_ROOT / eq["test_file"]).is_file()
        seen_tests.add(eq["test_basename"])

    for test_name in EXPECTED_TEST_PROVENANCE:
        assert test_name in seen_tests


def test_upload_nba_slate_r2_mirror_unconfigured_noop_and_dry_run(monkeypatch: Any) -> None:
    for var in ("R2_ENDPOINT_URL", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET"):
        monkeypatch.delenv(var, raising=False)

    res = upload_nba_slate_r2_mirror(
        {"packet_id": "nba_daily_2026-12-04_v1", "slate_date": "2026-12-04"},
        slate_date="2026-12-04",
        packet_id="nba_daily_2026-12-04_v1",
    )
    assert res == {"uploaded": False, "reason": "r2_unconfigured"}

    monkeypatch.setenv("R2_ENDPOINT_URL", "https://r2.example.invalid")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test-key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test-secret")
    monkeypatch.setenv("R2_BUCKET", "gse-nba-test")

    dry_res = upload_nba_slate_r2_mirror(
        {"packet_id": "nba_daily_2026-12-04_v1"},
        slate_date="2026-12-04",
        packet_id="nba_daily_2026-12-04_v1",
        dry_run=True,
    )
    assert dry_res["uploaded"] is False
    assert dry_res["reason"] == "dry_run"
    assert dry_res["dry_run"] is True
    assert dry_res["keys"] == ["nba_active_slate_bundle.json", "nba_daily_2026-12-04_v1.json"]


def test_upload_nba_slate_r2_mirror_mocked_upload_and_missing_boto3(monkeypatch: Any) -> None:
    monkeypatch.setenv("R2_ENDPOINT_URL", "https://r2.example.invalid")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test-key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test-secret")
    monkeypatch.setenv("R2_BUCKET", "gse-nba-test")

    calls: List[Dict[str, Any]] = []

    class _MockR2Client:
        def put_object(self, **kwargs: Any) -> Dict[str, Any]:
            calls.append(kwargs)
            return {"ETag": "mock-etag"}

    payload = {"packet_id": "nba_daily_2026-12-04_v1", "readiness_tier": "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"}
    res = upload_nba_slate_r2_mirror(
        payload,
        slate_date="2026-12-04",
        packet_id="nba_daily_2026-12-04_v1",
        r2_client=_MockR2Client(),
    )
    assert res["uploaded"] is True
    assert res["bucket"] == "gse-nba-test"
    assert res["keys"] == ["nba_active_slate_bundle.json", "nba_daily_2026-12-04_v1.json"]
    assert len(calls) == 2
    assert all(c["Bucket"] == "gse-nba-test" for c in calls)
    assert all(c["ContentType"] == "application/json" for c in calls)

    monkeypatch.setitem(sys.modules, "boto3", None)
    no_boto_res = upload_nba_slate_r2_mirror(
        payload,
        slate_date="2026-12-04",
        packet_id="nba_daily_2026-12-04_v1",
    )
    assert no_boto_res == {"uploaded": False, "reason": "r2_unconfigured"}
