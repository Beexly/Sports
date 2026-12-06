"""Sync DraftKings NFL DFS pool projections to sharp 2-sided props & live inactives.

Anchors DK Classic PPR projections to unauthenticated live Pinnacle Arcadia
2-sided sharp lines (with Underdog v2 fallback) and official ESPN inactives.
Defaults strictly to --dry-run (reads pool safely without overwriting it).
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

for _pk in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
    os.environ.pop(_pk, None)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = Path(__file__).resolve().parent
for _p in (str(_OPS_DIR), str(_REPO_ROOT / "src"), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from intelligence.guardrails.empirical_football_reality_gate import (  # noqa: E402
    CANONICAL_NFL_STADIUM_ROOFS,
    is_indoor_venue,
    normalize_player_name,
    normalize_team_abbr,
)
from live_sharp_pickem_scanner import (  # noqa: E402
    BROWSER_HEADERS,
    _norm_cdf,
    _norm_ppf,
    canonical_stat,
    fetch_pinnacle_arcadia_props,
    fetch_underdog_v2_lines,
)

DEFAULT_POOL_PATH = _REPO_ROOT / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"

_STAT_STD_DEVS: dict[str, float] = {
    "pass_yds": 62.0,
    "pass_tds": 0.95,
    "interceptions": 0.72,
    "rush_yds": 24.0,
    "rec_yds": 24.0,
    "receptions": 1.8,
    "rush_rec_yds": 29.0,
}

_INACTIVE_STATUSES = {"OUT", "INJURED RESERVE", "INACTIVE", "SUSPENDED", "PUP", "NFI", "O", "IR"}

_ANYTIME_TD_KEYS = {
    "touchdowns",
    "anytime_td",
    "anytime_touchdown",
    "anytime_touchdown_scorer",
    "rush_rec_tds",
}


def devigged_expected_stat(line: float, over_prob: float, std_dev: float) -> float:
    """Convert a two-sided sharp prop (line, P(Over)) into an implied mean."""
    p = max(0.05, min(0.95, float(over_prob)))
    sigma = max(0.05, float(std_dev))
    # P(X > L) = Phi((mu - L) / sigma) => mu = L + sigma * Phi^-1(P(X > L))
    mu = float(line) + sigma * _norm_ppf(p)
    return round(max(0.0, mu), 3)


def _normalize_dfs_stat_key(raw_stat: Any) -> str:
    s = canonical_stat(raw_stat)
    if s in _ANYTIME_TD_KEYS:
        return "anytime_td"
    return s


def _milestone_bonus_prob(mean_val: float, threshold: float, std_dev: float) -> float:
    if mean_val <= 0.0 or std_dev <= 0.0:
        return 0.0
    z = (threshold - mean_val) / std_dev
    return max(0.0, min(1.0, 1.0 - _norm_cdf(z)))


def compute_dk_ppr_from_sharp_props(
    pos: str,
    stats: Mapping[str, float],
    *,
    implied_pts: float | None = None,
) -> dict[str, Any]:
    """Compute DraftKings Classic NFL PPR expectation from sharp prop expectations."""
    pos_u = str(pos or "").strip().upper()
    pass_yds = max(0.0, float(stats.get("pass_yds", 0.0)))
    pass_tds = max(0.0, float(stats.get("pass_tds", 0.0)))
    ints = max(0.0, float(stats.get("interceptions", 0.0)))
    rush_yds = max(0.0, float(stats.get("rush_yds", 0.0)))
    rec_yds = max(0.0, float(stats.get("rec_yds", 0.0)))
    receptions = max(0.0, float(stats.get("receptions", 0.0)))
    rush_rec_yds = max(0.0, float(stats.get("rush_rec_yds", 0.0)))

    matched_keys = [k for k in stats if k != "anytime_td" or stats[k] > 0]
    if rush_rec_yds > 0.0 and rush_yds == 0.0 and rec_yds == 0.0:
        if pos_u == "RB":
            rush_yds = 0.72 * rush_rec_yds
            rec_yds = 0.28 * rush_rec_yds
        else:
            rec_yds = rush_rec_yds

    if rec_yds > 0.0 and receptions == 0.0 and pos_u in ("WR", "TE", "RB"):
        ypr = 12.2 if pos_u == "WR" else (10.5 if pos_u == "TE" else 8.0)
        receptions = rec_yds / ypr

    if pass_yds > 0.0 and "pass_tds" not in stats:
        team_scale = max(0.75, min(1.30, (implied_pts or 22.0) / 22.0))
        pass_tds = round((pass_yds / 160.0) * team_scale, 3)

    if pass_yds > 0.0 and "interceptions" not in stats:
        ints = 0.72

    if "anytime_td" in stats:
        td_expected = max(0.0, min(2.2, float(stats["anytime_td"])))
    elif pos_u == "QB":
        # QBs rush TDs stay separate from passing TDs so pass TDs are never double-counted.
        td_expected = 0.12 if rush_yds >= 18.0 else 0.05
    else:
        total_scrim = rush_yds + rec_yds
        team_scale = max(0.75, min(1.30, (implied_pts or 21.0) / 21.0))
        rate = 0.0052 if pos_u == "RB" else 0.0044
        td_expected = round(min(1.15, total_scrim * rate * team_scale), 3)

    p300_pass = (
        _milestone_bonus_prob(pass_yds, 299.5, _STAT_STD_DEVS["pass_yds"])
        if pass_yds > 0
        else 0.0
    )
    p100_rush = (
        _milestone_bonus_prob(rush_yds, 99.5, _STAT_STD_DEVS["rush_yds"])
        if rush_yds > 0
        else 0.0
    )
    p100_rec = (
        _milestone_bonus_prob(rec_yds, 99.5, _STAT_STD_DEVS["rec_yds"])
        if rec_yds > 0
        else 0.0
    )
    bonus_pts = 3.0 * (p300_pass + p100_rush + p100_rec)

    base_pts = (
        pass_yds * 0.04
        + pass_tds * 4.0
        - ints * 1.0
        + rush_yds * 0.10
        + rec_yds * 0.10
        + receptions * 1.0
        + td_expected * 6.0
    )
    total_proj = round(max(0.0, base_pts + bonus_pts), 2)

    expected_core = 2 if pos_u == "QB" else (2 if pos_u in ("WR", "TE", "RB") else 1)
    coverage = round(min(1.0, len(matched_keys) / max(1, expected_core)), 2)

    return {
        "sharp_proj": total_proj,
        "bonus_pts": round(bonus_pts, 2),
        "matched_stats": sorted(set(matched_keys)),
        "coverage_ratio": coverage,
    }


def compute_dst_dual_projections(
    opp_implied_pts: float,
    spread: float = 0.0,
    is_indoor: bool = False,
    wind_mph: float = 0.0,
    precip_prob: float = 0.0,
) -> dict[str, float]:
    """Return both unadjusted pure Vegas DST and bounded outdoor weather DST projections."""
    opp_pts = max(6.0, min(42.0, float(opp_implied_pts)))
    # Anchor monotonically to Vegas opponent implied team total (baseline ~7.6 DK at 17.5 opp pts).
    base_vegas = 13.7 - 0.345 * opp_pts
    # Small bounded favorite sack/script adjustment (negative spread = favorite).
    spread_adj = max(-0.8, min(1.0, -float(spread) * 0.06))
    dst_vegas_pure = round(max(1.5, min(14.0, base_vegas + spread_adj)), 2)

    wx_boost = 0.0
    if not is_indoor:
        if wind_mph >= 15.0:
            wx_boost += min(1.3, (float(wind_mph) - 13.0) * 0.08)
        if precip_prob >= 50.0:
            wx_boost += min(0.7, (float(precip_prob) - 40.0) * 0.014)
        wx_boost = max(0.0, min(2.0, wx_boost))

    dst_wx_adj = round(min(15.0, dst_vegas_pure + wx_boost), 2)
    return {
        "dst_vegas_pure": dst_vegas_pure,
        "dst_wx_adj": dst_wx_adj,
        "wx_boost": round(wx_boost, 2),
    }


def fetch_espn_live_inactives(timeout: float = 12.0) -> tuple[str, set[str]]:
    """Fetch normalized inactive/Out player names from live ESPN scoreboard + summaries."""
    inactives: set[str] = set()
    sb_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
    try:
        sb_resp = httpx.get(
            sb_url, headers=BROWSER_HEADERS, timeout=timeout, trust_env=False, follow_redirects=True
        )
        if sb_resp.status_code != 200:
            return f"HTTP_{sb_resp.status_code}", inactives
        sb = sb_resp.json()
    except (OSError, ValueError, httpx.HTTPError) as exc:
        return f"ERR:{exc}", inactives

    event_ids = [str(ev.get("id")) for ev in (sb.get("events") or []) if ev.get("id")]
    for eid in event_ids:
        sum_url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}"
        try:
            r = httpx.get(
                sum_url,
                headers=BROWSER_HEADERS,
                timeout=timeout,
                trust_env=False,
                follow_redirects=True,
            )
            if r.status_code != 200:
                continue
            data = r.json()
        except (OSError, ValueError, httpx.HTTPError):
            continue

        for blk in data.get("injuries") or []:
            for item in blk.get("injuries") or []:
                status_u = str(item.get("status") or "").strip().upper()
                f_stat = (item.get("details") or {}).get("fantasyStatus") or {}
                det_u = str(f_stat.get("abbreviation") or "").upper()
                if status_u in _INACTIVE_STATUSES or det_u in _INACTIVE_STATUSES:
                    name = str((item.get("athlete") or {}).get("displayName") or "").strip()
                    if name:
                        inactives.add(normalize_player_name(name))
    return "OK", inactives


def _build_player_stat_index(
    sharp_props: Sequence[Mapping[str, Any]],
    ud_lines: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, dict[str, float]], dict[str, str]]:
    """Aggregate expected stats per player prioritizing Pinnacle 2-sided sharp props."""
    pin_stats: dict[str, dict[str, float]] = {}
    for prop in sharp_props:
        pnorm = str(prop.get("player_norm") or normalize_player_name(prop.get("player"))).strip()
        stat_k = _normalize_dfs_stat_key(prop.get("stat") or prop.get("stat_raw"))
        if not pnorm or not stat_k:
            continue
        line = prop.get("line")
        p_over = prop.get("p_fair_over")
        if line is None or p_over is None:
            continue
        if stat_k == "anytime_td":
            val = (
                float(p_over)
                if float(line) <= 0.6
                else devigged_expected_stat(float(line), float(p_over), 0.75)
            )
        else:
            sigma = _STAT_STD_DEVS.get(stat_k, max(1.0, abs(float(line)) * 0.25))
            val = devigged_expected_stat(float(line), float(p_over), sigma)
        pin_stats.setdefault(pnorm, {})[stat_k] = val

    ud_stats: dict[str, dict[str, float]] = {}
    for u in ud_lines:
        if not u.get("is_flat_1x"):
            continue
        pnorm = str(u.get("player_norm") or normalize_player_name(u.get("player"))).strip()
        stat_k = _normalize_dfs_stat_key(u.get("stat") or u.get("stat_raw"))
        if not pnorm or not stat_k or u.get("line") is None:
            continue
        ud_stats.setdefault(pnorm, {})[stat_k] = float(u["line"])

    merged: dict[str, dict[str, float]] = {}
    sources: dict[str, str] = {}
    for pnorm in set(pin_stats) | set(ud_stats):
        if pnorm in pin_stats:
            row = dict(ud_stats.get(pnorm, {}))
            row.update(pin_stats[pnorm])
            merged[pnorm] = row
            sources[pnorm] = "pinnacle"
        else:
            merged[pnorm] = dict(ud_stats[pnorm])
            sources[pnorm] = "underdog_fallback"
    return merged, sources


def sync_pool_projections(
    pool_doc: Mapping[str, Any],
    sharp_props: Sequence[Mapping[str, Any]],
    ud_lines: Sequence[Mapping[str, Any]],
    inactive_names: set[str],
    weather_by_home_team: Mapping[str, Mapping[str, float]] | None = None,
    *,
    slate_id: int | None = None,
) -> dict[str, Any]:
    """Compare and anchor DK DFS pool projections without mutating the input document."""
    games_by_home: dict[str, Mapping[str, Any]] = {}
    games_by_away: dict[str, Mapping[str, Any]] = {}
    for gm in pool_doc.get("games") or []:
        if not isinstance(gm, Mapping):
            continue
        hm = normalize_team_abbr(gm.get("homeTeam"))
        aw = normalize_team_abbr(gm.get("awayTeam"))
        if hm:
            games_by_home[hm] = gm
        if aw:
            games_by_away[aw] = gm

    stat_index, src_index = _build_player_stat_index(sharp_props, ud_lines)
    norm_inactives = {normalize_player_name(n) for n in inactive_names if str(n).strip()}
    wx_lookup = {normalize_team_abbr(k): v for k, v in (weather_by_home_team or {}).items()}

    synced_players: list[dict[str, Any]] = []
    counts = {
        "evaluated": 0,
        "pinnacle": 0,
        "underdog_fallback": 0,
        "dst_dual": 0,
        "pool_only": 0,
        "inactive_zeroed": 0,
        "divergences_5plus": 0,
    }

    for raw_pl in pool_doc.get("players") or []:
        if not isinstance(raw_pl, Mapping):
            continue
        if slate_id is not None and slate_id not in (raw_pl.get("slateIds") or []):
            continue

        pl = copy.deepcopy(dict(raw_pl))
        counts["evaluated"] += 1
        pos_u = str(pl.get("pos") or "").strip().upper()
        name = str(pl.get("name") or "").strip()
        pnorm = normalize_player_name(name)
        team_u = normalize_team_abbr(pl.get("team"))
        pool_proj = round(float(pl.get("proj") or 0.0), 2)
        status_u = str(pl.get("status") or "").strip().upper()
        is_out = status_u in _INACTIVE_STATUSES or pnorm in norm_inactives

        entry: dict[str, Any] = {
            "name": name,
            "pos": pos_u,
            "team": team_u,
            "opp": normalize_team_abbr(pl.get("opp")),
            "salary": pl.get("salary"),
            "pool_proj": pool_proj,
            "inactive_flag": is_out,
        }

        if is_out:
            counts["inactive_zeroed"] += 1
            entry.update(
                {
                    "sharp_proj": 0.0,
                    "sharp_source": "inactive_out",
                    "delta_pts": round(-pool_proj, 2),
                    "divergence_flag": pool_proj >= 5.0,
                    "matched_stats": [],
                }
            )
        elif pos_u == "DST":
            counts["dst_dual"] += 1
            gm = games_by_home.get(team_u) or games_by_away.get(team_u) or {}
            home_u = normalize_team_abbr(gm.get("homeTeam"))
            is_home = team_u == home_u
            raw_spread = float(gm.get("spread") or 0.0)
            team_spread = raw_spread if is_home else -raw_spread
            gm_opp_pts = gm.get("awayImpliedPts") if is_home else gm.get("homeImpliedPts")
            opp_pts = float(pl.get("oppImpliedPts") or gm_opp_pts or 20.0)
            indoor = bool(gm.get("isIndoor")) if "isIndoor" in gm else is_indoor_venue(
                home_u or team_u, CANONICAL_NFL_STADIUM_ROOFS.get(home_u or team_u)
            )
            wx = wx_lookup.get(home_u or team_u, {})
            dst_res = compute_dst_dual_projections(
                opp_implied_pts=opp_pts,
                spread=team_spread,
                is_indoor=indoor,
                wind_mph=float(wx.get("wind_mph", 0.0)),
                precip_prob=float(wx.get("precip_prob", 0.0)),
            )
            delta = round(dst_res["dst_vegas_pure"] - pool_proj, 2)
            entry.update(
                {
                    "sharp_proj": dst_res["dst_vegas_pure"],
                    "dst_vegas_pure": dst_res["dst_vegas_pure"],
                    "dst_wx_adj": dst_res["dst_wx_adj"],
                    "sharp_source": "dst_dual",
                    "delta_pts": delta,
                    "divergence_flag": abs(delta) >= 5.0,
                    "matched_stats": ["opp_implied_pts", "spread"],
                }
            )
        elif pnorm in stat_index:
            src = src_index[pnorm]
            counts[src] += 1
            res = compute_dk_ppr_from_sharp_props(
                pos_u, stat_index[pnorm], implied_pts=float(pl.get("impliedPts") or 21.5)
            )
            delta = round(float(res["sharp_proj"]) - pool_proj, 2)
            entry.update(
                {
                    "sharp_proj": res["sharp_proj"],
                    "bonus_pts": res["bonus_pts"],
                    "coverage_ratio": res["coverage_ratio"],
                    "sharp_source": src,
                    "delta_pts": delta,
                    "divergence_flag": abs(delta) >= 5.0,
                    "matched_stats": res["matched_stats"],
                }
            )
        else:
            counts["pool_only"] += 1
            entry.update(
                {
                    "sharp_proj": pool_proj,
                    "sharp_source": "pool_only",
                    "delta_pts": 0.0,
                    "divergence_flag": False,
                    "matched_stats": [],
                }
            )

        if entry["divergence_flag"]:
            counts["divergences_5plus"] += 1
        synced_players.append(entry)

    synced_players.sort(key=lambda r: (-abs(float(r["delta_pts"])), -(float(r["sharp_proj"]))))
    return {
        "schema": "gse-sharp-dfs-projection-sync-v1",
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "slate_id": slate_id,
        "counts": counts,
        "top_divergences": [r for r in synced_players if r["divergence_flag"]][:25],
        "players": synced_players,
    }


def _apply_sync_to_pool_doc(
    pool_doc: Mapping[str, Any], sync_report: Mapping[str, Any]
) -> dict[str, Any]:
    out_doc = copy.deepcopy(dict(pool_doc))
    by_key = {(r["name"], r["team"]): r for r in sync_report.get("players") or []}
    for pl in out_doc.get("players") or []:
        match = by_key.get((str(pl.get("name") or "").strip(), normalize_team_abbr(pl.get("team"))))
        if not match:
            continue
        pl["poolProj"] = pl.get("proj")
        pl["proj"] = match["sharp_proj"]
        pl["sharpSource"] = match["sharp_source"]
        if match.get("inactive_flag"):
            pl["status"] = "O"
        if "dst_vegas_pure" in match:
            pl["dstVegasPure"] = match["dst_vegas_pure"]
            pl["dstWxAdj"] = match["dst_wx_adj"]
    return out_doc


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint to sync DK DFS pool projections to sharp props."""
    parser = argparse.ArgumentParser(
        description="Sync DK NFL DFS projections to sharp 2-sided props."
    )
    parser.add_argument("--pool", type=Path, default=DEFAULT_POOL_PATH)
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON report path.")
    parser.add_argument(
        "--dry-run", action="store_true", default=True, help="Default safe mode."
    )
    parser.add_argument(
        "--write-pool", action="store_true", help="Write sharp projections back to --pool."
    )
    parser.add_argument(
        "--include-started", action="store_true", help="Include started games from Pinnacle."
    )
    parser.add_argument("--no-espn", action="store_true", help="Skip live ESPN inactive lookup.")
    parser.add_argument(
        "--slate-id", type=int, default=None, help="Filter players by DK draftGroupId."
    )
    parser.add_argument("--timeout", type=float, default=12.0)
    args = parser.parse_args(argv)

    pool_doc = json.loads(args.pool.read_text(encoding="utf-8"))
    pin_status, pin_props = fetch_pinnacle_arcadia_props(
        "NFL", timeout=args.timeout, upcoming_only=not args.include_started
    )
    ud_status, ud_lines = fetch_underdog_v2_lines("NFL", timeout=args.timeout)
    if args.no_espn:
        espn_status, inactives = "SKIPPED", set()
    else:
        espn_status, inactives = fetch_espn_live_inactives(timeout=args.timeout)

    report = sync_pool_projections(pool_doc, pin_props, ud_lines, inactives, slate_id=args.slate_id)
    report["feeds"] = {
        "pinnacle_status": pin_status,
        "pinnacle_props": len(pin_props),
        "underdog_status": ud_status,
        "underdog_lines": len(ud_lines),
        "espn_status": espn_status,
        "espn_inactives": len(inactives),
    }

    c = report["counts"]
    print(
        f"DFS_SHARP_SYNC | eval={c['evaluated']} | pin={c['pinnacle']} | "
        f"ud={c['underdog_fallback']} | dst={c['dst_dual']} | "
        f"out_zeroed={c['inactive_zeroed']} | div_5plus={c['divergences_5plus']}"
    )
    for row in report["top_divergences"][:10]:
        print(
            f"  {row['pos']:3s} {row['name']:24s} ({row['team']}) "
            f"pool={row['pool_proj']:5.1f} -> sharp={row['sharp_proj']:5.1f} "
            f"(delta={row['delta_pts']:+5.1f}, src={row['sharp_source']})"
        )

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if args.write_pool:
        updated = _apply_sync_to_pool_doc(pool_doc, report)
        args.pool.write_text(json.dumps(updated, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
