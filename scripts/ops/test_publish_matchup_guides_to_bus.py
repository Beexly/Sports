"""Unit tests for zero-binary agent-bus matchup guide publisher."""

from __future__ import annotations

import json
import sys
from pathlib import Path

OPS_DIR = Path(__file__).resolve().parent
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

from publish_matchup_guides_to_bus import publish_manifest_to_bus  # noqa: E402


def test_publish_manifest_to_bus_zero_binaries_and_fail_closed(tmp_path: Path) -> None:
    manifest = tmp_path / "social_manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "schema": "gse_visual_matchup_social_manifest_v1",
                "week": 13,
                "count": 1,
                "games": [
                    {
                        "game_id": "2026_13_DAL_SEA",
                        "week": 13,
                        "matchup": "DAL @ SEA",
                        "kickoff_label": "Week 13 | December 7, 2026",
                        "chaos_score": 40,
                        "pdf_file": "2026_13_DAL_SEA_redline_briefing.pdf",
                        "page1_png": "2026_13_DAL_SEA_redline_page1.png",
                        "social_x_png": "2026_13_DAL_SEA_social_x_16x9.png",
                        "x_root_caption": "NFL Week 13: Dallas Cowboys at Seattle Seahawks. Surprise Risk: 40/100.",
                        "x_reply_cta": "Full cards: https://www.galaxysportsedge.com/packages",
                        "ig_caption": "Link in bio for full member card.",
                        "reel_storyboard": ["Hook", "Setup", "Film", "CTA"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    bus_root = tmp_path / "agent-bus"
    res = publish_manifest_to_bus(
        manifest,
        bus_root=bus_root,
        exports_dir=r"C:\Users\Garrett\Downloads\GSE-Week13-Visual-Matchup-Guides",
    )

    inbox_json = Path(res["inbox_json"])
    brief_md = Path(res["brief_md"])
    assert inbox_json.is_file() and brief_md.is_file()
    # Strictly zero PNG/PDF binaries copied into bus_root
    assert list(bus_root.rglob("*.png")) == []
    assert list(bus_root.rglob("*.pdf")) == []

    payload = json.loads(inbox_json.read_text(encoding="ascii"))
    assert payload["publish_gate"]["mute_bot"] is True
    assert payload["publish_gate"]["draft_only"] is True
    assert payload["publish_gate"]["muse_x_publish_approved"] is False
    assert payload["publish_gate"]["root_tweet_links_allowed"] is False
    assert payload["count"] == 1
    assert "http" not in payload["games"][0]["x_root_caption"].lower()
    # Verify generated Markdown table rows have exact 6 columns (unescaped pipe stripped)
    table_rows = [ln for ln in brief_md.read_text(encoding="ascii").splitlines() if ln.startswith("| `2026_")]
    assert len(table_rows) == 1
    assert table_rows[0].count("|") == 7  # 6 columns + leading/trailing pipes
