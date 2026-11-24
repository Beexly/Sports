"""Fellegi-Sunter probabilistic player & entity linkage + multi-ID crosswalk.

Adapted from `moj-analytical-services/splink` (MIT) (`term_frequencies.py`,
`expectation_maximisation.py`) and `nflverse/nflreadpy` `ff_playerids`: implements
deterministic Jaro-Winkler + unsupervised EM `(m, u, lambda)` parameter estimation +
Splink exact Term-Frequency Bayes-factor adjustment (`log2(u / tf) * w`) while preserving
all temporal and `forbidden_2026_teams` contamination checks.
"""
from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
import re
import unicodedata
from typing import Any, Iterable, Mapping

import pandas as pd

from intelligence.identity.entity_resolver import (
    CanonicalEntityResolver,
    EntityResolutionContaminationError,
)

try:  # optional native splink package
    import splink  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    splink = None  # type: ignore[assignment]

_SUFFIX_RE = re.compile(r"\b(?:jr|sr|ii|iii|iv|v)\b\.?", re.I)
_PUNCT_RE = re.compile(r"[^a-z0-9\s]")

# Fellegi-Sunter prior and (m_k, u_k) reliability probabilities per comparison criterion
_FS_PRIOR = 0.02
_FS_WEIGHTS: dict[str, tuple[float, float]] = {
    "exact_norm": (0.94, 0.0005),
    "jw_high": (0.92, 0.0020),
    "jw_mid": (0.85, 0.0120),
    "surname_initial": (0.93, 0.0080),
    "team_match": (0.88, 0.0400),
    "pos_match": (0.96, 0.2200),
}


def normalize_player_name(name: Any) -> str:
    """Canonicalize noisy sportsbook / DFS player names (`D.J. Moore`, `Kenneth Walker III`)."""
    txt = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    txt = txt.replace("'", "").replace("-", " ")
    txt = _SUFFIX_RE.sub(" ", txt)
    txt = txt.replace(".", "")
    txt = _PUNCT_RE.sub(" ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def jaro_winkler(s1: str, s2: str, prefix_weight: float = 0.1) -> float:
    """Compute exact Jaro-Winkler string similarity in `[0.0, 1.0]`."""
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0
    max_dist = max(len1, len2) // 2 - 1
    if max_dist < 0:
        max_dist = 0
    s1_matches = [False] * len1
    s2_matches = [False] * len2
    matches = 0
    for i in range(len1):
        start = max(0, i - max_dist)
        end = min(i + max_dist + 1, len2)
        for j in range(start, end):
            if not s2_matches[j] and s1[i] == s2[j]:
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break
    if matches == 0:
        return 0.0
    t = 0
    k = 0
    for i in range(len1):
        if s1_matches[i]:
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                t += 1
            k += 1
    jaro = (matches / len1 + matches / len2 + (matches - t / 2.0) / matches) / 3.0
    prefix = 0
    for c1, c2 in zip(s1, s2):
        if c1 == c2 and prefix < 4:
            prefix += 1
        else:
            break
    return float(min(1.0, jaro + prefix * prefix_weight * (1.0 - jaro)))


def _norm_pos(pos: Any) -> str:
    p = str(pos or "").strip().upper()
    if p in {"HB", "FB"}:
        return "RB"
    if p in {"PK", "K"}:
        return "K"
    return p


def compute_splink_tf_adjustment_log2_bf(
    u_probability: float,
    tf_value: float | None,
    tf_adjustment_weight: float = 1.0,
    max_abs_adj: float = 4.5,
) -> float:
    """Exact Splink term-frequency Bayes factor adjustment (`splink/internals/term_frequencies.py`).

    Computes `clip(log2(u_probability / tf_value) * tf_adjustment_weight, -max_abs_adj, max_abs_adj)`.
    Common surnames (e.g., 'williams', 'smith') yield negative adjustment; rare surnames
    (e.g., 'tagovailoa', 'juszczyk') yield positive Bayes lift.
    """
    if tf_value is None or tf_value <= 0.0 or u_probability <= 0.0:
        return 0.0
    raw = math.log2(float(u_probability) / max(float(tf_value), 1e-6)) * float(tf_adjustment_weight)
    return float(max(-float(max_abs_adj), min(float(max_abs_adj), raw)))


def estimate_fellegi_sunter_em(
    agreement_vectors: Iterable[tuple[int, ...]],
    n_levels: tuple[int, ...],
    init_m: list[list[float]] | None = None,
    init_u: list[list[float]] | None = None,
    init_lambda: float = 0.05,
    max_iter: int = 30,
    tol: float = 1e-5,
) -> dict[str, Any]:
    """Unsupervised Fellegi-Sunter EM parameter estimator (`splink/internals/expectation_maximisation.py`).

    Compresses comparison vectors into exact unique agreement-pattern counts
    (`count_agreement_patterns_sql` equivalent), alternates E-step posterior match
    probability with M-step Laplace-smoothed `(m_k, u_k, lambda)` updates excluding
    missing levels (`gamma == -1`).
    """
    counts: Counter[tuple[int, ...]] = Counter(tuple(int(v) for v in vec) for vec in agreement_vectors)
    k_cols = len(n_levels)
    if not counts or k_cols == 0:
        return {"converged": False, "iterations": 0, "lambda_prior": float(init_lambda), "m_probs": [], "u_probs": []}

    m_probs: list[list[float]] = []
    u_probs: list[list[float]] = []
    for k, L in enumerate(n_levels):
        if init_m and k < len(init_m):
            m_row = [max(1e-5, float(x)) for x in init_m[k]]
        else:
            # Monotonic increasing match reliability prior toward highest agreement level L-1
            raw_m = [0.05 + 0.80 * (lvl / max(1, L - 1)) ** 2 for lvl in range(L)]
            sm = sum(raw_m)
            m_row = [x / sm for x in raw_m]
        if init_u and k < len(init_u):
            u_row = [max(1e-5, float(x)) for x in init_u[k]]
        else:
            raw_u = [max(0.01, (L - lvl) ** 2) for lvl in range(L)]
            su = sum(raw_u)
            u_row = [x / su for x in raw_u]
        m_probs.append(m_row)
        u_probs.append(u_row)

    lam = max(1e-4, min(0.50, float(init_lambda)))
    total_pairs = float(sum(counts.values()))
    converged = False
    iters = 0

    for it in range(1, int(max_iter) + 1):
        iters = it
        m_counts = [[1e-5 for _ in range(L)] for L in n_levels]
        u_counts = [[1e-5 for _ in range(L)] for L in n_levels]
        sum_match = 0.0

        # E-step over compressed agreement patterns
        for pat, cnt in counts.items():
            log_ratio = math.log(lam / (1.0 - lam))
            for k in range(k_cols):
                g = pat[k]
                if g < 0 or g >= n_levels[k]:
                    continue
                log_ratio += math.log(max(1e-7, m_probs[k][g]) / max(1e-7, u_probs[k][g]))
            log_ratio = max(-35.0, min(35.0, log_ratio))
            p_match = 1.0 / (1.0 + math.exp(-log_ratio))
            w_m = p_match * cnt
            w_u = (1.0 - p_match) * cnt
            sum_match += w_m
            for k in range(k_cols):
                g = pat[k]
                if 0 <= g < n_levels[k]:
                    m_counts[k][g] += w_m
                    u_counts[k][g] += w_u

        # M-step normalization excluding missing (-1)
        new_lam = max(1e-5, min(0.95, sum_match / max(1.0, total_pairs)))
        max_delta = abs(new_lam - lam)
        new_m: list[list[float]] = []
        new_u: list[list[float]] = []
        for k, L in enumerate(n_levels):
            sm = sum(m_counts[k]) or 1.0
            su = sum(u_counts[k]) or 1.0
            mr = [x / sm for x in m_counts[k]]
            ur = [x / su for x in u_counts[k]]
            for g in range(L):
                max_delta = max(max_delta, abs(mr[g] - m_probs[k][g]), abs(ur[g] - u_probs[k][g]))
            new_m.append(mr)
            new_u.append(ur)
        lam, m_probs, u_probs = new_lam, new_m, new_u
        if max_delta < float(tol):
            converged = True
            break

    return {
        "converged": converged,
        "iterations": iters,
        "unique_patterns": len(counts),
        "total_pairs": int(total_pairs),
        "lambda_prior": round(lam, 6),
        "m_probs": [[round(x, 6) for x in row] for row in m_probs],
        "u_probs": [[round(x, 6) for x in row] for row in u_probs],
    }


class FellegiSunterPlayerLinker:
    """Probabilistic Fellegi-Sunter entity matcher, EM estimator & `ff_playerids` crosswalk."""

    def __init__(self, candidates: Iterable[Mapping[str, Any]] | None = None, prior: float = _FS_PRIOR) -> None:
        self.prior = float(max(1e-5, min(0.5, prior)))
        self.candidates: list[dict[str, Any]] = []
        self._ff_records: list[dict[str, Any]] = []
        self.surname_tf: dict[str, float] = {}
        self.firstname_tf: dict[str, float] = {}
        if candidates:
            for c in candidates:
                self.candidates.append(dict(c))
            self._build_term_frequency_tables()

    def _build_term_frequency_tables(self) -> None:
        surnames: list[str] = []
        firsts: list[str] = []
        for c in self.candidates:
            nm = ""
            for nk in ("canonical_name", "name", "display_name", "player_display_name"):
                if c.get(nk):
                    nm = str(c[nk])
                    break
            toks = normalize_player_name(nm).split()
            if len(toks) >= 2:
                firsts.append(toks[0])
                surnames.append(toks[-1])
        if surnames:
            sc = Counter(surnames)
            tot_s = float(len(surnames))
            self.surname_tf = {k: v / tot_s for k, v in sc.items()}
        if firsts:
            fc = Counter(firsts)
            tot_f = float(len(firsts))
            self.firstname_tf = {k: v / tot_f for k, v in fc.items()}

    @classmethod
    def from_ff_playerids_parquet(cls, parquet_path: Path) -> "FellegiSunterPlayerLinker":
        linker = cls()
        if parquet_path.is_file():
            df = pd.read_parquet(parquet_path)
            cols = [
                "gsis_id", "pfr_id", "espn_id", "sleeper_id", "pff_id",
                "sportradar_id", "rotowire_id", "fantasypros_id", "name",
                "merge_name", "position", "team",
            ]
            use_cols = [c for c in cols if c in df.columns]
            recs = df[use_cols].dropna(subset=["name"]).to_dict(orient="records")
            linker._ff_records = recs
            linker.candidates = recs
            linker._build_term_frequency_tables()
        return linker

    def score_pair(
        self,
        query_name: str,
        cand_name: str,
        query_team: str | None = None,
        cand_team: str | None = None,
        query_pos: str | None = None,
        cand_pos: str | None = None,
        use_tf_adjustment: bool = True,
        tf_adjustment_weight: float = 0.65,
    ) -> dict[str, Any]:
        """Compute Fellegi-Sunter comparison vector, Bayes log-odds, Splink TF adj, and match probability."""
        qn = normalize_player_name(query_name)
        cn = normalize_player_name(cand_name)
        if not qn or not cn:
            return {"match_prob": 0.0, "log_odds": -20.0, "jw": 0.0, "gamma": {}, "tf_log2_adjustment": 0.0}

        jw = jaro_winkler(qn, cn)
        q_toks = qn.split()
        c_toks = cn.split()
        exact = qn == cn
        surname_init = (
            len(q_toks) >= 2
            and len(c_toks) >= 2
            and q_toks[-1] == c_toks[-1]
            and q_toks[0][0] == c_toks[0][0]
        )
        # Collapsed-initial match e.g. "dj moore" vs "d j moore" -> "djmoore" vs "djmoore"
        if qn.replace(" ", "") == cn.replace(" ", ""):
            exact = True
            jw = 1.0

        qt = CanonicalEntityResolver._normalize_team(query_team) if query_team else ""
        ct = CanonicalEntityResolver._normalize_team(cand_team) if cand_team else ""
        qp = _norm_pos(query_pos)
        cp = _norm_pos(cand_pos)

        gamma = {
            "exact_norm": 1 if exact else 0,
            "jw_high": 1 if jw >= 0.92 else 0,
            "jw_mid": 1 if (0.85 <= jw < 0.92) else 0,
            "surname_initial": 1 if surname_init else 0,
            "team_match": (1 if qt == ct else -1) if (qt and ct) else 0,
            "pos_match": (1 if qp == cp else -1) if (qp and cp) else 0,
        }

        llr = math.log2(self.prior / (1.0 - self.prior))
        # Mutual exclusion among jw tiers avoids double-counting exact with mid
        if gamma["exact_norm"]:
            m, u = _FS_WEIGHTS["exact_norm"]
            llr += math.log2(m / u)
        elif gamma["jw_high"]:
            m, u = _FS_WEIGHTS["jw_high"]
            llr += math.log2(m / u)
        elif gamma["jw_mid"]:
            m, u = _FS_WEIGHTS["jw_mid"]
            llr += math.log2(m / u)
        else:
            llr += math.log2((1.0 - _FS_WEIGHTS["jw_mid"][0]) / (1.0 - _FS_WEIGHTS["jw_mid"][1]))

        if gamma["surname_initial"]:
            m, u = _FS_WEIGHTS["surname_initial"]
            llr += math.log2(m / u)
        elif not exact:
            llr += math.log2((1.0 - _FS_WEIGHTS["surname_initial"][0]) / (1.0 - _FS_WEIGHTS["surname_initial"][1]))

        tf_adj = 0.0
        matched_tf: float | None = None
        if (
            use_tf_adjustment
            and self.surname_tf
            and len(q_toks) >= 2
            and len(c_toks) >= 2
            and q_toks[-1] == c_toks[-1]
        ):
            matched_tf = self.surname_tf.get(c_toks[-1])
            if matched_tf is not None:
                # Baseline average NFL surname frequency ~0.0025 under u_overall
                tf_adj = compute_splink_tf_adjustment_log2_bf(
                    u_probability=0.0025,
                    tf_value=matched_tf,
                    tf_adjustment_weight=tf_adjustment_weight,
                )
                llr += tf_adj

        for key in ("team_match", "pos_match"):
            val = gamma[key]
            m, u = _FS_WEIGHTS[key]
            if val == 1:
                llr += math.log2(m / u)
            elif val == -1:
                llr += math.log2((1.0 - m) / (1.0 - u))

        odds = 2.0 ** max(-30.0, min(30.0, llr))
        prob = odds / (1.0 + odds)
        return {
            "match_prob": round(float(prob), 6),
            "log_odds": round(float(llr), 4),
            "tf_log2_adjustment": round(float(tf_adj), 4),
            "matched_surname_tf": round(float(matched_tf), 6) if matched_tf is not None else None,
            "jw": round(float(jw), 4),
            "gamma": gamma,
        }

    def match_best(
        self,
        query_name: str,
        candidates: Iterable[Mapping[str, Any]] | None = None,
        team: str | None = None,
        position: str | None = None,
        min_prob: float = 0.80,
        name_keys: tuple[str, ...] = ("canonical_name", "name", "display_name", "player_display_name"),
    ) -> dict[str, Any] | None:
        pool = list(candidates) if candidates is not None else self.candidates
        best: dict[str, Any] | None = None
        best_score = -1.0
        for cand in pool:
            cname = ""
            for nk in name_keys:
                if cand.get(nk):
                    cname = str(cand[nk])
                    break
            if not cname:
                continue
            sc = self.score_pair(
                query_name,
                cname,
                query_team=team,
                cand_team=str(cand.get("current_team_id") or cand.get("team") or ""),
                query_pos=position,
                cand_pos=str(cand.get("position") or cand.get("pos") or ""),
            )
            if sc["match_prob"] > best_score:
                best_score = sc["match_prob"]
                best = {"record": dict(cand), **sc, "matched_name": cname}
        if best and best["match_prob"] >= float(min_prob):
            return best
        return None

    def crosswalk_external_ids(
        self,
        name: str,
        team: str | None = None,
        position: str | None = None,
        min_prob: float = 0.85,
    ) -> dict[str, Any] | None:
        """Look up `gsis_id`, `pfr_id`, `espn_id`, `sleeper_id`, `pff_id` from `ff_playerids`."""
        hit = self.match_best(name, candidates=self._ff_records, team=team, position=position, min_prob=min_prob)
        if not hit:
            return None
        rec = hit["record"]
        return {
            "matched_name": hit["matched_name"],
            "match_prob": hit["match_prob"],
            "gsis_id": rec.get("gsis_id"),
            "pfr_id": rec.get("pfr_id"),
            "espn_id": rec.get("espn_id"),
            "sleeper_id": rec.get("sleeper_id"),
            "pff_id": rec.get("pff_id"),
            "sportradar_id": rec.get("sportradar_id"),
            "rotowire_id": rec.get("rotowire_id"),
            "fantasypros_id": rec.get("fantasypros_id"),
        }


def resolve_with_contamination_guard(
    resolver: CanonicalEntityResolver,
    name_or_id: str,
    entity_type: str | None = "player",
    team_id: str | None = None,
    as_of_date: str = "2026-11-23",
    min_prob: float = 0.88,
) -> dict[str, Any]:
    """Resolve an entity with Fellegi-Sunter fallback while strictly preserving contamination guards.

    Exact matches run first. Only when `Unresolved entity` occurs does Fellegi-Sunter link
    among `resolver.by_id.values()`, and the linked canonical name is ALWAYS passed back
    through `resolver.resolve_entity(...)` so temporal windows and `forbidden_2026_teams`
    contamination checks can never be bypassed.
    """
    try:
        return resolver.resolve_entity(name_or_id, entity_type=entity_type, team_id=team_id, as_of_date=as_of_date)
    except EntityResolutionContaminationError as exc:
        if "Unresolved entity" not in str(exc):
            raise

    linker = FellegiSunterPlayerLinker()
    pool = [
        rec for rec in resolver.by_id.values()
        if not entity_type or str(rec.get("entity_type") or "").strip().lower() == entity_type.strip().lower()
    ]
    # Score on name (+ optional position) first without pre-filtering out forbidden teams so resolver can raise contamination error!
    hit = linker.match_best(name_or_id, candidates=pool, team=None, min_prob=min_prob)
    if not hit:
        raise EntityResolutionContaminationError(
            f"Unresolved entity '{name_or_id}' after Fellegi-Sunter linkage (min_prob={min_prob})"
        )
    winner_name = str(hit["record"].get("canonical_name") or hit["matched_name"])
    resolved = resolver.resolve_entity(winner_name, entity_type=entity_type, team_id=team_id, as_of_date=as_of_date)
    enriched = dict(resolved)
    enriched["fellegi_sunter_match_prob"] = hit["match_prob"]
    return enriched
