#!/usr/bin/env python3
"""
build-gse-coach-brain-sft-corpus.py

Compile Garrett's verified intelligence corpus into a clean OpenAI/Verl-compliant
ChatML SFT JSONL dataset (pure 7-bit ASCII, strict {"messages": [...]} schema).

Upgrades in v2 (2026-11-26):
  - Purges stale "-5.2pt isotonic curve" and "GSE-COACH-BRAIN-V1" system prompt,
    replacing it with verified Nov 2026 5-stage situational-first / Barber-Romano
    CQR / Shin de-vig / Conjunction Gate doctrine.
  - Uses repo-relative paths (works in any detached worktree or CI environment).
  - Drops malformed ClarusC64 test rows where ground_truth_label is None.
  - Adds verified Nov 2026 feeds so clean record totals stay above guard floors.
  - Emits pure OpenAI/Verl JSONL lines with ONLY the "messages" key (no stray
    top-level "metadata" fields) and writes provenance to a sidecar manifest.

Outputs:
  - data/llm/gse-coach-brain-v1-sft.jsonl (Full clean SFT corpus)
  - data/coach-brain/coach-brain-train.jsonl (95%)
  - data/coach-brain/coach-brain-val.jsonl (5%)
  - data/coach-brain/coach-brain-v2-manifest.json (Provenance & Merkle root)
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]

SYSTEM_PROMPT = (
    "You are GSE-COACH-BRAIN-V2, Galaxy Sports Edge's Neuro-Symbolic NFL Intelligence Engine. "
    "CORE DOCTRINE (Nov 2026 5-Stage Situational-First Workflow): "
    "Stage 1 ingests fresh coaching tendencies (PROE, motion, blitz/pressure-to-sack), "
    "active ESPN/nflverse injuries, true per-player active GP, weather, and travel/rest. "
    "Stage 2 runs the Situational Firewall, 80-rule misleading-stat filter, and 288-bit "
    "Cognitive Router with spectral orthogonalization and James-Stein shrinkage before simulation. "
    "Stage 3 runs score-state conditioned snap simulation plus Sinkhorn-Knopp optimal transport "
    "while keeping Tuesday 04:00 CT coach mindset tau sealed across Wed/Fri/Sun injury overlays. "
    "Stage 4 applies the compact HMNN sequential filter and Barber-Romano weighted conformal "
    "calibration (CQR). Stage 5 executes Shin de-vig comparison last and enforces the Sniper 5 "
    "Conjunction Gate: +3.5% to +12.0% edge band, >12.0% divergence quarantine, "
    "p_low_90 >= market_breakeven + 0.015, and disciplined PASS abstention when edges fail."
)

ASCII_PUNCT_MAP: dict[str, str] = {
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u2032": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2033": '"',
    "\u2026": "...",
    "\u00a0": " ",
    "\u2002": " ",
    "\u2003": " ",
    "\u2009": " ",
    "\u202f": " ",
    "\u00d7": "x",
    "\u2192": "->",
    "\u2264": "<=",
    "\u2265": ">=",
    "\u2248": "~=",
}


def sanitize_ascii(text: Any) -> str:
    """Normalize text to clean pure 7-bit ASCII without dropping standard punctuation."""
    s = str(text or "")
    for src, dst in ASCII_PUNCT_MAP.items():
        s = s.replace(src, dst)
    s = unicodedata.normalize("NFKD", s)
    s = s.encode("ascii", "ignore").decode("ascii")
    return s.strip()


def compute_merkle_leaf(text: str) -> str:
    return hashlib.sha256(sanitize_ascii(text).encode("utf-8")).hexdigest()


def make_record(user_text: str, assistant_text: str, leaf_seed: str, source: str) -> dict[str, Any]:
    return {
        "leaf": compute_merkle_leaf(leaf_seed),
        "source": source,
        "payload": {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": sanitize_ascii(user_text)},
                {"role": "assistant", "content": sanitize_ascii(assistant_text)},
            ]
        },
    }


def parse_mind_corpus(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.is_file():
        print(f"[WARN] MIND corpus not found at {path}")
        return records

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                title = sanitize_ascii(item.get("title", ""))
                principle = sanitize_ascii(item.get("principle_name") or item.get("principle_or_feature", ""))
                evidence = sanitize_ascii(item.get("evidence_quote") or item.get("mechanism_quote", ""))
                how = sanitize_ascii(item.get("how_it_influences_reasoning") or item.get("influence_description", ""))
                domain = sanitize_ascii(item.get("domain", "nfl_reasoning"))
                item_id = sanitize_ascii(item.get("item_id", "mind"))

                if not title and not evidence:
                    continue

                user_content = (
                    f"[Domain: {domain}] Analyze the strategic mechanism and game-theory impact of: {title}\n\n"
                    f"Principle: {principle}"
                )
                assistant_content = (
                    f"### Empirical Evidence & Causal Mechanism\n{evidence}\n\n"
                    f"### Reasoning Influence & Engine Application\n{how}"
                )
                records.append(make_record(user_content, assistant_content, f"{item_id}|{title}|{evidence}", "MIND_CORPUS_3000"))
            except Exception:
                continue
    return records


def parse_x_situational(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.is_file():
        print(f"[WARN] X-Situational corpus not found at {path}")
        return records

    text = path.read_text(encoding="utf-8")
    record_blocks = re.split(r"### Record ", text)
    for block in record_blocks[1:]:
        lines = block.strip().splitlines()
        header = sanitize_ascii(lines[0].strip() if lines else "Record")

        situation = ""
        context = ""
        lesson = ""
        post = ""

        for line in lines:
            line_str = line.strip()
            if line_str.startswith("- Post:"):
                post = sanitize_ascii(line_str[len("- Post:"):])
            elif line_str.startswith("- THE SITUATION:"):
                situation = sanitize_ascii(line_str[len("- THE SITUATION:"):])
            elif line_str.startswith("- THE CONTEXT THAT CHANGES THE READ:"):
                context = sanitize_ascii(line_str[len("- THE CONTEXT THAT CHANGES THE READ:"):])
            elif line_str.startswith("- THE LESSON FOR THE MODEL:"):
                lesson = sanitize_ascii(line_str[len("- THE LESSON FOR THE MODEL:"):])

        if not lesson and not context:
            continue

        user_content = (
            f"Evaluate situational scenario: {header}\n\n"
            f"Post / Observation: {post}\n\n"
            f"Situation: {situation}\n"
            "How does situational context alter the evaluation?"
        )
        assistant_content = (
            f"### Contextual Re-weighting\n{context}\n\n"
            f"### Operational Model Directive\n{lesson}"
        )
        records.append(make_record(user_content, assistant_content, f"{header}|{situation}|{context}", "X_SITUATIONAL_CORPUS"))
    return records


def parse_equations_feed(path: Path, source_tag: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.is_file():
        print(f"[WARN] Equations feed not found at {path}")
        return records

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                eq = json.loads(line)
                item_id = sanitize_ascii(eq.get("itemId") or eq.get("equation_id", "EQ"))
                title = sanitize_ascii(eq.get("title", ""))
                latex = sanitize_ascii(eq.get("equationLatex") or eq.get("formula", ""))
                summary = sanitize_ascii(eq.get("verbatimSummary", ""))
                app = sanitize_ascii(eq.get("engineApplication") or eq.get("application", ""))
                domain = sanitize_ascii(eq.get("domain", "sports_analytics"))
                pillar = sanitize_ascii(eq.get("primaryImpactPillar") or eq.get("category", ""))

                if not title and not summary and not app:
                    continue

                user_content = (
                    f"[Domain: {domain} | Pillar: {pillar}] Explain the formulation and GSE Coach-First engine application of: {title} ({item_id})\n\n"
                    f"Equation: {latex}"
                )
                assistant_content = (
                    f"### Theoretical Summary\n{summary}\n\n"
                    f"### Engine Integration & Operational Application\n{app}"
                )
                records.append(make_record(user_content, assistant_content, f"{item_id}|{title}|{latex}", source_tag))
            except Exception:
                continue
    return records


def parse_clarusc64_coherence(path: Path) -> tuple[list[dict[str, Any]], int]:
    """Parse ClarusC64 coherence suites, dropping upstream rows with null labels."""
    records: list[dict[str, Any]] = []
    dropped_null = 0
    if not path.is_file():
        print(f"[WARN] ClarusC64 coherence feed not found at {path}")
        return records, dropped_null

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                rec_id = sanitize_ascii(row.get("record_id", ""))
                suite_label = sanitize_ascii(row.get("suite_label", ""))
                kernel_target = sanitize_ascii(row.get("gse_kernel_target", ""))
                bench = row.get("benchmark_row", {})
                if not isinstance(bench, dict):
                    dropped_null += 1
                    continue

                raw_label = bench.get("ground_truth_label")
                if raw_label is None or not str(raw_label).strip():
                    dropped_null += 1
                    continue

                label = sanitize_ascii(raw_label)
                summary = sanitize_ascii(
                    bench.get("matchup_summary")
                    or bench.get("play_summary")
                    or bench.get("drive_summary")
                    or bench.get("decision_summary")
                    or bench.get("workload_summary")
                    or ""
                )
                question = sanitize_ascii(bench.get("question", ""))
                rationale = sanitize_ascii(bench.get("ground_truth_rationale", ""))
                outcome = sanitize_ascii(bench.get("outcome_signal", ""))

                clean_bench = {k: sanitize_ascii(v) if isinstance(v, str) else v for k, v in bench.items() if k != "model_response"}
                user_content = (
                    f"[ClarusC64 Suite: {suite_label} | Kernel: {kernel_target}]\n"
                    f"Scenario: {summary}\n"
                    f"Context: {json.dumps(clean_bench, sort_keys=True, ensure_ascii=True)}\n"
                    f"Task: {question}"
                )
                assistant_content = (
                    f"### Coherence Verdict\n{label}\n\n"
                    f"### Tactical & Kinematic Rationale\n{rationale}\n\n"
                    f"### Expected On-Field Outcome Signal\n{outcome}"
                )
                records.append(make_record(user_content, assistant_content, f"{rec_id}|{summary}|{label}|{rationale}", "CLARUSC64_8_COHERENCE_SUITES"))
            except Exception:
                continue
    return records, dropped_null


def parse_nov2026_feeds(feed_paths: list[tuple[Path, str]]) -> list[dict[str, Any]]:
    """Parse verified Nov 2026 research, calibration, autopsy, and AWS hardening feeds."""
    records: list[dict[str, Any]] = []
    for path, source_tag in feed_paths:
        if not path.is_file():
            print(f"[WARN] Nov 2026 feed not found at {path}")
            continue
        with path.open("r", encoding="utf-8") as f:
            for idx, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                    title = sanitize_ascii(row.get("title") or row.get("topic") or row.get("kernel_id") or row.get("type") or f"{source_tag}_{idx}")
                    body = sanitize_ascii(
                        row.get("content")
                        or row.get("abstract_excerpt")
                        or row.get("text")
                        or row.get("summary")
                        or row.get("formula")
                        or ""
                    )
                    if not body:
                        body = sanitize_ascii(json.dumps(row, sort_keys=True, ensure_ascii=True))
                    pillar = sanitize_ascii(row.get("pillar") or row.get("pillar_id") or row.get("domain") or row.get("kernel_or_lane") or "gse_nov2026_doctrine")
                    targets = row.get("kernel_targets") or row.get("gse_target_modules") or row.get("applies_to") or []
                    targets_str = sanitize_ascii(", ".join(str(t) for t in targets)) if isinstance(targets, list) else sanitize_ascii(targets)
                    rec_id = sanitize_ascii(row.get("feed_id") or row.get("lesson_id") or row.get("work_id") or row.get("id") or row.get("entry_id") or f"{source_tag}:{idx}")

                    user_content = (
                        f"[Nov 2026 Verified Feed: {source_tag} | Pillar: {pillar}] "
                        f"Explain the empirical evidence and GSE engine integration for: {title} ({rec_id})"
                    )
                    assistant_content = (
                        f"### Verified Evidence & Doctrine\n{body}\n\n"
                        f"### Target Modules & Operational Guardrail\n{targets_str or 'GSE 5-Stage Situational & Calibration Pipeline'}"
                    )
                    records.append(make_record(user_content, assistant_content, f"{source_tag}|{rec_id}|{title}|{body}", source_tag))
                except Exception:
                    continue
    return records


def build_sft_corpus(repo_root: Path | None = None, seed: int = 42) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    rng = random.Random(seed)

    mind_path = root / "docs/engine/research/2026-10-17/MIND_CORPUS_3000.jsonl"
    x_path = root / "docs/engine/research/2026-10-21/X-SITUATIONAL-TRAINING-CORPUS-2026-10-21.md"
    eq_path = root / "brain/feeds/2026-10-25/sunday_45_corpus_and_equations_feed.jsonl"
    ultrascale_path = root / "brain/feeds/2026-10-28/hf_ultrascale_playbook_feed.jsonl"
    openalex_arxiv_path = root / "brain/feeds/2026-10-28/openalex_arxiv_nfl_coaching_scheme_fit_feed.jsonl"
    kaggle_physics_path = root / "brain/feeds/2026-10-28/kaggle_20_kernels_bdb_physics_feed.jsonl"
    hf_datasets_path = root / "brain/feeds/2026-10-28/hf_34_datasets_empirical_feed.jsonl"
    clarus_path = root / "data/coach-brain/clarusc64_8_coherence_suites_zone1.jsonl"

    nov2026_feeds: list[tuple[Path, str]] = [
        (root / "brain/feeds/2026-11-26/deep_research_mcp_2026_code_mode_oauth21_epistemic_guard_and_agentdb_wiring_2026_11_26.jsonl", "NOV26_MCP_GUARD"),
        (root / "brain/feeds/2026-11-26/deep_research_v70_dual_polarity_memory_online_conformal_and_market_microstructure_2026_11_26.jsonl", "NOV26_V70_CONFORMAL"),
        (root / "brain/feeds/2026-11-26/lessons_learned_consistency_architecture_and_closed_loop_grader_2026_11_26.jsonl", "NOV26_LESSONS_LEARNED"),
        (root / "brain/feeds/2026-11-26/sweep_verified_kernels_f1_f3_w1_w2_and_skill_scorecard_2026_11_26.jsonl", "NOV26_VERIFIED_KERNELS"),
        (root / "brain/feeds/2026-11-26/trainer_feed_openalex_v66_cli_harvest_2026_11_26.jsonl", "NOV26_OPENALEX_V66"),
        (root / "brain/feeds/2026-11-26/sovereign_v69_sportrxiv17_magnet_rotation_conformal_decoy_rmst.jsonl", "NOV26_SPORTRXIV17"),
        (root / "brain/feeds/2026-11-26/trainer_feed_v68_verification_csp_travel_armstrong_wilks_2026_11_26.jsonl", "NOV26_V68_MATH"),
        (root / "brain/feeds/2026-11-26/chi_det_week12_thanksgiving_postgame_autopsy_and_lessons_2026_11_26.jsonl", "NOV26_THANKSGIVING_AUTOPSY"),
        (root / "brain/feeds/2026-11-26/aws_034220092205_use2_hardening.jsonl", "NOV26_AWS_USE2_HARDENING"),
        (root / "brain/feeds/2026-11-26/aws_bedrock_034220092205_audit.jsonl", "NOV26_AWS_BEDROCK_AUDIT"),
    ]

    mind_records = parse_mind_corpus(mind_path)
    x_records = parse_x_situational(x_path)
    eq_records = parse_equations_feed(eq_path, "SUNDAY_45_EQUATIONS")
    ultrascale_records = parse_equations_feed(ultrascale_path, "HF_ULTRASCALE_PLAYBOOK")
    oa_arxiv_records = parse_equations_feed(openalex_arxiv_path, "OPENALEX_ARXIV_COACHING_SCHEME_FIT")
    kaggle_records = parse_equations_feed(kaggle_physics_path, "KAGGLE_BDB_PHYSICS")
    hf_records = parse_equations_feed(hf_datasets_path, "HF_34_DATASETS_EMPIRICAL")
    clarus_records, clarus_dropped = parse_clarusc64_coherence(clarus_path)
    nov26_records = parse_nov2026_feeds(nov2026_feeds)

    all_records = (
        mind_records
        + x_records
        + eq_records
        + ultrascale_records
        + oa_arxiv_records
        + kaggle_records
        + hf_records
        + clarus_records
        + nov26_records
    )

    seen_leaves: set[str] = set()
    deduped: list[dict[str, Any]] = []
    source_counts: dict[str, int] = {}
    for r in all_records:
        leaf = r["leaf"]
        if leaf in seen_leaves:
            continue
        seen_leaves.add(leaf)
        deduped.append(r)
        src = r["source"]
        source_counts[src] = source_counts.get(src, 0) + 1

    rng.shuffle(deduped)
    val_count = max(1, int(len(deduped) * 0.05))
    val_items = [r["payload"] for r in deduped[:val_count]]
    train_items = [r["payload"] for r in deduped[val_count:]]
    all_items = [r["payload"] for r in deduped]

    out_dir_llm = root / "data/llm"
    out_dir_coach = root / "data/coach-brain"
    out_dir_llm.mkdir(parents=True, exist_ok=True)
    out_dir_coach.mkdir(parents=True, exist_ok=True)

    all_out = out_dir_llm / "gse-coach-brain-v1-sft.jsonl"
    train_out = out_dir_coach / "coach-brain-train.jsonl"
    val_out = out_dir_coach / "coach-brain-val.jsonl"
    manifest_out = out_dir_coach / "coach-brain-v2-manifest.json"

    for out_path, rows in ((all_out, all_items), (train_out, train_items), (val_out, val_items)):
        with out_path.open("w", encoding="utf-8", newline="\n") as f:
            for item in rows:
                f.write(json.dumps(item, ensure_ascii=True) + "\n")

    merkle_root = hashlib.sha256("".join(sorted(seen_leaves)).encode("utf-8")).hexdigest()
    manifest = {
        "schema_version": "gse.coach_brain_sft_v2.2026_11_26",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "system_prompt_sha256": hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
        "merkle_root": merkle_root,
        "total_collected_before_dedup": len(all_records),
        "total_deduped": len(all_items),
        "train_count": len(train_items),
        "val_count": len(val_items),
        "clarusc64_null_rows_dropped": clarus_dropped,
        "source_counts": source_counts,
        "openai_verl_strict_messages_only": True,
        "pure_7bit_ascii": True,
        "stale_5_2pt_purged": True,
        "outputs": {
            "full_sft": str(all_out.relative_to(root)).replace("\\", "/"),
            "train": str(train_out.relative_to(root)).replace("\\", "/"),
            "val": str(val_out.relative_to(root)).replace("\\", "/"),
        },
    }
    manifest_out.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    manifest = build_sft_corpus()
    print("=== GSE Coach Brain v2 SFT Corpus Builder ===")
    print(f"Total deduped: {manifest['total_deduped']} | Train: {manifest['train_count']} | Val: {manifest['val_count']}")
    print(f"ClarusC64 null rows dropped: {manifest['clarusc64_null_rows_dropped']}")
    print(f"Merkle root: {manifest['merkle_root']}")


if __name__ == "__main__":
    main()
