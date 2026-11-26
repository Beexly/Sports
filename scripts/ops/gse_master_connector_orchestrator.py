#!/usr/bin/env python3
"""
GSE Unified Master Connector Control Plane (`--mode doctor` / `--mode connect`).

Connects every local & cloud plane under one repeatable, week-agnostic command:
  1. Worktree-aware env hydration (`scripts/ops/gse_env_loader.py`)
  2. Production Storefront & Whop (`www.galaxysportsedge.com` + `whop-live-catalog` -> `storefront-products.json`)
  3. Sovereign V61 + 5-Gate Week-Agnostic Slate Compiler (`scripts/ops/compile_sovereign_sealed_slate.py`)
  4. Live NFL Context Auto-Sync + Durable Cloud Bus (`gs://galaxysportsedge-gse-data/live/`)
  5. Multi-Sport +EV Scanner + Durable Cloud Bus (`gs://galaxysportsedge-gse-data/live/`)
  6. GCP Cloud Run (`gse-ml-service`, Cloud Scheduler), Neon DB posture, GitHub Actions/public feed,
     Hermes/JEV inference fabric, local skills parity, Windows Scheduled Tasks, and read-only host diagnostics.

Strictly secret-free: never prints or serializes credential values.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud
from scripts.ops.gse_env_loader import load_gse_env, mask_presence
from scripts.ops.platform_health_and_hook_doctor import inspect_windows_soc_gate_hook

OUT_AUDIT_PATH = REPO_ROOT / "data" / "audits" / "master_connector_control_plane_latest.json"
PROD_ORIGIN = "https://www.galaxysportsedge.com"
ML_SERVICE_HEALTH = "https://gse-ml-service-z3nslqwvla-uc.a.run.app/health"

TRACKED_SECRET_KEYS = (
    "DATABASE_URL",
    "DIRECT_URL",
    "CRON_SECRET",
    "WHOP_API_KEY",
    "WHOP_WEBHOOK_SECRET",
    "STRIPE_SECRET_KEY",
    "THE_ODDS_API_KEY",
    "GSE_ML_SERVICE_URL",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
    "NVIDIA_GSE_API_KEY",
    "NVIDIA_API_KEY",
    "ALIBABA_API_KEY",
    "NOUS_API_KEY",
    "JULES_API_KEY",
    "PINECONE_API_KEY",
    "POSTHOG_PERSONAL_API_KEY",
    "NEXT_PUBLIC_POSTHOG_KEY",
    "SENTRY_AUTH_TOKEN",
    "SENTRY_DSN",
    "RESEND_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "X_BEARER_TOKEN",
    "CLOUDFLARE_R2_BUCKET",
    "AWS_ENDPOINT_URL_S3",
    "OPENALEX_API_KEY",
    "KAGGLE_API_TOKEN",
    "SPORTRXIV_API_TOKEN",
)


def _http_get_probe(url: str, timeout: float = 8.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-Master-Connector/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(32768).decode("utf-8", errors="ignore")
            return {"ok": 200 <= resp.status < 400, "status": resp.status, "body": body}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "status": exc.code, "error": str(exc)[:120]}
    except Exception as exc:
        return {"ok": False, "status": 0, "error": f"{type(exc).__name__}: {str(exc)[:120]}"}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        return None


def _http_redirect_probe(url: str, timeout: float = 8.0) -> dict[str, Any]:
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-Master-Connector/1.0"})
    try:
        resp = opener.open(req, timeout=timeout)
        return {"status": resp.status, "location": resp.headers.get("Location")}
    except urllib.error.HTTPError as exc:
        return {"status": exc.code, "location": exc.headers.get("Location")}
    except Exception as exc:
        return {"status": 0, "error": f"{type(exc).__name__}: {str(exc)[:100]}"}


def _http_post_unsigned_status(url: str, timeout: float = 8.0) -> int:
    req = urllib.request.Request(
        url,
        data=b'{"action":"probe"}',
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "GSE-Master-Connector/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status)
    except urllib.error.HTTPError as exc:
        return int(exc.code)
    except Exception:
        return 0


def _probe_cli_tools() -> dict[str, Any]:
    cli_status: dict[str, bool] = {}
    for cmd in ("gh", "vercel", "gcloud", "aws", "neonctl", "stripe", "hermes", "jev", "openalex", "kaggle", "python", "node"):
        cli_status[cmd] = shutil.which(cmd) is not None
    return cli_status


def _probe_local_daemons_and_files(repo_root: Path) -> dict[str, Any]:
    jev_client = Path.home() / "hermes-jev-skills" / "jevkit" / "client.py"
    hermes_cfg = Path.home() / ".hermes" / "config.yaml"
    omni_probe = _http_get_probe("http://127.0.0.1:20128/v1/models", timeout=1.5)
    skills_dir_counts = {}
    for label, path in (
        ("gemini_config_skills", Path.home() / ".gemini" / "config" / "skills"),
        ("home_agents_skills", Path.home() / ".agents" / "skills"),
        ("repo_claude_skills", repo_root / ".claude" / "skills"),
        ("repo_agents_skills", repo_root / ".agents" / "skills"),
        ("hermes_skills", Path.home() / ".hermes" / "skills"),
    ):
        skills_dir_counts[label] = (
            sum(1 for entry in path.iterdir() if entry.is_dir()) if path.is_dir() else 0
        )

    return {
        "jevkit_client_present": jev_client.is_file(),
        "hermes_config_present": hermes_cfg.is_file(),
        "omniroute_localhost_20128_up": omni_probe["ok"],
        "skills_counts": skills_dir_counts,
        "windows_soc_gate_hook_diagnosis": inspect_windows_soc_gate_hook(),
    }


def _run_subprocess(cmd: list[str], cwd: Path, timeout: int = 120) -> dict[str, Any]:
    env = dict(os.environ)
    existing_pp = env.get("PYTHONPATH", "")
    root_str = str(cwd)
    if root_str not in existing_pp:
        env["PYTHONPATH"] = f"{root_str}{os.pathsep}{existing_pp}" if existing_pp else root_str
    try:
        proc = subprocess.run(cmd, cwd=root_str, env=env, capture_output=True, text=True, timeout=timeout)
        tail = "\n".join((proc.stdout or proc.stderr or "").strip().splitlines()[-12:])
        return {"ok": proc.returncode == 0, "returncode": proc.returncode, "output_tail": tail}
    except Exception as exc:
        return {"ok": False, "returncode": -1, "output_tail": f"{type(exc).__name__}: {exc}"}


def run_doctor(repo_root: Path = REPO_ROOT, *, offline: bool = False) -> dict[str, Any]:
    """Run read-only probes across all local, cloud, storefront, and inference surfaces."""
    env_hydration = load_gse_env(repo_root)
    env_presence = mask_presence(TRACKED_SECRET_KEYS)

    prod_surfaces: dict[str, Any] = {}
    ml_service: dict[str, Any] = {}
    whop_redirects: dict[str, Any] = {}
    webhook_security: dict[str, int] = {}

    if not offline:
        health_probe = _http_get_probe(f"{PROD_ORIGIN}/api/health")
        health_json = {}
        if health_probe.get("ok") and health_probe.get("body"):
            try:
                health_json = json.loads(str(health_probe["body"]))
            except Exception:
                health_json = {}
        prod_surfaces["health"] = {
            "status_code": health_probe.get("status"),
            "ok": health_probe.get("ok"),
            "deployment_sha": (health_json.get("deployment") or {}).get("sha"),
            "service_status": health_json.get("status"),
        }
        for route_path in ("/packages", "/pricing", "/ev", "/picks", "/record", "/products.json"):
            p = _http_get_probe(f"{PROD_ORIGIN}{route_path}", timeout=20.0)
            prod_surfaces[route_path] = {"status_code": p.get("status"), "ok": p.get("ok")}

        ml_probe = _http_get_probe(ML_SERVICE_HEALTH, timeout=10.0)
        ml_json = {}
        if ml_probe.get("ok") and ml_probe.get("body"):
            try:
                ml_json = json.loads(str(ml_probe["body"]))
            except Exception:
                ml_json = {}
        ml_service = {
            "url": ML_SERVICE_HEALTH,
            "ok": ml_probe.get("ok"),
            "status_code": ml_probe.get("status"),
            "consensus_eligible": ml_json.get("consensus_eligible", []),
        }

        for slug in (
            "open-field-pass",
            "primetime-showdown-pack",
            "thanksgiving-5game-pack",
            "pro-monthly",
            "elite-monthly",
            "gse-pro-rest-of-season",
        ):
            whop_redirects[slug] = _http_redirect_probe(f"{PROD_ORIGIN}/api/packages/checkout?slug={slug}")

        for wh in ("/api/webhooks/whop", "/api/v2/webhooks/whop", "/api/cron/reconcile-entitlements"):
            webhook_security[wh] = (
                _http_post_unsigned_status(f"{PROD_ORIGIN}{wh}")
                if "webhooks" in wh
                else _http_get_probe(f"{PROD_ORIGIN}{wh}").get("status", 0)
            )

    local_guard_check = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "guardrails" / "wiring-integrity-guard.py")],
        cwd=repo_root,
        timeout=30,
    )
    structure_consistency_audit = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "audit_structure_and_consistency.py"), "--no-write"],
        cwd=repo_root,
        timeout=45,
    )

    report = {
        "schema": "gse.master_connector_control_plane.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "doctor_offline" if offline else "doctor",
        "env_hydration": env_hydration,
        "env_presence": env_presence,
        "cli_tools": _probe_cli_tools(),
        "local_runtime": _probe_local_daemons_and_files(repo_root),
        "wiring_integrity_guard": local_guard_check,
        "structure_consistency_audit": structure_consistency_audit,
        "production_vercel": prod_surfaces,
        "gcp_ml_service": ml_service,
        "whop_checkout_redirects": whop_redirects,
        "fail_closed_endpoints": webhook_security,
    }
    return report


def run_connect(repo_root: Path = REPO_ROOT, *, week: str = "auto") -> dict[str, Any]:
    """Execute end-to-end synchronization across catalog, Sovereign slate, live feeds, and cloud bus."""
    env_hydration = load_gse_env(repo_root)

    steps: dict[str, Any] = {}
    steps["omni_research_harvester"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "gse_omni_research_harvester.py"), "--lanes", "2", "--limit", "3"],
        cwd=repo_root,
        timeout=60,
    )
    wk_arg = "12" if week == "auto" else str(week)
    steps["stage0_live_truth"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "build_live_stage0_truth.py"), "--season", "2026", "--week", wk_arg],
        cwd=repo_root,
        timeout=90,
    )
    steps["game_boards_360"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "build_game_boards_360.py"), "--season", "2026", "--week", wk_arg],
        cwd=repo_root,
        timeout=90,
    )
    steps["whop_catalog_sync"] = _run_subprocess(
        ["node", str(repo_root / "scripts" / "ops" / "sync-whop-storefront-catalog.mjs")],
        cwd=repo_root,
        timeout=45,
    )
    steps["sovereign_slate_compile"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "compile_sovereign_sealed_slate.py"), "--week", week],
        cwd=repo_root,
        timeout=120,
    )
    steps["live_context_autosync"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "gse_live_context_autosync.py"), "--upload-cloud"],
        cwd=repo_root,
        timeout=60,
    )
    steps["ev_pickem_scanner"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "gse_ev_pickem_scanner.py"), "--upload-cloud"],
        cwd=repo_root,
        timeout=60,
    )
    steps["skills_integrity"] = _run_subprocess(
        ["node", str(repo_root / "scripts" / "guardrails" / "verify-skills-integrity.mjs")],
        cwd=repo_root,
        timeout=30,
    )
    steps["presim_dag_manifest"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "build_pregame_presim_master_dag_manifest.py")],
        cwd=repo_root,
        timeout=45,
    )
    steps["gameday_cadence_plan"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "run_gameday_cadence_pipeline.py"), "--schedule-plan", "--week", wk_arg, "--write-plan"],
        cwd=repo_root,
        timeout=30,
    )
    steps["structure_consistency_audit"] = _run_subprocess(
        [sys.executable, str(repo_root / "scripts" / "ops" / "audit_structure_and_consistency.py")],
        cwd=repo_root,
        timeout=45,
    )

    doctor = run_doctor(repo_root, offline=False)
    report = {
        **doctor,
        "mode": "connect",
        "env_hydration": env_hydration,
        "connect_steps": steps,
    }

    OUT_AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_AUDIT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    report["control_plane_cloud_bus"] = publish_artifact_to_cloud(
        OUT_AUDIT_PATH, "master_connector_control_plane_latest.json"
    )
    OUT_AUDIT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="GSE Unified Master Connector Control Plane")
    parser.add_argument("--mode", choices=["doctor", "connect"], default="doctor")
    parser.add_argument("--week", default="auto", help="NFL week selector or 'auto'")
    parser.add_argument("--offline", action="store_true", help="Skip network probes in doctor mode")
    args = parser.parse_args()

    result = (
        run_connect(REPO_ROOT, week=args.week)
        if args.mode == "connect"
        else run_doctor(REPO_ROOT, offline=args.offline)
    )
    if args.mode == "doctor":
        OUT_AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_AUDIT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
