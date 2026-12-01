from intelligence.features.cfbquant_audit import check_cfbquant_wiring
from intelligence.features.cfbquant_pipeline import (
    GLOSSARY_METRIC_COUNT,
    RIDGE_LAMBDA,
    compute_aq_production_scores,
    is_garbage_time,
)


def test_cfbquant_audit_reports_honest_wiring_state():
    audit = check_cfbquant_wiring(".")
    assert audit["intake_file_exists"] is True
    assert audit["pipeline_module_exists"] is True
    assert audit["ridge_lambda"] == 50
    assert audit["metrics_glossary_count"] == 264
    assert audit["is_wired_live"] is False


def test_cfbquant_garbage_time_and_ridge_solver():
    assert RIDGE_LAMBDA == 50.0
    assert GLOSSARY_METRIC_COUNT == 264
    assert is_garbage_time(3, 30) is True
    assert is_garbage_time(4, -22) is True
    assert is_garbage_time(2, 35) is False

    plays = [
        {"offense": "UGA", "defense": "BAMA", "quarter": 1, "score_diff": 0, "epa": 0.45},
        {"offense": "BAMA", "defense": "UGA", "quarter": 2, "score_diff": -7, "epa": -0.15},
        {"offense": "UGA", "defense": "BAMA", "quarter": 4, "score_diff": 28, "epa": 1.20},  # garbage time excluded
    ]
    scores = compute_aq_production_scores(plays)
    by_team = {s["team"]: s for s in scores}
    assert set(by_team) == {"BAMA", "UGA"}
    assert by_team["UGA"]["aq_production_score"] > by_team["BAMA"]["aq_production_score"]
