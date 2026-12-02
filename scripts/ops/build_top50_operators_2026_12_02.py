"""Validate Wave 2 JSONL feeds, audit foundry.db read-only, and rank Top 50 unwired operators."""

from __future__ import annotations

import datetime
import json
import pathlib
import re
import sqlite3
from collections import Counter

WT = pathlib.Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
FEEDS_DIR = WT / "brain" / "feeds" / "2026-12-02"
OUT_JSON = WT / "docs" / "engine" / "research" / "2026-12-02" / "TOP_50_UNWIRED_OPERATORS_2026_12_02.json"

CLINICAL_BAN_RE = re.compile(
    r"\b(concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda|510\(k\)|clinical diagnosis|brainstem)\b",
    re.IGNORECASE,
)

PRIORITY_TERMS = (
    "brier",
    "conformal",
    "venn-abers",
    "kelly",
    "logit",
    "copula",
    "sinkhorn",
    "transport",
    "causal",
    "epa",
    "cpoe",
    "kalman",
    "martingale",
    "savi",
    "shrinkage",
    "residual",
    "hierarchical",
    "hazard",
    "poisson",
    "bayesian",
    "calibration",
    "entropy",
    "variance",
    "bayesian",
)


def score_record(rec: dict) -> float:
    txt = f"{rec.get('formal_law_or_equation', '')} {rec.get('test_hypothesis', '')}".lower()
    score = 0.0
    for term in PRIORITY_TERMS:
        if term in txt:
            score += 2.0
    sub = str(rec.get("target_subsystem", ""))
    if sub in ("stage5_calibration", "stage1b_features", "stage3_simulation", "sgp_copula"):
        score += 3.0
    if rec.get("armstrong_class") in ("mathematical_theorem", "probability_law", "causal_operator"):
        score += 2.5
    if rec.get("license_tier") == "commercial_safe":
        score += 1.0
    if "=" in txt or ">" in txt or "<" in txt or "sum" in txt or "log" in txt:
        score += 1.5
    return round(score, 2)


def find_foundry_db() -> dict:
    candidates = [
        pathlib.Path(r"C:\Users\Garrett\Sports\brain\foundry.db"),
        pathlib.Path(r"C:\Users\Garrett\foundry\foundry.db"),
        WT / "brain" / "foundry.db",
    ]
    for c in candidates:
        if c.is_file():
            try:
                conn = sqlite3.connect(f"file:{c.as_posix()}?mode=ro", uri=True)
                tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
                counts = {}
                for t in tables:
                    if t.isidentifier():
                        counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                conn.close()
                return {"found": True, "path": str(c), "tables": counts}
            except sqlite3.Error as exc:
                return {"found": True, "path": str(c), "error": str(exc)[:180]}
    return {"found": False, "path": None}


def main() -> int:
    jsonl_files = sorted(FEEDS_DIR.glob("*.jsonl"))
    validation = {}
    all_records: list[dict] = []
    seen_formulas: set[str] = set()
    subsystem_counts: Counter[str] = Counter()

    for jp in jsonl_files:
        total = 0
        valid_json = 0
        ascii_ok = True
        clinical_hits = 0
        with jp.open("r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    continue
                total += 1
                if not all(ord(c) < 128 for c in s):
                    ascii_ok = False
                if CLINICAL_BAN_RE.search(s):
                    clinical_hits += 1
                try:
                    obj = json.loads(s)
                    valid_json += 1
                except json.JSONDecodeError:
                    continue
                if isinstance(obj, dict):
                    subsystem_counts[str(obj.get("target_subsystem", "unknown"))] += 1
                    key = re.sub(r"\s+", " ", str(obj.get("formal_law_or_equation", "")).lower())[:120]
                    if key and key not in seen_formulas:
                        seen_formulas.add(key)
                        all_records.append(obj)
        validation[jp.name] = {
            "total_lines": total,
            "valid_json": valid_json,
            "ascii_only": ascii_ok,
            "clinical_hits": clinical_hits,
            "valid": (total == valid_json and ascii_ok and clinical_hits == 0),
        }

    ranked = sorted(all_records, key=lambda r: (score_record(r), str(r.get("id", ""))), reverse=True)
    top50 = []
    for idx, rec in enumerate(ranked[:50], start=1):
        op = rec.get("executable_operator_spec") or {}
        top50.append({
            "rank": idx,
            "leverage_score": score_record(rec),
            "id": rec.get("id"),
            "source_title": rec.get("source_title"),
            "source_id": rec.get("source_id"),
            "license_tier": rec.get("license_tier"),
            "target_subsystem": rec.get("target_subsystem"),
            "armstrong_class": rec.get("armstrong_class"),
            "function_name": op.get("function_name"),
            "formal_law_or_equation": str(rec.get("formal_law_or_equation", ""))[:320],
            "test_hypothesis": str(rec.get("test_hypothesis", ""))[:220],
            "zero_bookmaker_verified": bool(rec.get("zero_bookmaker_verified", True)),
        })

    payload = {
        "generated_at_cst": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "feeds_validation": validation,
        "total_unique_records": len(all_records),
        "subsystem_distribution": dict(subsystem_counts),
        "foundry_db_readonly": find_foundry_db(),
        "top_50_operators": top50,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="ascii")
    print("Validated JSONLs:", {k: v["valid"] for k, v in validation.items()})
    print("Unique records:", len(all_records), "Top 50 written:", len(top50))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
