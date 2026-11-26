"""Read-only connector & Windows MCP PreToolUse hook diagnostic (zero secret values logged)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


CONNECTOR_ENV_MAP: dict[str, tuple[str, ...]] = {
    "neon_postgres": ("DATABASE_URL", "NEON_PROJECT_ID"),
    "railway_ml_service": ("GSE_ML_SERVICE_URL",),
    "stripe": ("STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET"),
    "whop": ("WHOP_API_KEY", "NEXT_PUBLIC_WHOP_SEASON_PRO_URL"),
    "cloudflare_r2": ("CLOUDFLARE_R2_BUCKET", "CLOUDFLARE_ACCOUNT_ID"),
    "sentry": ("SENTRY_DSN", "NEXT_PUBLIC_SENTRY_DSN"),
    "arize": ("ARIZE_API_KEY", "ARIZE_SPACE_ID"),
    "posthog": ("POSTHOG_API_KEY", "NEXT_PUBLIC_POSTHOG_KEY"),
    "odds_api": ("THE_ODDS_API_KEY",),
    "resend": ("RESEND_API_KEY",),
}


def inspect_windows_soc_gate_hook() -> dict[str, Any]:
    """Read-only diagnosis of Windows soc-gate PreToolUse hook quoting/POSIX command mismatch."""
    home = Path.home()
    candidates = [
        home / ".gemini" / "settings.json",
        home / ".claude" / "settings.json",
    ]
    found_paths: list[str] = []
    has_soc_gate = False
    for p in candidates:
        if p.exists():
            found_paths.append(str(p))
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                if "soc-gate" in txt or "PreToolUse" in txt:
                    has_soc_gate = True
            except OSError:
                pass
    return {
        "hook_name": "jsonhook__soc-gate_PreToolUse_0_0",
        "suspected_root_cause": (
            "POSIX inline subcommand / single-quoted command expression invoked under cmd.exe/PowerShell "
            "raises `'_in' is not recognized` on Windows hosts."
        ),
        "recommended_remediation": (
            "Invoke hook via explicit `bash -lc ...` or native Python executable instead of raw sh syntax under cmd.exe."
        ),
        "config_files_observed": found_paths,
        "soc_gate_reference_detected": has_soc_gate,
        "read_only": True,
    }


def diagnose_platform_connectors_and_hooks(*, hydrate_env: bool = True) -> dict[str, Any]:
    """Return secret-free readiness matrix across all clouds, telemetry, and payment gateways."""
    env_summary: dict[str, Any] | None = None
    if hydrate_env:
        try:
            from scripts.ops.gse_env_loader import load_gse_env

            env_summary = load_gse_env()
        except Exception:
            env_summary = None
    connectors: dict[str, Any] = {}
    for name, keys in CONNECTOR_ENV_MAP.items():
        present = {k: bool(os.environ.get(k, "").strip()) for k in keys}
        connectors[name] = {
            "configured_any": any(present.values()),
            "configured_all": all(present.values()),
            "env_keys_present": present,
        }
    return {
        "schema": "gse_platform_health_diagnosis_v1",
        "env_hydration": env_summary,
        "windows_hook_diagnosis": inspect_windows_soc_gate_hook(),
        "connectors": connectors,
    }


if __name__ == "__main__":
    print(json.dumps(diagnose_platform_connectors_and_hooks(), indent=2))
