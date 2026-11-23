"""
Weekly / Daily 1-Page Founder Scorecard Generator (Section 5B of Turnaround Plan).

Aggregates live health, checkout/gate status, /ev scanner edge counts, HMNN walk-forward
calibration, Kit 7 Cloudflare Workers preview status, and imminent corporate/credit deadlines
into a concise pure-ASCII markdown brief at `docs/predictions/research/2026-11-23/founder_scorecard_2026_11_23.md`.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict
import requests


REPO_ROOT = Path(__file__).resolve().parents[2]
WALKFORWARD_PATH = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "sniper_walkforward_2026_w1_w11.json"
SNIPER_CARD_PATH = REPO_ROOT / "data" / "published" / "active_sniper_card.json"
EV_BOARD_PATH = REPO_ROOT / "data" / "ev" / "live_ev_board.json"
SCORECARD_OUT = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "founder_scorecard_2026_11_23.md"


def _fetch_json(url: str) -> Dict[str, Any]:
    try:
        resp = requests.get(url, timeout=8)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {}


def _check_http(url: str) -> int | None:
    try:
        resp = requests.head(url, timeout=6, allow_redirects=True)
        return int(resp.status_code)
    except Exception:
        return None


def _load_json(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def build_scorecard() -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    health = _fetch_json("https://www.galaxysportsedge.com/api/health")
    checkout_status = _fetch_json("https://www.galaxysportsedge.com/api/packages/checkout?action=status")
    ev_live = _fetch_json("https://www.galaxysportsedge.com/api/ev")
    ev_disk = _load_json(EV_BOARD_PATH)
    wf = _load_json(WALKFORWARD_PATH)
    sniper_card = _load_json(SNIPER_CARD_PATH)
    kit_status = _check_http("https://gse-kit-previews.baxley-garrett.workers.dev/kit/")

    ev_counts = ev_live.get("counts") or ev_disk.get("counts") or {}
    sniper_wf = wf.get("sniper5_filtered") or {}
    env_wf = wf.get("environment_metrics") or {}

    summary = {
        "generated_utc": now_utc,
        "prod_health": health.get("status", "unknown"),
        "prod_sha": (health.get("deployment") or {}).get("sha", "unknown"),
        "checkout_membership_founding": (checkout_status.get("membershipPlans") or {}).get("founding-monthly"),
        "sniper_card_status": sniper_card.get("status", "unknown"),
        "ev_total_edges": ev_counts.get("total_edges", 0),
        "ev_by_sport": ev_counts.get("by_sport", {}),
        "wf_oos_games": wf.get("oos_graded_games", 0),
        "wf_indoor_ece": (env_wf.get("indoor_dome") or {}).get("ece"),
        "wf_outdoor_ece": (env_wf.get("outdoor") or {}).get("ece"),
        "wf_sniper_record": f"{sniper_wf.get('wins', 0)}-{sniper_wf.get('losses', 0)}-{sniper_wf.get('pushes', 0)}",
        "wf_sniper_units": sniper_wf.get("net_units_at_minus_110"),
        "kit_preview_http": kit_status,
    }

    md = "\n".join(
        [
            f"# GSE Founder Scorecard ({now_utc})",
            "",
            "## 1. Platform & Revenue Health",
            f"- **Production Health:** `{summary['prod_health']}` (Live SHA: `{summary['prod_sha']}`)",
            f"- **Whop Door 1 Pro Checkout ($39/mo):** `{summary['checkout_membership_founding']}`",
            f"- **Door 2 Sniper 5 Gate:** `{summary['sniper_card_status']}` (`plays: {len(sniper_card.get('plays', []))}`)",
            f"- **Kit 7 Client Previews (Cloudflare Workers):** HTTP `{summary['kit_preview_http']}` at `https://gse-kit-previews.baxley-garrett.workers.dev/kit/`",
            "",
            "## 2. Dual Profit Engine Metrics",
            f"- **Engine A (`/ev` Scanner):** `{summary['ev_total_edges']}` active cross-book edges (`{json.dumps(summary['ev_by_sport'])}`)",
            f"- **Engine B (HMNN + Sniper 5 W4-11 Walk-Forward):** `{summary['wf_sniper_record']}`, `{summary['wf_sniper_units']}u` across `{summary['wf_oos_games']}` OOS games",
            f"- **Calibration ECE (Indoor Dome vs Outdoor):** Dome `{summary['wf_indoor_ece']}` | Outdoor `{summary['wf_outdoor_ece']}` (Target Dome < 0.09 before auto-unlock)",
            "",
            "## 3. Imminent Deadlines & Owner Actions",
            "- **Nov 28:** Alibaba $200 credit / Coach K follow-up",
            "- **Nov 29:** PostHog $50k startup credits expiry check",
            "- **Nov 30:** Shophand deadline",
            "- **Dec 06:** Nova / Higgsfield 218 credits expiry",
            "- **Dec 10:** TX-SOS GSI Cure (`15043440630001`) [Box 3]",
            "- **Dec 16:** DOE SBIR submission [Box 3]",
            "- **Dec 31:** UHC FSA `$669` capture",
            "",
        ]
    )

    SCORECARD_OUT.parent.mkdir(parents=True, exist_ok=True)
    SCORECARD_OUT.write_text(md, encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(build_scorecard(), indent=2))
