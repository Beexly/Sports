"""de-exposure: schema/column change blast radius over the merged Graphify graph.

A column rename in a TS interface or a Python dataclass is not local: it breaks
every downstream consumer. This kernel finds the nodes that *own* a changed
field (via `_ts_fields`, `_ts_property_shape`, `metadata.type_path`, or label),
then walks `imports`, `imports_from`, `calls`, `references`, `contains` and
`re_exports` edges outward to enumerate affected consumers with source locations.

Fail-closed: a missing graph or an unknown field yields an explicit unresolved
result, never an empty "nothing affected" pass.
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

DEFAULT_GRAPH = Path(__file__).resolve().parents[2] / "graphify-out/merged-graph.json"
PROPAGATING = frozenset({"imports", "imports_from", "calls", "references", "re_exports",
                         "contains", "method", "indirect_call", "dynamic_import"})
MAX_HOPS = 4


def _field_owner(node: dict[str, Any], field: str) -> bool:
    if str(node.get("label", "")).lower() == field.lower():
        return True
    if field in (node.get("_ts_fields") or {}):
        return True
    if field in (node.get("_ts_property_shape") or {}):
        return True
    tp = str((node.get("metadata") or {}).get("type_path", ""))
    return tp.rsplit(".", 1)[-1].lower() == field.lower()


def blast_radius(field: str, graph: dict[str, Any] | None = None,
                 graph_path: Path | None = None, max_hops: int = MAX_HOPS) -> dict[str, Any]:
    """Return {resolved, owners, affected, by_repo, by_file, hops, unresolved}."""
    if graph is None:
        path = graph_path or DEFAULT_GRAPH
        if not path.exists():
            return {"resolved": False, "unresolved": "GRAPH_MISSING", "field": field,
                    "owners": [], "affected": [], "by_repo": {}, "by_file": {}}
        graph = json.loads(path.read_text(encoding="utf-8"))

    nodes = graph.get("nodes") or []
    links = graph.get("links") or []
    owners = [n for n in nodes if isinstance(n, dict) and _field_owner(n, field)]
    if not owners:
        return {"resolved": False, "unresolved": "FIELD_NOT_IN_GRAPH", "field": field,
                "owners": [], "affected": [], "by_repo": {}, "by_file": {}}

    by_id = {n.get("id"): n for n in nodes if isinstance(n, dict) and n.get("id")}
    out: dict[str, list[str]] = {}
    for link in links:
        if not isinstance(link, dict) or link.get("relation") not in PROPAGATING:
            continue
        out.setdefault(link.get("source"), []).append(link.get("target"))

    seen = {n["id"] for n in owners if n.get("id")}
    queue = deque([(n["id"], 0) for n in owners if n.get("id")])
    distances: dict[str, int] = {}
    while queue:
        node_id, hop = queue.popleft()
        if hop > max_hops:
            continue
        distances[node_id] = min(distances.get(node_id, hop), hop)
        if hop == max_hops:
            continue  # do not expand past the requested radius
        for nxt in out.get(node_id, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, hop + 1))

    affected: list[dict[str, Any]] = []
    by_repo: dict[str, int] = {}
    by_file: dict[str, int] = {}
    for node_id in sorted(seen):
        node = by_id.get(node_id)
        if not node or node_id in {n.get("id") for n in owners}:
            continue
        repo = node.get("repo") or "unknown"
        src = node.get("source_file") or "unknown"
        rec = {"id": node_id, "label": node.get("label"),
               "repo": repo, "file": src, "location": node.get("source_location"),
               "hops": distances.get(node_id, 0)}
        affected.append(rec)
        by_repo[repo] = by_repo.get(repo, 0) + 1
        by_file[src] = by_file.get(src, 0) + 1

    return {
        "resolved": True, "unresolved": None, "field": field,
        "owners": [{"id": n.get("id"), "file": n.get("source_file"),
                    "location": n.get("source_location")} for n in owners],
        "affected": affected, "by_repo": by_repo, "by_file": by_file,
        "n_affected": len(affected), "max_hops": max_hops,
    }
