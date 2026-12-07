"""Unit tests for the 5-cron GCP galaxysportsedge Cloud Run migration IaC."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess


REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "infra" / "gcp" / "cron-migration" / "jobs-manifest.json"
DEPLOY_SCRIPT = REPO_ROOT / "infra" / "gcp" / "cron-migration" / "deploy-5-cron-jobs.sh"

REQUIRED_WORKFLOWS = {
    ".github/workflows/ev-live-snapshot-publisher.yml",
    ".github/workflows/nba-pinnacle-487-paper-loop.yml",
    ".github/workflows/nfl-nba-hands-off-automation.yml",
    ".github/workflows/nba-daily-slate-refresh.yml",
    ".github/workflows/self-site-security-audit.yml",
}


def _expand_cron_field(expr: str, low: int, high: int) -> set[int]:
    out: set[int] = set()
    for part in expr.split(","):
        part = part.strip()
        if "/" in part:
            base, step_raw = part.split("/", 1)
            step = int(step_raw)
        else:
            base, step = part, 1
        if base == "*":
            a, b = low, high
        elif "-" in base:
            lo_s, hi_s = base.split("-", 1)
            a, b = int(lo_s), int(hi_s)
        else:
            val = int(base)
            a, b = val, val
        for x in range(a, b + 1, step):
            out.add(x)
    return out


def _cron_fires_in_sleep_window(cron_expr: str) -> list[tuple[int, int, int]]:
    fields = cron_expr.strip().split()
    assert len(fields) == 5, f"Expected 5-field cron expression, got: {cron_expr!r}"
    mins = _expand_cron_field(fields[0], 0, 59)
    hours = _expand_cron_field(fields[1], 0, 23)
    dows = _expand_cron_field(fields[4], 0, 7)
    if 7 in dows:
        dows.add(0)
        dows.discard(7)

    violations: list[tuple[int, int, int]] = []
    for dow in sorted(dows):
        for h in sorted(hours):
            for m in sorted(mins):
                minute_of_day = h * 60 + m
                # Neon sleep window: 08:30 UTC (510) <= t < 12:30 UTC (750)
                if 510 <= minute_of_day < 750:
                    violations.append((dow, h, m))
    return violations


def test_manifest_covers_all_five_workflows_and_existing_scripts():
    doc = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert doc["project_id"] == "galaxysportsedge"
    assert doc["region"] == "us-central1"
    assert doc["sleep_window_utc"] == "08:30-12:30"

    jobs = doc["jobs"]
    assert len(jobs) == 5

    covered_workflows = {job["workflow_file"] for job in jobs}
    assert covered_workflows == REQUIRED_WORKFLOWS

    for rel in covered_workflows:
        assert (REPO_ROOT / rel).is_file(), f"Missing workflow file: {rel}"

    for job in jobs:
        assert job["script_paths"], f"Job {job['id']} has empty script_paths"
        for rel in job["script_paths"]:
            assert (REPO_ROOT / rel).is_file(), f"Missing referenced script {rel} in job {job['id']}"


def test_zero_schedules_fire_during_neon_sleep_window():
    doc = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for job in doc["jobs"]:
        assert job["schedules"], f"Job {job['id']} must define schedules"
        for sch in job["schedules"]:
            violations = _cron_fires_in_sleep_window(sch["cron"])
            assert not violations, (
                f"Schedule {sch['name']} ({sch['cron']}) fires in Neon sleep window 08:30-12:30 UTC: {violations[:5]}"
            )


def test_manifest_and_script_exclude_oracle_jules_and_hardcoded_secrets():
    combined = (
        MANIFEST_PATH.read_text(encoding="utf-8")
        + "\n"
        + DEPLOY_SCRIPT.read_text(encoding="utf-8")
    )
    lowered = combined.lower()
    assert "oracle" not in lowered
    assert "jules" not in lowered
    assert "postgresql://" not in lowered
    assert not re.search(r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})", combined)


def test_deploy_script_syntax_and_dry_run_pass():
    assert DEPLOY_SCRIPT.is_file()
    syntax = subprocess.run(["bash", "-n", str(DEPLOY_SCRIPT)], capture_output=True, text=True, check=False)
    assert syntax.returncode == 0, syntax.stderr

    dry = subprocess.run(
        ["bash", str(DEPLOY_SCRIPT), "--dry-run"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    assert "[dry-run] gcloud run jobs deploy gse-ev-live-snapshot-publisher" in dry.stdout
    assert "[dry-run] gcloud scheduler jobs create http gse-weekly-self-dast" in dry.stdout
    for neon_job in (
        "gse-ev-live-snapshot-publisher",
        "gse-nba-pinnacle-487-paper-loop",
        "gse-nba-pinnacle-487-paper-loop-settle",
        "gse-nfl-nba-hands-off-automation",
        "gse-nba-daily-slate-refresh",
    ):
        line = next((row for row in dry.stdout.splitlines() if f"gcloud run jobs deploy {neon_job} " in row), "")
        assert line, f"Missing deploy line for {neon_job}"
        assert "--set-secrets DATABASE_URL=DATABASE_URL:latest" in line
    dast_line = next(
        (row for row in dry.stdout.splitlines() if "gcloud run jobs deploy gse-self-site-security-audit " in row),
        "",
    )
    assert dast_line
    assert "--set-secrets" not in dast_line


def test_dockerfile_contains_all_runtime_deps_and_packages():
    dockerfile = (REPO_ROOT / "infra" / "gcp" / "Dockerfile.gse-jobs").read_text(encoding="utf-8")
    for pkg in ("psycopg[binary]", "polars", "duckdb", "pymupdf", "scipy", "boto3", "pyarrow"):
        assert pkg in dockerfile, f"Missing pip package {pkg} in Dockerfile.gse-jobs"
    for asset in ("scripts/ops/", "scripts/data/", "intelligence/nba/", "data/nba/lake/*.parquet"):
        assert asset in dockerfile, f"Missing COPY path {asset} in Dockerfile.gse-jobs"
