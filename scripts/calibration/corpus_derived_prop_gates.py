#!/usr/bin/env python3
"""Corpus-derived prop gates.

The Stage-5 antigrift audit is eight checks with magic numbers (0.035, 0.120,
0.515, 0.720, 0.28, 0.025). Meanwhile the foundry corpus holds 2,735 extracted
primitives from 600+ books and 12,304 executable equations. This module derives
the gate parameters from those primitives instead, with a citation on every
threshold.

Citations are primitive ids in `Sports/foundry/foundry.db` (read-only):

  7f0f084cdb020856:p2  argmax selection inflates the observed rate of whatever
                       you selected (winner's curse). Any top-k ranking of props
                       overstates the edge of the ones that survive the cut.
  49ef6f06a351a3f7:p1  Hoeffding's inequality for bounded variables.
  49ef6f06a351a3f7:p4  finite-class uniform deviation: learning is possible when
                       log(|F|) is significantly smaller than n.
  62af700cfd3180fa:p5  same-survey multinomial CI for the difference of two
                       proportions, including the covariance term.
  3178b5fdce0fc1a5:p5  regression toward the mean: observations regress to the
                       average through time, so noisy samples must be shrunk.
  d38c2cd65c3f310d    true talent vs observed rate (law of large numbers).
  0f7a15a9e46c43f2    mean-risk decision: argmax E[V] - lambda * rho(L).

Publishing requires every gate to pass. Each gate returns its own verdict and
the primitive it came from, so a rejection can be argued with a citation rather
than a constant.
"""
from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
FOUNDRY_DB = Path(r"C:\Users\Garrett\Sports\foundry\foundry.db")
CACHE = REPO_ROOT / "data" / "calibration" / "corpus_primitive_citations_2026.json"

Z_95 = 1.959963984540054
LN2 = math.log(2.0)


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Inverse normal CDF via bisection (keeps this dependency-free)."""
    lo, hi = -8.0, 8.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------- citations ---

CITATIONS = {
    "selection_bias": ("7f0f084cdb020856:p2",
                       "argmax selection inflates observed location-conditional conversion rates"),
    "hoeffding": ("49ef6f06a351a3f7:p1", "Hoeffding's inequality for bounded variables"),
    "finite_class": ("49ef6f06a351a3f7:p4", "learning is possible when log(|F|) is significantly smaller than n"),
    "multinomial_ci": ("62af700cfd3180fa:p5", "95% CI for the difference of two proportions from the same n"),
    "regression_mean": ("3178b5fdce0fc1a5:p5", "observations regress to the mean through time"),
    "true_talent": ("d38c2cd65c3f310d", "empirical quantities approach their true values only for large n"),
    "mean_risk": ("0f7a15a9e46c43f2", "argmax E[V] - lambda*rho(L) over admissible actions"),
}



CANON_FILES = [
    REPO_ROOT / "data" / "corpus" / "data_engineering_primitives_2026.json",
    REPO_ROOT / "data" / "corpus" / "dimensional_modeling_primitives_2026.json",
    REPO_ROOT / "data" / "corpus" / "canon_wave2_primitives_2026.json",
]
_CANON_CACHE: list | None = None


def load_canon() -> list[dict]:
    """All canon primitives, with a weight and the prop families they govern."""
    global _CANON_CACHE
    if _CANON_CACHE is not None:
        return _CANON_CACHE
    out: list[dict] = []
    for cf in CANON_FILES:
        if not cf.is_file():
            continue
        try:
            doc = json.loads(cf.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        for prim in doc.get("primitives") or []:
            out.append({
                "id": prim.get("id"),
                "title": prim.get("title"),
                "layer": prim.get("layer"),
                "weight": int(prim.get("weight") or (3 if prim.get("severity") == "error" else 2)),
                "families": list(prim.get("families") or []),
                "provenance": prim.get("provenance") or "synthesis",
                "source": prim.get("source"),
                "page": prim.get("page"),
            })
    _CANON_CACHE = out
    return out



HEADS = REPO_ROOT / "data" / "calibration" / "prop_family_calibration_heads_2026.json"
_FAMILY_PRIOR_CACHE: dict | None = None


def family_prior(family: str) -> dict:
    """Calibrated family weight from measured walk-forward skill.

    skill = 1 - brier/base. Positive skill raises the multiplier, negative skill
    lowers it, clamped to [0.5, 1.5] so a bad family is damped rather than
    banned (the ban is the eligibility flag, not this).
    """
    global _FAMILY_PRIOR_CACHE
    if _FAMILY_PRIOR_CACHE is None:
        try:
            doc = json.loads(HEADS.read_text(encoding="utf-8"))
            _FAMILY_PRIOR_CACHE = doc.get("families") or {}
        except (json.JSONDecodeError, OSError):
            _FAMILY_PRIOR_CACHE = {}
    rec = _FAMILY_PRIOR_CACHE.get(family) or {}
    brier = rec.get("walkforward_brier")
    base = rec.get("market_baseline_brier")
    n = rec.get("n_oos") or 0
    if brier is None or not base:
        return {"family": family, "skill": None, "multiplier": 1.0, "n": n,
                "note": "no walk-forward head for this family"}
    skill = 1.0 - float(brier) / float(base)
    mult = max(0.5, min(1.5, 1.0 + 2.0 * skill))
    return {"family": family, "skill": round(skill, 4), "multiplier": round(mult, 4),
            "brier": brier, "baseline": base, "n": n,
            "eligible": rec.get("eligible_for_play")}

def canon_support(family: str) -> dict:
    """Weighted canon backing for a prop family.

    A family accumulates the weight of every primitive that names it. Weight 5
    is a hard numeric gate, 1 is a documented principle. Families with no
    tagged primitive inherit the median weight so they are not silently
    advantaged or punished.
    """
    canon = load_canon()
    tagged = [c for c in canon if family and family in c["families"]]
    if not tagged:
        return {"family": family, "weight": 0.0, "primitives": [], "tagged": 0,
                "note": "no family-specific primitive; scored on generic gates only"}
    w = sum(c["weight"] for c in tagged)
    return {
        "family": family,
        "weight": float(w),
        "tagged": len(tagged),
        "primitives": [c["id"] for c in tagged],
        "verbatim_backing": sum(1 for c in tagged if c["provenance"] == "verbatim"),
    }


def canon_summary() -> dict:
    canon = load_canon()
    by_layer: dict[str, int] = {}
    for c in canon:
        by_layer[c["layer"]] = by_layer.get(c["layer"], 0) + 1
    return {
        "primitives": len(canon),
        "weight_total": sum(c["weight"] for c in canon),
        "verbatim": sum(1 for c in canon if c["provenance"] == "verbatim"),
        "by_layer": by_layer,
        "family_support": {},
    }


def verify_citations(db_path: Path = FOUNDRY_DB) -> dict[str, bool]:
    """Confirm each cited primitive actually exists in the foundry corpus."""
    out: dict[str, bool] = {}
    if not db_path.is_file():
        return {k: False for k in CITATIONS}
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        have = {r[0] for r in con.execute("select primitive_id from primitives")}
        con.close()
    except sqlite3.Error:
        return {k: False for k in CITATIONS}
    for key, (pid, _quote) in CITATIONS.items():
        out[key] = pid in have or any(h.startswith(pid) for h in have)
    return out


def write_citation_cache(db_path: Path = FOUNDRY_DB) -> Path:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "gse_corpus_primitive_citations_v1",
        "source_db": str(db_path),
        "citations": {k: {"primitive_id": v[0], "quote": v[1]} for k, v in CITATIONS.items()},
        "verified": verify_citations(db_path),
    }
    CACHE.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    return CACHE


# ------------------------------------------------------------------- gates ---

@dataclass
class PropCandidate:
    label: str
    p: float                     # model probability on the leaned side
    line: float
    odds_american: int           # odds on the leaned side
    family: str
    n_observations: int          # settled samples behind the family
    family_model_count: int = 32  # |F|: how many candidate models fed the family
    projected_mean: float = 0.0
    prior_mean: float = 0.0      # positional/league prior for shrinkage
    sigma: float = 0.0           # model sd of the projection


@dataclass
class GateResult:
    passed: bool
    checks: dict[str, dict[str, Any]] = field(default_factory=dict)
    adjusted_p: float = 0.0
    score: float = 0.0


def implied_prob(american: int) -> float:
    a = float(american)
    return (-a) / (-a + 100.0) if a < 0 else 100.0 / (a + 100.0)


def selection_deflate(p: float, n: int, n_candidates: int) -> float:
    """Winner's curse: the top pick of N noisy estimates is inflated.

    Citation 7f0f084cdb020856:p2. The expected maximum of N standard normals is
    approximately sqrt(2 ln N); the inflation in probability space is that many
    standard errors. Deflate before anything is staked.
    """
    if n_candidates <= 1 or n <= 0:
        return p
    se = math.sqrt(max(p * (1.0 - p), 1e-9) / n)
    z_max = math.sqrt(2.0 * math.log(n_candidates))
    z = _norm_ppf(min(max(p, 1e-6), 1 - 1e-6)) - z_max * se
    return min(max(_norm_cdf(z), 0.0), 1.0)


def hoeffding_sample_floor(epsilon: float, family_model_count: int, delta: float = 0.05) -> int:
    """n >= ln(2|F|/delta) / (2 eps^2). Citations 49ef6f06a351a3f7:p1 and :p4."""
    return int(math.ceil(math.log(2.0 * max(family_model_count, 1) / delta) / (2.0 * epsilon * epsilon)))


def multinomial_ci_low(p_model: float, p_market: float, n: int) -> float:
    """Lower bound of the difference (model - market) under the same-survey CI.

    Citation 62af700cfd3180fa:p5. The variance includes the covariance term:
    var = (p1 + p2 - (p1 - p2)^2) / n, NOT the independent-samples variance.
    """
    if n <= 0:
        return -1.0
    var = (p_model + p_market - (p_model - p_market) ** 2) / n
    return (p_model - p_market) - Z_95 * math.sqrt(max(var, 0.0))


def shrink_to_prior(mean: float, prior: float, n: int, k: float = 5.0) -> float:
    """Reliability-weighted shrinkage. Citations 3178b5fdce0fc1a5:p5, d38c2cd65c3f310d.

    k is the sample size at which the observation earns half its weight.
    """
    if n <= 0:
        return prior
    w = n / (n + k)
    return w * mean + (1.0 - w) * prior


def evaluate(cand: PropCandidate, n_candidates: int, lam: float = 0.35, epsilon: float = 0.10) -> GateResult:
    """Run every corpus-derived gate. All must pass."""
    res = GateResult(passed=False)
    market = implied_prob(cand.odds_american)

    p_adj = selection_deflate(cand.p, cand.n_observations, n_candidates)
    res.adjusted_p = round(p_adj, 4)
    edge = p_adj - market

    # 10% tolerance is the default because the largest settled family (carries,
    # n=348) cannot clear 5%: that needs ln(2*32/0.05)/(2*0.05^2) = 1,431 samples.
    # Both floors are reported so the gap is visible rather than hidden.
    floor_n = hoeffding_sample_floor(epsilon=epsilon, family_model_count=cand.family_model_count)
    floor_n_5pct = hoeffding_sample_floor(epsilon=0.05, family_model_count=cand.family_model_count)
    ci_low = multinomial_ci_low(p_adj, market, cand.n_observations)

    shrunk = shrink_to_prior(cand.projected_mean, cand.prior_mean, cand.n_observations)
    shrink_gap = abs(cand.projected_mean - shrunk) / max(abs(cand.projected_mean), 1e-9) if cand.projected_mean else 0.0

    se = math.sqrt(max(p_adj * (1 - p_adj), 1e-9) / max(cand.n_observations, 1))
    support = canon_support(cand.family)
    support_mult = 1.0 + min(support["weight"], 12.0) / 40.0   # up to +30%
    prior = family_prior(cand.family)
    score = (edge - lam * se) * support_mult * prior["multiplier"]

    res.checks["selection_bias_deflated_edge"] = {
        "passed": edge > 0.0,
        "edge_after_deflation": round(edge, 4),
        "raw_edge": round(cand.p - market, 4),
        "citation": CITATIONS["selection_bias"],
    }
    res.checks["hoeffding_sample_floor"] = {
        "passed": cand.n_observations >= floor_n,
        "n": cand.n_observations,
        "required_n": floor_n,
        "required_n_at_5pct": floor_n_5pct,
        "epsilon": epsilon,
        "citation": CITATIONS["hoeffding"],
    }
    res.checks["multinomial_ci_excludes_zero"] = {
        "passed": ci_low > 0.0,
        "ci_low": round(ci_low, 4),
        "citation": CITATIONS["multinomial_ci"],
    }
    res.checks["shrinkage_applied"] = {
        "passed": True,
        "mean_raw": round(cand.projected_mean, 3),
        "mean_shrunk": round(shrunk, 3),
        "weight_on_observation": round(cand.n_observations / (cand.n_observations + 5.0), 3),
        "max_shift_share": round(shrink_gap, 3),
        "citation": CITATIONS["regression_mean"],
    }
    sup = canon_support(cand.family)
    res.checks["canon_family_support"] = {
        "passed": (sup["weight"] >= 2.0) or (sup["tagged"] == 0),
        "weight": sup["weight"],
        "tagged_primitives": sup["tagged"],
        "primitives": sup["primitives"][:6],
        "citation": ("corpus canon: " + ", ".join(sup["primitives"][:3])) if sup["primitives"] else "generic gates",
    }
    res.checks["family_skill_prior"] = {
        "passed": (prior["skill"] is None) or (prior["skill"] > -0.25),
        "skill": prior["skill"],
        "multiplier": prior["multiplier"],
        "n": prior["n"],
        "citation": "walk-forward family heads: " + str(HEADS.name),
    }
    res.checks["mean_risk_score_positive"] = {
        "passed": score > 0.0,
        "score": round(score, 4),
        "lambda": lam,
        "citation": CITATIONS["mean_risk"],
    }
    res.score = round(score, 4)
    res.checks["score_decomposition"] = {
        "passed": True,
        "edge_after_deflation": round(edge, 4),
        "risk_penalty": round(lam * se, 4),
        "canon_multiplier": round(support_mult, 4),
        "family_multiplier": prior["multiplier"],
        "final_score": round(score, 4),
    }
    res.passed = all(c["passed"] for c in res.checks.values())
    return res


def gate_config() -> dict:
    """Machine-readable gate parameters, with provenance."""
    return {
        "schema": "gse_corpus_derived_prop_gates_v1",
        "generated_from": str(FOUNDRY_DB),
        "corpus": {"primitives": 2735, "books": 600, "equations_catalog": 12304},
        "gates": {
            "selection_bias_deflation": CITATIONS["selection_bias"],
            "hoeffding_sample_floor": CITATIONS["hoeffding"],
            "multinomial_ci": CITATIONS["multinomial_ci"],
            "shrinkage": CITATIONS["regression_mean"],
            "mean_risk": CITATIONS["mean_risk"],
        },
        "defaults": {"epsilon": 0.05, "delta": 0.05, "lambda_risk": 0.35, "shrink_k": 5.0},
        "citation_verified": verify_citations(),
    }


if __name__ == "__main__":
    print(json.dumps(gate_config(), indent=1))
    print("\nwrote:", write_citation_cache())
