"""
Autonomous Daily Funnel & Distribution Content Engine (`gse_auto_content_engine.py`).

Generates strictly read-only, zero-link root social drafts + self-reply CTAs (`/ev`, `/codex/01..03`,
`/calibration`) from live ESPN/Open-Meteo context, multi-sport `/api/ev` macro discrepancy counts,
and strictly causal OOS walk-forward calibration receipts.

HARD GUARDRAILS:
  - Always `draft_only: true` (never posts externally without explicit owner review).
  - Never reveals paid picks, side/total tickets, or unlocked prop legs.
  - Pure 7-bit ASCII (`ord <= 127`) and zero banned hype vocabulary.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Dict, List
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_PATH = REPO_ROOT / "data" / "live" / "current_nfl_context_snapshot.json"
WALKFORWARD_PATH = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "sniper_walkforward_2026_w1_w11.json"
EV_BOARD_PATH = REPO_ROOT / "data" / "ev" / "live_ev_board.json"
LIVE_EV_API_URL = "https://www.galaxysportsedge.com/api/ev"
DRAFTS_MD_PATH = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "auto_daily_funnel_drafts_2026_11_23.md"
DRAFTS_JSON_PATH = REPO_ROOT / "data" / "live" / "auto_daily_funnel_drafts.json"

BANNED_COPY_RE = re.compile(r"\b(lock|locks|guaranteed|guarantee|free money|risk-free|100% hit)\b", re.I)


def sanitize_ascii_copy(text: str) -> str:
    ascii_text = text.encode("ascii", errors="ignore").decode("ascii")
    if BANNED_COPY_RE.search(ascii_text):
        ascii_text = BANNED_COPY_RE.sub("edge", ascii_text)
    return ascii_text.strip()


def _load_json(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def build_daily_funnel_drafts(
    snapshot: Dict[str, Any] | None = None,
    walkforward: Dict[str, Any] | None = None,
    ev_board: Dict[str, Any] | None = None,
    write_outputs: bool = True,
) -> Dict[str, Any]:
    snap = snapshot if snapshot is not None else _load_json(SNAPSHOT_PATH)
    wf = walkforward if walkforward is not None else _load_json(WALKFORWARD_PATH)
    if ev_board is not None:
        ev = ev_board
    else:
        ev = _load_json(EV_BOARD_PATH)
        try:
            r = requests.get(LIVE_EV_API_URL, headers={"User-Agent": "Mozilla/5.0 GSE-AutoContent/1.0"}, timeout=8.0)
            if r.status_code == 200:
                live_ev = r.json()
                if (live_ev.get("counts") or {}).get("total_edges", 0) >= (ev.get("counts") or {}).get("total_edges", 0):
                    ev = live_ev
        except Exception:
            pass

    sb = snap.get("scoreboard") or {}
    games: List[Dict[str, Any]] = sb.get("games") or []
    outdoor_games = [g for g in games if isinstance(g.get("weather"), dict) and float(g["weather"].get("indoor_neutral", 0.0)) < 0.5]
    top_wx = max(outdoor_games, key=lambda g: float((g.get("weather") or {}).get("passing_suppression_index", 0.0)), default=None)

    inj_by_team = (snap.get("injuries") or {}).get("by_team") or {}
    sorted_inj = sorted(inj_by_team.items(), key=lambda kv: len(kv[1]), reverse=True)
    inj_line = ", ".join(f"{tm} ({len(rows)} Out/Q/IR)" for tm, rows in sorted_inj[:4]) or "32-team feed synced"

    if top_wx:
        w = top_wx["weather"]
        wx_post = (
            f"NFL Week {sb.get('week') or 12} Environment Brief: {top_wx.get('matchup')} leads outdoor "
            f"aerodynamic drag (wind {w.get('wind_mph', 0)} mph, passing suppression "
            f"{float(w.get('passing_suppression_index', 0.0)):.2f}, implied total drag "
            f"{float(w.get('expected_total_drop_pts', 0.0)):.2f} pts). Tracked injury clusters: {inj_line}. "
            "No sides or props leaked - environment data only."
        )
    else:
        wx_post = (
            f"NFL Week {sb.get('week') or 12} Context Sync: {len(games)} slate games and {inj_line} tracked live. "
            "Indoor domes short-circuit cleanly with zero synthetic weather drift."
        )

    ev_counts = ev.get("counts") or {}
    total_edges = int(ev_counts.get("total_edges") or 0)
    corr_slips = int(ev_counts.get("correlated_slips") or 0)
    by_sport = ev_counts.get("by_sport") or {}
    corr_phrase = f" and {corr_slips} correlated same-team stacks" if corr_slips > 0 else ""
    ev_post = (
        f"Live Cross-Book Soft-Line Pulse: {total_edges} standard line discrepancies{corr_phrase} surfaced across "
        f"PrizePicks vs Underdog (NFL {by_sport.get('NFL', 0)}, NBA {by_sport.get('NBA', 0)}, "
        f"NHL {by_sport.get('NHL', 0)}). Specific player legs remain gated inside GSE Pro."
    )

    env_wf = wf.get("environment_metrics") or {}
    dome_ece = (env_wf.get("indoor_dome") or {}).get("ece")
    out_ece = (env_wf.get("outdoor") or {}).get("ece")
    codex_post = (
        "All 6 GSE Math Codex labs (01-06) are live: (1) Brier Bluff Tax (0.3025 vs 0.2500 coin flip), "
        "(2) Owen-scrambled Sobol RQMC, (3) NFL 3 & 7 Key-Number Lattice, (4) Rule 4 Kneeldown Absorption, "
        "(5) Frechet-Hoeffding Copula Bounds, and (6) SHA-256 Pre-Kickoff Commit Seals. "
        f"Causal W4-11 calibration ECE: Dome {dome_ece} / Outdoor {out_ece}."
    )

    drafts = [
        {
            "id": "draft_weather_trench",
            "category": "environment_signal",
            "draft_only": True,
            "root_post": sanitize_ascii_copy(wx_post),
            "self_reply": "Live matchups and public ledger: https://www.galaxysportsedge.com/matchups | https://www.galaxysportsedge.com/record",
        },
        {
            "id": "draft_crossbook_pulse",
            "category": "soft_book_macro",
            "draft_only": True,
            "root_post": sanitize_ascii_copy(ev_post),
            "self_reply": "Inspect top public price gaps and GSE Pro Founding access: https://www.galaxysportsedge.com/ev",
        },
        {
            "id": "draft_nova_codex",
            "category": "nova_guided_learning",
            "draft_only": True,
            "root_post": sanitize_ascii_copy(codex_post),
            "self_reply": "Try all 6 interactive Guided Learning labs: https://www.galaxysportsedge.com/codex",
        },
    ]

    payload = {
        "schema": "gse.auto_daily_funnel_drafts.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "draft_only": True,
        "drafts": drafts,
    }

    if write_outputs:
        DRAFTS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        DRAFTS_JSON_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        lines = [
            "# Autonomous Daily Funnel Drafts (2026-11-23)",
            "",
            "- **Mode:** `draft_only: true` (zero free picks leaked, pure 7-bit ASCII, awaiting founder post confirmation)",
            "",
        ]
        for idx, d in enumerate(drafts, 1):
            lines.extend(
                [
                    f"## Draft {idx}: `{d['id']}` (`{d['category']}`)",
                    f"- **Root Post (zero external links):** {d['root_post']}",
                    f"- **Self-Reply Funnel Link:** {d['self_reply']}",
                    "",
                ]
            )
        DRAFTS_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
        DRAFTS_MD_PATH.write_text("\n".join(lines), encoding="utf-8")

    return payload


def main() -> int:
    res = build_daily_funnel_drafts(write_outputs=True)
    print(json.dumps({"ok": True, "draft_count": len(res["drafts"]), "draft_only": True}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
