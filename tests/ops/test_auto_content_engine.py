from __future__ import annotations

from scripts.ops.gse_auto_content_engine import build_daily_funnel_drafts


def test_build_daily_funnel_drafts_clean_ascii_and_no_free_picks():
    snap = {
        "scoreboard": {
            "week": 12,
            "games": [
                {
                    "matchup": "PHI@DAL",
                    "weather": {"indoor_neutral": 1.0, "passing_suppression_index": 0.0, "expected_total_drop_pts": 0.0},
                },
                {
                    "matchup": "KC@BUF",
                    "weather": {"indoor_neutral": 0.0, "wind_mph": 19.5, "passing_suppression_index": 0.34, "expected_total_drop_pts": -5.68},
                },
            ],
        },
        "injuries": {"by_team": {"NE": [{"player": "Drake Maye"}], "MIN": [{"player": "Aaron Jones"}]}},
    }
    wf = {"environment_metrics": {"indoor_dome": {"ece": 0.0818}, "outdoor": {"ece": 0.0752}}}
    ev = {"counts": {"total_edges": 154, "by_sport": {"NFL": 38, "NBA": 116, "NHL": 0}}}

    out = build_daily_funnel_drafts(snapshot=snap, walkforward=wf, ev_board=ev, write_outputs=False)
    assert out["draft_only"] is True
    assert len(out["drafts"]) == 3
    for d in out["drafts"]:
        assert all(ord(ch) <= 127 for ch in d["root_post"])
        assert "KC@BUF" in out["drafts"][0]["root_post"]
        assert "http" not in d["root_post"].lower()
        assert "lock" not in d["root_post"].lower()
