"""Tests for secret-free scale-to-zero GCP starter kit under infra/gcp-scale-to-zero."""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KIT_ROOT = REPO_ROOT / "infra" / "gcp-scale-to-zero"


def test_gcp_scale_to_zero_kit_structure_and_guards() -> None:
    expected = [
        KIT_ROOT / "bigquery" / "schema_and_bqml_baseline.sql",
        KIT_ROOT / "functions" / "ingest-game-event" / "index.ts",
        KIT_ROOT / "functions" / "ingest-game-event" / "package.json",
        KIT_ROOT / "iap" / "verify-iap-jwt.ts",
        KIT_ROOT / "scripts" / "bootstrap-gcp-free-tier.sh",
    ]
    for path in expected:
        assert path.is_file() and path.stat().st_size > 0, str(path)

    pkg = json.loads((KIT_ROOT / "functions" / "ingest-game-event" / "package.json").read_text(encoding="utf-8"))
    deploy_cmd = pkg["scripts"]["deploy"]
    assert "--gen2" in deploy_cmd
    assert "--runtime=nodejs22" in deploy_cmd
    assert "--max-instances=5" in deploy_cmd

    sh_text = (KIT_ROOT / "scripts" / "bootstrap-gcp-free-tier.sh").read_text(encoding="utf-8")
    assert "--dry-run" in sh_text
    assert "gcloud container clusters create" not in sh_text
    assert "gcloud compute instances create" not in sh_text

    iap_text = (KIT_ROOT / "iap" / "verify-iap-jwt.ts").read_text(encoding="utf-8")
    assert "verifySignedJwtWithCertsAsync" in iap_text
    assert "IAP_AUDIENCE" in iap_text

    sql_text = (KIT_ROOT / "bigquery" / "schema_and_bqml_baseline.sql").read_text(encoding="utf-8")
    assert "PARTITION BY DATE(event_ts)" in sql_text
    assert "gse_analytics.team_game_features" in sql_text

    # No hardcoded local paths, secrets, or em-dashes
    for path in expected:
        raw = path.read_text(encoding="utf-8")
        assert "\u2014" not in raw
        host_bs = "\\".join(["Users", "Garrett"])
        host_fs = "/".join(["Users", "Garrett"])
        assert host_bs not in raw and host_fs not in raw
        assert not re.search(r"sk_live_|AIza[0-9A-Za-z_-]{35}", raw)
