"""Wave AE Clean-Room Qualitative Lexicometry, Correspondence Analysis (AFC),
Coach-Speak Spontaneity, Word-Tree Entropy, and Pseudonymization Integrity Engine.

License & Clean-Room Boundary:
- Audited repository: `https://github.com/qwertygc/SonalPi` (v1.0.80, Electron/JS,
  109 files, license: `GPL-3.0`).
- Because `qwertygc/SonalPi` is `GPL-3.0`, direct source code reuse or bundling is
  strictly quarantined (`direct_code_reuse_allowed=False`, `gpl_quarantined=True`).
- All algorithms in this module are 100% clean-room Python/NumPy/SciPy implementations
  derived from standard peer-reviewed quantitative linguistics and multivariate statistics
  literature:
    1. Lafon (1980), *Sur la variabilite de la frequence des formes dans un corpus*, Mots 1.
    2. Benzecri (1973) & Greenacre (1984), *Theory and Applications of Correspondence Analysis*.
    3. Guiraud (1954), Herdan (1960), & Shannon (1948), lexical richness & context entropy.
    4. Speaker turn diarization, interviewer-induced vs spontaneous mention tracking,
       and alias-collision-free deterministic pseudonymization auditing.

Designed for GSE's Tuesday-vs-Sunday Coach-Speak, Beat-Desk, and Post-Game Grading
Qualitative Discourse Loop (`AGENTS.md` THE LEARNING LOOP doctrine).
Strict 7-bit ASCII. Zero external pickle loads.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import math
import re
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

import numpy as np
from scipy import special, stats


SONALPI_GPL_QUARANTINE_MANIFEST: Dict[str, Any] = {
    "repo": "qwertygc/SonalPi",
    "url": "https://github.com/qwertygc/SonalPi",
    "version_inspected": "1.0.80",
    "license": "GPL-3.0",
    "gpl_quarantined": True,
    "direct_code_reuse_allowed": False,
    "clean_room_implementation": True,
    "production_module": "intelligence/features/wave_ae_qualitative_lexicometry_and_coach_discourse_engine.py",
    "audited_subsystems": [
        "modules/lexico.js (Lafon 1980 hypergeometric specificity, AFC contingency/eigen, spontaneity, word-tree)",
        "modules/thematisation.js (hierarchical qualitative theme taxonomy and span coding)",
        "modules/synthese.js (theme-by-interview cross-tabulation synthesis and multi-format export)",
        "modules/segmentation.js (word-rank reindexing, segment bounds validation, speaker compaction)",
        "modules/locutarisation.js (speaker diarization, duration/word share stats, question flagging)",
        "modules/conversions.js (SRT, WebVTT, plaintext, and diarized speaker transcript parsers)",
        "modules/refi_qda.js (REFI-QDA XML code-book and quotation coordinate exchange schema)",
        "modules/Anonymisation/* (deterministic entity/alias pseudonymization and conflict integrity)",
        "Dico/* (verb/irregular morphological inflection lookup tables)",
    ],
    "clean_room_literature_basis": [
        "Lafon (1980) Mots 1:127-165 - Exact hypergeometric lexical specificity",
        "Benzecri (1973) / Greenacre (1984) - SVD Correspondence Analysis & barycentric transition",
        "Guiraud (1954) / Herdan (1960) - Vocabulary richness laws (Root TTR, Herdan C)",
        "Shannon (1948) - Syntagmatic word-tree branching entropy and speaker dominance entropy",
    ],
}

_TOKEN_RE = re.compile(r"[a-z0-9']+")
_DEFAULT_STOPWORDS = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "will", "have", "has", "had", "not", "but", "you", "your", "they", "their",
        "our", "his", "her", "its", "can", "all", "one", "two", "out", "into",
        "over", "about", "what", "when", "where", "which", "who", "how", "more",
        "than", "then", "also", "been", "being", "use", "used", "using", "per",
    }
)


def tokenize_discourse_words(text: str, min_len: int = 2) -> List[str]:
    """Tokenize input text into normalized lowercase ASCII alphanumeric/apostrophe tokens."""
    toks = _TOKEN_RE.findall(str(text or "").lower())
    return [t.strip("'") for t in toks if len(t.strip("'")) >= min_len]


def _log_hypergeom_pmf(k: int, gt: int, f: int, pt: int) -> float:
    """Exact log P(X = k) for X ~ Hypergeometric(M=gt, n=f, N=pt) via gammaln."""
    # P(X=k) = C(f, k) * C(gt - f, pt - k) / C(gt, pt)
    if k < 0 or k > f or k > pt or (pt - k) > (gt - f):
        return float("-inf")
    log_c1 = special.gammaln(f + 1) - special.gammaln(k + 1) - special.gammaln(f - k + 1)
    log_c2 = special.gammaln(gt - f + 1) - special.gammaln(pt - k + 1) - special.gammaln(gt - f - pt + k + 1)
    log_den = special.gammaln(gt + 1) - special.gammaln(pt + 1) - special.gammaln(gt - pt + 1)
    return float(log_c1 + log_c2 - log_den)


def _exact_log_tail_hypergeom(k_start: int, gt: int, f: int, pt: int, upper: bool) -> float:
    """Underflow-free natural-log tail probability sum in extreme tails."""
    k_min = max(0, f + pt - gt)
    k_max = min(f, pt)
    if upper:
        if k_start <= k_min:
            return 0.0
        if k_start > k_max:
            return -300.0 * math.log(10.0)
        log_cur = _log_hypergeom_pmf(k_start, gt, f, pt)
        log_terms = [log_cur]
        j = k_start
        while j < k_max and len(log_terms) < 4096:
            num = (f - j) * (pt - j)
            den = (j + 1) * (gt - f - pt + j + 1)
            if num <= 0 or den <= 0:
                break
            log_cur = log_cur + math.log(num / den)
            log_terms.append(log_cur)
            if log_cur - log_terms[0] < -40.0:
                break
            j += 1
        return float(special.logsumexp(log_terms))
    else:
        if k_start >= k_max:
            return 0.0
        if k_start < k_min:
            return -300.0 * math.log(10.0)
        log_cur = _log_hypergeom_pmf(k_start, gt, f, pt)
        log_terms = [log_cur]
        j = k_start
        while j > k_min and len(log_terms) < 4096:
            num = j * (gt - f - pt + j)
            den = (f - j + 1) * (pt - j + 1)
            if num <= 0 or den <= 0:
                break
            log_cur = log_cur + math.log(num / den)
            log_terms.append(log_cur)
            if log_cur - log_terms[0] < -40.0:
                break
            j -= 1
        return float(special.logsumexp(log_terms))


def compute_lafon_hypergeometric_specificity(
    total_tokens_gt: int,
    subcorpus_tokens_pt: int,
    term_global_freq_f: int,
    term_subcorpus_freq_k: int,
) -> Dict[str, Any]:
    """Lafon (1980) exact log-hypergeometric lexical specificity index.

    Parameters
    ----------
    total_tokens_gt : int
        Total token count across the full reference corpus ($T$).
    subcorpus_tokens_pt : int
        Token count inside the target sub-corpus ($t$).
    term_global_freq_f : int
        Global frequency of the term in the reference corpus ($f$).
    term_subcorpus_freq_k : int
        Observed frequency of the term inside the target sub-corpus ($k$).

    Returns
    -------
    dict
        Signed specificity (`> 0` over-represented, `<= 0` under-represented),
        `polarity` (`POS` or `NEG`), expected frequency, enrichment ratio, and `p_value`.
    """
    gt = int(total_tokens_gt)
    pt = int(subcorpus_tokens_pt)
    f = int(term_global_freq_f)
    k = int(term_subcorpus_freq_k)

    if gt <= 0 or pt <= 0 or f <= 0 or pt > gt or f > gt or k < 0 or k > f or k > pt:
        return {
            "expected": 0.0,
            "enrichment_ratio": 0.0,
            "p_value": 1.0,
            "log10_p_value": 0.0,
            "signed_specificity": 0.0,
            "polarity": "NEU",
        }

    expected = float(f * pt) / float(gt)
    enrichment = float(k) / max(expected, 1e-12)
    upper = float(k) > expected

    if upper:
        p_scipy = float(stats.hypergeom.sf(k - 1, gt, f, pt))
    else:
        p_scipy = float(stats.hypergeom.cdf(k, gt, f, pt))

    if math.isfinite(p_scipy) and p_scipy >= 1e-12:
        log10_p = float(math.log10(min(1.0, max(p_scipy, 1e-300))))
        p_val = float(min(1.0, max(p_scipy, 1e-300)))
    else:
        ln_p = _exact_log_tail_hypergeom(k, gt, f, pt, upper=upper)
        log10_p = float(max(-300.0, min(0.0, ln_p / math.log(10.0))))
        p_val = float(10.0 ** log10_p)

    if upper:
        signed_spec = float(-log10_p)
        polarity = "POS"
    else:
        signed_spec = float(log10_p)
        polarity = "NEG"

    return {
        "expected": round(expected, 6),
        "enrichment_ratio": round(enrichment, 6),
        "p_value": p_val,
        "log10_p_value": round(log10_p, 6),
        "signed_specificity": round(signed_spec, 6),
        "polarity": polarity,
    }


def compute_lexical_richness_laws(tokens: Sequence[str]) -> Dict[str, Any]:
    """Compute Guiraud's Root TTR, Herdan's C, Hapax ratio, and Shannon lexical entropy."""
    n = len(tokens)
    if n == 0:
        return {
            "tokens_n": 0,
            "vocab_v": 0,
            "hapax_v1": 0,
            "ttr": 0.0,
            "guiraud_root_ttr": 0.0,
            "herdan_c": 0.0,
            "hapax_ratio": 0.0,
            "shannon_entropy_bits": 0.0,
        }
    counts = Counter(tokens)
    v = len(counts)
    v1 = sum(1 for c in counts.values() if c == 1)
    freqs = np.fromiter(counts.values(), dtype=np.float64)
    probs = freqs / float(n)
    entropy = float(-np.sum(probs * np.log2(probs)))
    herdan_c = float(math.log(v) / math.log(n)) if (n > 1 and v > 0) else 0.0
    return {
        "tokens_n": int(n),
        "vocab_v": int(v),
        "hapax_v1": int(v1),
        "ttr": round(float(v) / float(n), 6),
        "guiraud_root_ttr": round(float(v) / math.sqrt(float(n)), 6),
        "herdan_c": round(herdan_c, 6),
        "hapax_ratio": round(float(v1) / float(max(1, v)), 6),
        "shannon_entropy_bits": round(entropy, 6),
    }


def rank_subcorpus_lafon_specificities(
    corpus_docs_by_group: Mapping[str, Sequence[str]],
    min_global_freq: int = 5,
    top_k: int = 12,
    stopwords: Iterable[str] | None = None,
) -> Dict[str, Any]:
    """Rank over- and under-represented characteristic vocabulary per sub-corpus via Lafon (1980)."""
    stop = _DEFAULT_STOPWORDS if stopwords is None else frozenset(stopwords)
    group_counters: Dict[str, Counter[str]] = {}
    group_totals: Dict[str, int] = {}
    global_counter: Counter[str] = Counter()
    total_gt = 0

    for grp, docs in corpus_docs_by_group.items():
        cnt: Counter[str] = Counter()
        toks_grp: List[str] = []
        for d in docs:
            toks = [t for t in tokenize_discourse_words(d) if t not in stop]
            cnt.update(toks)
            toks_grp.extend(toks)
        group_counters[str(grp)] = cnt
        group_totals[str(grp)] = len(toks_grp)
        global_counter.update(cnt)
        total_gt += len(toks_grp)

    vocab_candidates = [w for w, f in global_counter.items() if f >= int(min_global_freq)]
    per_group: Dict[str, Any] = {}
    for grp, cnt in group_counters.items():
        pt = group_totals[grp]
        pos_list: List[Dict[str, Any]] = []
        neg_list: List[Dict[str, Any]] = []
        for w in vocab_candidates:
            f = int(global_counter[w])
            k = int(cnt.get(w, 0))
            res = compute_lafon_hypergeometric_specificity(total_gt, pt, f, k)
            entry = {
                "term": w,
                "k": k,
                "f": f,
                "expected": res["expected"],
                "signed_specificity": res["signed_specificity"],
                "p_value": res["p_value"],
            }
            if res["polarity"] == "POS":
                pos_list.append(entry)
            elif res["polarity"] == "NEG":
                neg_list.append(entry)

        pos_list.sort(key=lambda r: (-r["signed_specificity"], -r["k"], r["term"]))
        neg_list.sort(key=lambda r: (r["signed_specificity"], r["k"], r["term"]))
        all_tokens_flat = [w for w, c in cnt.items() for _ in range(c)]
        richness = compute_lexical_richness_laws(all_tokens_flat)
        per_group[grp] = {
            "tokens_pt": pt,
            "richness": richness,
            "top_positive": pos_list[:top_k],
            "top_negative": neg_list[:top_k],
        }

    return {
        "total_tokens_gt": int(total_gt),
        "global_vocab_v": int(len(global_counter)),
        "candidate_vocab_count": int(len(vocab_candidates)),
        "groups": per_group,
    }


def compute_correspondence_analysis_afc(
    contingency: np.ndarray,
    row_labels: Sequence[str],
    col_labels: Sequence[str],
    active_row_mask: Sequence[bool] | None = None,
    n_components: int = 3,
) -> Dict[str, Any]:
    """Clean-room Benzecri (1973) / Greenacre (1984) SVD Correspondence Analysis (AFC).

    Supports passive / supplementary out-of-sample rows via exact barycentric transition
    equations (`f_sup = r_sup_profile @ (D_c^{-1/2} V)`).
    """
    mat = np.asarray(contingency, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != len(row_labels) or mat.shape[1] != len(col_labels):
        raise ValueError("Contingency matrix shape must match row_labels and col_labels.")
    if np.any(mat < 0.0):
        raise ValueError("Contingency matrix must be non-negative.")

    if active_row_mask is None:
        mask = np.ones(mat.shape[0], dtype=bool)
    else:
        mask = np.asarray(active_row_mask, dtype=bool)
        if mask.shape[0] != mat.shape[0]:
            raise ValueError("active_row_mask length must match number of rows.")

    act_idx = np.where(mask)[0]
    sup_idx = np.where(~mask)[0]

    # Filter out zero-sum active rows and columns strictly within the active subtable
    row_sums_raw = np.sum(mat[act_idx], axis=1)
    keep_act = act_idx[row_sums_raw > 0.0]
    col_sums_raw = np.sum(mat[keep_act], axis=0) if keep_act.size else np.zeros(mat.shape[1])
    keep_col = np.where(col_sums_raw > 0.0)[0]

    if keep_act.size < 2 or keep_col.size < 2:
        raise ValueError("AFC requires at least 2 non-empty active rows and 2 non-empty columns.")

    n_act = mat[np.ix_(keep_act, keep_col)]
    grand_total = float(np.sum(n_act))
    P = n_act / grand_total
    r = np.sum(P, axis=1)
    c = np.sum(P, axis=0)

    dr_inv_sqrt = 1.0 / np.sqrt(r)
    dc_inv_sqrt = 1.0 / np.sqrt(c)
    residual = P - np.outer(r, c)
    chi2_stat = float(grand_total * np.sum((residual ** 2) / np.outer(r, c)))

    S = (dr_inv_sqrt[:, None] * residual) * dc_inv_sqrt[None, :]
    U, svals, Vt = np.linalg.svd(S, full_matrices=False)
    V = Vt.T

    # Non-trivial rank bound is min(I - 1, J - 1)
    max_rank = min(n_act.shape[0] - 1, n_act.shape[1] - 1)
    k_retain = min(max(1, int(n_components)), max_rank)

    all_eigvals = np.maximum(0.0, svals[:max_rank] ** 2)
    total_inertia = float(np.sum(all_eigvals))
    eigvals = all_eigvals[:k_retain]
    s_ret = svals[:k_retain]
    explained_pct = (
        (eigvals / total_inertia) * 100.0 if total_inertia > 1e-15 else np.zeros_like(eigvals)
    )

    U_k = U[:, :k_retain]
    V_k = V[:, :k_retain]
    F = dr_inv_sqrt[:, None] * U_k * s_ret[None, :]
    G = dc_inv_sqrt[:, None] * V_k * s_ret[None, :]

    # Squared distances to barycenter across full active space equal row/col total inertia weights
    row_dist2 = np.sum(((P / r[:, None]) - c[None, :]) ** 2 / c[None, :], axis=1)
    col_dist2 = np.sum(((P.T / c[:, None]) - r[None, :]) ** 2 / r[None, :], axis=1)

    safe_eig = np.where(eigvals > 1e-15, eigvals, 1.0)
    row_ctr = np.where(eigvals[None, :] > 1e-15, (r[:, None] * (F ** 2)) / safe_eig[None, :], 0.0)
    col_ctr = np.where(eigvals[None, :] > 1e-15, (c[:, None] * (G ** 2)) / safe_eig[None, :], 0.0)
    row_cos2 = np.where(row_dist2[:, None] > 1e-15, (F ** 2) / np.maximum(row_dist2[:, None], 1e-15), 0.0)
    col_cos2 = np.where(col_dist2[:, None] > 1e-15, (G ** 2) / np.maximum(col_dist2[:, None], 1e-15), 0.0)

    # Barycentric column transition vectors: Gamma_k = D_c^{-1/2} V_k = G_k / sigma_k
    gamma_cols = dc_inv_sqrt[:, None] * V_k
    sup_coords: Dict[str, List[float]] = {}
    for idx in sup_idx:
        vec = mat[idx, keep_col]
        vsum = float(np.sum(vec))
        if vsum > 0.0:
            prof = vec / vsum
            f_sup = prof @ gamma_cols
        else:
            f_sup = np.zeros(k_retain, dtype=np.float64)
        sup_coords[str(row_labels[idx])] = [round(float(x), 6) for x in f_sup]

    return {
        "active_row_labels": [str(row_labels[i]) for i in keep_act],
        "active_col_labels": [str(col_labels[j]) for j in keep_col],
        "supplementary_row_labels": [str(row_labels[i]) for i in sup_idx],
        "grand_total_n": round(grand_total, 4),
        "chi2_stat": round(chi2_stat, 6),
        "total_inertia": float(total_inertia),
        "eigenvalues": [round(float(x), 8) for x in eigvals],
        "explained_inertia_pct": [round(float(x), 4) for x in explained_pct],
        "cumulative_inertia_pct": [round(float(x), 4) for x in np.cumsum(explained_pct)],
        "row_coordinates": F,
        "col_coordinates": G,
        "row_contributions": row_ctr,
        "col_contributions": col_ctr,
        "row_cos2": row_cos2,
        "col_cos2": col_cos2,
        "gamma_transition": gamma_cols,
        "supplementary_row_coordinates": sup_coords,
    }


def _parse_time_seconds(ts: str) -> float:
    """Parse HH:MM:SS.mmm / MM:SS.mmm / HH:MM:SS,mmm into seconds."""
    cleaned = str(ts or "").strip().replace(",", ".")
    parts = cleaned.split(":")
    try:
        if len(parts) == 3:
            return float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2])
        if len(parts) == 2:
            return float(parts[0]) * 60.0 + float(parts[1])
        return float(parts[0])
    except ValueError:
        return 0.0


def parse_timestamped_transcript_turns(raw_text: str) -> List[Dict[str, Any]]:
    """Clean-room parser supporting WebVTT, SRT, and `[MM:SS] Speaker: text` interview blocks."""
    lines = [ln.rstrip() for ln in str(raw_text or "").splitlines()]
    turns: List[Dict[str, Any]] = []
    bracket_re = re.compile(r"^\[(\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?)\]\s*([^:]{1,48}):\s*(.+)$")
    cue_re = re.compile(
        r"^(\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?)\s*-->\s*(\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?)"
    )

    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if not ln or ln.upper() == "WEBVTT" or ln.isdigit():
            i += 1
            continue
        m_br = bracket_re.match(ln)
        if m_br:
            t_start = _parse_time_seconds(m_br.group(1))
            spk = m_br.group(2).strip()
            body = m_br.group(3).strip()
            is_q = spk.endswith("?") or ("reporter" in spk.lower()) or ("interviewer" in spk.lower())
            turns.append(
                {
                    "speaker": spk,
                    "is_question": bool(is_q),
                    "text": body,
                    "start_sec": t_start,
                    "end_sec": t_start + 5.0,
                }
            )
            i += 1
            continue
        m_cue = cue_re.match(ln)
        if m_cue:
            t_start = _parse_time_seconds(m_cue.group(1))
            t_end = _parse_time_seconds(m_cue.group(2))
            i += 1
            body_lines: List[str] = []
            while i < len(lines) and lines[i].strip():
                body_lines.append(lines[i].strip())
                i += 1
            joined = " ".join(body_lines).strip()
            spk = "Speaker"
            text_only = joined
            m_spk = re.match(r"^([^:]{1,40}):\s*(.+)$", joined)
            if m_spk:
                spk = m_spk.group(1).strip()
                text_only = m_spk.group(2).strip()
            is_q = spk.endswith("?") or ("reporter" in spk.lower()) or ("interviewer" in spk.lower())
            turns.append(
                {
                    "speaker": spk,
                    "is_question": bool(is_q),
                    "text": text_only,
                    "start_sec": t_start,
                    "end_sec": max(t_end, t_start),
                }
            )
            continue
        i += 1

    # Adjust synthetic bracket end times using next start time when consecutive
    for idx in range(len(turns) - 1):
        if turns[idx + 1]["start_sec"] > turns[idx]["start_sec"]:
            turns[idx]["end_sec"] = float(turns[idx + 1]["start_sec"])
    return turns


def compute_speaker_turn_diarization_stats(turns: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Summarize turn balance, word count, speaking duration, question share, and speaker entropy."""
    by_spk: Dict[str, Dict[str, Any]] = {}
    prev_spk = None
    total_words = 0
    total_q_words = 0
    total_dur = 0.0

    for t in turns:
        spk = str(t.get("speaker") or "Unknown").strip()
        is_q = bool(t.get("is_question", False) or spk.endswith("?"))
        toks = tokenize_discourse_words(str(t.get("text") or ""), min_len=1)
        n_w = len(toks)
        dur = max(0.0, float(t.get("end_sec", 0.0)) - float(t.get("start_sec", 0.0)))
        if spk not in by_spk:
            by_spk[spk] = {"speaker": spk, "is_question": is_q, "interventions": 0, "words": 0, "duration_sec": 0.0}
        if spk != prev_spk:
            by_spk[spk]["interventions"] += 1
            prev_spk = spk
        by_spk[spk]["words"] += n_w
        by_spk[spk]["duration_sec"] += dur
        total_words += n_w
        total_dur += dur
        if is_q:
            total_q_words += n_w

    rows = sorted(by_spk.values(), key=lambda r: (-r["words"], r["speaker"]))
    if total_words > 0 and rows:
        w_probs = np.array([r["words"] / float(total_words) for r in rows if r["words"] > 0], dtype=np.float64)
        spk_entropy = float(-np.sum(w_probs * np.log2(w_probs)))
    else:
        spk_entropy = 0.0

    for r in rows:
        r["duration_sec"] = round(float(r["duration_sec"]), 3)
        r["word_share"] = round(float(r["words"]) / float(max(1, total_words)), 6)

    return {
        "speaker_count": len(rows),
        "total_words": int(total_words),
        "total_duration_sec": round(total_dur, 3),
        "question_word_share": round(float(total_q_words) / float(max(1, total_words)), 6),
        "speaker_balance_entropy_bits": round(spk_entropy, 6),
        "speakers": rows,
    }


def evaluate_interview_lexical_spontaneity(
    transcripts: Sequence[Sequence[Mapping[str, Any]]],
    target_terms: Sequence[str],
) -> Dict[str, Any]:
    """Detect spontaneous interviewee vocabulary vs interviewer-prompted mentions vs dodges (`bides`).

    For each target term across N interviews:
      - `spontaneous`: interviewee uses the term BEFORE any reporter/question turn mentions it.
      - `prompted_only`: interviewee uses the term ONLY AFTER a reporter/question turn mentioned it.
      - `bide` (dodge): reporter/question turn asks about the term, interviewee NEVER utters it.
    """
    n_int = len(transcripts)
    results: Dict[str, Any] = {}
    for raw_term in target_terms:
        term = str(raw_term or "").strip().lower()
        term_rx = re.compile(r"\b" + re.escape(term) + r"[a-z]*\b")
        nb_fq = 0
        nb_fr = 0
        spont_cnt = 0
        prompted_cnt = 0
        bide_cnt = 0
        unmentioned_cnt = 0
        first_resp_positions: List[float] = []

        for tr in transcripts:
            first_q_idx = None
            first_r_idx = None
            q_hits = 0
            r_hits = 0
            n_turns = max(1, len(tr))
            for idx, turn in enumerate(tr):
                txt = str(turn.get("text") or "").lower()
                hits = len(term_rx.findall(txt))
                if hits <= 0:
                    continue
                is_q = bool(turn.get("is_question", False) or str(turn.get("speaker", "")).endswith("?"))
                if is_q:
                    q_hits += hits
                    if first_q_idx is None:
                        first_q_idx = idx
                else:
                    r_hits += hits
                    if first_r_idx is None:
                        first_r_idx = idx
            nb_fq += q_hits
            nb_fr += r_hits
            if first_r_idx is not None:
                first_resp_positions.append(float(first_r_idx) / float(max(1, n_turns - 1)))
                if first_q_idx is None or first_r_idx < first_q_idx:
                    spont_cnt += 1
                else:
                    prompted_cnt += 1
            elif first_q_idx is not None:
                bide_cnt += 1
            else:
                unmentioned_cnt += 1

        mentioned_in_resp = spont_cnt + prompted_cnt
        asked_or_spont = mentioned_in_resp + bide_cnt
        results[term] = {
            "total_occurrences": int(nb_fq + nb_fr),
            "question_occurrences_fq": int(nb_fq),
            "response_occurrences_fr": int(nb_fr),
            "spontaneous_interview_count": int(spont_cnt),
            "prompted_only_interview_count": int(prompted_cnt),
            "bide_dodge_interview_count": int(bide_cnt),
            "unmentioned_interview_count": int(unmentioned_cnt),
            "spontaneity_rate_given_response": round(float(spont_cnt) / float(max(1, mentioned_in_resp)), 6),
            "dodge_bide_rate_given_asked": round(float(bide_cnt) / float(max(1, bide_cnt + prompted_cnt)), 6)
            if (bide_cnt + prompted_cnt) > 0
            else 0.0,
            "mean_first_response_turn_norm": round(float(np.mean(first_resp_positions)), 6)
            if first_resp_positions
            else None,
            "interviews_analyzed": int(n_int),
            "active_topic_interviews": int(asked_or_spont),
        }

    return {"interviews_analyzed": int(n_int), "terms": results}


def compute_pivot_word_tree_branching_entropy(
    texts: Sequence[str],
    pivot_term: str,
    window: int = 4,
    top_syntagms: int = 8,
) -> Dict[str, Any]:
    """Compute forward/backward KWIC syntagmatic branching entropy & cliche rigidity around `pivot_term`."""
    piv = str(pivot_term or "").strip().lower()
    win = max(1, int(window))
    right_step1: Counter[str] = Counter()
    left_step1: Counter[str] = Counter()
    right_grams: Counter[Tuple[str, ...]] = Counter()
    left_grams: Counter[Tuple[str, ...]] = Counter()
    occ = 0

    for doc in texts:
        toks = tokenize_discourse_words(doc, min_len=1)
        n_t = len(toks)
        for i, tok in enumerate(toks):
            if tok != piv:
                continue
            occ += 1
            if i + 1 < n_t:
                r_seq = tuple(toks[i + 1 : min(n_t, i + 1 + win)])
                right_step1[r_seq[0]] += 1
                right_grams[r_seq] += 1
            if i - 1 >= 0:
                l_seq = tuple(reversed(toks[max(0, i - win) : i]))
                left_step1[l_seq[0]] += 1
                left_grams[l_seq] += 1

    def _entropy_bits(cnt: Counter[str]) -> float:
        tot = sum(cnt.values())
        if tot <= 0:
            return 0.0
        p = np.fromiter((v / float(tot) for v in cnt.values()), dtype=np.float64)
        return float(-np.sum(p * np.log2(p)))

    h_right = _entropy_bits(right_step1)
    h_left = _entropy_bits(left_step1)
    k_r = len(right_step1)
    if sum(right_step1.values()) < 2 or k_r == 0:
        rigidity = 0.0
    elif k_r == 1:
        rigidity = 1.0
    else:
        rigidity = max(0.0, min(1.0, 1.0 - (h_right / math.log2(float(k_r)))))

    return {
        "pivot_term": piv,
        "occurrences": int(occ),
        "right_unique_step1": int(k_r),
        "left_unique_step1": int(len(left_step1)),
        "right_branching_entropy_bits": round(h_right, 6),
        "left_branching_entropy_bits": round(h_left, 6),
        "cliche_rigidity_score": round(float(rigidity), 6),
        "top_right_syntagms": [
            {"phrase": " ".join((piv,) + g), "count": int(c)}
            for g, c in right_grams.most_common(top_syntagms)
        ],
        "top_left_syntagms": [
            {"phrase": " ".join(tuple(reversed(g)) + (piv,)), "count": int(c)}
            for g, c in left_grams.most_common(top_syntagms)
        ],
    }


def verify_and_apply_alias_safe_pseudonymization(
    texts: Sequence[str],
    rules: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Deterministic entity pseudonymization with bijective alias-collision & leak verification."""
    alias_owners: Dict[str, set[str]] = defaultdict(set)
    entity_pseudos: Dict[str, set[str]] = defaultdict(set)
    all_aliases_lower: set[str] = set()
    all_pseudos_lower: set[str] = set()
    pattern_pairs: List[Tuple[str, str]] = []

    for r in rules:
        canon = str(r.get("entity") or "").strip()
        pseudo = str(r.get("pseudonym") or "").strip()
        aliases = [canon] + [str(a).strip() for a in (r.get("aliases") or []) if str(a).strip()]
        if not canon or not pseudo:
            continue
        entity_pseudos[canon.lower()].add(pseudo.lower())
        all_pseudos_lower.add(pseudo.lower())
        for al in aliases:
            al_low = al.lower()
            alias_owners[al_low].add(canon.lower())
            all_aliases_lower.add(al_low)
            pattern_pairs.append((al, pseudo))

    alias_collisions = sorted([al for al, owners in alias_owners.items() if len(owners) > 1])
    conflicting_pseudonyms = sorted([ent for ent, ps in entity_pseudos.items() if len(ps) > 1])
    pseudonym_alias_cycles = sorted(all_aliases_lower.intersection(all_pseudos_lower))
    integrity_ok = (len(alias_collisions) == 0) and (len(conflicting_pseudonyms) == 0) and (len(pseudonym_alias_cycles) == 0)

    if not integrity_ok:
        return {
            "integrity_ok": False,
            "alias_collisions": alias_collisions,
            "conflicting_pseudonyms": conflicting_pseudonyms,
            "pseudonym_alias_cycles": pseudonym_alias_cycles,
            "residual_entity_leaks": None,
            "replacements_applied": 0,
            "redacted_texts": [],
        }

    # Longest-first compilation prevents partial prefix corruption on multi-token names
    unique_pairs = sorted(set(pattern_pairs), key=lambda kv: (-len(kv[0]), kv[0]))
    compiled = [
        (re.compile(r"\b" + re.escape(al) + r"\b", flags=re.IGNORECASE), pseudo, al.lower())
        for al, pseudo in unique_pairs
    ]

    redacted_texts: List[str] = []
    replacements = 0
    residual_leaks = 0
    for txt in texts:
        cur = str(txt)
        for rx, pseudo, _ in compiled:
            cur, n_sub = rx.subn(pseudo, cur)
            replacements += n_sub
        for rx, _, _ in compiled:
            residual_leaks += len(rx.findall(cur))
        redacted_texts.append(cur)

    return {
        "integrity_ok": bool(residual_leaks == 0),
        "alias_collisions": alias_collisions,
        "conflicting_pseudonyms": conflicting_pseudonyms,
        "pseudonym_alias_cycles": pseudonym_alias_cycles,
        "residual_entity_leaks": int(residual_leaks),
        "replacements_applied": int(replacements),
        "redacted_texts": redacted_texts,
    }


__all__ = [
    "SONALPI_GPL_QUARANTINE_MANIFEST",
    "tokenize_discourse_words",
    "compute_lafon_hypergeometric_specificity",
    "compute_lexical_richness_laws",
    "rank_subcorpus_lafon_specificities",
    "compute_correspondence_analysis_afc",
    "parse_timestamped_transcript_turns",
    "compute_speaker_turn_diarization_stats",
    "evaluate_interview_lexical_spontaneity",
    "compute_pivot_word_tree_branching_entropy",
    "verify_and_apply_alias_safe_pseudonymization",
]
