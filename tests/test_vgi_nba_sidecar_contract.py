"""Contract tests for self-site security audit workflow and VGI/optical NBA sidecar sync."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml
from scripts.ops import sync_local_vgi_nba_optical_sidecar as sidecar

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "self-site-security-audit.yml"
SIDECAR_SCRIPT_PATH = REPO_ROOT / "scripts" / "ops" / "sync_local_vgi_nba_optical_sidecar.py"
PINNED_DOMAIN_REGEX = r"^https://(www\.)?galaxysportsedge\.com(/|$)"


def test_owned_files_are_pure_7bit_ascii() -> None:
    for path in (WORKFLOW_PATH, SIDECAR_SCRIPT_PATH, Path(__file__).resolve()):
        raw = path.read_bytes()
        raw.decode("ascii")


def test_self_site_security_audit_workflow_yaml_and_pinning() -> None:
    text = WORKFLOW_PATH.read_text(encoding="ascii")
    parsed = yaml.safe_load(text)
    assert isinstance(parsed, dict)
    assert parsed.get("name") == "Self-Site Security Audit"

    # PyYAML parses unquoted `on:` as boolean True in YAML 1.1.
    triggers = parsed.get("on") if "on" in parsed else parsed.get(True)
    assert isinstance(triggers, dict)
    assert triggers["schedule"] == [{"cron": "0 14 * * 1"}]
    assert "0 10 * * 1" not in text
    assert "workflow_dispatch" in triggers
    dispatch_inputs = triggers["workflow_dispatch"]["inputs"]
    assert "target_url" in dispatch_inputs
    assert dispatch_inputs["target_url"]["default"] == "https://www.galaxysportsedge.com"

    assert parsed["permissions"] == {"contents": "read"}
    assert PINNED_DOMAIN_REGEX in text

    jobs = parsed["jobs"]
    assert "self-site-dast" in jobs
    steps = jobs["self-site-dast"]["steps"]
    assert len(steps) >= 1

    sleep_guard_step = steps[0]
    assert sleep_guard_step.get("id") == "sleep_guard"
    assert sleep_guard_step.get("shell") == "bash"
    sleep_guard_run = sleep_guard_step.get("run", "")
    assert "830" in sleep_guard_run
    assert "1230" in sleep_guard_run
    assert "UTC_INT" in sleep_guard_run
    assert "skip=true" in sleep_guard_run
    assert "skip=false" in sleep_guard_run
    assert "GITHUB_OUTPUT" in sleep_guard_run

    downstream_steps = steps[1:]
    assert len(downstream_steps) == 7
    for step in downstream_steps:
        step_if = step.get("if", "")
        assert "steps.sleep_guard.outputs.skip != 'true'" in step_if
    assert "always()" in downstream_steps[-1].get("if", "")

    step_dump = json.dumps(steps)

    # Ensure MIT ProjectDiscovery katana + nuclei@v3.8.0 are invoked directly.
    katana_runs = [s.get("run", "") for s in steps if "katana -u" in s.get("run", "")]
    assert len(katana_runs) == 1
    katana_run = katana_runs[0]
    assert "-fs fqdn" in katana_run
    assert f"-cs '{PINNED_DOMAIN_REGEX}'" in katana_run
    assert "|| true" not in katana_run
    assert "nuclei-action" not in step_dump
    assert "github.com/projectdiscovery/nuclei/v3/cmd/nuclei@v3.8.0" in step_dump
    assert "nuclei -l katana_urls.txt" in step_dump
    assert "-etags dos,fuzz,intrusive,bruteforce" in step_dump
    assert "http/misconfiguration,http/exposures,ssl,dns,http/technologies" in step_dump
    assert "nuclei_report.sarif" in step_dump
    assert "nuclei_report.jsonl" in step_dump
    assert "actions/upload-artifact@v4" in step_dump


def test_pinned_domain_regex_accepts_gse_and_rejects_third_party() -> None:
    pattern = re.compile(PINNED_DOMAIN_REGEX)
    assert pattern.search("https://galaxysportsedge.com")
    assert pattern.search("https://www.galaxysportsedge.com")
    assert pattern.search("https://www.galaxysportsedge.com/board")
    assert pattern.search("https://galaxysportsedge.com/api/health")

    assert not pattern.search("https://evil.com")
    assert not pattern.search("https://galaxysportsedge.com.evil.com")
    assert not pattern.search("http://www.galaxysportsedge.com")
    assert not pattern.search("https://sub.galaxysportsedge.com")


def test_sidecar_schema_validation_accepts_valid_record() -> None:
    record = {
        "season": 2026,
        "game_id": "NBA_2026_12_02_BOS_NYK",
        "player_id": "nba_tatum_jayson",
        "available_at_utc": "2026-12-02T18:00:00Z",
        "tipoff_utc": "2026-12-03T00:30:00Z",
        "spacing_gravity": 1.42,
        "rim_contest_rate": 0.315,
        "off_ball_speed_mph": 4.28,
        "source_license": "INTERNAL_RESEARCH_ONLY",
    }
    validated = sidecar.validate_record(record)
    assert validated["season"] == 2026
    assert validated["source_license"] == "INTERNAL_RESEARCH_ONLY"
    assert validated["available_at_utc"] == "2026-12-02T18:00:00Z"
    assert validated["tipoff_utc"] == "2026-12-03T00:30:00Z"


def test_sidecar_schema_validation_rejects_missing_or_wrong_license() -> None:
    incomplete = {
        "season": 2026,
        "game_id": "NBA_2026_12_02_BOS_NYK",
        "player_id": "nba_tatum_jayson",
    }
    with pytest.raises(sidecar.SidecarValidationError, match="Missing required fields"):
        sidecar.validate_record(incomplete)

    wrong_license = {
        "season": 2026,
        "game_id": "NBA_2026_12_02_BOS_NYK",
        "player_id": "nba_tatum_jayson",
        "available_at_utc": "2026-12-02T18:00:00Z",
        "tipoff_utc": "2026-12-03T00:30:00Z",
        "spacing_gravity": 1.42,
        "rim_contest_rate": 0.315,
        "off_ball_speed_mph": 4.28,
        "source_license": "COMMERCIAL_REDISTRIBUTION",
    }
    with pytest.raises(sidecar.SidecarValidationError, match="INTERNAL_RESEARCH_ONLY"):
        sidecar.validate_record(wrong_license)


def test_sidecar_rejects_huge_int_overflow_as_validation_error() -> None:
    huge_record = {
        "season": 2026,
        "game_id": "NBA_2026_12_02_BOS_NYK",
        "player_id": "nba_tatum_jayson",
        "available_at_utc": "2026-12-02T18:00:00Z",
        "tipoff_utc": "2026-12-03T00:30:00Z",
        "spacing_gravity": 10**400,
        "rim_contest_rate": 0.315,
        "off_ball_speed_mph": 4.28,
        "source_license": "INTERNAL_RESEARCH_ONLY",
    }
    with pytest.raises(sidecar.SidecarValidationError, match="finite number"):
        sidecar.validate_record(huge_record)


def test_sidecar_fail_closed_missing_tipoff_and_tipoff_by_game_fallback() -> None:
    record_without_tipoff = {
        "season": 2026,
        "game_id": "NBA_2026_12_02_BOS_NYK",
        "player_id": "nba_tatum_jayson",
        "available_at_utc": "2026-12-02T18:00:00Z",
        "spacing_gravity": 1.42,
        "rim_contest_rate": 0.315,
        "off_ball_speed_mph": 4.28,
        "source_license": "INTERNAL_RESEARCH_ONLY",
    }
    with pytest.raises(sidecar.SidecarValidationError, match="tipoff_utc"):
        sidecar.validate_record(record_without_tipoff)

    validated = sidecar.validate_record(
        record_without_tipoff,
        tipoff_by_game={"NBA_2026_12_02_BOS_NYK": "2026-12-03T00:30:00Z"},
    )
    assert validated["tipoff_utc"] == "2026-12-03T00:30:00Z"


def test_sidecar_bitemporal_leak_rejection() -> None:
    leaked_record = {
        "season": 2026,
        "game_id": "NBA_2026_12_02_BOS_NYK",
        "player_id": "nba_tatum_jayson",
        "available_at_utc": "2026-12-03T01:00:00Z",
        "tipoff_utc": "2026-12-03T00:30:00Z",
        "spacing_gravity": 1.42,
        "rim_contest_rate": 0.315,
        "off_ball_speed_mph": 4.28,
        "source_license": "INTERNAL_RESEARCH_ONLY",
    }
    with pytest.raises(sidecar.BitemporalLeakError, match="Bitemporal leak detected"):
        sidecar.validate_record(leaked_record)


def test_sidecar_dry_run_validate_and_sync_without_disk_writes(tmp_path: Path) -> None:
    out_path = tmp_path / "vgi_optical_sidecar_latest.json"

    res_validate = sidecar.run_sidecar("validate", output_path=out_path, dry_run=True)
    assert res_validate["status"] == "ok"
    assert res_validate["mode"] == "validate"
    assert res_validate["dry_run"] is True
    assert res_validate["offline_only"] is True
    assert res_validate["record_count"] == 2
    assert not out_path.exists()

    res_sync = sidecar.run_sidecar("sync", output_path=out_path, dry_run=True)
    assert res_sync["status"] == "ok"
    assert res_sync["mode"] == "sync"
    assert res_sync["dry_run"] is True
    assert res_sync["wrote_file"] is False
    assert not out_path.exists()


def test_sidecar_cli_dry_run_execution(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_path = tmp_path / "vgi_cli_out.json"
    rc = sidecar.main(["--mode", "sync", "--dry-run", "--output", str(out_path)])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    payload = json.loads(captured.out)
    assert payload["status"] == "ok"
    assert payload["wrote_file"] is False
    assert payload["record_count"] == 2
    assert not out_path.exists()
