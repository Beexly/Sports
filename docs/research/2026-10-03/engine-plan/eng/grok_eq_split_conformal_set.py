def split_conformal_set(score_fn, x_test, candidates, qhat):
    """Guarded implementation of Angelopoulos et al. eq (2):
    C(X_test) = {y : s(X_test, y) <= qhat}
    Fail-closed: returns empty set on invalid inputs."""
    if not callable(score_fn) or qhat is None or not isinstance(candidates, (list, tuple)):
        return set()  # fail-closed
    try:
        return {y for y in candidates if score_fn(x_test, y) <= qhat}
    except Exception:
        return set()  # fail-closed
