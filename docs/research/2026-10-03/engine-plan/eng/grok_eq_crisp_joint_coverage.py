def crisp_joint_coverage(covered_horizons):
    """Guarded empirical joint coverage for CRISP sequence-level conformal regions.
    From Wei et al. arXiv:2611.41122 eq (2): P(forall t, y_t in Gamma_t) >= 1-alpha.
    covered_horizons: list of bools, True if the entire trajectory was covered.
    Returns fraction of fully covered trajectories if valid, else None (fail-closed).
    """
    import math
    try:
        if not isinstance(covered_horizons, (list, tuple)):
            return None
        if len(covered_horizons) == 0:
            return None
        covered = 0
        for c in covered_horizons:
            if not isinstance(c, bool):
                return None
            if c:
                covered += 1
        return covered / len(covered_horizons)
    except (TypeError, ValueError, OverflowError):
        return None
