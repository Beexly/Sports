def maicp_mission_level_score(robot_scores, k_required):
    """Guarded mission-level score from Cherenson & Panagou arXiv:2611.29037.
    S_c^mis(ω; r) := S_c,[K_c](ω; r)  (K-th order statistic of robot-level scores).
    Fail-closed on non-finite, non-numeric, empty, or invalid K.
    """
    import math
    try:
        if not isinstance(robot_scores, (list, tuple)) or len(robot_scores) == 0:
            return None
        scores = []
        for s in robot_scores:
            v = float(s)
            if not math.isfinite(v) or v < 0:
                return None
            scores.append(v)
        k = int(k_required)
        n = len(scores)
        if k < 1 or k > n:
            return None
        sorted_scores = sorted(scores)
        return sorted_scores[k - 1]  # 1-based K-th smallest
    except (TypeError, ValueError, OverflowError):
        return None
