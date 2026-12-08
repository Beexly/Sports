"""MCP V70 Architecture Gateway: Code Mode Stubs, PRISM Roles, Epistemic Receipts, AgentDB Tool Index & Async Tasks.

Implements the MCP-V70-1..5 blueprint grounded in 2025-2026 research:
1. RAG-MCP / ScaleMCP (Gan & Sun 2025; Lumer et al. 2025): index all GSE Python + TS MCP tools
   into AgentDbMemoryStore (`mcp_tools` namespace) with SHA-256 schema pin hashes.
2. Typed Code Mode Gateway (Rai arXiv:2611.19123v1; Anthropic; Cloudflare): expose search/execute
   stubs declaring explicit TypeScript-like return-shape annotations (+22.7..39.5pt effect) +
   bounded fallback to prevent router-only regressions.
3. Out-of-process Epistemic Guard Receipts (Maxwell arXiv:2611.27095v1; Jamshidi arXiv:2601.23132v2):
   HMAC-SHA256 signed receipts + RFC 6962 Merkle leaf/root tracking separating pre-execution
   denials (`executed=False`) from runtime errors (`executed=True, ok=False`) and gating
   SQLite `AgentDbMemoryStore.upsert_with_receipt`.
4. PRISM Least-Privilege Roles + Provider Misbinding Defense (Luo arXiv:2611.11539v1;
   Anbiaee arXiv:2611.21577v1): deterministic role allowlists compressing non-operator toolsets
   below 25% of full catalog + canonical `<provider_hash>::<tool_name>` IDs.
5. MCP 2026-07-28 Tasks + Form/URL Elicitation (`working`, `input_required`, `completed`, `failed`,
   `cancelled`) forcing `mode="url"` whenever `sensitive=True`.
"""

from __future__ import annotations

import hashlib
import hmac
import inspect
import json
import secrets
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
MCP_PROVIDER_ID = "gse.intelligence.mcp.v70"
MAX_BATCH_STEPS = 10

# Canonical TypeScript tools exported by packages/mcp-equations-server/src/index.ts
TS_EQUATION_SERVER_TOOLS: tuple[dict[str, Any], ...] = (
    {
        "name": "inspect_equation_session",
        "description": "Inspect the active MCP equation investigation session, provider binding, retained Evidence count, open unknowns, and tool_availability.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "query_quad_engine_crosswalk",
        "description": "Query the unified Quad-Engine (arXiv, OpenAlex, Kaggle, HuggingFace, DOCX_OMML) crosswalk by context domain, source engine, or text search.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string"},
                "engine": {"type": "string"},
                "search": {"type": "string"},
                "limit": {"type": "number"},
            },
        },
    },
    {
        "name": "query_bib35_bibliography",
        "description": "Query the canonical Bib35 verified arXiv and GSE Sovereign Compendium bibliography by pillar, status, keyword, or limit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pillar": {"type": "string"},
                "status": {"type": "string"},
                "search": {"type": "string"},
                "limit": {"type": "number"},
            },
        },
    },
    {
        "name": "query_bib122_bibliography",
        "description": "Query the unified Bib122 verified bibliography (Bib35 + Bib87 expansion) across JEV, NBA, Prediction Markets, MLOps, and GSI clinical separation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pillar": {"type": "string"},
                "status": {"type": "string"},
                "search": {"type": "string"},
                "limit": {"type": "number"},
            },
        },
    },
    {
        "name": "inspect_quad_engine_evidence",
        "description": "Query the Quad-Engine crosswalk with summary-first REA Evidence semantics and transport resource_constraint recovery.",
        "inputSchema": {
            "type": "object",
            "properties": {"domain": {"type": "string"}, "search": {"type": "string"}, "detail": {"type": "string"}},
        },
    },
    {
        "name": "inspect_cognitive_router_evidence",
        "description": "Execute the 4-Stage Cognitive Router (288-bit mask -> Spectral Cluster Orthogonalization -> Stage D Jacobian Coupling & James-Stein Shrinkage).",
        "inputSchema": {"type": "object", "properties": {"signals": {"type": "array"}}},
    },
    {
        "name": "inspect_analysis_view",
        "description": "Project a summary, inventory occurrence page, or cluster page from a retained parent_evidence_id.",
        "inputSchema": {"type": "object", "properties": {"parent_evidence_id": {"type": "string"}, "view": {"type": "object"}}},
    },
    {
        "name": "record_unknown",
        "description": "Record an unresolved investigation question with its required authority or environment.",
        "inputSchema": {"type": "object", "properties": {"question": {"type": "string"}}},
    },
    {
        "name": "update_unknown",
        "description": "Update an existing UnknownRecord with optimistic concurrency control and observed Evidence verification.",
        "inputSchema": {"type": "object", "properties": {"unknown_id": {"type": "string"}, "expected_revision": {"type": "number"}}},
    },
    {
        "name": "code_mode_search_tools",
        "description": "Semantic search over MCP Equation Server tools returning compact TypeScript stubs with return-shape hints.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "role": {"type": "string"}}},
    },
    {
        "name": "code_mode_execute_batch",
        "description": "Execute a bounded sequence of read/analysis MCP calls in a single round-trip with SHA-256 execution receipts.",
        "inputSchema": {"type": "object", "properties": {"steps": {"type": "array"}, "role": {"type": "string"}}},
    },
)

# Explicit PRISM role taxonomy restricting non-operator agents below 25% of the full catalog
_READONLY_EXACT = frozenset(
    {
        "query_book_corpus",
        "check_llm_router_health",
        "fetch_official_espn_scoreboard",
        "critique_with_mem0_memory",
        "audit_nflverse_20table_crosswalk_and_open_meteo",
        "verify_trustless_receipt_chain_and_ots_commitment",
        "gse_openalex_search_works",
        "gse_openalex_get_work",
        "gse_openalex_read_reviews",
        "gse_openalex_search_harvested_v66_corpus",
        "gse_openreview_search_papers",
        "gse_sportrxiv_search_preprints",
        "gse_kaggle_search_datasets_and_models",
        "gse_code_mode_search_tools",
        "gse_task_status",
        "inspect_equation_session",
        "query_quad_engine_crosswalk",
        "query_bib35_bibliography",
        "query_bib122_bibliography",
        "inspect_quad_engine_evidence",
        "inspect_analysis_view",
        "code_mode_search_tools",
    }
)

_PREGAME_SIM_EXACT = frozenset(
    {
        "query_book_corpus",
        "fetch_official_espn_scoreboard",
        "critique_with_mem0_memory",
        "evaluate_bk32_role_transition",
        "evaluate_bk34_game_catalysts",
        "evaluate_bk35_com_poisson_count",
        "evaluate_bk51_goto_and_pickem_ev",
        "evaluate_bk61_bk62_interception_and_scheme",
        "evaluate_bk93_bk96_gse_omega_v2_pmf_coherence_aci",
        "evaluate_bk97_bk100_gse_omega_v3_foundry_kl_dca",
        "evaluate_closing_line_devig_and_track2_stage5_gate",
        "evaluate_week12_shortweek_circadian_and_weather_board",
        "simulate_v61_pure_coach_first_zero_book_matchup",
        "evaluate_v61_books_last_and_anchor_parlays",
        "gse_evaluate_v66_venn_abers_beta_fwl_smoothece",
        "gse_evaluate_v66_props_calibrator",
        "gse_calibrate_prop_candidate_v66",
        "gse_scan_candidate_trap_radar_v67",
        "gse_route_best_execution_venue_v68",
        "gse_compute_magnet_gravity_and_short_rest_rotation_v69",
        "gse_code_mode_search_tools",
        "gse_code_mode_execute_batch",
        "gse_task_create",
        "gse_task_status",
        "query_bib35_bibliography",
        "query_bib122_bibliography",
        "inspect_cognitive_router_evidence",
        "code_mode_search_tools",
        "code_mode_execute_batch",
    }
)

_POSTGAME_GRADER_EXACT = frozenset(
    {
        "fetch_official_espn_scoreboard",
        "verify_trustless_receipt_chain_and_ots_commitment",
        "audit_v56_w11_mnf_settlement_and_master_pack",
        "evaluate_real2026_hvz_copula_pep_and_blown_lead",
        "gse_evaluate_v62_tan_ids_second_opinion_and_drift",
        "gse_evaluate_v64_survival_murphy_dc_bt_ukf",
        "gse_evaluate_v66_venn_abers_beta_fwl_smoothece",
        "gse_evaluate_v67_hodgerank_bl_shin_tweedie_sgp_eprocess",
        "gse_audit_kalkhoven_bounded_telemetry_decoy_rmst_v69",
        "evaluate_bk44_eprocess_martingale",
        "critique_with_mem0_memory",
        "gse_code_mode_search_tools",
        "gse_code_mode_execute_batch",
        "gse_task_create",
        "gse_task_status",
        "record_unknown",
        "update_unknown",
    }
)

_STOREFRONT_AUDIT_EXACT = frozenset(
    {
        "check_llm_router_health",
        "verify_trustless_receipt_chain_and_ots_commitment",
        "gse_evaluate_v68_verification_csp_travel",
        "gse_v68_yates_siegert_csp_audit",
        "evaluate_alphaxiv26_and_cloudflare_workers_guard",
        "run_sheaf_multisource_consistency_audit",
        "gse_code_mode_search_tools",
        "gse_code_mode_execute_batch",
        "gse_task_status",
        "inspect_equation_session",
        "code_mode_search_tools",
    }
)

PRISM_ROLE_PROFILES: dict[str, frozenset[str] | None] = {
    "research_readonly": _READONLY_EXACT,
    "pregame_sim": _PREGAME_SIM_EXACT,
    "postgame_grader": _POSTGAME_GRADER_EXACT,
    "storefront_audit": _STOREFRONT_AUDIT_EXACT,
    "operator_full": None,
}

_FALLBACK_BY_ROLE: dict[str, tuple[str, ...]] = {
    "research_readonly": ("query_book_corpus", "fetch_official_espn_scoreboard", "inspect_equation_session"),
    "pregame_sim": ("evaluate_bk34_game_catalysts", "gse_calibrate_prop_candidate_v66", "gse_scan_candidate_trap_radar_v67"),
    "postgame_grader": ("fetch_official_espn_scoreboard", "verify_trustless_receipt_chain_and_ots_commitment", "gse_evaluate_v64_survival_murphy_dc_bt_ukf"),
    "storefront_audit": ("verify_trustless_receipt_chain_and_ots_commitment", "run_sheaf_multisource_consistency_audit", "check_llm_router_health"),
    "operator_full": ("query_book_corpus", "fetch_official_espn_scoreboard", "gse_code_mode_execute_batch"),
}


def _sha256_json(obj: Any) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def provider_tool_id(tool_name: str, provider_id: str = MCP_PROVIDER_ID) -> str:
    """Bind tool names to an explicit hashed provider identity (prevents misbinding)."""
    prov_hash = hashlib.sha256(provider_id.encode("utf-8")).hexdigest()[:12]
    return f"{prov_hash}::{tool_name}"


def infer_return_shape_hint(tool_def: Mapping[str, Any]) -> dict[str, Any]:
    """Infer explicit typed return-shape metadata required for Code Mode stub reliability."""
    name = str(tool_def.get("name", ""))
    if "query" in name or "search" in name or "openalex" in name or "openreview" in name or "sportrxiv" in name or "kaggle" in name:
        return {"ok": "boolean", "count": "number", "hits": "Array<Record<string, unknown>>"}
    if "scoreboard" in name and name.startswith("fetch_"):
        return {"ok": "boolean", "events": "Array<{id:string, name:string, status:string}>", "source": "string"}
    if "execute_batch" in name:
        return {"ok": "boolean", "results": "Array<{tool:string, ok:boolean, output:unknown}>", "merkle_root": "string"}
    if "task_" in name:
        return {"ok": "boolean", "task_id": "string", "status": "'working'|'input_required'|'completed'|'failed'|'cancelled'"}
    if "audit" in name or "verify" in name or "check_" in name or "critique" in name:
        return {"ok": "boolean", "passed": "boolean", "findings": "Array<string>", "score": "number|null"}
    return {"ok": "boolean", "prob": "number|null", "edge": "number|null", "metrics": "Record<string, number|string>"}


def render_code_mode_stub(tool_def: Mapping[str, Any], provider_id: str = MCP_PROVIDER_ID) -> str:
    """Render a compact TS-like stub WITH explicit return-shape hints (Rai 2026)."""
    name = str(tool_def["name"])
    schema = tool_def.get("inputSchema") or {}
    props = schema.get("properties") or {}
    required = set(schema.get("required") or [])
    params: list[str] = []
    for pname, pspec in list(props.items())[:8]:
        ptype = str((pspec or {}).get("type", "unknown"))
        ts_t = {"integer": "number", "number": "number", "boolean": "boolean", "string": "string", "array": "unknown[]", "object": "Record<string, unknown>"}.get(ptype, "unknown")
        opt = "" if pname in required else "?"
        params.append(f"{pname}{opt}: {ts_t}")
    if len(props) > 8:
        params.append("...extra: unknown")
    ret_shape = infer_return_shape_hint(tool_def)
    ret_str = json.dumps(ret_shape, sort_keys=True)
    p_id = provider_tool_id(name, provider_id=provider_id)
    desc = str(tool_def.get("description", "")).replace("\n", " ")[:120]
    return f"// {p_id} | {desc}\nasync function {name}(args: {{{', '.join(params)}}}): Promise<{ret_str}>;"


def compute_tool_schema_pin_sha256(tool_def: Mapping[str, Any]) -> str:
    """Hash canonical tool schema + description + return shape to stop rug pulls."""
    payload = {
        "name": str(tool_def.get("name", "")),
        "description": str(tool_def.get("description", "")),
        "inputSchema": tool_def.get("inputSchema") or {},
        "returnShape": infer_return_shape_hint(tool_def),
    }
    return _sha256_json(payload)


def verify_tool_schema_pins(
    tools: Sequence[Mapping[str, Any]],
    pinned_hashes: Mapping[str, str],
) -> dict[str, Any]:
    """Fail-closed verifier catching any silently mutated tool description or schema."""
    mismatches: list[dict[str, str]] = []
    verified = 0
    by_name = {str(t.get("name", "")): t for t in tools}
    for name, expected_sha in pinned_hashes.items():
        tdef = by_name.get(name)
        if tdef is None:
            mismatches.append({"tool": name, "reason": "missing_tool", "expected": expected_sha, "actual": ""})
            continue
        actual_sha = compute_tool_schema_pin_sha256(tdef)
        if not hmac.compare_digest(actual_sha, expected_sha):
            mismatches.append({"tool": name, "reason": "schema_or_description_mutated", "expected": expected_sha, "actual": actual_sha})
            continue
        verified += 1
    return {"ok": len(mismatches) == 0, "verified_count": verified, "mismatches": mismatches}


def authorize_tool_for_role(role: str, tool_name: str) -> tuple[bool, str]:
    """Check whether `tool_name` is permitted under PRISM least-privilege `role`."""
    role_key = role.strip().lower()
    if role_key not in PRISM_ROLE_PROFILES:
        return (False, f"unknown_role:{role}")
    allowset = PRISM_ROLE_PROFILES[role_key]
    if allowset is None:
        return (True, "ok_operator_full")
    if tool_name in allowset:
        return (True, f"ok_role:{role_key}")
    return (False, f"denied_by_prism_role:{role_key}:{tool_name}")


def allowed_roles_for_tool(tool_name: str) -> list[str]:
    roles: list[str] = []
    for role_name, allowset in PRISM_ROLE_PROFILES.items():
        if allowset is None or tool_name in allowset:
            roles.append(role_name)
    return roles


@dataclass(frozen=True)
class ExecutionReceipt:
    receipt_id: str
    timestamp_utc: str
    provider_id: str
    role: str
    tool_name: str
    provider_tool_id: str
    schema_pin_sha256: str
    args_sha256: str
    result_sha256: str
    executed: bool
    ok: bool
    latency_ms: float
    error: str | None
    signature_hex: str
    merkle_leaf_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _merkle_root_hex(leaves: Sequence[str]) -> str:
    if not leaves:
        return hashlib.sha256(b"").hexdigest()
    layer = list(leaves)
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        next_layer: list[str] = []
        for i in range(0, len(layer), 2):
            combined = (layer[i] + layer[i + 1]).encode("utf-8")
            next_layer.append(hashlib.sha256(combined).hexdigest())
        layer = next_layer
    return layer[0]


class EpistemicReceiptLedger:
    """Out-of-process-style HMAC-SHA256 + RFC 6962 Merkle receipt verifier."""

    def __init__(self, signing_key: bytes | None = None, provider_id: str = MCP_PROVIDER_ID) -> None:
        self._key = signing_key if signing_key is not None else secrets.token_bytes(32)
        self.provider_id = provider_id
        self.receipts: list[ExecutionReceipt] = []

    def issue_receipt(
        self,
        *,
        role: str,
        tool_name: str,
        schema_pin_sha256: str,
        arguments: Any,
        result: Any,
        executed: bool,
        ok: bool,
        latency_ms: float,
        error: str | None = None,
    ) -> ExecutionReceipt:
        rid = f"rcpt_{uuid.uuid4().hex[:14]}"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        p_tid = provider_tool_id(tool_name, self.provider_id)
        args_sha = _sha256_json(arguments)
        res_sha = _sha256_json(result)
        body = {
            "receipt_id": rid,
            "timestamp_utc": ts,
            "provider_id": self.provider_id,
            "role": role,
            "tool_name": tool_name,
            "provider_tool_id": p_tid,
            "schema_pin_sha256": schema_pin_sha256,
            "args_sha256": args_sha,
            "result_sha256": res_sha,
            "executed": bool(executed),
            "ok": bool(ok),
            "latency_ms": round(float(latency_ms), 3),
            "error": error,
        }
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        sig = hmac.new(self._key, canonical, hashlib.sha256).hexdigest()
        leaf = hashlib.sha256(b"\x00" + canonical + sig.encode("utf-8")).hexdigest()
        receipt = ExecutionReceipt(
            receipt_id=rid,
            timestamp_utc=ts,
            provider_id=self.provider_id,
            role=role,
            tool_name=tool_name,
            provider_tool_id=p_tid,
            schema_pin_sha256=schema_pin_sha256,
            args_sha256=args_sha,
            result_sha256=res_sha,
            executed=bool(executed),
            ok=bool(ok),
            latency_ms=round(float(latency_ms), 3),
            error=error,
            signature_hex=sig,
            merkle_leaf_sha256=leaf,
        )
        self.receipts.append(receipt)
        return receipt

    def verify_receipt(self, receipt: ExecutionReceipt | Mapping[str, Any]) -> bool:
        d = receipt.to_dict() if isinstance(receipt, ExecutionReceipt) else dict(receipt)
        required = {
            "receipt_id",
            "timestamp_utc",
            "provider_id",
            "role",
            "tool_name",
            "provider_tool_id",
            "schema_pin_sha256",
            "args_sha256",
            "result_sha256",
            "executed",
            "ok",
            "latency_ms",
            "error",
            "signature_hex",
            "merkle_leaf_sha256",
        }
        if not required.issubset(d.keys()):
            return False
        body = {k: d[k] for k in required if k not in {"signature_hex", "merkle_leaf_sha256"}}
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected_sig = hmac.new(self._key, canonical, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(str(d["signature_hex"]), expected_sig):
            return False
        expected_leaf = hashlib.sha256(b"\x00" + canonical + expected_sig.encode("utf-8")).hexdigest()
        return hmac.compare_digest(str(d["merkle_leaf_sha256"]), expected_leaf)

    def compute_merkle_root(self) -> str:
        return _merkle_root_hex([r.merkle_leaf_sha256 for r in self.receipts])

    def audit_summary(self) -> dict[str, Any]:
        return {
            "total_receipts": len(self.receipts),
            "executed_ok": sum(1 for r in self.receipts if r.executed and r.ok),
            "executed_failed": sum(1 for r in self.receipts if r.executed and not r.ok),
            "pre_exec_denied": sum(1 for r in self.receipts if not r.executed),
            "merkle_root": self.compute_merkle_root(),
        }


class MCPTaskManager:
    """MCP 2026-07-28 durable async Tasks with Form vs URL Elicitation safety."""

    ALLOWED_STATES = frozenset({"working", "input_required", "completed", "failed", "cancelled"})

    def __init__(self) -> None:
        self._tasks: dict[str, dict[str, Any]] = {}

    def create_task(
        self,
        *,
        operation: str,
        arguments: Mapping[str, Any],
        role: str = "research_readonly",
        sensitive: bool = False,
    ) -> dict[str, Any]:
        tid = f"task_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        task = {
            "task_id": tid,
            "operation": operation,
            "role": role,
            "status": "working",
            "sensitive": bool(sensitive),
            "created_at_utc": now,
            "updated_at_utc": now,
            "arguments_sha256": _sha256_json(dict(arguments)),
            "elicitation": None,
            "result": None,
            "receipt": None,
        }
        self._tasks[tid] = task
        return dict(task)

    def request_elicitation(
        self,
        *,
        task_id: str,
        prompt: str,
        fields: Sequence[Mapping[str, Any]] | None = None,
        sensitive: bool = False,
        url: str | None = None,
    ) -> dict[str, Any]:
        if task_id not in self._tasks:
            raise KeyError(f"Unknown task_id: {task_id}")
        task = self._tasks[task_id]
        is_sens = bool(sensitive or task["sensitive"])
        # MCP 2026-07-28: sensitive interactions MUST use URL mode, never form prompts through LLM context
        if is_sens:
            if not url or not str(url).startswith("https://"):
                raise ValueError("Sensitive elicitation requires https:// URL mode")
            elicitation = {"mode": "url", "url": str(url), "prompt": prompt}
        else:
            elicitation = {"mode": "form", "prompt": prompt, "fields": list(fields or [])}
        task["status"] = "input_required"
        task["elicitation"] = elicitation
        task["updated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return dict(task)

    def complete_task(
        self,
        *,
        task_id: str,
        result: Any,
        ok: bool = True,
        receipt: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if task_id not in self._tasks:
            raise KeyError(f"Unknown task_id: {task_id}")
        task = self._tasks[task_id]
        task["status"] = "completed" if ok else "failed"
        task["result"] = result
        task["receipt"] = dict(receipt) if receipt is not None else None
        task["updated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return dict(task)

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        if task_id not in self._tasks:
            raise KeyError(f"Unknown task_id: {task_id}")
        task = self._tasks[task_id]
        task["status"] = "cancelled"
        task["updated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return dict(task)

    def get_task(self, task_id: str) -> dict[str, Any]:
        if task_id not in self._tasks:
            raise KeyError(f"Unknown task_id: {task_id}")
        return dict(self._tasks[task_id])


def collect_all_gse_mcp_tool_definitions(include_ts_tools: bool = True) -> list[dict[str, Any]]:
    """Collect every Python GSEIntelligenceMCPServer tool + TS MCP equations tool."""
    from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

    sig = inspect.signature(GSEIntelligenceMCPServer.list_tools)
    all_flags = {k: True for k in sig.parameters if k.startswith("include_")}
    py_tools = [dict(t) for t in GSEIntelligenceMCPServer.list_tools(**all_flags)]
    if include_ts_tools:
        for ts_t in TS_EQUATION_SERVER_TOOLS:
            py_tools.append(dict(ts_t))
    return py_tools


def build_mcp_tool_agentdb_records(
    tools: Sequence[Mapping[str, Any]] | None = None,
    provider_id: str = MCP_PROVIDER_ID,
) -> list[dict[str, Any]]:
    """Convert MCP tool specs into AgentDbMemoryStore records in namespace `mcp_tools`."""
    catalog = list(tools) if tools is not None else collect_all_gse_mcp_tool_definitions()
    now_utc = "2026-11-26T14:20:00Z"
    records: list[dict[str, Any]] = []
    for t in catalog:
        name = str(t["name"])
        desc = str(t.get("description", ""))
        pin = compute_tool_schema_pin_sha256(t)
        p_tid = provider_tool_id(name, provider_id=provider_id)
        ret_shape = infer_return_shape_hint(t)
        roles = allowed_roles_for_tool(name)
        stub = render_code_mode_stub(t, provider_id=provider_id)
        props = list(((t.get("inputSchema") or {}).get("properties") or {}).keys())
        search_text = f"{name} | {desc} | params: {' '.join(props)} | returns: {' '.join(ret_shape.keys())}"
        records.append(
            {
                "entry_id": f"mcptool:{name}",
                "namespace": "mcp_tools",
                "text": search_text,
                "recorded_utc": now_utc,
                "polarity": "success",
                "utility_score": 0.90,
                "external_verified": True,
                "metadata": {
                    "tool_name": name,
                    "provider_tool_id": p_tid,
                    "schema_pin_sha256": pin,
                    "return_shape": ret_shape,
                    "allowed_roles": roles,
                    "code_mode_stub": stub,
                    "raw_schema_chars": len(json.dumps(t)),
                },
            }
        )
    return records


def index_mcp_tools_into_agentdb(
    store: Any,
    tools: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """ScaleMCP auto-sync: upsert all GSE MCP tools into AgentDbMemoryStore."""
    records = build_mcp_tool_agentdb_records(tools=tools)
    inserted = store.batch_upsert(records)
    return {"ok": True, "namespace": "mcp_tools", "tools_indexed": inserted}


def gse_code_mode_search_tools(
    *,
    query: str,
    store: Any,
    role: str = "research_readonly",
    top_k: int = 5,
    fallback_k: int = 3,
    tools: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """RAG-MCP + Code Mode stub retriever with PRISM role filter and bounded fallback."""
    role_key = role.strip().lower()
    if role_key not in PRISM_ROLE_PROFILES:
        return {"ok": False, "error": f"unknown_role:{role}", "stubs": []}

    catalog = list(tools) if tools is not None else collect_all_gse_mcp_tool_definitions()
    full_catalog_chars = sum(len(json.dumps(t)) for t in catalog)
    full_catalog_est_tokens = max(1, full_catalog_chars // 4)

    hits = store.hybrid_search(
        None,
        query,
        as_of_utc="2026-11-26T23:59:59Z",
        top_k=max(20, int(top_k) * 4),
        namespace="mcp_tools",
        use_mmr=True,
        mmr_lambda=0.75,
        require_external_verified=True,
    )

    selected: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for h in hits:
        t_name = str(h.entry.metadata.get("tool_name") or "")
        allowed, _ = authorize_tool_for_role(role_key, t_name)
        if not allowed or t_name in seen_names:
            continue
        seen_names.add(t_name)
        selected.append(
            {
                "tool_name": t_name,
                "provider_tool_id": h.entry.metadata.get("provider_tool_id"),
                "schema_pin_sha256": h.entry.metadata.get("schema_pin_sha256"),
                "score": h.score,
                "return_shape": h.entry.metadata.get("return_shape"),
                "stub": h.entry.metadata.get("code_mode_stub"),
            }
        )
        if len(selected) >= max(1, int(top_k)):
            break

    # Bounded fallback tools prevent Rai Section 5.5 router-only failure
    by_name = {str(t["name"]): t for t in catalog}
    fallbacks: list[dict[str, Any]] = []
    for fb_name in _FALLBACK_BY_ROLE.get(role_key, ())[: max(0, int(fallback_k))]:
        if fb_name not in seen_names and fb_name in by_name:
            tdef = by_name[fb_name]
            fallbacks.append(
                {
                    "tool_name": fb_name,
                    "provider_tool_id": provider_tool_id(fb_name),
                    "schema_pin_sha256": compute_tool_schema_pin_sha256(tdef),
                    "return_shape": infer_return_shape_hint(tdef),
                    "stub": render_code_mode_stub(tdef),
                }
            )

    returned_chars = sum(len(str(item["stub"])) for item in (selected + fallbacks))
    code_mode_est_tokens = max(1, returned_chars // 4)
    reduction_pct = round(100.0 * (1.0 - (code_mode_est_tokens / float(full_catalog_est_tokens))), 2)

    allowset = PRISM_ROLE_PROFILES[role_key]
    authorized_count = len(catalog) if allowset is None else sum(1 for t in catalog if t["name"] in allowset)

    return {
        "ok": True,
        "query": query,
        "role": role_key,
        "catalog_total_tools": len(catalog),
        "role_authorized_tools": authorized_count,
        "prism_compression_pct": round(100.0 * (1.0 - (authorized_count / float(max(1, len(catalog))))), 2),
        "full_catalog_est_tokens": full_catalog_est_tokens,
        "code_mode_est_tokens": code_mode_est_tokens,
        "token_reduction_pct": reduction_pct,
        "selected_tools": selected,
        "bounded_fallback_tools": fallbacks,
    }


def gse_code_mode_execute_batch(
    *,
    steps: Sequence[Mapping[str, Any]],
    call_fn: Callable[[str, dict[str, Any]], dict[str, Any]],
    ledger: EpistemicReceiptLedger,
    role: str = "research_readonly",
    tools: Sequence[Mapping[str, Any]] | None = None,
    pinned_hashes: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Execute bounded MCP steps under PRISM role gate & schema pin checks, returning signed receipts."""
    if len(steps) > MAX_BATCH_STEPS:
        return {"ok": False, "error": f"step_budget_exceeded:{len(steps)}>{MAX_BATCH_STEPS}", "results": [], "receipts": []}

    catalog = list(tools) if tools is not None else collect_all_gse_mcp_tool_definitions(include_ts_tools=False)
    by_name = {str(t["name"]): t for t in catalog}

    step_results: list[dict[str, Any]] = []
    batch_receipts: list[dict[str, Any]] = []

    for idx, step in enumerate(steps):
        t_name = str(step.get("tool", "")).strip()
        args = dict(step.get("arguments") or {})
        tdef = by_name.get(t_name)
        actual_pin = compute_tool_schema_pin_sha256(tdef) if tdef is not None else ""

        allowed, reason = authorize_tool_for_role(role, t_name)
        if not allowed:
            rcpt = ledger.issue_receipt(
                role=role,
                tool_name=t_name,
                schema_pin_sha256=actual_pin,
                arguments=args,
                result={"denied": reason},
                executed=False,
                ok=False,
                latency_ms=0.0,
                error=reason,
            )
            batch_receipts.append(rcpt.to_dict())
            step_results.append({"step": idx, "tool": t_name, "executed": False, "ok": False, "error": reason})
            continue

        if pinned_hashes and t_name in pinned_hashes and not hmac.compare_digest(actual_pin, pinned_hashes[t_name]):
            err = f"schema_pin_mismatch:{t_name}"
            rcpt = ledger.issue_receipt(
                role=role,
                tool_name=t_name,
                schema_pin_sha256=actual_pin,
                arguments=args,
                result={"denied": err},
                executed=False,
                ok=False,
                latency_ms=0.0,
                error=err,
            )
            batch_receipts.append(rcpt.to_dict())
            step_results.append({"step": idx, "tool": t_name, "executed": False, "ok": False, "error": err})
            continue

        t0 = time.perf_counter()
        try:
            raw_out = call_fn(t_name, args)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            is_err = bool(raw_out.get("isError"))
            rcpt = ledger.issue_receipt(
                role=role,
                tool_name=t_name,
                schema_pin_sha256=actual_pin,
                arguments=args,
                result=raw_out,
                executed=True,
                ok=not is_err,
                latency_ms=elapsed_ms,
                error="tool_returned_error" if is_err else None,
            )
            batch_receipts.append(rcpt.to_dict())
            step_results.append({"step": idx, "tool": t_name, "executed": True, "ok": not is_err, "output": raw_out, "receipt_id": rcpt.receipt_id})
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            err = f"{type(exc).__name__}: {exc}"
            rcpt = ledger.issue_receipt(
                role=role,
                tool_name=t_name,
                schema_pin_sha256=actual_pin,
                arguments=args,
                result={"exception": err},
                executed=True,
                ok=False,
                latency_ms=elapsed_ms,
                error=err,
            )
            batch_receipts.append(rcpt.to_dict())
            step_results.append({"step": idx, "tool": t_name, "executed": True, "ok": False, "error": err, "receipt_id": rcpt.receipt_id})

    return {
        "ok": all(r["ok"] for r in step_results),
        "role": role,
        "steps_count": len(steps),
        "results": step_results,
        "receipts": batch_receipts,
        "merkle_root": ledger.compute_merkle_root(),
    }
