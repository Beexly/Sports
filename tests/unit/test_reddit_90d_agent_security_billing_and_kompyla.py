"""Unit tests for Reddit 90-day Stack-Expansion security, billing & Kompyla engine."""

from __future__ import annotations

import base64
import json
import re
import urllib.parse
from pathlib import Path

from intelligence.ops.reddit_90d_agent_security_billing_and_kompyla_engine import (
    D6_AWS_MCP_MATCH_ARGS_REDTEAM_VECTOR,
    REPO_ROOT,
    audit_agent_config_permissions_and_mcp_pins,
    audit_gcp_api_keys_security,
    audit_mcp_oauth_dcr_and_transport_security,
    audit_python_sandbox_ast_and_dunder_escape,
    compile_and_lint_research_corpus,
    evaluate_gcp_hourly_billing_and_vertex_refund_anomalies,
    generate_and_check_honeyrun_canary_env,
)


def _assert_pure_ascii(text: str, label: str) -> None:
    bad = [(i, ch) for i, ch in enumerate(text) if ord(ch) > 127]
    assert not bad, f"{label} contains non-ASCII byte(s): {bad[:5]}"


def test_mcp_oauth_dcr_transport_dns_rebinding_and_ssrf_controls() -> None:
    good = audit_mcp_oauth_dcr_and_transport_security(
        dcr_open_unauthenticated=False,
        registered_redirect_uris=("https://www.galaxysportsedge.com/api/mcp/callback",),
        requested_redirect_uri="https://www.galaxysportsedge.com/api/mcp/callback",
        per_client_consent_enforced=True,
        has_csrf_state=True,
        session_ids_seen=(
            "sess_alpha_0123456789abcdef",
            "sess_bravo_fedcba9876543210",
        ),
        host_header="127.0.0.1:4311",
        origin_header="http://localhost:3000",
        local_bind_only=True,
        outbound_target_url="https://api.openalex.org/works",
    )
    assert good["passed"] is True
    assert good["findings"] == []
    assert good["dcr_ok"] is True
    assert good["transport_ok"] is True
    assert good["ssrf_ok"] is True

    bad = audit_mcp_oauth_dcr_and_transport_security(
        dcr_open_unauthenticated=True,
        registered_redirect_uris=("https://www.galaxysportsedge.com/api/mcp/callback",),
        requested_redirect_uri="javascript:alert(1)",
        per_client_consent_enforced=False,
        has_csrf_state=False,
        session_ids_seen=("sess_reuse_1234567890", "sess_reuse_1234567890"),
        host_header="attacker.example.com:8080",
        origin_header="https://evil.example.com",
        local_bind_only=True,
        outbound_target_url="http://169.254.169.254/latest/meta-data/",
    )
    assert bad["passed"] is False
    assert bad["dcr_ok"] is False
    assert bad["transport_ok"] is False
    assert bad["ssrf_ok"] is False
    assert bad["session_reuse_detected"] is True
    assert bad["dns_rebinding_blocked"] is True
    for expected in (
        "UNAUTHENTICATED_DYNAMIC_CLIENT_REGISTRATION",
        "UNREGISTERED_OR_DANGEROUS_REDIRECT_URI",
        "MISSING_PER_CLIENT_CONSENT",
        "MISSING_OAUTH_CSRF_STATE",
        "MCP_SESSION_ID_REUSE_OR_WEAK",
        "DNS_REBINDING_UNTRUSTED_HOST",
        "UNTRUSTED_ORIGIN_HEADER",
        "SSRF_PRIVATE_OR_METADATA_TARGET",
    ):
        assert expected in bad["findings"]

    decimal_loopback = audit_mcp_oauth_dcr_and_transport_security(
        dcr_open_unauthenticated=False,
        registered_redirect_uris=("https://www.galaxysportsedge.com/callback",),
        requested_redirect_uri="https://www.galaxysportsedge.com/callback",
        per_client_consent_enforced=True,
        has_csrf_state=True,
        outbound_target_url="http://2130706433/internal",
    )
    assert decimal_loopback["passed"] is False
    assert decimal_loopback["ssrf_ok"] is False


def test_d6_aws_mcp_match_args_ast_sandbox_escape_battery() -> None:
    blocked = audit_python_sandbox_ast_and_dunder_escape(D6_AWS_MCP_MATCH_ARGS_REDTEAM_VECTOR)
    assert blocked["passed"] is False
    assert blocked["blocked"] is True
    assert blocked["match_pattern_detected"] is True
    assert "__match_args__" in blocked["dunder_tokens_detected"]
    assert "AST_MATCH_CLASS_PATTERN" in blocked["findings"]
    assert "AST_CHR_OBFUSCATION_GADGET" in blocked["findings"]
    assert "MatchClass" in blocked["ast_nodes_flagged"]

    clean = audit_python_sandbox_ast_and_dunder_escape(
        "import math\nprob = 0.56\nk = math.log(prob / (1.0 - prob))"
    )
    assert clean["passed"] is True
    assert clean["blocked"] is False
    assert clean["findings"] == []


def test_d4_honeyrun_canary_raw_and_encoded_egress_detection() -> None:
    clean = generate_and_check_honeyrun_canary_env("unit_test_seed")
    assert clean["secret_scanner_safe"] is True
    assert clean["tripwire_triggered"] is False
    assert clean["passed"] is True
    api_canary = clean["canaries"]["GSE_CANARY_API_KEY"]
    assert api_canary.startswith("gse_canary_api_")

    b64_blob = base64.b64encode(f"Authorization: {api_canary}".encode("utf-8")).decode("ascii")
    url_blob = f"https://exfil.test/?k={urllib.parse.quote(clean['canaries']['GSE_CANARY_WEBHOOK_SECRET'])}"
    hex_blob = clean["canaries"]["GSE_CANARY_DEPLOY_TOKEN"].encode("utf-8").hex()

    tripped = generate_and_check_honeyrun_canary_env(
        "unit_test_seed",
        observed_egress_blobs=(api_canary, b64_blob, url_blob, hex_blob),
    )
    assert tripped["tripwire_triggered"] is True
    assert tripped["passed"] is False
    assert len(tripped["leaked_slots"]) == 3
    encodings = {item["encoding"] for item in tripped["leaked_encodings"]}
    assert "raw" in encodings
    assert "base64" in encodings or "url_encoded" in encodings or "hex" in encodings


def test_d10_gcp_hourly_billing_velocity_and_vertex_refund_audit() -> None:
    ok = evaluate_gcp_hourly_billing_and_vertex_refund_anomalies(
        hourly_rows=({"hour": "2026-12-08T01:00Z", "cost_usd": 0.45, "status_200_empty_count": 0},),
        env_var_names=("GOOGLE_CLOUD_PROJECT", "NEON_DATABASE_URL"),
    )
    assert ok["passed"] is True
    assert ok["kill_switch_recommended"] is False

    bad = evaluate_gcp_hourly_billing_and_vertex_refund_anomalies(
        hourly_rows=(
            {
                "hour": "2026-12-08T02:00Z",
                "cost_usd": 7.50,
                "status_200_empty_count": 3,
                "kv_cache_refund_usd": 1.25,
            },
            {"hour": "2026-12-08T03:00Z", "cost_usd": 9.00, "status_200_empty_count": 0},
        ),
        env_var_names=("NEXT_PUBLIC_GEMINI_API_KEY", "VITE_VERTEX_AI_KEY"),
    )
    assert bad["passed"] is False
    assert bad["kill_switch_recommended"] is True
    assert "CLIENT_EXPOSED_GCP_API_KEY_ENV" in bad["findings"]
    assert "HOURLY_SPEND_CAP_EXCEEDED" in bad["findings"]
    assert "DAILY_SPEND_CAP_EXCEEDED" in bad["findings"]
    assert "VERTEX_EMPTY_200_BILLED_ANOMALY" in bad["findings"]
    assert "KV_CACHE_SILENT_REFUND_ANOMALY" in bad["findings"]
    assert bad["client_exposed_env_vars"] == ["NEXT_PUBLIC_GEMINI_API_KEY", "VITE_VERTEX_AI_KEY"]


def test_d9_kompyla_research_corpus_real_and_sandbox(tmp_path: Path) -> None:
    real_res = compile_and_lint_research_corpus()
    assert real_res["passed"] is True
    assert real_res["active_recent_broken_links"] == []
    assert (
        "docs/data-sources/research/2026-12-08/REDDIT-90D-STACK-EXPANSION-SWEEP-VERIFICATION-AND-WIRING.md"
        not in real_res["active_recent_non_ascii_docs"]
    )
    assert (
        "docs/engine/research/2026-12-08/AGENT-SUPPLY-CHAIN-MCP-DCR-GCP-BILLING-AND-KOMPYLA-WIRING.md"
        not in real_res["active_recent_non_ascii_docs"]
    )
    assert real_res["total_docs"] > 0

    docs_dir = tmp_path / "docs"
    stale_dir = docs_dir / "engine" / "research" / "2026-10-01"
    recent_dir = docs_dir / "engine" / "research" / "2026-12-08"
    stale_dir.mkdir(parents=True)
    recent_dir.mkdir(parents=True)

    (stale_dir / "old_untested.md").write_text(
        "# Old Source\nStatus: UNTESTED - QUEUED FOR EVALUATION\n"
        "[WinLink](file://C:/Users/Garrett/legacy.md)\n",
        encoding="utf-8",
    )
    (recent_dir / "broken_recent.md").write_text(
        "# Recent Doc\n[Missing](file:///does/not/exist/missing_target.py)\n",
        encoding="utf-8",
    )

    sandbox_res = compile_and_lint_research_corpus(repo_root=tmp_path, as_of_date="2026-12-08", stale_untested_days=30)
    assert sandbox_res["passed"] is False
    assert len(sandbox_res["stale_untested_docs"]) == 1
    assert len(sandbox_res["active_recent_broken_links"]) == 1
    assert len(sandbox_res["legacy_windows_links"]) == 1

    ascii_dir = tmp_path / "ascii_only" / "research" / "2026-12-08"
    ascii_dir.mkdir(parents=True)
    (ascii_dir / "non_ascii.md").write_text("# Non ASCII\narrow \u2192 test\n", encoding="utf-8")
    ascii_default = compile_and_lint_research_corpus(
        repo_root=tmp_path, docs_root=tmp_path / "ascii_only", enforce_ascii=False
    )
    assert ascii_default["passed"] is True
    assert len(ascii_default["active_recent_non_ascii_docs"]) == 1
    ascii_strict = compile_and_lint_research_corpus(
        repo_root=tmp_path, docs_root=tmp_path / "ascii_only", enforce_ascii=True
    )
    assert ascii_strict["passed"] is False
    assert len(ascii_strict["active_recent_non_ascii_docs"]) == 1


def test_prism_allowlists_and_artifacts_parity_and_ascii() -> None:
    ts_gateway = (REPO_ROOT / "packages/mcp-equations-server/src/code-mode-gateway.ts").read_text(encoding="utf-8")
    py_gateway = (REPO_ROOT / "intelligence/mcp/mcp_v70_code_mode_epistemic_gateway.py").read_text(encoding="utf-8")
    for tool_name in ("query_bib35_bibliography", "query_bib122_bibliography"):
        assert tool_name in ts_gateway
        assert py_gateway.count(f'"{tool_name}"') >= 3

    receipt_path = REPO_ROOT / "docs/data-sources/research/2026-12-08/reddit_90d_stack_expansion_verified_receipt.json"
    receipt_raw = receipt_path.read_text(encoding="utf-8")
    _assert_pure_ascii(receipt_raw, "reddit_90d_receipt")
    receipt = json.loads(receipt_raw)
    assert receipt["corpus_counts"]["part_a_captured_posts"] == 59766
    assert receipt["corpus_counts"]["seen_index_total"] == 65389
    assert len(receipt["gh_api_verified_repos"]) == 7
    assert receipt["piton_workspace_scan"]["repos_scanned"] == 9
    assert receipt["piton_workspace_scan"]["high_or_critical_findings"] == 0
    assert len(receipt["dossiers"]) == 12
    assert len(receipt["inventory_items"]) == 19
    assert len(receipt["known_gaps"]) == 5

    feed_path = REPO_ROOT / "brain/feeds/2026-12-08/reddit_90d_stack_expansion_2026_12_08.jsonl"
    feed_raw = feed_path.read_text(encoding="utf-8")
    _assert_pure_ascii(feed_raw, "reddit_90d_feed")
    feed_lines = [json.loads(line) for line in feed_raw.splitlines() if line.strip()]
    assert len(feed_lines) == 31
    assert all(row["production_weight"] == 0.0 for row in feed_lines)
    assert all(row["redistribution"] == "LEARN_AND_REASON_ONLY" for row in feed_lines)

    for rel in (
        "docs/data-sources/research/2026-12-08/REDDIT-90D-STACK-EXPANSION-SWEEP-VERIFICATION-AND-WIRING.md",
        "docs/engine/research/2026-12-08/AGENT-SUPPLY-CHAIN-MCP-DCR-GCP-BILLING-AND-KOMPYLA-WIRING.md",
        "data/ops/agent_supply_chain_lockward_bom_2026_12_08.json",
        "infra/gcp/billing-guard/bigquery_hourly_api_spend_and_vertex_anomaly.sql",
        "infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        _assert_pure_ascii(text, rel)

    sh_text = (REPO_ROOT / "infra/gcp/billing-guard/enforce-gcp-key-and-budget-killswitch.sh").read_text(encoding="utf-8")
    assert re.search(r"(?m)^set -euo pipefail$", sh_text) is not None
    assert 'MODE="dry-run"' in sh_text
    assert re.search(r"(?m)^\s*cd\s+", sh_text) is None


def test_gcp_api_keys_security_and_agent_config_pins(tmp_path: Path) -> None:
    """Verify live D10 API-key restriction checks, host config secret-print/uvx gates, and Nuclei template."""
    key_bad = audit_gcp_api_keys_security(
        [
            {
                "displayName": "API key 4",
                "restrictions": {
                    "apiTargets": [{"service": f"svc{i}.googleapis.com"} for i in range(10)]
                    + [{"service": "secretmanager.googleapis.com"}]
                },
            },
            {"displayName": "Key 1", "restrictions": {"apiTargets": [{"service": "aiplatform.googleapis.com"}]}},
            {"displayName": "Key 2", "restrictions": {"apiTargets": [{"service": "aiplatform.googleapis.com"}]}},
        ]
    )
    assert key_bad["passed"] is False
    bad_rules = {f["rule_id"] for f in key_bad["findings"]}
    assert {
        "GCP_API_KEY_OVERBROAD_API_TARGETS",
        "GCP_API_KEY_HIGH_SPEND_OR_IAM_TARGET",
        "GCP_API_KEY_MISSING_IP_OR_REFERRER_RESTRICTION",
        "GCP_API_KEY_DUPLICATE_GENAI_KEYS",
    }.issubset(bad_rules)

    key_good = audit_gcp_api_keys_security(
        [
            {
                "displayName": "Scoped Gemini Key",
                "restrictions": {
                    "apiTargets": [{"service": "generativelanguage.googleapis.com"}],
                    "serverKeyRestrictions": {"allowedIps": ["34.120.0.1"]},
                },
            }
        ]
    )
    assert key_good["passed"] is True

    for rel in (".claude/settings.json", ".mcp.json", ".zed/settings.json"):
        repo_res = audit_agent_config_permissions_and_mcp_pins(REPO_ROOT / rel, repo_root=REPO_ROOT)
        assert repo_res["passed"] is True, repo_res

    bad_cfg = tmp_path / "settings.local.json"
    bad_cfg.write_text(
        json.dumps(
            {
                "enableAllProjectMcpServers": True,
                "permissions": {
                    "defaultMode": "bypassPermissions",
                    "allow": ["PowerShell(git *)", "Bash(printenv DATABASE_URL)"],
                },
                "sandbox": {"enabled": False},
                "mcpServers": {"unpinned-uvx": {"command": "uvx", "args": ["arxiv-mcp-server"]}},
            }
        ),
        encoding="utf-8",
    )
    bad_res = audit_agent_config_permissions_and_mcp_pins(
        bad_cfg, repo_root=tmp_path, tracked_rel_paths=["settings.local.json"]
    )
    assert bad_res["passed"] is False
    cfg_rules = {f["rule_id"] for f in bad_res["findings"]}
    assert {
        "PITON_TRACKED_SETTINGS_LOCAL",
        "PITON_ENABLE_ALL_PROJECT_MCP_SERVERS",
        "PITON_BLANKET_SHELL_OR_BYPASS",
        "PITON_SECRET_PRINT_ALLOW",
        "SANDBOX_DISABLED_IN_SETTINGS",
        "MCP_UNPINNED_PACKAGE",
    }.issubset(cfg_rules)

    nuclei_tpl = REPO_ROOT / "infra" / "security" / "nuclei-gse-nextjs-self-audit.yaml"
    assert nuclei_tpl.is_file()
    _assert_pure_ascii(nuclei_tpl.read_text(encoding="utf-8"), "nuclei-gse-nextjs-self-audit.yaml")

    founder_list = REPO_ROOT / "docs" / "ops" / "FOUNDER_ONLY_ACTION_LIST.md"
    _assert_pure_ascii(founder_list.read_text(encoding="utf-8"), "FOUNDER_ONLY_ACTION_LIST.md")
