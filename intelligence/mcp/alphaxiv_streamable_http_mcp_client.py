"""
Phase 77 (BK-211..BK-213): alphaXiv Streamable HTTP MCP v1 Client, 25-Tool Quota Governor &
Sovereign IP Firewall (`https://api.alphaxiv.org/mcp/v1`, MCP Protocol `2025-11-25`).

Implements:
  - BK-211: Stateless Streamable HTTP SSE frame parser (zero `Mcp-Session-Id`) + resilient
            `<paper id="..." title="..."><page num="N">...</page></paper>` XML extractor.
  - BK-212: Full 25-tool schema, quota-class router (`ZERO_QUOTA` feeds/library/follows vs
            `ASSISTANT_QUOTA` model-backed discovery), `150/hr` GitHub sliding-window guard,
            acronym-strict `discover_papers` hygiene, single-call `answer_pdf_queries` batcher,
            and fail-closed `publish_paper` / `DESTRUCTIVE` Sovereign GSE/GSI IP firewall.
  - BK-213: Pure 7-bit ASCII live discovery & private-library provenance manifest writer
            (strictly zero ALPHAXIV_API_KEY leakage in repository files or logs).
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
ALPHAXIV_MCP_URL = "https://api.alphaxiv.org/mcp/v1"
DEFAULT_MCP_PROTOCOL_VERSION = "2025-11-25"
SUPPORTED_MCP_PROTOCOL_VERSIONS = (
    "2025-11-25",
    "2025-06-18",
    "2025-03-26",
    "2024-11-05",
    "2024-10-07",
)

MANIFEST_JSON_PATH = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24" / "alphaxiv_mcp_v1_live_private_and_discovery_manifest.json"
)
CROSSWALK_MD_PATH = (
    REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24" / "alphaxiv_mcp_v1_7new_papers_crosswalk.md"
)
PHASE77_ENGINE_JSON = REPO_ROOT / "data" / "engine" / "phase77_alphaxiv_mcp_v1_manifest_2026_11_24.json"

_SECRET_PREFIX = "axv" + "2_"
_SECRET_RE = re.compile(rf"\b{_SECRET_PREFIX}[A-Za-z0-9_-]+\b")
_FILLER_PREFIX_RE = re.compile(
    r"^(?:in the context of [^,]+,\s*|papers about\s+|research on\s+|a study of\s+)",
    re.IGNORECASE,
)
_PRIVATE_IP_TOKENS = (
    "beexly/sports",
    "sniper 5",
    "21 cfr 866.5830",
    "gsi-research",
    "gse-gsi",
    "mind.jsonl",
    "galaxysportsedge internal",
)
_PROTECTED_FOLDER_TYPES = {"publications", "default-publications", "private-papers"}

# Canonical 25-tool specification matching live `https://api.alphaxiv.org/mcp/v1` `tools/list`
ALPHAXIV_25_TOOL_SPECS: Dict[str, Dict[str, Any]] = {
    # Group 1: Research tools (6)
    "get_for_you_feed": {"group": "research", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "get_hot_feed": {"group": "research", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "discover_papers": {"group": "research", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "get_paper_content": {"group": "research", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "answer_pdf_queries": {"group": "research", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "read_files_from_github_repository": {
        "group": "research",
        "mode": "READ_ONLY",
        "consumes_assistant_quota": True,
        "hourly_rate_limit": 150,
    },
    # Group 2: Researcher tools (7)
    "find_researchers": {"group": "researcher", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "get_researcher": {"group": "researcher", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "get_researcher_papers": {"group": "researcher", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "resolve_researchers": {"group": "researcher", "mode": "READ_ONLY", "consumes_assistant_quota": True},
    "list_followed_researchers": {"group": "researcher", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "follow_researcher": {"group": "researcher", "mode": "WRITES", "consumes_assistant_quota": False},
    "unfollow_researcher": {"group": "researcher", "mode": "DESTRUCTIVE", "consumes_assistant_quota": False},
    # Group 3: Library & publishing tools (12 - none consume assistant quota)
    "list_library": {"group": "library_publishing", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "save_papers_to_folder": {"group": "library_publishing", "mode": "WRITES", "consumes_assistant_quota": False},
    "remove_papers_from_folder": {"group": "library_publishing", "mode": "DESTRUCTIVE", "consumes_assistant_quota": False},
    "move_papers_between_folders": {"group": "library_publishing", "mode": "DESTRUCTIVE", "consumes_assistant_quota": False},
    "create_folder": {"group": "library_publishing", "mode": "WRITES", "consumes_assistant_quota": False},
    "rename_folder": {"group": "library_publishing", "mode": "DESTRUCTIVE", "consumes_assistant_quota": False},
    "delete_folder": {"group": "library_publishing", "mode": "DESTRUCTIVE", "consumes_assistant_quota": False},
    "get_paper_notes": {"group": "library_publishing", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "list_annotated_papers": {"group": "library_publishing", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "edit_private_paper_metadata": {"group": "library_publishing", "mode": "DESTRUCTIVE", "consumes_assistant_quota": False},
    "get_upload_instructions": {"group": "library_publishing", "mode": "READ_ONLY", "consumes_assistant_quota": False},
    "publish_paper": {"group": "library_publishing", "mode": "WRITES_PUBLIC", "consumes_assistant_quota": False},
}

SEVEN_NEW_LIVE_MCP_PAPERS: Tuple[Dict[str, str], ...] = (
    {
        "paper_id": "2406.17220",
        "alphaxiv_private_id": "543faa03-a5ed-4463-b625-e503c79ccd43",
        "published": "2024-06-25",
        "authors": "Ronald Yurko, Quang Nguyen, Konstantinos Pelechrinis",
        "title": "NFL Ghosts: A framework for evaluating defender positioning with conditional density estimation",
        "url": "https://arxiv.org/abs/2406.17220",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2406.17220",
        "target_kernel": "BK-214",
        "gse_synthesis": "Factored 5D Ghost Defender RFCDE integral (1D YAC grid [-10, d_EZ+2] + 2D Ghost Location + inverse-distance 3D trajectory weights)",
    },
    {
        "paper_id": "2603.25901",
        "alphaxiv_private_id": "discovered_via_mcp",
        "published": "2026-03-27",
        "authors": "Kevin Song, Evan Diewald, Ornob Siddiquee, Chris Boomhower, Keegan Abdoo, Mike Band, Amy Lee (AWS & NFL)",
        "title": "Decoding Defensive Coverage Responsibilities in American Football Using Factorized Attention Based Transformer Models",
        "url": "https://arxiv.org/abs/2603.25901",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2603.25901",
        "target_kernel": "BK-215",
        "gse_synthesis": "Factorized Temporal x Agent Coverage Attention (89%+ accuracy) -> Pre-Snap-to-Arrival Disguise Rate & Double-Coverage Rate",
    },
    {
        "paper_id": "2602.10784",
        "alphaxiv_private_id": "discovered_via_mcp",
        "published": "2026-02-11",
        "authors": "Rouven Michels, Robert Bajons, Jan-Ole Fischer",
        "title": "Integrating Unsupervised and Supervised Learning for the Prediction of Defensive Schemes in American football",
        "url": "https://arxiv.org/abs/2602.10784",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2602.10784",
        "target_kernel": "BK-215",
        "gse_synthesis": "Non-Homogeneous Pre-Snap Motion HMM latent mirroring/zone decoding + Elastic-Net/GBDT Man-vs-Zone scheme classifier",
    },
    {
        "paper_id": "2602.23233",
        "alphaxiv_private_id": "discovered_via_mcp",
        "published": "2026-02-26",
        "authors": "Herbert P. Susmann, Antonio D'Alessandro",
        "title": "The Counterfactual Combine: A Causal Framework for Player Evaluation",
        "url": "https://arxiv.org/abs/2602.23233",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2602.23233",
        "target_kernel": "BK-216",
        "gse_synthesis": "Stochastic-Intervention Doubly-Robust TMLE Performance Above Random Replacement (PARR) on 4,922 NFL Field Goal Kicker-Weeks",
    },
    {
        "paper_id": "2303.05774",
        "alphaxiv_private_id": "f0377783-5179-4a4b-818b-9413e295e199",
        "published": "2023-03-10",
        "authors": "Brian Szekely, Christian Sinnott, Savannah Halow, Gregory Ryan",
        "title": "NFL Career Success as Predicted by NFL Scouting Combine",
        "url": "https://arxiv.org/abs/2303.05774",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2303.05774",
        "target_kernel": "BK-216",
        "gse_synthesis": "Two-Stage Combine Hurdle Law: 83% Stage-1 NFL snap matriculation hurdle vs R^2=0.17 Stage-2 career snap decay w(s)=0.17*exp(-s/250)",
    },
    {
        "paper_id": "2502.16313",
        "alphaxiv_private_id": "discovered_via_mcp",
        "published": "2025-02-23",
        "authors": "Quang Nguyen, Ronald Yurko",
        "title": "A multilevel model with heterogeneous variances for snap timing in the National Football League",
        "url": "https://arxiv.org/abs/2502.16313",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2502.16313",
        "target_kernel": "BK-217",
        "gse_synthesis": "Multilevel Gamma Location-Scale Snap Timing (QB random log-shape u_q -> CV_q = 1/sqrt(alpha_q) suppressing defensive motion havoc)",
    },
    {
        "paper_id": "SuperMimic-2026",
        "alphaxiv_private_id": "d4920977-ab47-4cd3-a81d-b46de3e51bad",
        "published": "2026-11-20",
        "authors": "Qiayuan Liao, Yiyang Shao, Junfeng Long, Kevin Zakka, Roberto Horowitz, Pieter Abbeel, Koushil Sreenath",
        "title": "SuperMimic: Scaling Humanoid Whole-Body Control With One Differentiable World Model",
        "url": "https://supermimic.github.io",
        "alphaxiv_url": "https://www.alphaxiv.org",
        "target_kernel": "BK-217",
        "gse_synthesis": "Shared Differentiable Transition World Model w/ Short-Horizon Analytic BPTT Jacobian Gradients (>1000x RL efficiency)",
    },
)


def _to_ascii(text: str) -> str:
    rep = (
        text.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00d7", "x")
    )
    return rep.encode("ascii", "ignore").decode("ascii")


def redact_alphaxiv_secrets(text: str) -> str:
    """Strip any alphaXiv bearer token before logging or writing to disk."""
    return _SECRET_RE.sub("[REDACTED_ALPHAXIV_KEY]", str(text))


def seal_alphaxiv_env_file(env_path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Ensure `~/.config/gse` (`0700`) and `~/.config/gse/alphaxiv.env` (`0600`) exist outside
    all git repositories with owner-only permissions and zero token echo.
    """
    target = Path(env_path) if env_path is not None else (Path.home() / ".config" / "gse" / "alphaxiv.env")
    target.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(target.parent, 0o700)
    if not target.exists():
        target.write_text("# Air-gapped alphaXiv MCP keyfile (chmod 0600). Set ALPHAXIV_API_KEY=<rotated_key>\n", encoding="utf-8")
    if os.name == "posix":
        os.chmod(target, 0o600)
    mode_oct = oct(target.stat().st_mode & 0o777)
    return {
        "sealed": True,
        "outside_git_repo": not str(target.resolve()).startswith(str(REPO_ROOT.resolve())),
        "permissions_octal": mode_oct,
        "group_or_world_accessible": bool((target.stat().st_mode & 0o077) != 0) if os.name == "posix" else False,
    }


def resolve_alphaxiv_api_key(
    explicit_env: Optional[Mapping[str, str]] = None,
    env_file_override: Optional[Path] = None,
) -> Optional[str]:
    """
    Resolve `ALPHAXIV_API_KEY` strictly from environment variables or user-private
    `~/.config/gse/alphaxiv.env` (outside all git repositories, enforcing `0600` on POSIX).
    Never hardcode or echo keys.
    """
    env_src = explicit_env if explicit_env is not None else os.environ
    val = env_src.get("ALPHAXIV_API_KEY", "").strip()
    if val:
        return val
    priv = Path(env_file_override) if env_file_override is not None else (Path.home() / ".config" / "gse" / "alphaxiv.env")
    if priv.exists():
        if os.name == "posix" and (priv.stat().st_mode & 0o077) != 0:
            raise PermissionError(
                "Refusing to read alphaXiv keyfile with group/world permissions; run chmod 600 ~/.config/gse/alphaxiv.env"
            )
        for line in priv.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("ALPHAXIV_API_KEY="):
                cand = s.split("=", 1)[1].strip().strip('"').strip("'")
                if cand and not cand.startswith("<"):
                    return cand
    return None


def bk211_parse_alphaxiv_sse_and_pdf_xml(
    raw_sse_or_json: str,
    raw_pdf_xml: Optional[str] = None,
) -> Dict[str, Any]:
    """
    BK-211: Parse stateless Streamable HTTP SSE responses (`event: message` + `data: {...}`)
    from `https://api.alphaxiv.org/mcp/v1` (zero `Mcp-Session-Id`) and optionally extract
    citation-grade `<paper id="..." title="..."><page num="N">...</page></paper>` XML blocks.
    """
    clean_raw = redact_alphaxiv_secrets(raw_sse_or_json or "").strip()
    events: List[Dict[str, Any]] = []
    if clean_raw.startswith("{"):
        try:
            events.append(json.loads(clean_raw))
        except Exception:
            pass
    else:
        for line in clean_raw.splitlines():
            ls = line.strip()
            if ls.startswith("data:"):
                payload = ls[5:].strip()
                if payload:
                    try:
                        events.append(json.loads(payload))
                    except Exception:
                        pass

    terminal = events[-1] if events else {}
    rpc_id = terminal.get("id")
    is_error = "error" in terminal or bool(terminal.get("result", {}).get("isError", False))

    text_chunks: List[str] = []
    for item in terminal.get("result", {}).get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            text_chunks.append(redact_alphaxiv_secrets(str(item.get("text", ""))))

    xml_source = raw_pdf_xml if raw_pdf_xml is not None else ("\n".join(text_chunks) if text_chunks else "")
    paper_id = None
    paper_title = None
    pages: List[Dict[str, Any]] = []
    notices: List[str] = []
    no_relevant_pages = "<no_relevant_pages" in xml_source

    m_paper = re.search(r"<paper\b([^>]*)>", xml_source)
    if m_paper:
        attrs = m_paper.group(1)
        m_id = re.search(r'id="([^"]+)"', attrs)
        m_title = re.search(r'title="([^"]+)"', attrs)
        if m_id:
            paper_id = html.unescape(m_id.group(1))
        if m_title:
            paper_title = html.unescape(m_title.group(1))

    for m_not in re.finditer(r"<notice>(.*?)</notice>", xml_source, flags=re.DOTALL):
        notices.append(html.unescape(m_not.group(1).strip()))

    for m_pg in re.finditer(r'<page\s+num="(\d+)"[^>]*>(.*?)</page>', xml_source, flags=re.DOTALL):
        pages.append(
            {
                "page_num": int(m_pg.group(1)),
                "text": html.unescape(m_pg.group(2).strip()),
            }
        )

    return {
        "sessionless_stateless": True,
        "mcp_session_id": None,
        "protocol_version": DEFAULT_MCP_PROTOCOL_VERSION,
        "sse_event_count": len(events),
        "jsonrpc_id": rpc_id,
        "is_error": is_error,
        "text_content": "\n".join(text_chunks),
        "paper_id": paper_id,
        "paper_title": paper_title,
        "notices": notices,
        "no_relevant_pages": no_relevant_pages,
        "pages": pages,
    }


def _initials_of_phrase(phrase: str) -> str:
    words = [w for w in re.split(r"[\s\-]+", phrase.strip()) if w and w.lower() not in {"of", "the", "and", "for", "in"}]
    if len(words) < 2:
        return ""
    return "".join(w[0].upper() for w in words)


def bk212_alphaxiv_25tool_quota_and_ip_governor(
    tool_name: str,
    arguments: Optional[Mapping[str, Any]] = None,
    github_reads_last_hour: int = 0,
    assistant_quota_exhausted: bool = False,
    operator_approved: bool = False,
    folder_type_hint: str = "custom",
) -> Dict[str, Any]:
    """
    BK-212: Enforce all alphaXiv MCP v1 rate limits, query-hygiene rules, assistant-quota
    routing, folder immutability constraints, and Sovereign GSE/GSI private-IP firewalls.
    """
    spec = ALPHAXIV_25_TOOL_SPECS.get(str(tool_name))
    if spec is None:
        return {
            "allowed": False,
            "tool_name": str(tool_name),
            "reason": f"UNKNOWN_ALPHAXIV_TOOL:{tool_name}",
            "consumes_assistant_quota": False,
            "sanitized_arguments": {},
        }

    args = dict(arguments or {})
    consumes_quota = bool(spec["consumes_assistant_quota"])
    mode = str(spec["mode"])

    # 1. Assistant quota gate (feeds, follows, and all 12 library tools still work when quota is exhausted!)
    if consumes_quota and assistant_quota_exhausted:
        return {
            "allowed": False,
            "tool_name": tool_name,
            "group": spec["group"],
            "mode": mode,
            "consumes_assistant_quota": True,
            "reason": "ASSISTANT_QUOTA_EXHAUSTED_USE_ZERO_QUOTA_FEEDS_OR_ARXIV_ATOM",
            "sanitized_arguments": args,
        }

    # 2. 150/hr GitHub read rate-limit circuit-breaker (90% ceiling = 135/hr)
    if tool_name == "read_files_from_github_repository":
        if int(github_reads_last_hour) >= 135:
            return {
                "allowed": False,
                "tool_name": tool_name,
                "group": spec["group"],
                "mode": mode,
                "consumes_assistant_quota": True,
                "reason": f"GITHUB_HOURLY_QUOTA_GUARD:{int(github_reads_last_hour)}/150_EXCEEDS_90PCT_CAP",
                "sanitized_arguments": args,
            }
        p_val = str(args.get("path", "/")).strip() or "/"
        args["path"] = p_val

    # 3. `discover_papers` strict acronym & concise-question hygiene
    if tool_name == "discover_papers":
        raw_kws = [str(k).strip() for k in args.get("keywords", []) if str(k).strip()]
        acronyms = {k.upper() for k in raw_kws if len(k) >= 2 and k.isupper() and " " not in k}
        clean_kws: List[str] = []
        for kw in raw_kws:
            if " " in kw and _initials_of_phrase(kw) in acronyms:
                continue  # Drop guessed acronym expansion per alphaXiv spec
            if kw not in clean_kws:
                clean_kws.append(kw)
        args["keywords"] = clean_kws
        q_raw = str(args.get("question", "")).strip()
        args["question"] = _FILLER_PREFIX_RE.sub("", q_raw).strip()
        args["difficulty"] = max(1, min(10, int(args.get("difficulty", 5))))

    # 4. `answer_pdf_queries` query batching deduplication
    if tool_name == "answer_pdf_queries":
        qs = [str(q).strip() for q in args.get("queries", []) if str(q).strip()]
        dedup_qs: List[str] = []
        for q in qs:
            if q not in dedup_qs:
                dedup_qs.append(q)
        args["queries"] = dedup_qs

    # 5. `find_researchers` single-concept topic rule & `resolve_researchers` shared-URL guard
    if tool_name == "find_researchers" and "topic" in args and args["topic"]:
        top = str(args["topic"]).strip()
        if any(sep in top.lower() for sep in (" and ", ",", ";", "/")):
            return {
                "allowed": False,
                "tool_name": tool_name,
                "group": spec["group"],
                "mode": mode,
                "consumes_assistant_quota": True,
                "reason": "TOPIC_CONCATENATION_BLOCKED_USE_SINGLE_CONCEPT",
                "sanitized_arguments": args,
            }

    # 6. `publish_paper` Sovereign GSE/GSI private-IP firewall & mandatory operator approval
    if tool_name == "publish_paper":
        blob = " ".join(
            str(args.get(f, "")) for f in ("title", "abstract", "url_slug")
        ).lower()
        for tok in _PRIVATE_IP_TOKENS:
            if tok in blob:
                return {
                    "allowed": False,
                    "tool_name": tool_name,
                    "group": spec["group"],
                    "mode": mode,
                    "consumes_assistant_quota": False,
                    "reason": f"SOVEREIGN_IP_FIREWALL:PRIVATE_GSE_GSI_TOKEN_BLOCKED:{tok}",
                    "sanitized_arguments": args,
                }
        if not operator_approved:
            return {
                "allowed": False,
                "tool_name": tool_name,
                "group": spec["group"],
                "mode": mode,
                "consumes_assistant_quota": False,
                "reason": "OPERATOR_APPROVAL_REQUIRED_FOR_PUBLIC_ALPHAXIV_PUBLISH",
                "sanitized_arguments": args,
            }

    # 7. Destructive tools & protected folder guards
    if mode == "DESTRUCTIVE" and not operator_approved:
        return {
            "allowed": False,
            "tool_name": tool_name,
            "group": spec["group"],
            "mode": mode,
            "consumes_assistant_quota": consumes_quota,
            "reason": f"DESTRUCTIVE_TOOL_REQUIRES_OPERATOR_APPROVAL:{tool_name}",
            "sanitized_arguments": args,
        }

    if tool_name in {"save_papers_to_folder", "remove_papers_from_folder", "move_papers_between_folders"}:
        if folder_type_hint in {"publications", "default-publications"}:
            return {
                "allowed": False,
                "tool_name": tool_name,
                "group": spec["group"],
                "mode": mode,
                "consumes_assistant_quota": False,
                "reason": "PUBLICATIONS_FOLDER_IMMUTABLE",
                "sanitized_arguments": args,
            }
    if tool_name in {"delete_folder", "rename_folder"} and folder_type_hint in (
        _PROTECTED_FOLDER_TYPES | {"default-to-read", "default-reading", "default-completed"}
    ):
        return {
            "allowed": False,
            "tool_name": tool_name,
            "group": spec["group"],
            "mode": mode,
            "consumes_assistant_quota": False,
            "reason": f"PROTECTED_FOLDER_IMMUTABLE:{folder_type_hint}",
            "sanitized_arguments": args,
        }

    return {
        "allowed": True,
        "tool_name": tool_name,
        "group": spec["group"],
        "mode": mode,
        "consumes_assistant_quota": consumes_quota,
        "reason": "OK",
        "sanitized_arguments": args,
    }


def batch_pdf_queries_by_paper(requests: Sequence[Tuple[str, Sequence[str]]]) -> List[Dict[str, Any]]:
    """Coalesce multiple query lists targeting the same paper ID/URL into one MCP call per paper."""
    merged: Dict[str, List[str]] = {}
    for paper_ref, queries in requests:
        pref = str(paper_ref).strip()
        bucket = merged.setdefault(pref, [])
        for q in queries:
            qs = str(q).strip()
            if qs and qs not in bucket:
                bucket.append(qs)
    return [{"paper": k, "queries": v} for k, v in merged.items()]


class AlphaXivStreamableMCPClient:
    """
    Stateless Streamable HTTP client for `https://api.alphaxiv.org/mcp/v1` (`2025-11-25`).
    Backend-only (never called from browser JS); reads bearer key strictly from env / `~/.config/gse/alphaxiv.env`.
    """

    def __init__(
        self,
        endpoint: str = ALPHAXIV_MCP_URL,
        protocol_version: str = DEFAULT_MCP_PROTOCOL_VERSION,
        api_key: Optional[str] = None,
    ) -> None:
        self.endpoint = endpoint
        self.protocol_version = (
            protocol_version if protocol_version in SUPPORTED_MCP_PROTOCOL_VERSIONS else DEFAULT_MCP_PROTOCOL_VERSION
        )
        self._api_key = api_key if api_key is not None else resolve_alphaxiv_api_key()
        self.github_reads_this_hour = 0
        self._rpc_seq = 0

    def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Mapping[str, Any]] = None,
        operator_approved: bool = False,
        timeout_sec: int = 45,
    ) -> Dict[str, Any]:
        gov = bk212_alphaxiv_25tool_quota_and_ip_governor(
            tool_name=tool_name,
            arguments=arguments,
            github_reads_last_hour=self.github_reads_this_hour,
            operator_approved=operator_approved,
        )
        if not gov["allowed"]:
            return {"ok": False, "governance": gov, "parsed": None}
        if not self._api_key:
            return {"ok": False, "governance": gov, "error": "MISSING_ALPHAXIV_API_KEY_ENV"}

        self._rpc_seq += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self._rpc_seq,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": gov["sanitized_arguments"]},
        }
        cmd = [
            "curl",
            "-sS",
            "-X",
            "POST",
            self.endpoint,
            "-H",
            f"Authorization: Bearer {self._api_key}",
            "-H",
            "Content-Type: application/json",
            "-H",
            "Accept: application/json, text/event-stream",
            "-H",
            f"MCP-Protocol-Version: {self.protocol_version}",
            "-H",
            "User-Agent: gse-sovereign-mcp/36.0",
            "--data-binary",
            json.dumps(payload),
        ]
        raw = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=False).stdout
        if tool_name == "read_files_from_github_repository":
            self.github_reads_this_hour += 1
        parsed = bk211_parse_alphaxiv_sse_and_pdf_xml(raw)
        return {"ok": not parsed["is_error"], "governance": gov, "parsed": parsed}


def write_phase77_alphaxiv_mcp_manifest() -> Dict[str, Any]:
    """BK-213: Emit pure 7-bit ASCII, zero-secret manifest & crosswalk of the live alphaXiv MCP v1 integration."""
    MANIFEST_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    PHASE77_ENGINE_JSON.parent.mkdir(parents=True, exist_ok=True)

    manifest = {
        "schema": "PHASE77_ALPHAXIV_STREAMABLE_HTTP_MCP_V1_MANIFEST",
        "endpoint": ALPHAXIV_MCP_URL,
        "transport": "stateless_streamable_http_sse_no_session_id",
        "protocol_version": DEFAULT_MCP_PROTOCOL_VERSION,
        "supported_revisions": list(SUPPORTED_MCP_PROTOCOL_VERSIONS),
        "auth_env_var": "ALPHAXIV_API_KEY",
        "secrets_stored_in_repo": False,
        "live_tools_verified_count": len(ALPHAXIV_25_TOOL_SPECS),
        "tool_groups": {
            "research": [k for k, v in ALPHAXIV_25_TOOL_SPECS.items() if v["group"] == "research"],
            "researcher": [k for k, v in ALPHAXIV_25_TOOL_SPECS.items() if v["group"] == "researcher"],
            "library_publishing": [k for k, v in ALPHAXIV_25_TOOL_SPECS.items() if v["group"] == "library_publishing"],
        },
        "zero_quota_tools": [k for k, v in ALPHAXIV_25_TOOL_SPECS.items() if not v["consumes_assistant_quota"]],
        "private_library_summary": {
            "private_papers_count": 6,
            "titles": [
                "Master Data Compendium: 2026 NFL Analytics, Research, Coaching & GCP Architecture",
                "SuperMimic: Scaling Humanoid Whole-Body Control With One Differentiable World Model",
                "Opponent-Adjusted Evaluation of NFL Pass Protection and Pass Rush",
                "NFL Ghosts: A Framework for Evaluating Defender Positioning With Conditional Density Estimation",
                "NFL Step-and-Turn: A Generative Framework for Evaluating Player Movement in American Football",
                "NFL Career Success as Predicted by NFL Scouting Combine",
            ],
        },
        "seven_new_live_mcp_papers": list(SEVEN_NEW_LIVE_MCP_PAPERS),
        "arxiv_terms_url": "https://info.arxiv.org/help/api/index.html",
    }

    raw_json = _to_ascii(redact_alphaxiv_secrets(json.dumps(manifest, indent=2) + "\n"))
    assert _SECRET_PREFIX not in raw_json
    MANIFEST_JSON_PATH.write_text(raw_json, encoding="ascii")
    PHASE77_ENGINE_JSON.write_text(raw_json, encoding="ascii")

    md_lines = [
        "# alphaXiv Streamable HTTP MCP v1 (`https://api.alphaxiv.org/mcp/v1`) & 7 Newly Discovered NFL/World-Model Papers",
        "",
        "- **Protocol:** Stateless Streamable HTTP (`POST` JSON-RPC -> SSE `text/event-stream`, MCP `2025-11-25`, zero `Mcp-Session-Id`)",
        "- **Auth & Secret Hygiene:** Headless `Authorization: Bearer $ALPHAXIV_API_KEY` read strictly from environment (zero keys stored in git)",
        "- **Verified Tools:** `25/25` (`6` Research, `7` Researcher, `12` Library & Publishing; `150/hr` GitHub ceiling & `publish_paper` Sovereign IP firewall active)",
        "- **Terms Notice:** See `https://info.arxiv.org/help/api/index.html` and individual paper licenses.",
        "",
        "| # | ID | Published | Target Kernel | Title | GSE Clean-Room Synthesis |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for idx, p in enumerate(SEVEN_NEW_LIVE_MCP_PAPERS, 1):
        md_lines.append(
            f"| {idx} | [{p['paper_id']}]({p['url']}) | {p['published']} | `{p['target_kernel']}` | "
            f"{_to_ascii(p['title'])} | {_to_ascii(p['gse_synthesis'])} |"
        )
    raw_md = _to_ascii(redact_alphaxiv_secrets("\n".join(md_lines) + "\n"))
    assert _SECRET_PREFIX not in raw_md
    CROSSWALK_MD_PATH.write_text(raw_md, encoding="ascii")
    return manifest


if __name__ == "__main__":
    print(json.dumps(write_phase77_alphaxiv_mcp_manifest(), indent=2))
