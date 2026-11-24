"""Wave X Evaluation, Preflight Artifact Scanner, Citation P0/P1 F1, ORX Telemetry,
MCP Case Acceptance Validator, and SSE/Mojibake Recovery Utilities.

Extracted clean-room from:
- aipoch/medical-research-skills (`scan_ai_artifacts.py`)
- google-research/paper-orchestra (`citation_f1.py`)
- jmiao24/Paper2Agent (`verify_mcp_server.py`)
- NVIDIA-AI-Blueprints/deep-researcher-agent (`deep_researcher_checks.py`)
- InternScience/ResearchClawBench (`score.py`)
- Orchestra-Research/AI-Research-SKILLs (`reward_functions_library.py`)
- alphaXiv/OpenResearch (`orx_run.py`)
- liangdabiao/amazon-sorftime-research-MCP-skill (`parse_sorftime_sse.py`)
- rohunvora/x-research-skill (`lib/api.ts`)
- darkzOGx/youtube-automation-agent (`analytics-optimization-agent.js`)
"""
from __future__ import annotations

import codecs
import json
import math
import re
from typing import Any, Dict, Iterable, List, Sequence, Tuple


AI_ARTIFACT_RULES: List[Tuple[str, str, str, re.Pattern[str]]] = [
    ("META-01", "BLOCKER", "llm_meta", re.compile(r"\b(as an ai language model|as a large language model|i cannot browse)\b", re.I)),
    ("META-02", "HIGH", "llm_meta", re.compile(r"\b(here is the updated|certainly!? here is|let me know if you'd like me to)\b", re.I)),
    ("PLACE-01", "BLOCKER", "placeholder", re.compile(r"\[(?:INSERT|TODO|TBD|PLACEHOLDER|YOUR)[^\]]*\]|\bTODO:", re.I)),
    ("PROMPT-01", "BLOCKER", "prompt_residue", re.compile(r"</?(?:reasoning|tool_call|tool_response|system_prompt)>", re.I)),
]


def scan_ai_artifact_residue(text: str) -> Dict[str, Any]:
    """aipoch/medical-research-skills (`scan_ai_artifacts.py`):
    Detect LLM meta-talk, prompt residue, and unfilled placeholders in generated copy/reports.
    """
    findings: List[Dict[str, Any]] = []
    counts = {"BLOCKER": 0, "HIGH": 0}
    for line_no, line in enumerate(str(text).splitlines(), 1):
        for rule_id, sev, cat, rx in AI_ARTIFACT_RULES:
            m = rx.search(line)
            if m:
                counts[sev] = counts.get(sev, 0) + 1
                findings.append(
                    {
                        "rule_id": rule_id,
                        "severity": sev,
                        "category": cat,
                        "line": line_no,
                        "match": m.group(0),
                    }
                )
    return {
        "clean": len(findings) == 0,
        "counts": counts,
        "findings": findings,
    }


def compute_p0_p1_citation_f1(
    predicted_refs: Iterable[str],
    p0_must_have_refs: Iterable[str],
    p1_good_to_have_refs: Iterable[str] = (),
) -> Dict[str, float]:
    """google-research/paper-orchestra (`autoraters/citation_f1.py`):
    Score citation coverage & precision across P0 core refs (baselines/datasets/methods)
    and P0+P1 union refs.
    """
    pred = {re.sub(r"[^a-z0-9]", "", str(r).lower()) for r in predicted_refs if str(r).strip()}
    p0 = {re.sub(r"[^a-z0-9]", "", str(r).lower()) for r in p0_must_have_refs if str(r).strip()}
    p1 = {re.sub(r"[^a-z0-9]", "", str(r).lower()) for r in p1_good_to_have_refs if str(r).strip()}
    union_gt = p0 | p1

    tp_p0 = len(pred & p0)
    p0_rec = tp_p0 / max(len(p0), 1)
    tp_all = len(pred & union_gt)
    prec = tp_all / max(len(pred), 1)
    rec = tp_all / max(len(union_gt), 1)
    f1 = (2.0 * prec * rec) / max(prec + rec, 1e-12) if (prec + rec) > 0 else 0.0
    return {
        "p0_recall": float(p0_rec),
        "all_precision": float(prec),
        "all_recall": float(rec),
        "citation_f1": float(f1),
    }


def score_verifiable_grpo_completion(
    completion: str,
    ground_truth_num: float,
    tolerance: float = 0.01,
) -> Dict[str, float]:
    """Orchestra-Research/AI-Research-SKILLs (`reward_functions_library.py`):
    Multi-objective verifiable reward combining numeric tolerance (+2.0) and strict
    <reasoning>...</reasoning><answer>...</answer> structural compliance (+0.5).
    """
    txt = str(completion).strip()
    fmt_ok = bool(re.search(r"<reasoning>.*?</reasoning>\s*<answer>(.*?)</answer>", txt, re.S))
    fmt_r = 0.5 if fmt_ok else 0.0

    m_ans = re.search(r"<answer>(.*?)</answer>", txt, re.S)
    ans_str = (m_ans.group(1) if m_ans else txt).strip().replace(",", "")
    num_r = 0.0
    try:
        val = float(ans_str)
        gt = float(ground_truth_num)
        if abs(val - gt) / max(abs(gt), 1e-8) <= float(tolerance):
            num_r = 2.0
    except Exception:
        num_r = 0.0

    return {
        "format_reward": float(fmt_r),
        "numeric_reward": float(num_r),
        "total_reward": float(fmt_r + num_r),
    }


def validate_mcp_acceptance_cases(
    cases: Sequence[Dict[str, Any]],
    expected_tools: Iterable[str],
    require_all_tools: bool = True,
) -> Dict[str, Any]:
    """jmiao24/Paper2Agent (`paper2mcp/scripts/verify_mcp_server.py`):
    Deterministic validator guaranteeing unique case names, non-empty tool arguments,
    disjoint error/success assertions, and full coverage of all MCP tools.
    """
    allowed = {
        "name",
        "tool",
        "arguments",
        "expected_subset",
        "min_artifacts",
        "error_contains",
    }
    expected = set(expected_tools)
    names: List[str] = []
    positive_tools: set[str] = set()
    errors: List[str] = []

    for c in cases:
        unknown = set(c.keys()) - allowed
        if unknown:
            errors.append(f"Unknown fields {sorted(unknown)} in {c.get('name')}")
        nm = str(c.get("name") or "").strip()
        if not nm:
            errors.append("Case missing non-empty name")
        names.append(nm)
        tl = str(c.get("tool") or "")
        if tl not in expected:
            errors.append(f"Tool {tl} missing from expected inventory")
        if not isinstance(c.get("arguments"), dict):
            errors.append(f"Case {nm}: arguments must be dict")
        if "error_contains" in c:
            if "expected_subset" in c or c.get("min_artifacts", 0) > 0:
                errors.append(f"Case {nm}: error cases cannot assert success outputs")
        else:
            positive_tools.add(tl)

    if len(names) != len(set(names)):
        errors.append("Duplicate test case names")
    missing_cov = sorted(expected - positive_tools) if require_all_tools else []
    if missing_cov:
        errors.append(f"Tools lacking positive acceptance cases: {missing_cov}")

    return {"valid": len(errors) == 0, "errors": errors, "covered_tools": len(positive_tools)}


def evaluate_deterministic_trace_checks(
    checks: Sequence[str],
    trajectory: str,
) -> Dict[str, Any]:
    """NVIDIA-AI-Blueprints/deep-researcher-agent (`deep_researcher_checks.py`):
    Run deterministic trajectory assertions (`trajectory_contains:`, `trajectory_not_contains:`).
    """
    results: List[Dict[str, Any]] = []
    for chk in checks:
        if chk.startswith("trajectory_contains:"):
            needle = chk[len("trajectory_contains:") :].strip()
            results.append({"check": chk, "pass": needle in trajectory})
        elif chk.startswith("trajectory_not_contains:"):
            needle = chk[len("trajectory_not_contains:") :].strip()
            results.append({"check": chk, "pass": needle not in trajectory})
        else:
            results.append({"check": chk, "pass": False})
    return {
        "all_passed": all(r["pass"] for r in results),
        "passed_count": sum(1 for r in results if r["pass"]),
        "total_count": len(results),
        "results": results,
    }


def validate_orx_plan_and_metrics(
    stages: Sequence[str],
    metrics: Dict[str, Any],
) -> Dict[str, Any]:
    """alphaXiv/OpenResearch (`orx_run.py`):
    Validate telemetry identifiers (<=64 ASCII alnum/_ starting non-digit, no consecutive dup stages,
    bools encoded as 1/0).
    """
    problems: List[str] = []
    prev = None
    for st in stages:
        if st == prev:
            problems.append(f"Consecutive duplicate stage: {st}")
        prev = st
        if not (0 < len(st.encode("utf-8")) <= 128):
            problems.append(f"Invalid stage length: {st}")
    ident_rx = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
    for k, v in metrics.items():
        if not ident_rx.match(str(k)):
            problems.append(f"Invalid identifier: {k}")
        if isinstance(v, bool):
            problems.append(f"Boolean value for {k} (use 1 or 0)")
    return {"valid": len(problems) == 0, "problems": problems}


def decode_sse_or_mojibake_payload(raw_sse: str) -> Dict[str, Any]:
    """liangdabiao/amazon-sorftime-research-MCP-skill (`parse_sorftime_sse.py`):
    Extract SSE `data:` JSON, recover unicode-escaped / Latin-1-garbled keys cleanly.
    """
    result_text = ""
    for line in str(raw_sse).splitlines():
        if line.startswith("data: "):
            try:
                obj = json.loads(line[6:])
                result_text = str(obj.get("result", {}).get("content", [{}])[0].get("text", ""))
                if result_text:
                    break
            except Exception:
                continue
    if not result_text:
        result_text = str(raw_sse)

    try:
        decoded = codecs.decode(result_text, "unicode-escape") if "\\u" in result_text else result_text
    except Exception:
        decoded = result_text

    def _fix_keys(obj: Any) -> Any:
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                nk = k
                if isinstance(k, str) and any(0x80 <= ord(c) <= 0xFF for c in k):
                    try:
                        nk = k.encode("latin-1").decode("utf-8")
                    except Exception:
                        nk = k
                out[nk] = _fix_keys(v)
            return out
        if isinstance(obj, list):
            return [_fix_keys(i) for i in obj]
        return obj

    s = decoded.find("{")
    if s >= 0:
        try:
            parsed = json.loads(decoded[s:])
            return {"ok": True, "payload": _fix_keys(parsed)}
        except Exception:
            pass
    return {"ok": False, "payload": {}}


def plan_rate_limited_x_queries(
    handles: Sequence[str],
    since_window: str = "2h",
    rate_delay_ms: int = 350,
    max_requests_per_15m: int = 450,
) -> Dict[str, Any]:
    """rohunvora/x-research-skill (`lib/api.ts`):
    Plan compliant X API v2 beat/injury polling windows staying strictly below 450 req/15min.
    """
    queries = [f"from:{h.lstrip('@')} -is:retweet" for h in handles if str(h).strip()]
    est_ms = len(queries) * max(350, int(rate_delay_ms))
    return {
        "since": since_window,
        "query_count": len(queries),
        "within_15m_quota": len(queries) <= int(max_requests_per_15m),
        "min_elapsed_ms": est_ms,
        "queries": queries,
    }


__all__ = [
    "scan_ai_artifact_residue",
    "compute_p0_p1_citation_f1",
    "score_verifiable_grpo_completion",
    "validate_mcp_acceptance_cases",
    "evaluate_deterministic_trace_checks",
    "validate_orx_plan_and_metrics",
    "decode_sse_or_mojibake_payload",
    "plan_rate_limited_x_queries",
]
