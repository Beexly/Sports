"""Wave AA Runner: Full State-Space + Graph Laplacian + Decomposed QB-EPA + 4-Family Logit GRPO-LOO + Murphy Decomposition.

Executes strictly on real local 1999-2026 NFL datasets (`schedules_2026.csv`, `schedules_master.parquet`,
`espn_qbr_week_through_2026_w10.parquet`), registers `EQ-WAA-001`..`EQ-WAA-006` in
`thousand_equation_matrix_2026.json` with exact `matrix_sha256`, rebuilds additive LanceDB Mind,
syncs `wave_s`/`v`/`w`/`x`/`y`/`z` eval JSONs, and emits pure 7-bit ASCII zero-NaN artifacts.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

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
from intelligence.models.wave_aa_gse_omega_v3_foundry_engine import (
    RSPLCommitRecord,
    run_full_10season_omega_v3_state_space_benchmark,
)

USER_PATH_RE = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\s\"',;]+", re.IGNORECASE)


def sanitize_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFKD", str(text))
    txt = norm.encode("ascii", "ignore").decode("ascii")
    return USER_PATH_RE.sub("data/nflverse/pbp/lancedb_mind", txt)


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


def register_wave_aa_equations() -> Dict[str, Any]:
    mat_path = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mat_path.read_text(encoding="utf-8"))
    eqs: List[Dict[str, Any]] = mat.get("equations", [])
    by_id = {e.get("id"): i for i, e in enumerate(eqs)}

    wave_aa_eqs = [
        {
            "id": "EQ-WAA-001",
            "family": "F_WAA_Spectral_Graph_Laplacian",
            "family_name": "Causal Graph Laplacian Rating & Effective Resistance",
            "name": "Regularized Inverse Laplacian Rating Differential & Edge Resistance",
            "formula": "L = D - W + reg*I; lap_diff = (L^{-1}b)_h - (L^{-1}b)_a; R_eff = L^{-1}_hh + L^{-1}_aa - 2*L^{-1}_ha",
            "source": "GSE-Omega v3.0 Spectral Graph Spine",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAA-002",
            "family": "F_WAA_MacKay_TrueSkill_Kalman",
            "family_name": "MacKay Evidence-Moderated Bayesian TrueSkill & Kalman Margin",
            "name": "Uncertainty-Moderated Skill Gap",
            "formula": "mackay_ts = (mu_h - mu_a + hfa) / sqrt(1 + (pi/8)*(sig_h^2 + sig_a^2)/beta^2)",
            "source": "GSE-Omega v3.0 Bayesian State-Space",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAA-003",
            "family": "F_WAA_StudentT_KeyNumber_BrowseConf",
            "family_name": "Student-t Key-Number Discrete Score-PMF & BrowseConf Quadrature",
            "name": "Empirical Key-Number Score PMF with 5-Node Epistemic Integration",
            "formula": "PMF(m) propto t_7((m - mu_k)/sig) * w_key(m); sum_{k=1}^5 w_k * sum_{m>0} PMF_k(m)",
            "source": "Alibaba-NLP/DeepResearch BrowseConf + GSE-Omega v3.0",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAA-004",
            "family": "F_WAA_4Family_Logit_GRPO_KL",
            "family_name": "4-Family Logit-Space GRPO-LOO + Acme KL Pooling",
            "name": "Log-Odds Trust-Region Ensemble Pooling",
            "formula": "p_raw = sigmoid(sum_{m=1}^4 w_m^{KL-GRPO} * logit(p_m))",
            "source": "google-deepmind/acme + Alibaba-NLP/DeepResearch",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAA-005",
            "family": "F_WAA_BooleFrechet_GraphConviction",
            "family_name": "Boole-Frechet Sign Coherence & Graph-Precision XX/100 Conviction",
            "name": "Coherence Clamp & Graph-Modulated Integer Conviction Score",
            "formula": "p_coh = clip(p_raw, p_pmf - 0.08, p_pmf + 0.08); conv = clip(round(50 + 95*|p-0.5|/sqrt(1 + 1.35*max(0, R_eff - 0.12))), 50, 99)",
            "source": "GSE-Omega v3.0 Fail-Closed Coherence Gate",
            "production_allowed": True,
        },
        {
            "id": "EQ-WAA-006",
            "family": "F_WAA_Murphy_Brier_Decomposition",
            "family_name": "Murphy (1973) Exact Brier Decomposition",
            "name": "Reliability minus Resolution plus Uncertainty Identity",
            "formula": "Brier_binned = sum_k (n_k/N)(p_k - y_k)^2 - sum_k (n_k/N)(y_k - y_bar)^2 + y_bar*(1 - y_bar)",
            "source": "Murphy (1973) + PROBAST Audit",
            "production_allowed": True,
        },
    ]

    for eq in wave_aa_eqs:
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
    bench = run_full_10season_omega_v3_state_space_benchmark(REPO_ROOT)
    mat_res = register_wave_aa_equations()

    oos = bench["oos_2016_2025"]
    zpk = bench["zero_peek_2022_2025"]
    h26 = bench["holdout_2026"]

    rspl_trace = [
        {
            "step_id": 0,
            "commit_hash": hashlib.sha256(b"waa-v2-base").hexdigest()[:7],
            "parent_hash": "root",
            "val_brier": bench["dev_v2_baseline_brier"],
            "delta_brier_bps": 0.0,
            "status": "COMMITTED",
            "description": "v2.0 15-feature state-space spine",
        },
        {
            "step_id": 1,
            "commit_hash": hashlib.sha256(b"waa-pruned-12").hexdigest()[:7],
            "parent_hash": hashlib.sha256(b"waa-v2-base").hexdigest()[:7],
            "val_brier": bench["dev_pruned_12_brier"],
            "delta_brier_bps": round((bench["dev_pruned_12_brier"] - bench["dev_v2_baseline_brier"]) * 10000.0, 2),
            "status": "COMMITTED",
            "description": "Pruned eff_hfa, qb_backup_shock_diff, pyth_diff -> 12 core features",
        },
        {
            "step_id": 2,
            "commit_hash": hashlib.sha256(b"waa-spliced-13").hexdigest()[:7],
            "parent_hash": hashlib.sha256(b"waa-pruned-12").hexdigest()[:7],
            "val_brier": round(float(bench["agent_r_splice"]["spliced_loss"]), 6),
            "delta_brier_bps": round((float(bench["agent_r_splice"]["spliced_loss"]) - bench["dev_v2_baseline_brier"]) * 10000.0, 2),
            "status": "SPLICED",
            "description": f"Agent-R sibling splice ({bench['agent_r_splice']['spliced_branch_name']})",
        },
    ]
    rspl_rec = RSPLCommitRecord(**rspl_trace[-1])

    shard_rows = [
        {
            "id": "wave_aa:state_space_graph_laplacian_spine",
            "title": "Wave AA 1999-2026 Causal State-Space, Graph-Laplacian Resistance & Decomposed QB-EPA Spine",
            "source_wave": "Wave_AA",
            "record_type": "state_space_benchmark",
            "family": "Wave_AA_Omega_v3_Foundry",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"1999-2026 spine rows={bench['spine_rows_1999_2026']}, dev_n={bench['dev_window_2016_2021_n']}, OOS 2016-2025 n={oos['n']} v3_master brier={oos['v3_master']['brier']:.5f} acc={oos['v3_master']['accuracy']:.5f} DM_z={oos['dm_z_v3_vs_v2']['dm_z']:.3f}; blind 2022-2025 n={zpk['n']} acc={zpk['v3_master']['accuracy']:.5f} brier={zpk['v3_master']['brier']:.5f}."
            ),
        },
        {
            "id": "wave_aa:boole_frechet_murphy_foundry",
            "title": "Wave AA 4-Family Logit GRPO-LOO, Student-t Key-Number BrowseConf, Murphy REL/RES & XX/100 Conviction",
            "source_wave": "Wave_AA",
            "record_type": "foundry_architecture",
            "family": "Wave_AA_Coherence_Conviction",
            "production_allowed": True,
            "description": sanitize_ascii(
                f"Boole-Frechet coherence={oos['boole_frechet_coherence_rate_pct']}%, Cox slope={oos['v3_master']['cox_slope']}, Murphy REL={oos['v3_master']['murphy_rel']} RES={oos['v3_master']['murphy_res']}, ACI 80/90={oos['distributional_margin']['aci_80']['realized_coverage']}/{oos['distributional_margin']['aci_90']['realized_coverage']}."
            ),
        },
    ]
    shard_path = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_aa_omega_v3_state_space_graph_laplacian.jsonl"
    shard_path.write_text("\n".join(json.dumps(r, ensure_ascii=True, allow_nan=False) for r in shard_rows) + "\n", encoding="utf-8")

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
    recall_probe = query_mind_hybrid("Graph Laplacian Effective Resistance MacKay TrueSkill Murphy decomposition", top_k=3)

    for eval_rel in (
        "data/eval/wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json",
        "data/eval/wave_v_osf_and_drive_books_audit_2026_11_23.json",
        "data/eval/wave_w_96_drive_links_and_kernels_audit_2026_11_23.json",
        "data/eval/wave_x_25_github_repos_benchmark_2026_11_23.json",
        "data/eval/wave_y_25_repos_live_icir_ars_mpo_benchmark_2026_11_24.json",
        "data/eval/wave_z_gse_omega_v3_autoresearch_benchmark_2026_11_24.json",
    ):
        ep = REPO_ROOT / eval_rel
        if ep.is_file():
            obj = json.loads(ep.read_text(encoding="utf-8"))
            obj.setdefault("lancedb_index_summary", {})["doc_count"] = int(idx_summary["doc_count"])
            obj["lancedb_index_summary"]["db_dir"] = "data/nflverse/pbp/lancedb_mind"
            ep.write_text(json.dumps(obj, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")

    catalog = {
        "wave": "Wave_AA",
        "date": "2026-11-24",
        "rspl_lineage_trace": rspl_trace,
        "terminal_rspl_commit": rspl_rec.commit_hash,
        "selected_base_12_features": bench["selected_base_12_features"],
        "use_orthogonal_synergy": bench["use_orthogonal_synergy"],
        "frozen_base_l2": bench["frozen_base_l2"],
        "terminal_grpo_acme_weights": bench["terminal_grpo_acme_weights"],
        "wired_existing_modules": [
            "intelligence/models/wave_z_gse_omega_v3_autoresearch_engine.py (compute_murphy_brier_decomposition + murphy_rel/res/unc in compute_probast_cox_calibration)",
        ],
        "total_equations_in_matrix": mat_res["total_equations"],
        "matrix_sha256": mat_res["matrix_sha256"],
    }
    eval_obj = {
        "wave": "Wave_AA",
        "date": "2026-11-24",
        "lancedb_index_summary": idx_summary,
        "lancedb_optimize_summary": opt_summary,
        "lancedb_recall_titles": [sanitize_ascii(h["title"]) for h in recall_probe],
        "omega_v3_state_space_benchmark": bench,
        "rspl_lineage_trace": rspl_trace,
    }

    cat_path = REPO_ROOT / "data" / "engine" / "wave_aa_omega_v3_state_space_catalog_2026_11_24.json"
    ev_path = REPO_ROOT / "data" / "eval" / "wave_aa_omega_v3_state_space_benchmark_2026_11_24.json"
    doc_dir = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24"
    doc_dir.mkdir(parents=True, exist_ok=True)
    doc_path = doc_dir / "wave_aa_omega_v3_state_space_graph_laplacian_benchmark_2026_11_24.md"

    cat_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")
    ev_path.write_text(json.dumps(eval_obj, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")

    md_lines = [
        "# Wave AA Audit: GSE-Omega v3.0 Full State-Space, Graph-Laplacian Resistance & 4-Family Logit GRPO-LOO",
        "",
        f"- **Causal Spine Coverage**: `{bench['spine_rows_1999_2026']}` rows (`1999-2026`, REG+POST) with `12` orthogonal core features (`elo_diff`, `ts_diff`, `kalman_margin`, `mom_diff`, `lap_diff`, `r_eff`, `mackay_mod_ts`, `qb_epa_diff`, `qb_pass_epa_diff`, `qb_rush_epa_diff`, `qb_sack_epa_diff`, `qb_qbr_diff`) + orthogonalized `rd_roster_qb_synergy`",
        f"- **Additive LanceDB Mind Index**: `{idx_summary['doc_count']}` docs (`native_lancedb={idx_summary['native_lancedb']}`)",
        f"- **Total Matrix Equations**: `{mat_res['total_equations']}` (`EQ-WAA-001`..`EQ-WAA-006`, `matrix_sha256` updated)",
        "",
        "## Real Local Zero-Peek REG+POST Benchmarks (Zero Market Lines)",
        f"- **Inner Dev (`2016-2021`, n={bench['dev_window_2016_2021_n']})**: `v2_baseline={bench['dev_v2_baseline_brier']:.5f}` -> `pruned_12={bench['dev_pruned_12_brier']:.5f}` -> `spliced={bench['agent_r_splice']['spliced_loss']:.5f}` (`L2_base={bench['frozen_base_l2']}`)",
        f"- **Full 10-Season OOS (`2016-2025`, n={oos['n']})**: `v2={oos['v2_baseline']['accuracy']:.4f} / brier={oos['v2_baseline']['brier']:.5f}` vs `v3_master={oos['v3_master']['accuracy']:.4f} / brier={oos['v3_master']['brier']:.5f}` (`DM z={oos['dm_z_v3_vs_v2']['dm_z']:.3f}`, `p_one={oos['dm_z_v3_vs_v2']['p_value_one_sided']:.4f}`, `cox_slope={oos['v3_master']['cox_slope']}`, `ece={oos['v3_master']['ece']}`, `coherence={oos['boole_frechet_coherence_rate_pct']}%`)",
        f"- **Blind Unseen (`2022-2025`, n={zpk['n']})**: `v2={zpk['v2_baseline']['accuracy']:.4f} / brier={zpk['v2_baseline']['brier']:.5f}` vs `v3_master={zpk['v3_master']['accuracy']:.4f} / brier={zpk['v3_master']['brier']:.5f}`",
        f"- **Holdout `2026` (n={h26.get('n', 0)})**: `v2={h26.get('v2_baseline', {}).get('accuracy', 0):.4f} / brier={h26.get('v2_baseline', {}).get('brier', 0):.5f}` vs `v3_master={h26.get('v3_master', {}).get('accuracy', 0):.4f} / brier={h26.get('v3_master', {}).get('brier', 0):.5f}`",
        f"- **Margin ACI Coverage (`2016-2025`)**: `80%={oos['distributional_margin']['aci_80']['realized_coverage']}`, `90%={oos['distributional_margin']['aci_90']['realized_coverage']}`, `MAE={oos['distributional_margin']['margin_mae_pts']} pts`, `RMSE={oos['distributional_margin']['margin_rmse_pts']} pts`",
        "",
    ]
    doc_path.write_text(sanitize_ascii("\n".join(md_lines)), encoding="utf-8")
    print(
        json.dumps(
            {
                "lancedb_docs": idx_summary["doc_count"],
                "total_eqs": mat_res["total_equations"],
                "oos_n": oos["n"],
                "oos_v3_acc": oos["v3_master"]["accuracy"],
                "oos_v3_brier": oos["v3_master"]["brier"],
                "dm_z": oos["dm_z_v3_vs_v2"]["dm_z"],
                "unseen_n": zpk["n"],
                "unseen_v3_acc": zpk["v3_master"]["accuracy"],
                "unseen_v3_brier": zpk["v3_master"]["brier"],
                "coherence_pct": oos["boole_frechet_coherence_rate_pct"],
            },
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
