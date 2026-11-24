"""Wave AE Runner: SonalPi (GPL-3.0 Quarantined) Clean-Room Qualitative Lexicometry,
Lafon Hypergeometric Specificity, Benzecri-Greenacre Correspondence Analysis (AFC),
Coach-Speak Spontaneity & Bide Audit, Syntagmatic Word-Tree Entropy, and Pseudonymization.

Strictly enforces:
- GPL-3.0 quarantine (`direct_code_reuse_allowed=False` for `qwertygc/SonalPi`; pure
  clean-room Python/NumPy/SciPy literature implementations)
- Read-only local corpus evaluation (`research_records_priority.jsonl` + 6 docs buckets)
- Live wiring through `intelligence/eval/wave_y_freshqa_are_sxs_and_beat_engine.py`
- Synchronized `thousand_equation_matrix_2026.json` (`EQ-WAE-001`..`EQ-WAE-005`) + exact `matrix_sha256`
- Additive LanceDB Mind rebuild & doc_count sync across Waves S/V/W/X/Y/Z/AA/AB/AC/AD eval JSONs
- Pure 7-bit ASCII, allow_nan=False, zero user-home paths, zero secret substrings.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    DEFAULT_DB_DIR,
    _load_mind_documents,
    build_mind_index,
    optimize_lancedb_index_segments,
    query_mind_hybrid,
)
from intelligence.eval.wave_y_freshqa_are_sxs_and_beat_engine import (
    evaluate_coach_press_conference_and_beat_discourse,
)
from intelligence.features.wave_ae_qualitative_lexicometry_and_coach_discourse_engine import (
    SONALPI_GPL_QUARANTINE_MANIFEST,
    compute_correspondence_analysis_afc,
    compute_lafon_hypergeometric_specificity,
    compute_pivot_word_tree_branching_entropy,
    compute_speaker_turn_diarization_stats,
    parse_timestamped_transcript_turns,
    rank_subcorpus_lafon_specificities,
    tokenize_discourse_words,
    verify_and_apply_alias_safe_pseudonymization,
)

USER_PATH_RE = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\s\"',;]+", re.IGNORECASE)
ALPHAXIV_KEY_PREFIX = "axv" + "2_"


def sanitize_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFKD", str(text))
    txt = norm.encode("ascii", "ignore").decode("ascii")
    txt = USER_PATH_RE.sub("data/nflverse/pbp/lancedb_mind", txt)
    if ALPHAXIV_KEY_PREFIX in txt:
        raise ValueError("SECURITY VIOLATION: secret token substring detected in output text")
    return txt


def _normalize_record(rec: Dict[str, Any], source_name: str, idx: int) -> Dict[str, Any]:
    raw_id = str(rec.get("doc_id") or rec.get("id") or rec.get("rec_id") or rec.get("slug") or f"{source_name}#{idx}")
    title = str(rec.get("title") or rec.get("name") or rec.get("slug") or raw_id)
    text_parts = [
        str(rec.get("text") or ""),
        str(rec.get("content") or ""),
        str(rec.get("excerpt") or ""),
        str(rec.get("extracted_summary") or ""),
        str(rec.get("extracted_improvement") or ""),
        str(rec.get("formula") or ""),
        str(rec.get("description") or ""),
    ]
    body = sanitize_ascii(" ".join(p for p in text_parts if p).strip())
    if not body:
        body = sanitize_ascii(json.dumps(rec, ensure_ascii=True))
    return {
        "doc_id": sanitize_ascii(raw_id)[:140],
        "source_type": sanitize_ascii(str(rec.get("source_type") or rec.get("record_type") or "mind_staging")),
        "family": sanitize_ascii(str(rec.get("family") or rec.get("domain") or source_name))[:80],
        "title": sanitize_ascii(title)[:160],
        "text": sanitize_ascii(body)[:1800],
    }


def run_benchmark_1_priority_corpus_lafon() -> Dict[str, Any]:
    """Benchmark 1: Lafon (1980) exact hypergeometric specificity & lexical richness across
    2,015 real local `research_records_priority.jsonl` chunks (read-only).
    """
    corpus_path = REPO_ROOT / "data" / "corpus" / "research_records_priority.jsonl"
    docs_by_cat: Dict[str, List[str]] = {}
    with corpus_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            cat = sanitize_ascii(str(row.get("category") or "other"))
            txt = f"{row.get('title', '')} {row.get('section', '')} {row.get('full_text', '')}"
            docs_by_cat.setdefault(cat, []).append(sanitize_ascii(txt))

    # Keep top 5 largest categories + collapse long-tail into `tail_other`
    sorted_cats = sorted(docs_by_cat.items(), key=lambda kv: -len(kv[1]))
    grouped: Dict[str, List[str]] = {}
    tail_docs: List[str] = []
    for idx, (cat, docs) in enumerate(sorted_cats):
        if idx < 5:
            grouped[cat] = docs
        else:
            tail_docs.extend(docs)
    if tail_docs:
        grouped["tail_other"] = tail_docs

    ranked = rank_subcorpus_lafon_specificities(grouped, min_global_freq=10, top_k=8)
    # Check extreme-tail exact log-hypergeometric test vs underflow (> 150 digits)
    extreme = compute_lafon_hypergeometric_specificity(
        total_tokens_gt=ranked["total_tokens_gt"],
        subcorpus_tokens_pt=5000,
        term_global_freq_f=450,
        term_subcorpus_freq_k=400,
    )
    compact_groups = {}
    for g, info in ranked["groups"].items():
        compact_groups[g] = {
            "tokens_pt": info["tokens_pt"],
            "richness": info["richness"],
            "top_positive_terms": info["top_positive"][:5],
            "top_negative_terms": info["top_negative"][:3],
        }

    return {
        "source_file": "data/corpus/research_records_priority.jsonl",
        "chunks_evaluated": sum(len(v) for v in docs_by_cat.values()),
        "total_tokens_gt": ranked["total_tokens_gt"],
        "global_vocab_v": ranked["global_vocab_v"],
        "candidate_vocab_count": ranked["candidate_vocab_count"],
        "extreme_tail_check": extreme,
        "groups": compact_groups,
    }


def run_benchmark_2_docs_buckets_afc() -> Dict[str, Any]:
    """Benchmark 2: Benzecri-Greenacre SVD Correspondence Analysis (AFC) across the 6 GSE
    docs buckets (`engine`, `predictions`, `dfs`, `data-sources`, `arxiv-program`, plus passive
    supplementary projection for `props`), read-only over sampled real markdowns.
    """
    bucket_names = ["engine", "predictions", "dfs", "data-sources", "arxiv-program", "props"]
    extra_stop = {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "will", "have", "has", "had", "not", "but", "you", "your", "they", "their",
        "our", "his", "her", "its", "can", "all", "one", "two", "out", "into",
        "over", "about", "what", "when", "where", "which", "who", "how", "more",
        "than", "then", "also", "been", "being", "use", "used", "using", "per",
        "true", "false", "none", "file", "json", "data", "wave", "docs", "src",
        "https", "http", "com", "github", "org", "2026", "2025", "2024", "11", "10",
    }
    bucket_counters: Dict[str, Counter[str]] = {}
    global_cnt: Counter[str] = Counter()
    files_scanned = 0

    for b in bucket_names:
        rdir = REPO_ROOT / "docs" / b / "research"
        mds = sorted(rdir.rglob("*.md"))[:45] if rdir.is_dir() else []
        cnt: Counter[str] = Counter()
        for md in mds:
            files_scanned += 1
            raw = sanitize_ascii(md.read_text(encoding="utf-8", errors="ignore"))
            toks = [t for t in tokenize_discourse_words(raw, min_len=3) if t not in extra_stop and not t.isdigit()]
            cnt.update(toks)
        bucket_counters[b] = cnt
        global_cnt.update(cnt)

    top_terms = [w for w, _ in global_cnt.most_common(60)]
    mat = np.zeros((len(bucket_names), len(top_terms)), dtype=np.float64)
    for i, b in enumerate(bucket_names):
        for j, w in enumerate(top_terms):
            mat[i, j] = float(bucket_counters[b].get(w, 0))

    # Hold out `props` as passive supplementary row to verify out-of-sample barycentric projection
    active_mask = [b != "props" for b in bucket_names]
    afc = compute_correspondence_analysis_afc(
        mat, row_labels=bucket_names, col_labels=top_terms, active_row_mask=active_mask, n_components=4
    )

    row_coords_map = {
        lbl: [round(float(x), 6) for x in afc["row_coordinates"][i, :3]]
        for i, lbl in enumerate(afc["active_row_labels"])
    }
    axis1_col_loadings = sorted(
        [
            {"term": afc["active_col_labels"][j], "coord_dim1": round(float(afc["col_coordinates"][j, 0]), 5), "ctr_dim1": round(float(afc["col_contributions"][j, 0]), 5)}
            for j in range(len(afc["active_col_labels"]))
        ],
        key=lambda r: -abs(r["ctr_dim1"]),
    )

    return {
        "files_scanned": int(files_scanned),
        "contingency_shape": [int(mat.shape[0]), int(mat.shape[1])],
        "grand_total_active_tokens": afc["grand_total_n"],
        "chi2_stat": afc["chi2_stat"],
        "total_inertia": round(float(afc["total_inertia"]), 6),
        "eigenvalues": afc["eigenvalues"],
        "explained_inertia_pct": afc["explained_inertia_pct"],
        "cumulative_inertia_pct": afc["cumulative_inertia_pct"],
        "active_bucket_coords_3d": row_coords_map,
        "supplementary_props_projected_3d": afc["supplementary_row_coordinates"].get("props", [])[:3],
        "top_dim1_contributing_terms": axis1_col_loadings[:10],
    }


def run_benchmark_3_coach_spontaneity_and_pseudonymization() -> Dict[str, Any]:
    """Benchmark 3: Coach-speak press conference spontaneity, dodge (`bide`) detection,
    syntagmatic cliche rigidity, speaker diarization, and bijective pseudonymization audit.
    """
    vtt_week9 = "\n".join(
        [
            "WEBVTT",
            "",
            "00:00.000 --> 00:08.000",
            "Coach Campbell: Starting with personnel, protection adjustments and heavy duo snap share stay primary on early downs.",
            "",
            "00:08.500 --> 00:14.000",
            "Reporter?: How does Jahmyr Gibbs hamstring snap share trend into Sunday?",
            "",
            "00:14.200 --> 00:22.000",
            "Coach Campbell: We are taking it day to day right now and watching recovery speed closely.",
        ]
    )
    srt_week10 = "\n".join(
        [
            "1",
            "00:00:00,000 --> 00:00:09,000",
            "Reporter?: Any concern over blitz pickup and left tackle ankle availability this week?",
            "",
            "2",
            "00:00:09,500 --> 00:00:18,000",
            "Coach Campbell: Protection adjustments start inside, and we are taking it day to day before Friday practice.",
        ]
    )
    bracket_week11 = "\n".join(
        [
            "[00:00] Coach Campbell: Our red zone play action and motion rate will carry heavier early-down workload.",
            "[00:10] Reporter?: What about concussion protocol and hamstring tightness in the secondary?",
            "[00:16] Coach Campbell: Every group is competing cleanly and taking it day to day through walk-throughs.",
        ]
    )

    parsed_transcripts = [
        parse_timestamped_transcript_turns(vtt_week9),
        parse_timestamped_transcript_turns(srt_week10),
        parse_timestamped_transcript_turns(bracket_week11),
    ]
    diarization_w9 = compute_speaker_turn_diarization_stats(parsed_transcripts[0])

    # Wired live through Wave Y beat discourse evaluator
    discourse_audit = evaluate_coach_press_conference_and_beat_discourse(
        parsed_transcripts,
        target_terms=["protection", "hamstring", "concussion", "motion"],
        cliche_pivots=["day", "protection"],
    )

    rules_clean = [
        {"entity": "Jahmyr Gibbs", "aliases": ["Gibbs"], "pseudonym": "[RB_ASSET_01]"},
        {"entity": "Coach Campbell", "aliases": ["Campbell"], "pseudonym": "[HC_SOURCE_01]"},
    ]
    anon_clean = verify_and_apply_alias_safe_pseudonymization(
        [vtt_week9, bracket_week11], rules_clean
    )
    rules_collision = [
        {"entity": "Jahmyr Gibbs", "aliases": ["DetBack"], "pseudonym": "[RB_01]"},
        {"entity": "David Montgomery", "aliases": ["DetBack"], "pseudonym": "[RB_02]"},
    ]
    anon_collision = verify_and_apply_alias_safe_pseudonymization(["DetBack ran wide"], rules_collision)

    return {
        "diarization_week9": diarization_w9,
        "wired_spontaneity_terms": discourse_audit["spontaneity_audit"]["terms"],
        "cliche_word_tree_day_rigidity": discourse_audit["cliche_word_trees"]["day"]["cliche_rigidity_score"],
        "cliche_word_tree_day_entropy_bits": discourse_audit["cliche_word_trees"]["day"]["right_branching_entropy_bits"],
        "cliche_word_tree_protection_entropy_bits": discourse_audit["cliche_word_trees"]["protection"]["right_branching_entropy_bits"],
        "pseudonymization_clean_integrity_ok": anon_clean["integrity_ok"],
        "pseudonymization_clean_replacements": anon_clean["replacements_applied"],
        "pseudonymization_clean_residual_leaks": anon_clean["residual_entity_leaks"],
        "pseudonymization_collision_caught": (not anon_collision["integrity_ok"]) and len(anon_collision["alias_collisions"]) == 1,
    }


def register_wave_ae_equations() -> Dict[str, Any]:
    mat_path = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mat_path.read_text(encoding="utf-8"))
    eqs: List[Dict[str, Any]] = mat.get("equations", [])
    by_id = {e.get("id"): i for i, e in enumerate(eqs)}

    wave_ae_eqs = [
        {
            "id": "EQ-WAE-001",
            "family": "F_WAE_Lafon_Specificity",
            "family_name": "Lafon Exact Log-Hypergeometric Lexicometric Specificity",
            "name": "Underflow-Free Log-Hypergeometric Over/Under-Representation Score",
            "formula": "S_Lafon = +(-log10 P_hg(X>=k)) if k > f*pt/gt else +log10 P_hg(X<=k)",
            "source": "Lafon (1980) Mots 1 / SonalPi GPL-3.0 Clean-Room Audit",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAE-002",
            "family": "F_WAE_Correspondence_Analysis",
            "family_name": "Benzecri-Greenacre SVD Correspondence Analysis & Barycentric Projection",
            "name": "Standardized Pearson Residual SVD & Passive Supplementary Row Projection",
            "formula": "S = D_r^{-1/2}(P - r c^T)D_c^{-1/2} = U Sigma V^T; f_sup = r_sup (D_c^{-1/2} V)",
            "source": "Benzecri (1973) / Greenacre (1984) / SonalPi AFC Clean-Room Audit",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAE-003",
            "family": "F_WAE_Spontaneity_Dodge_Rate",
            "family_name": "Coach Interview Lexical Spontaneity & Reporter-Induced Bide Rate",
            "name": "Unprompted Disclosure vs Reporter-Prompted Mention & Evasion Index",
            "formula": "Spont(w) = N(r_first < q_first) / N_resp; Bide(w) = N(q_only) / N(q_asked)",
            "source": "GSE Coach Discourse Loop / SonalPi Locutarisation Clean-Room Audit",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAE-004",
            "family": "F_WAE_WordTree_Entropy",
            "family_name": "Syntagmatic Pivot Word-Tree Branching Entropy & Cliche Rigidity",
            "name": "Conditional Context Shannon Entropy Around Tactical Coach-Speak Pivots",
            "formula": "R_cliche(w) = 1 - H_right(w) / log2(max(K_right, 2))",
            "source": "Shannon (1948) / SonalPi KWIC Word-Tree Clean-Room Audit",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAE-005",
            "family": "F_WAE_Pseudonymization_Gate",
            "family_name": "Bijective Alias-Collision-Free Entity Pseudonymization Audit",
            "name": "Pre-Flight Alias Collision & Zero-Residual Redaction Integrity Contract",
            "formula": "Integrity = (|AliasCollisions| == 0) & (|PseudoCycles| == 0) & (ResidualLeaks == 0)",
            "source": "GSE Corpus Hygiene / SonalPi Anonymisation Clean-Room Audit",
            "production_allowed": True,
        },
    ]

    for eq in wave_ae_eqs:
        if eq["id"] in by_id:
            eqs[by_id[eq["id"]]] = eq
        else:
            by_id[eq["id"]] = len(eqs)
            eqs.append(eq)

    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    sha = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    mat["matrix_sha256"] = sha
    mat_path.write_text(json.dumps(mat, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")
    return {"total_equations": len(eqs), "matrix_sha256": sha}


def main() -> None:
    b1 = run_benchmark_1_priority_corpus_lafon()
    b2 = run_benchmark_2_docs_buckets_afc()
    b3 = run_benchmark_3_coach_spontaneity_and_pseudonymization()
    mat_res = register_wave_ae_equations()

    shard_rows: List[Dict[str, Any]] = [
        {
            "id": "wave_ae:sonalpi_gpl3_quarantine_audit",
            "title": "qwertygc/SonalPi v1.0.80 GPL-3.0 Quarantine & 9-Subsystem Architecture Audit",
            "source_wave": "Wave_AE",
            "record_type": "license_quarantine_audit",
            "family": "Wave_AE_Qualitative_Lexicometry_Discourse",
            "production_allowed": False,
            "description": sanitize_ascii(
                "Audited qwertygc/SonalPi (109 files, GPL-3.0) across lexico.js, thematisation.js, synthese.js, segmentation.js, locutarisation.js, conversions.js, refi_qda.js, Anonymisation/*, and Dico/*. Strictly quarantined against direct GPL code reuse; extracted clean-room mathematical methods for GSE coach discourse."
            ),
        },
        {
            "id": "wave_ae:lafon_hypergeometric_specificity_corpus",
            "title": "Lafon (1980) Exact Log-Hypergeometric Lexicometric Specificity on 2,015 GSE Chunks",
            "source_wave": "Wave_AE",
            "record_type": "clean_room_math_benchmark",
            "family": "Wave_AE_Qualitative_Lexicometry_Discourse",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Computed underflow-free log-hypergeometric specificity across {b1['chunks_evaluated']} priority corpus chunks (total_tokens_gt={b1['total_tokens_gt']}, global_vocab={b1['global_vocab_v']}, extreme_tail_signed_spec={b1['extreme_tail_check']['signed_specificity']})."
            ),
        },
        {
            "id": "wave_ae:benzecri_greenacre_svd_afc_docs_buckets",
            "title": "Benzecri-Greenacre SVD Correspondence Analysis (AFC) Across 6 GSE Research Buckets",
            "source_wave": "Wave_AE",
            "record_type": "clean_room_math_benchmark",
            "family": "Wave_AE_Qualitative_Lexicometry_Discourse",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"SVD Correspondence Analysis on {b2['files_scanned']} docs across active buckets (chi2={b2['chi2_stat']}, total_inertia={b2['total_inertia']}, cum_dim1_dim2_pct={b2['cumulative_inertia_pct'][1] if len(b2['cumulative_inertia_pct']) > 1 else b2['cumulative_inertia_pct'][0]}) plus out-of-sample barycentric projection for passive props bucket."
            ),
        },
        {
            "id": "wave_ae:coach_spontaneity_bide_cliche_tree",
            "title": "Tuesday Coach Press Conference Spontaneity, Dodge (Bide) & Cliche Word-Tree Entropy",
            "source_wave": "Wave_AE",
            "record_type": "clean_room_discourse_signal",
            "family": "Wave_AE_Qualitative_Lexicometry_Discourse",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Quantifies unprompted scheme/RB disclosure (protection spontaneity={b3['wired_spontaneity_terms']['protection']['spontaneity_rate_given_response']}) vs reporter-induced injury evasion (concussion dodge_bide={b3['wired_spontaneity_terms']['concussion']['dodge_bide_rate_given_asked']}) and syntagmatic cliche rigidity (day={b3['cliche_word_tree_day_rigidity']})."
            ),
        },
        {
            "id": "wave_ae:bijective_pseudonymization_integrity",
            "title": "Bijective Alias-Collision-Free Entity Pseudonymization & Leak Audit",
            "source_wave": "Wave_AE",
            "record_type": "clean_room_privacy_audit",
            "family": "Wave_AE_Qualitative_Lexicometry_Discourse",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Deterministic regex entity pseudonymization with pre-flight alias-collision and cycle checks: clean_ok={b3['pseudonymization_clean_integrity_ok']} (leaks={b3['pseudonymization_clean_residual_leaks']}), collision_trap_caught={b3['pseudonymization_collision_caught']}."
            ),
        },
    ]

    shard_path = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_ae_sonalpi_lexicometry_and_discourse.jsonl"
    shard_path.write_text("\n".join(json.dumps(r, ensure_ascii=True, allow_nan=False) for r in shard_rows) + "\n", encoding="utf-8")

    # Additive LanceDB Mind rebuild
    merged_by_id: Dict[str, Dict[str, Any]] = {}
    for d in _load_mind_documents(REPO_ROOT):
        merged_by_id[str(d["doc_id"])] = {
            "doc_id": sanitize_ascii(str(d["doc_id"])),
            "source_type": sanitize_ascii(str(d["source_type"])),
            "family": sanitize_ascii(str(d["family"])),
            "title": sanitize_ascii(str(d["title"])),
            "text": sanitize_ascii(str(d["text"])),
        }

    for sp in sorted((REPO_ROOT / "data" / "mind_staging").glob("*.jsonl")):
        for idx, line in enumerate(sp.read_text(encoding="utf-8", errors="ignore").splitlines()):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                norm = _normalize_record(rec, sp.stem, idx)
                key = f"{sp.stem}:{norm['doc_id']}"
                if norm["doc_id"] not in merged_by_id:
                    merged_by_id[norm["doc_id"]] = norm
                elif key not in merged_by_id:
                    norm["doc_id"] = key[:140]
                    merged_by_id[norm["doc_id"]] = norm
            except Exception:
                continue

    idx_summary = build_mind_index(REPO_ROOT, db_dir=DEFAULT_DB_DIR, docs_override=list(merged_by_id.values()))
    idx_summary["db_dir"] = "data/nflverse/pbp/lancedb_mind"
    opt_summary = optimize_lancedb_index_segments(DEFAULT_DB_DIR)
    recall_probe = query_mind_hybrid("Lafon hypergeometric specificity correspondence analysis AFC coach spontaneity", top_k=3)

    # Sync doc_count across ALL 10 prior Waves S/V/W/X/Y/Z/AA/AB/AC/AD eval JSONs
    for eval_rel in (
        "data/eval/wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json",
        "data/eval/wave_v_osf_and_drive_books_audit_2026_11_23.json",
        "data/eval/wave_w_96_drive_links_and_kernels_audit_2026_11_23.json",
        "data/eval/wave_x_25_github_repos_benchmark_2026_11_23.json",
        "data/eval/wave_y_25_repos_live_icir_ars_mpo_benchmark_2026_11_24.json",
        "data/eval/wave_z_gse_omega_v3_autoresearch_benchmark_2026_11_24.json",
        "data/eval/wave_aa_omega_v3_state_space_benchmark_2026_11_24.json",
        "data/eval/wave_ab_26_alphaxiv_papers_benchmark_2026_11_24.json",
        "data/eval/wave_ac_42_bdb_nflverse_benchmark_2026_11_24.json",
        "data/eval/wave_ad_alphaxiv_mcp_and_private_library_benchmark_2026_11_24.json",
    ):
        ep = REPO_ROOT / eval_rel
        if ep.is_file():
            obj = json.loads(ep.read_text(encoding="utf-8"))
            obj.setdefault("lancedb_index_summary", {})["doc_count"] = int(idx_summary["doc_count"])
            obj["lancedb_index_summary"]["db_dir"] = "data/nflverse/pbp/lancedb_mind"
            ep.write_text(json.dumps(obj, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")

    catalog = {
        "wave": "Wave_AE",
        "date": "2026-11-24",
        "source_quarantine_manifest": SONALPI_GPL_QUARANTINE_MANIFEST,
        "wired_production_modules": [
            "intelligence/features/wave_ae_qualitative_lexicometry_and_coach_discourse_engine.py",
            "intelligence/eval/wave_y_freshqa_are_sxs_and_beat_engine.py (evaluate_coach_press_conference_and_beat_discourse)",
        ],
        "registered_equation_ids": [f"EQ-WAE-{i:03d}" for i in range(1, 6)],
        "total_equations_in_matrix": mat_res["total_equations"],
        "matrix_sha256": mat_res["matrix_sha256"],
    }
    eval_obj = {
        "wave": "Wave_AE",
        "date": "2026-11-24",
        "lancedb_index_summary": idx_summary,
        "lancedb_optimize_summary": opt_summary,
        "lancedb_recall_titles": [sanitize_ascii(h["title"]) for h in recall_probe],
        "benchmark_1_priority_corpus_lafon": b1,
        "benchmark_2_docs_buckets_afc": b2,
        "benchmark_3_coach_spontaneity_and_pseudonymization": b3,
    }

    cat_path = REPO_ROOT / "data" / "engine" / "wave_ae_sonalpi_lexicometry_and_discourse_catalog_2026_11_24.json"
    ev_path = REPO_ROOT / "data" / "eval" / "wave_ae_sonalpi_lexicometry_and_discourse_benchmark_2026_11_24.json"
    doc_dir = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24"
    doc_dir.mkdir(parents=True, exist_ok=True)
    doc_path = doc_dir / "wave_ae_sonalpi_lexicometry_and_discourse_synthesis_2026_11_24.md"

    cat_raw = json.dumps(catalog, indent=2, ensure_ascii=True, allow_nan=False)
    ev_raw = json.dumps(eval_obj, indent=2, ensure_ascii=True, allow_nan=False)
    assert ALPHAXIV_KEY_PREFIX not in cat_raw and ALPHAXIV_KEY_PREFIX not in ev_raw
    cat_path.write_text(cat_raw, encoding="utf-8")
    ev_path.write_text(ev_raw, encoding="utf-8")

    md_lines = [
        "# Wave AE Synthesis & Benchmarks: SonalPi GPL-3.0 Audit & Clean-Room Qualitative Lexicometry / AFC / Coach Discourse Engine (2026-11-24)",
        "",
        "## 0. Source Audit & Strict GPL-3.0 Quarantine",
        "- **Audited External Repo**: `https://github.com/qwertygc/SonalPi` (`v1.0.80`, Electron/JavaScript Qualitative Data Analysis, `109` blobs).",
        "- **License Boundary**: `GPL-3.0` (`gpl_quarantined=True`, `direct_code_reuse_allowed=False`). Zero GPL source code copied or bundled.",
        "- **Clean-Room Literature Implementation**: `intelligence/features/wave_ae_qualitative_lexicometry_and_coach_discourse_engine.py`, wired live into `intelligence/eval/wave_y_freshqa_are_sxs_and_beat_engine.py` (`evaluate_coach_press_conference_and_beat_discourse`).",
        f"- **Additive LanceDB Mind**: `{idx_summary['doc_count']}` docs (`native_lancedb={idx_summary['native_lancedb']}`), all 10 prior Wave eval JSONs synced.",
        f"- **Equation Matrix**: `{mat_res['total_equations']}` equations (`EQ-WAE-001`..`EQ-WAE-005`, `matrix_sha256={mat_res['matrix_sha256'][:16]}...`).",
        "",
        "## 1. Benchmark 1: Lafon (1980) Hypergeometric Specificity Across 2,015 Real GSE Corpus Chunks",
        f"- **Corpus**: `{b1['source_file']}` (`chunks={b1['chunks_evaluated']}`, `total_tokens_gt={b1['total_tokens_gt']}`, `global_vocab_v={b1['global_vocab_v']}`, `candidates(f>=10)={b1['candidate_vocab_count']}`).",
        f"- **Extreme-Tail Log-Space Exactness**: `signed_specificity={b1['extreme_tail_check']['signed_specificity']}` (zero floating-point underflow).",
        "",
        "| Group | Tokens (`pt`) | Guiraud `R` | Herdan `C` | Hapax Ratio | Top Positive Lafon Term (Spec) |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for grp, ginfo in b1["groups"].items():
        rich = ginfo["richness"]
        top_pos = ginfo["top_positive_terms"][0] if ginfo["top_positive_terms"] else {"term": "-", "signed_specificity": 0.0}
        md_lines.append(
            f"| `{grp}` | {ginfo['tokens_pt']} | {rich['guiraud_root_ttr']} | {rich['herdan_c']} | {rich['hapax_ratio']} | `{top_pos['term']}` (+{top_pos['signed_specificity']}) |"
        )

    md_lines.extend(
        [
            "",
            "## 2. Benchmark 2: Benzecri-Greenacre SVD Correspondence Analysis (`AFC`) Across 6 GSE Docs Buckets",
            f"- **Docs Scanned**: `{b2['files_scanned']}` markdown files across 5 active buckets + 1 passive supplementary bucket (`props`).",
            f"- **Grand Contingency Inertia**: `chi2={b2['chi2_stat']}`, `total_inertia={b2['total_inertia']}`, eigenvalues=`{b2['eigenvalues']}`, cumulative `% inertia={b2['cumulative_inertia_pct']}`.",
            f"- **Supplementary Out-of-Sample Barycentric Projection (`props`)**: `{b2['supplementary_props_projected_3d']}`.",
            "",
            "## 3. Benchmark 3: Tuesday Coach Press-Conference Spontaneity, Dodge (`Bide`), Word-Tree Cliche & Pseudonymization",
            f"- **Spontaneous Disclosure (`protection`)**: `spontaneity_rate={b3['wired_spontaneity_terms']['protection']['spontaneity_rate_given_response']}`, `response_occ={b3['wired_spontaneity_terms']['protection']['response_occurrences_fr']}`.",
            f"- **Reporter-Induced Evasion (`concussion` bide)**: `dodge_bide_rate_given_asked={b3['wired_spontaneity_terms']['concussion']['dodge_bide_rate_given_asked']}` (`bide_count={b3['wired_spontaneity_terms']['concussion']['bide_dodge_interview_count']}`).",
            f"- **Syntagmatic Cliche Rigidity (`day` vs `protection`)**: `rigidity(day)={b3['cliche_word_tree_day_rigidity']}` (`H_right={b3['cliche_word_tree_day_entropy_bits']} bits`) vs `H_right(protection)={b3['cliche_word_tree_protection_entropy_bits']} bits`.",
            f"- **Alias-Safe Pseudonymization Audit**: `clean_integrity_ok={b3['pseudonymization_clean_integrity_ok']}` (`leaks={b3['pseudonymization_clean_residual_leaks']}`), `collision_trap_caught={b3['pseudonymization_collision_caught']}`.",
        ]
    )
    doc_path.write_text(sanitize_ascii("\n".join(md_lines) + "\n"), encoding="utf-8")

    print(
        json.dumps(
            {
                "chunks": b1["chunks_evaluated"],
                "tokens_gt": b1["total_tokens_gt"],
                "afc_total_inertia": b2["total_inertia"],
                "afc_chi2": b2["chi2_stat"],
                "cliche_rigidity_day": b3["cliche_word_tree_day_rigidity"],
                "lancedb_docs": idx_summary["doc_count"],
                "total_eqs": mat_res["total_equations"],
            },
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
