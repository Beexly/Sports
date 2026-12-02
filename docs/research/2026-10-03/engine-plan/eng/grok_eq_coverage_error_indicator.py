def coverage_error_indicator(y, prediction_set):
    """Guarded coverage error indicator from Wang, Zhou, Dobriban arXiv:2611.38217.
    e_t = 1{y_t notin C_t}.
    Fail-closed on empty/non-iterable set or non-hashable y where membership fails.
    """
    if prediction_set is None or not hasattr(prediction_set, '__iter__') or isinstance(prediction_set, (str, bytes)):
        return None
    try:
        return 1 if y not in prediction_set else 0
    except (TypeError, ValueError):
        return None
