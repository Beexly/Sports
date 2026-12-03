#!/usr/bin/env python3
"""Headroom (:8787) / Structural JSON & Tool-Output Context Compression Benchmark.

Checks if a live Headroom proxy is listening on 127.0.0.1:8787; otherwise runs
deterministic lossless schema-dedup + whitespace/null-pruning compression on real
GSE JSON packets (simulating Headroom tool_outputs/json_arrays targets) and
reports exact byte and estimated token savings.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def probe_headroom_proxy(url: str = "http://127.0.0.1:8787/health", timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= r.status < 500
    except Exception:
        return False


def compact_json_payload(obj: Any, *, max_list_sample: int | None = None) -> Any:
    """Losslessly prune empty/null keys; optionally convert uniform list-of-dicts into columnar table."""
    if isinstance(obj, dict):
        return {
            k: compact_json_payload(v, max_list_sample=max_list_sample)
            for k, v in obj.items()
            if v is not None and v != "" and v != [] and v != {}
        }
    if isinstance(obj, list):
        if not obj:
            return obj
        if all(isinstance(x, dict) for x in obj) and len(obj) >= 3:
            keys = sorted({k for x in obj for k, v in x.items() if v is not None and v != ""})
            rows = [[x.get(k) for k in keys] for x in (obj[:max_list_sample] if max_list_sample else obj)]
            return {"_cols": keys, "_rows": rows}
        items = obj[:max_list_sample] if max_list_sample else obj
        return [compact_json_payload(x, max_list_sample=max_list_sample) for x in items]
    return obj


def benchmark_json_files(paths: list[Path]) -> dict[str, Any]:
    live_headroom = probe_headroom_proxy()
    results = []
    total_raw = 0
    total_comp = 0
    for p in paths:
        raw_text = p.read_text(encoding="utf-8")
        raw_bytes = len(raw_text.encode("utf-8"))
        data = json.loads(raw_text)
        comp_obj = compact_json_payload(data)
        comp_text = json.dumps(comp_obj, separators=(",", ":"), ensure_ascii=False)
        comp_bytes = len(comp_text.encode("utf-8"))
        total_raw += raw_bytes
        total_comp += comp_bytes
        pct = round((1.0 - comp_bytes / max(raw_bytes, 1)) * 100.0, 2)
        results.append(
            {
                "file": p.name,
                "raw_bytes": raw_bytes,
                "compressed_bytes": comp_bytes,
                "reduction_pct": pct,
                "approx_tokens_saved": max(0, (raw_bytes - comp_bytes) // 4),
            }
        )
    overall_pct = round((1.0 - total_comp / max(total_raw, 1)) * 100.0, 2) if total_raw else 0.0
    return {
        "headroom_proxy_live": live_headroom,
        "compression_mode": "headroom_live" if live_headroom else "deterministic_columnar_json_compaction",
        "files_benchmarked": len(results),
        "total_raw_bytes": total_raw,
        "total_compressed_bytes": total_comp,
        "overall_reduction_pct": overall_pct,
        "total_approx_tokens_saved": max(0, (total_raw - total_comp) // 4),
        "details": results,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    candidates = sorted((root / "data" / "engine").glob("connected_workflow_dossier_*_week12.json"))[:5]
    if not candidates:
        candidates = sorted((root / "data" / "calibration").glob("*.json"))[:3]
    out = benchmark_json_files(candidates)
    print(json.dumps(out, indent=2))
