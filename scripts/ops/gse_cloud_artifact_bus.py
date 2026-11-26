#!/usr/bin/env python3
"""
Durable Cloud Artifact Bus for GSE Cloud Run Jobs, Local Ops & Cloudflare R2.

Eliminates the ephemeral container disk black-hole: whenever EV scanner, Live Context
Auto-Sync, Pregame Sniper, or Master Connector writes a live JSON snapshot, this module
pushes it to:
  1. GCS Bucket `gs://galaxysportsedge-gse-data/<prefix>/<object_name>`
     - Inside Cloud Run: uses GCE Metadata Server OAuth token + GCS JSON upload API (zero extra deps)
     - Local/Workstation: uses `gcloud storage cp`
  2. Optional Cloudflare R2 / S3 mirror when `CLOUDFLARE_R2_BUCKET` + S3 credentials + `boto3` exist.

Fail-safe by design: local execution never crashes when offline or missing optional buckets.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_GCS_BUCKET = "galaxysportsedge-gse-data"
DEFAULT_GCP_PROJECT = "galaxysportsedge"


def is_cloud_bus_auto_enabled() -> bool:
    """Return True inside Cloud Run or when GSE_CLOUD_BUS_ENABLED is truthy."""
    flag = os.environ.get("GSE_CLOUD_BUS_ENABLED", "").strip().lower()
    if flag in ("1", "true", "yes", "on"):
        return True
    return bool(os.environ.get("K_SERVICE") or os.environ.get("CLOUD_RUN_JOB"))


def _sha256_file(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def _fetch_gcp_metadata_token(timeout: float = 2.0) -> str | None:
    url = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
    req = urllib.request.Request(url, headers={"Metadata-Flavor": "Google"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        token = str(payload.get("access_token") or "").strip()
        return token or None
    except Exception:
        return None


def _upload_gcs_via_metadata_http(
    local_path: Path,
    bucket: str,
    object_path: str,
    content_type: str = "application/json",
    timeout: float = 15.0,
) -> tuple[bool, str]:
    token = _fetch_gcp_metadata_token(timeout=2.0)
    if not token:
        return False, "metadata_token_unavailable"
    encoded_name = urllib.parse.quote(object_path, safe="")
    upload_url = (
        f"https://storage.googleapis.com/upload/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o"
        f"?uploadType=media&name={encoded_name}"
    )
    req = urllib.request.Request(
        upload_url,
        data=local_path.read_bytes(),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300, f"http_{resp.status}"
    except Exception as exc:
        return False, f"gcs_http_error:{type(exc).__name__}"


def _upload_gcs_via_gcloud(
    local_path: Path,
    gcs_uri: str,
    project: str = DEFAULT_GCP_PROJECT,
    timeout: int = 30,
) -> tuple[bool, str]:
    gcloud_exe = shutil.which("gcloud")
    if not gcloud_exe:
        return False, "gcloud_cli_not_found"
    cmd = [gcloud_exe, "storage", "cp", str(local_path), gcs_uri, f"--project={project}", "--quiet"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if proc.returncode == 0:
            return True, "gcloud_storage_cp_ok"
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        return False, f"gcloud_rc_{proc.returncode}:{(err[-1] if err else '')[:120]}"
    except Exception as exc:
        return False, f"gcloud_exc:{type(exc).__name__}"


def _upload_r2_if_configured(local_path: Path, object_path: str) -> tuple[bool, str]:
    bucket = (os.environ.get("CLOUDFLARE_R2_BUCKET") or os.environ.get("GSE_R2_BUCKET") or "").strip()
    endpoint = os.environ.get("AWS_ENDPOINT_URL_S3", "").strip()
    access_key = os.environ.get("AWS_ACCESS_KEY_ID", "").strip()
    secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY", "").strip()
    if not (bucket and endpoint and access_key and secret_key):
        return False, "r2_env_unconfigured"
    try:
        import boto3  # type: ignore[import-not-found]
    except ImportError:
        return False, "boto3_not_installed"
    try:
        client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=os.environ.get("AWS_REGION", "auto"),
        )
        client.upload_file(str(local_path), bucket, object_path, ExtraArgs={"ContentType": "application/json"})
        return True, f"r2_uploaded:{bucket}/{object_path}"
    except Exception as exc:
        return False, f"r2_error:{type(exc).__name__}"


def publish_artifact_to_cloud(
    local_path: Path,
    object_name: str,
    *,
    gcs_bucket: str = DEFAULT_GCS_BUCKET,
    prefix: str = "live",
    project: str = DEFAULT_GCP_PROJECT,
    allow_upload: bool = True,
) -> dict[str, Any]:
    """Publish a local JSON artifact to GCS (and R2 if configured), returning a receipt dict."""
    resolved = Path(local_path).resolve()
    if not resolved.is_file():
        return {
            "ok": False,
            "error": f"missing_local_file:{resolved}",
            "gcs_uploaded": False,
            "r2_uploaded": False,
        }

    digest, size_bytes = _sha256_file(resolved)
    clean_prefix = prefix.strip("/")
    clean_name = object_name.strip("/")
    object_path = f"{clean_prefix}/{clean_name}" if clean_prefix else clean_name
    gcs_uri = f"gs://{gcs_bucket}/{object_path}"

    gcs_ok = False
    gcs_detail = "upload_disabled"
    r2_ok = False
    r2_detail = "upload_disabled"

    if allow_upload:
        gcs_ok, gcs_detail = _upload_gcs_via_metadata_http(resolved, gcs_bucket, object_path)
        if not gcs_ok:
            gcs_ok, gcs_detail = _upload_gcs_via_gcloud(resolved, gcs_uri, project=project)
        r2_ok, r2_detail = _upload_r2_if_configured(resolved, object_path)

    return {
        "schema": "gse.cloud_artifact_receipt.v1",
        "published_at_utc": datetime.now(timezone.utc).isoformat(),
        "local_path": str(resolved),
        "object_path": object_path,
        "gcs_uri": gcs_uri,
        "gcs_uploaded": gcs_ok,
        "gcs_detail": gcs_detail,
        "r2_uploaded": r2_ok,
        "r2_detail": r2_detail,
        "sha256": digest,
        "bytes": size_bytes,
        "ok": gcs_ok or r2_ok or not allow_upload,
    }
