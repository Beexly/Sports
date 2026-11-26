#!/usr/bin/env python3
"""
GSE Sovereign Snowflake Key-Pair JWT, SQL REST API v2 & Cortex AI Bridge.

Connects to `suwqeou-ug17964.snowflakecomputing.com` ($400.00 live trial balance
through 2026-12-26) using strictly passwordless RSA-2048 Key-Pair JWTs (`KEYPAIR_JWT`),
with zero secrets stored in the repository.

Capabilities:
  1. RFC 7519 RS256 Key-Pair JWT minting (`<ORG>-<ACCOUNT>.<USER>.SHA256:<FP>`).
  2. Snowflake SQL REST API v2 (`/api/v2/statements`) parameterized execution on
     60s auto-suspending `GSE_SOVEREIGN_WH` (`STATEMENT_TIMEOUT_IN_SECONDS = 300`).
  3. Snowflake Cortex REST Inference (`/api/v2/cortex/inference:complete`) routing
     synthesis/audit tasks onto `$400` Snowflake credits ($0 cash burn).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

DEFAULT_SNOWFLAKE_ACCOUNT = "suwqeou-ug17964"
DEFAULT_SNOWFLAKE_USER = "GSE_SOVEREIGN_AGENT"
DEFAULT_SNOWFLAKE_ROLE = "GSE_SOVEREIGN_ROLE"
DEFAULT_SNOWFLAKE_WAREHOUSE = "GSE_SOVEREIGN_WH"
DEFAULT_SNOWFLAKE_DATABASE = "GSE_SOVEREIGN_DB"
DEFAULT_SNOWFLAKE_SCHEMA = "CALIBRATION"
DEFAULT_PRIVATE_KEY_PATH = Path.home() / ".snowflake" / "gse_snowflake_rsa_key.p8"

SANCTIONED_CORTEX_MODELS = (
    "llama3.3-70b",
    "claude-3-5-sonnet",
    "deepseek-r1",
    "mistral-large2",
    "snowflake-arctic",
)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def compute_public_key_sha256_fp(private_key: rsa.RSAPrivateKey) -> str:
    """Compute Snowflake's canonical `SHA256:<base64>` SPKI DER fingerprint."""
    pub_der = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    digest_b64 = base64.b64encode(hashlib.sha256(pub_der).digest()).decode("ascii")
    return f"SHA256:{digest_b64}"


def mint_snowflake_keypair_jwt(
    account: str = DEFAULT_SNOWFLAKE_ACCOUNT,
    user: str = DEFAULT_SNOWFLAKE_USER,
    private_key_pem: bytes | None = None,
    private_key_path: Path = DEFAULT_PRIVATE_KEY_PATH,
    now_epoch: int | None = None,
    ttl_seconds: int = 3540,
) -> dict[str, str]:
    """Mint a short-lived RS256 Snowflake `KEYPAIR_JWT` bearer token."""
    pem_bytes = private_key_pem if private_key_pem is not None else private_key_path.read_bytes()
    key = serialization.load_pem_private_key(pem_bytes, password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise TypeError("Snowflake key-pair authentication requires an RSA private key")

    acct_norm = account.strip().upper().replace(".", "-")
    user_norm = user.strip().upper()
    qualified_user = f"{acct_norm}.{user_norm}"
    fp = compute_public_key_sha256_fp(key)
    iat = int(time.time()) if now_epoch is None else int(now_epoch)
    exp = iat + max(60, min(3540, int(ttl_seconds)))

    header = {"alg": "RS256", "typ": "JWT"}
    payload = {
        "iss": f"{qualified_user}.{fp}",
        "sub": qualified_user,
        "iat": iat,
        "exp": exp,
    }
    signing_input = f"{_b64url(json.dumps(header, separators=(',', ':')).encode())}.{_b64url(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = key.sign(
        signing_input.encode("ascii"),
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    return {
        "jwt": f"{signing_input}.{_b64url(signature)}",
        "public_key_fp": fp,
        "qualified_user": qualified_user,
        "host": f"{account.strip().lower()}.snowflakecomputing.com",
    }


class GSESnowflakeSovereignClient:
    """Zero-secret RSA Key-Pair client for Snowflake SQL API v2 and Cortex Inference."""

    def __init__(
        self,
        account: str | None = None,
        user: str | None = None,
        role: str = DEFAULT_SNOWFLAKE_ROLE,
        warehouse: str = DEFAULT_SNOWFLAKE_WAREHOUSE,
        database: str = DEFAULT_SNOWFLAKE_DATABASE,
        schema: str = DEFAULT_SNOWFLAKE_SCHEMA,
        private_key_path: Path = DEFAULT_PRIVATE_KEY_PATH,
        private_key_pem: bytes | None = None,
        transport: Callable[[str, dict[str, str], dict[str, Any], float], dict[str, Any]] | None = None,
    ) -> None:
        self.account = (account or os.environ.get("SNOWFLAKE_ACCOUNT") or DEFAULT_SNOWFLAKE_ACCOUNT).strip()
        self.user = (user or os.environ.get("SNOWFLAKE_USER") or DEFAULT_SNOWFLAKE_USER).strip()
        self.role = role
        self.warehouse = warehouse
        self.database = database
        self.schema = schema
        self.private_key_path = private_key_path
        self.private_key_pem = private_key_pem
        self.transport = transport or self._urllib_json_post

    @property
    def base_url(self) -> str:
        return f"https://{self.account.lower()}.snowflakecomputing.com"

    def _auth_headers(self) -> dict[str, str]:
        tok = mint_snowflake_keypair_jwt(
            account=self.account,
            user=self.user,
            private_key_pem=self.private_key_pem,
            private_key_path=self.private_key_path,
        )
        return {
            "Authorization": f"Bearer {tok['jwt']}",
            "X-Snowflake-Authorization-Token-Type": "KEYPAIR_JWT",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "gse-sovereign-engine/1.0",
        }

    @staticmethod
    def _urllib_json_post(
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
        timeout_sec: float,
    ) -> dict[str, Any]:
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def execute_sql(
        self,
        statement: str,
        bindings: dict[str, dict[str, Any]] | None = None,
        timeout_sec: int = 60,
    ) -> dict[str, Any]:
        """Execute parameterized SQL via Snowflake SQL REST API v2 (`/api/v2/statements`)."""
        body: dict[str, Any] = {
            "statement": statement,
            "timeout": max(5, min(300, int(timeout_sec))),
            "database": self.database,
            "schema": self.schema,
            "warehouse": self.warehouse,
            "role": self.role,
        }
        if bindings:
            body["bindings"] = bindings
        return self.transport(
            f"{self.base_url}/api/v2/statements",
            self._auth_headers(),
            body,
            float(timeout_sec) + 5.0,
        )

    def cortex_complete(
        self,
        messages: list[dict[str, str]],
        model: str = "llama3.3-70b",
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout_sec: float = 45.0,
    ) -> dict[str, Any]:
        """Invoke Snowflake Cortex REST Inference (`/api/v2/cortex/inference:complete`)."""
        if model not in SANCTIONED_CORTEX_MODELS:
            raise ValueError(f"Unsupported Cortex model '{model}'; allowed={SANCTIONED_CORTEX_MODELS}")
        body = {
            "model": model,
            "messages": messages,
            "temperature": float(temperature),
            "max_tokens": int(max_tokens),
            "stream": False,
        }
        return self.transport(
            f"{self.base_url}/api/v2/cortex/inference:complete",
            self._auth_headers(),
            body,
            timeout_sec,
        )


def probe_account_endpoint_reachability(account: str = DEFAULT_SNOWFLAKE_ACCOUNT) -> dict[str, Any]:
    """Read-only unauthenticated probe verifying the Snowflake org-account endpoint is live."""
    url = f"https://{account.strip().lower()}.snowflakecomputing.com/session/authenticator-request"
    req = urllib.request.Request(
        url,
        data=json.dumps({"data": {"ACCOUNT_NAME": account.strip(), "LOGIN_NAME": "probe"}}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return {
                "ok": bool(payload.get("success")),
                "account": account,
                "endpoint": f"https://{account.strip().lower()}.snowflakecomputing.com",
                "http_status": resp.status,
            }
    except urllib.error.HTTPError as exc:
        return {"ok": False, "account": account, "http_status": exc.code, "error": str(exc)}


if __name__ == "__main__":
    print(json.dumps(probe_account_endpoint_reachability(), indent=2))
