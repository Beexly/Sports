from __future__ import annotations

import pandas as pd

from scripts.ops.build_nba_contextual_film_room_and_rl_autopsy import (
    classify_pbp_contextual_flags,
    compute_early_foul_trouble_keys,
    parse_clock_seconds,
    to_pure_ascii,
)


def test_classify_pbp_contextual_flags_and_foul_trouble_hooks() -> None:
    df = pd.DataFrame(
        [
            {
                "game_id": "g1",
                "sequence_number": 1,
                "period_number": 1,
                "clock_display_value": "9:42",
                "away_score": 4,
                "home_score": 6,
                "scoring_play": False,
                "score_value": 0,
                "shooting_play": False,
                "points_attempted": 0,
                "type_text": "Personal Foul",
                "text": "Star Player personal foul",
                "athlete_name_1": "Star Player",
            },
            {
                "game_id": "g1",
                "sequence_number": 2,
                "period_number": 1,
                "clock_display_value": "7:15",
                "away_score": 10,
                "home_score": 12,
                "scoring_play": False,
                "score_value": 0,
                "shooting_play": False,
                "points_attempted": 0,
                "type_text": "Shooting Foul",
                "text": "Star Player shooting foul",
                "athlete_name_1": "Star Player",
            },
            {
                "game_id": "g1",
                "sequence_number": 3,
                "period_number": 4,
                "clock_display_value": "4:20",
                "away_score": 90,
                "home_score": 112,
                "scoring_play": True,
                "score_value": 3,
                "shooting_play": True,
                "points_attempted": 3,
                "type_text": "Jump Shot",
                "text": "Bench Player makes 25-foot three point jumper",
                "athlete_name_1": "Bench Player",
            },
            {
                "game_id": "g2",
                "sequence_number": 4,
                "period_number": 4,
                "clock_display_value": "1:12",
                "away_score": 101,
                "home_score": 103,
                "scoring_play": False,
                "score_value": 0,
                "shooting_play": False,
                "points_attempted": 0,
                "type_text": "Technical Foul",
                "text": "Technical foul on Bench",
                "athlete_name_1": "",
            },
        ]
    )

    classified = classify_pbp_contextual_flags(df)
    assert bool(classified.loc[2, "is_garbage_q4"]) is True
    assert bool(classified.loc[2, "is_three_att"]) is True
    assert bool(classified.loc[3, "is_clutch"]) is True
    assert bool(classified.loc[3, "is_tech_flagrant"]) is True

    hooks = compute_early_foul_trouble_keys(classified)
    assert ("g1", "star player") in hooks
    assert ("g2", "") not in hooks

    assert parse_clock_seconds("4:20") == 260
    assert to_pure_ascii("Em\u2014dash and Luka Don\u010di\u0107") == "Em-dash and Luka Doncic"
