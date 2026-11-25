"""alphaXiv Streamable HTTP MCP v1 Client (Stateless JSON-RPC 2.0 + SSE Response Parser).

Implements the exact https://api.alphaxiv.org/mcp/v1 transport contract (MCP 2025-11-25,
compatible with 2025-06-18 / 2025-03-26 / 2024-11-05 / 2024-10-07):
- Stateless HTTP POST without Mcp-Session-Id session state
- Server-Sent Events (text/event-stream) + direct application/json response parsing
- Complete 25-tool registry (15 non-mutating read tools, 10 write/destructive tools)
- Fail-closed read-only guard (`allow_writes=False` by default raises PermissionError)
- Credential loading strictly from explicit argument, ALPHAXIV_API_KEY env var,
  user-private ~/.config/gse/alphaxiv.env, or gitignored local .env.local
  (never hardcoded, logged, or echoed in __repr__).

Strict 7-bit ASCII.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence
import urllib.parse
import urllib.request

ALPHAXIV_MCP_DEFAULT_URL = "https://api.alphaxiv.org/mcp/v1"
SUPPORTED_MCP_PROTOCOL_VERSIONS: tuple[str, ...] = (
    "2025-11-25",
    "2025-06-18",
    "2025-03-26",
    "2024-11-05",
    "2024-10-07",
)

RESEARCH_READ_TOOLS: tuple[str, ...] = (
    "get_for_you_feed",
    "get_hot_feed",
    "discover_papers",
    "get_paper_content",
    "answer_pdf_queries",
    "read_files_from_github_repository",
)

RESEARCHER_READ_TOOLS: tuple[str, ...] = (
    "find_researchers",
    "get_researcher",
    "get_researcher_papers",
    "resolve_researchers",
    "list_followed_researchers",
)

LIBRARY_READ_TOOLS: tuple[str, ...] = (
    "list_library",
    "get_paper_notes",
    "list_annotated_papers",
    "get_upload_instructions",
)

READ_ONLY_TOOLS: frozenset[str] = frozenset(RESEARCH_READ_TOOLS + RESEARCHER_READ_TOOLS + LIBRARY_READ_TOOLS)

MUTATING_OR_DESTRUCTIVE_TOOLS: frozenset[str] = frozenset(
    {
        "follow_researcher",
        "unfollow_researcher",
        "save_papers_to_folder",
        "remove_papers_from_folder",
        "move_papers_between_folders",
        "create_folder",
        "rename_folder",
        "delete_folder",
        "edit_private_paper_metadata",
        "publish_paper",
    }
)

ALPHAXIV_25_TOOLS: frozenset[str] = READ_ONLY_TOOLS | MUTATING_OR_DESTRUCTIVE_TOOLS


def _read_key_from_airgapped_env(env_file_override: Path | None = None) -> str | None:
    priv = Path(env_file_override) if env_file_override is not None else (Path.home() / ".config" / "gse" / "alphaxiv.env")
    if not priv.is_file():
        return None
    if os.name == "posix" and (priv.stat().st_mode & 0o077) != 0:
        raise PermissionError(
            "Refusing to read alphaXiv keyfile with group/world permissions; run chmod 600 ~/.config/gse/alphaxiv.env"
        )
    for raw_line in priv.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == "ALPHAXIV_API_KEY":
            val = v.strip().strip('"').strip("'")
            if val and not val.startswith("<"):
                return val
    return None


def _read_key_from_dotenv_local(repo_root: Path) -> str | None:
    env_p = Path(repo_root) / ".env.local"
    if not env_p.is_file():
        return None
    for raw_line in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == "ALPHAXIV_API_KEY":
            val = v.strip().strip('"').strip("'")
            if val:
                return val
    return None


def parse_alphaxiv_sse_payload(raw_body: str) -> dict[str, Any]:
    """Parse Streamable HTTP MCP response from SSE `data:` frames or raw JSON."""
    text = str(raw_body or "").strip()
    if not text:
        return {}
    messages: list[dict[str, Any]] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("data:"):
            payload = s[5:].strip()
            if payload and payload != "[DONE]":
                try:
                    obj = json.loads(payload)
                    if isinstance(obj, dict):
                        messages.append(obj)
                except json.JSONDecodeError:
                    continue
    if messages:
        return messages[-1]
    obj = json.loads(text)
    return obj if isinstance(obj, dict) else {"raw": obj}


def extract_mcp_text_and_json(rpc_response: Mapping[str, Any]) -> Any:
    """Extract parsed JSON (if valid) or text string from an MCP tools/call result envelope."""
    if "error" in rpc_response and rpc_response["error"]:
        raise RuntimeError(f"alphaXiv MCP RPC error: {rpc_response['error']}")
    result = rpc_response.get("result", rpc_response)
    if not isinstance(result, Mapping):
        return result
    content = result.get("content")
    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, Mapping) and "text" in first:
            txt = str(first["text"])
            try:
                return json.loads(txt)
            except json.JSONDecodeError:
                return txt
    return result


class AlphaXivMCPClient:
    """Stateless client for alphaXiv Streamable HTTP MCP v1 with fail-closed write guard."""

    def __init__(
        self,
        repo_root: Path | None = None,
        api_key: str | None = None,
        mcp_url: str = ALPHAXIV_MCP_DEFAULT_URL,
        protocol_version: str = "2025-11-25",
        allow_writes: bool = False,
        timeout_s: float = 45.0,
        env_file_override: Path | None = None,
    ) -> None:
        parsed = urllib.parse.urlparse(str(mcp_url).strip())
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("mcp_url must be a valid https:// URL")
        self.mcp_url: str = str(mcp_url).strip()
        self.protocol_version: str = (
            protocol_version if protocol_version in SUPPORTED_MCP_PROTOCOL_VERSIONS else "2025-11-25"
        )
        self.allow_writes: bool = bool(allow_writes)
        self.timeout_s: float = max(5.0, float(timeout_s))
        root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
        resolved_key = (api_key or "").strip() or os.environ.get("ALPHAXIV_API_KEY", "").strip()
        if not resolved_key:
            resolved_key = (_read_key_from_airgapped_env(env_file_override) or "").strip()
        if not resolved_key:
            resolved_key = (_read_key_from_dotenv_local(root) or "").strip()
        self._api_key: str = resolved_key
        self._req_counter: int = 0

    def __repr__(self) -> str:
        return (
            f"AlphaXivMCPClient(mcp_url={self.mcp_url!r}, "
            f"protocol_version={self.protocol_version!r}, "
            f"allow_writes={self.allow_writes!r}, "
            f"has_api_key={bool(self._api_key)!r})"
        )

    def _build_headers(self) -> dict[str, str]:
        if not self._api_key:
            raise RuntimeError("Missing alphaXiv API key in argument, ALPHAXIV_API_KEY, ~/.config/gse/alphaxiv.env, or .env.local")
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": self.protocol_version,
            "User-Agent": "GSE-AlphaXiv-MCP-Client/1.0",
        }

    def call_tool(self, name: str, arguments: Mapping[str, Any] | None = None) -> Any:
        """Execute an MCP `tools/call` request after validating tool membership and write policy."""
        tool_name = str(name).strip()
        if tool_name not in ALPHAXIV_25_TOOLS:
            raise ValueError(f"Unknown alphaXiv MCP tool: {tool_name}")
        if tool_name in MUTATING_OR_DESTRUCTIVE_TOOLS and not self.allow_writes:
            raise PermissionError(f"Fail-closed read-only guard blocked mutating tool '{tool_name}'")

        self._req_counter += 1
        body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": self._req_counter,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": dict(arguments or {})},
            },
            ensure_ascii=True,
        ).encode("utf-8")

        parsed_u = urllib.parse.urlparse(self.mcp_url)
        if parsed_u.scheme != "https":
            raise ValueError("Refusing non-HTTPS alphaXiv MCP endpoint")
        req = urllib.request.Request(self.mcp_url, data=body, headers=self._build_headers(), method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:  # nosec B310
            raw = resp.read().decode("utf-8", errors="replace")
        rpc = parse_alphaxiv_sse_payload(raw)
        return extract_mcp_text_and_json(rpc)

    def get_for_you_feed(self, limit: int = 20) -> dict[str, Any]:
        return dict(self.call_tool("get_for_you_feed", {"limit": max(1, min(200, int(limit)))}))

    def get_hot_feed(self, limit: int = 20) -> dict[str, Any]:
        return dict(self.call_tool("get_hot_feed", {"limit": max(1, min(200, int(limit)))}))

    def discover_papers(
        self,
        keywords: Sequence[str],
        question: str,
        difficulty: int = 4,
        prioritize: str | None = None,
        published_after: str | None = None,
        published_before: str | None = None,
    ) -> Any:
        args: dict[str, Any] = {
            "keywords": [str(k) for k in keywords],
            "question": str(question),
            "difficulty": max(1, min(10, int(difficulty))),
        }
        if prioritize:
            args["prioritize"] = str(prioritize)
        if published_after:
            args["published_after"] = str(published_after)
        if published_before:
            args["published_before"] = str(published_before)
        return self.call_tool("discover_papers", args)

    def get_paper_content(self, url: str, full_text: bool = False) -> Any:
        return self.call_tool("get_paper_content", {"url": str(url), "fullText": bool(full_text)})

    def answer_pdf_queries(self, paper: str, queries: Sequence[str]) -> Any:
        return self.call_tool("answer_pdf_queries", {"paper": str(paper), "queries": [str(q) for q in queries]})

    def read_files_from_github_repository(self, github_url: str, path: str = "/") -> Any:
        return self.call_tool("read_files_from_github_repository", {"githubUrl": str(github_url), "path": str(path)})

    def find_researchers(self, **kwargs: Any) -> Any:
        return self.call_tool("find_researchers", kwargs)

    def get_researcher(self, researchers: Sequence[str], **kwargs: Any) -> Any:
        return self.call_tool("get_researcher", {"researchers": list(researchers), **kwargs})

    def get_researcher_papers(self, researchers: Sequence[str], **kwargs: Any) -> Any:
        return self.call_tool("get_researcher_papers", {"researchers": list(researchers), **kwargs})

    def resolve_researchers(self, people: Sequence[Mapping[str, Any]], related_researchers: Sequence[str] | None = None) -> Any:
        args: dict[str, Any] = {"people": [dict(p) for p in people]}
        if related_researchers:
            args["related_researchers"] = list(related_researchers)
        return self.call_tool("resolve_researchers", args)

    def list_followed_researchers(self) -> Any:
        return self.call_tool("list_followed_researchers", {})

    def list_library(self, include_papers: bool = False, paper_ids_or_urls: Sequence[str] | None = None) -> Any:
        args: dict[str, Any] = {"include_papers": bool(include_papers)}
        if paper_ids_or_urls:
            args["paper_ids_or_urls"] = list(paper_ids_or_urls)
        return self.call_tool("list_library", args)

    def get_paper_notes(self, paper_id_or_url: str) -> Any:
        return self.call_tool("get_paper_notes", {"paper_id_or_url": str(paper_id_or_url)})

    def list_annotated_papers(self, page: int = 1) -> Any:
        return self.call_tool("list_annotated_papers", {"page": max(1, int(page))})


__all__ = [
    "ALPHAXIV_MCP_DEFAULT_URL",
    "SUPPORTED_MCP_PROTOCOL_VERSIONS",
    "RESEARCH_READ_TOOLS",
    "RESEARCHER_READ_TOOLS",
    "LIBRARY_READ_TOOLS",
    "READ_ONLY_TOOLS",
    "MUTATING_OR_DESTRUCTIVE_TOOLS",
    "ALPHAXIV_25_TOOLS",
    "parse_alphaxiv_sse_payload",
    "extract_mcp_text_and_json",
    "AlphaXivMCPClient",
]
