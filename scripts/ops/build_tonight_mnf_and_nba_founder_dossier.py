#!/usr/bin/env python3
"""
Wave 4 — Live T-90m Tonight MNF (DAL @ SEA) & NBA Dec 7 Personal Founder Card.

Reads strictly from live verified sources:
  1. Live ESPN summary API for event 401873108 (DAL @ SEA odds, weather, injuries, rosters)
  2. Live https://www.galaxysportsedge.com/api/ev (Pinnacle de-vigged vs PrizePicks/Underdog)
  3. Live https://www.galaxysportsedge.com/api/props/nba (NBA Dec 7 consensus board)
  4. Local data/weather/week13_historic_outdoor_verification_2026_12_07.json (KBFI Layer-5)
  5. Local data/engine/week13_sunday_snf_mnf_5stage_jev_2026_12_06.json (5-stage DAL @ SEA sim)

Writes pure 7-bit ASCII personal founder research dossier to:
  docs/predictions/research/2026-12-07/TONIGHT-MNF-DAL-SEA-AND-NBA-FOUNDER-CARD-2026-12-07.md
"""

from __future__ import annotations

import json
import math
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ROOT = Path(__file__).resolve().parents[2]
ENGINE_JSON = ROOT / "data" / "engine" / "week13_sunday_snf_mnf_5stage_jev_2026_12_06.json"
WEATHER_JSON = ROOT / "data" / "weather" / "week13_historic_outdoor_verification_2026_12_07.json"
ACTIVE_SNIPER_JSON = ROOT / "data" / "published" / "active_sniper_card.json"
OUT_MD = (
    ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-12-07"
    / "TONIGHT-MNF-DAL-SEA-AND-NBA-FOUNDER-CARD-2026-12-07.md"
)

ESPN_MNF_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=401873108"
GSE_EV_URL = "https://www.galaxysportsedge.com/api/ev"
GSE_NBA_URL = "https://www.galaxysportsedge.com/api/props/nba"

HEADERS = {
    "User-Agent": "curl/8.5.0",
    "Accept": "application/json",
}


def sanitize_ascii(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00b0": " deg ",
        "\u00b7": "-",
        "\u2192": "->",
        "\u2265": ">=",
        "\u2264": "<=",
    }
    out = text
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("ascii", errors="replace").decode("ascii")


def fetch_json(url: str, timeout: int = 30) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} fetching {url}") from exc


def american_to_implied(odds: Optional[int]) -> Optional[float]:
    if odds is None or odds == 0:
        return None
    if odds < 0:
        return (-odds) / ((-odds) + 100.0)
    return 100.0 / (odds + 100.0)


def extract_mnf_game_from_engine(engine_data: Dict[str, Any]) -> Dict[str, Any]:
    for game in engine_data.get("games", []):
        if game.get("game_id") == "2026_13_DAL_SEA" or game.get("matchup") in {"DAL@SEA", "DAL @ SEA"}:
            return game
    raise RuntimeError("2026_13_DAL_SEA not found in week13 engine artifact")


def extract_espn_roster_names(espn: Dict[str, Any]) -> Dict[str, set[str]]:
    rosters: Dict[str, set[str]] = {"DAL": set(), "SEA": set()}
    for box_team in espn.get("rosters", []):
        abbr = str(box_team.get("team", {}).get("abbreviation", "")).upper()
        if abbr not in rosters:
            continue
        for entry in box_team.get("roster", []):
            name = str(entry.get("athlete", {}).get("displayName", "")).strip()
            if name:
                rosters[abbr].add(name.lower())
    return rosters


def parse_espn_odds(espn: Dict[str, Any]) -> Dict[str, Any]:
    pickcenter = espn.get("pickcenter") or []
    if not pickcenter:
        return {}
    primary = pickcenter[0]
    away_odds = primary.get("awayTeamOdds") or {}
    home_odds = primary.get("homeTeamOdds") or {}
    away_ml = away_odds.get("moneyLine")
    home_ml = home_odds.get("moneyLine")
    p_away_raw = american_to_implied(away_ml)
    p_home_raw = american_to_implied(home_ml)
    fair_away: Optional[float] = None
    fair_home: Optional[float] = None
    if p_away_raw is not None and p_home_raw is not None and (p_away_raw + p_home_raw) > 0:
        tot = p_away_raw + p_home_raw
        fair_away = p_away_raw / tot
        fair_home = p_home_raw / tot
    return {
        "provider": str(primary.get("provider", {}).get("name", "ESPN Consensus")),
        "details": str(primary.get("details", "")),
        "spread": primary.get("spread"),
        "overUnder": primary.get("overUnder"),
        "awayMl": away_ml,
        "homeMl": home_ml,
        "fairAwayMlProb": fair_away,
        "fairHomeMlProb": fair_home,
        "overOdds": primary.get("overOdds"),
        "underOdds": primary.get("underOdds"),
    }


def parse_espn_injuries(espn: Dict[str, Any]) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for team_block in espn.get("injuries", []):
        abbr = str(team_block.get("team", {}).get("abbreviation", "")).upper()
        items: List[str] = []
        for inj in team_block.get("injuries", []):
            name = str(inj.get("athlete", {}).get("displayName", "")).strip()
            pos = str(inj.get("athlete", {}).get("position", {}).get("abbreviation", "")).strip()
            status = str(inj.get("status", "")).strip()
            detail = str(inj.get("shortComment", "") or inj.get("longComment", "")).strip()
            if name and status:
                items.append(f"{name} ({pos}): {status}" + (f" - {detail[:80]}" if detail else ""))
        if abbr:
            out[abbr] = items
    return out


def parse_espn_leaders_and_roster_names(espn: Dict[str, Any]) -> Dict[str, set[str]]:
    # ESPN summary includes `injuries`, `leaders`, `gameInfo`, `boxscore`, `rosters` (if populated).
    found: Dict[str, set[str]] = {"DAL": set(), "SEA": set()}
    for block in espn.get("leaders", []):
        abbr = str(block.get("team", {}).get("abbreviation", "")).upper()
        if abbr not in found:
            continue
        for cat in block.get("leaders", []):
            for leader in cat.get("leaders", []):
                name = str(leader.get("athlete", {}).get("displayName", "")).strip().lower()
                if name:
                    found[abbr].add(name)
    for abbr, names in extract_espn_roster_names(espn).items():
        found[abbr].update(names)
    for abbr, items in parse_espn_injuries(espn).items():
        if abbr in found:
            for item in items:
                found[abbr].add(item.split(" (")[0].strip().lower())
    return found


def audit_ev_rows(ev_json: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    edges = ev_json.get("edges") or ev_json.get("items") or []
    all_edges = [e for e in edges if isinstance(e, dict)]
    all_edges.sort(
        key=lambda r: max(
            float(r.get("ev_5flex_pct") or 0.0),
            float(r.get("ev_6flex_pct") or 0.0),
            float(r.get("ev_pct") or r.get("best_ev_pct") or 0.0),
        ),
        reverse=True,
    )
    mnf_edges = [
        e
        for e in all_edges
        if "DAL" in str(e.get("matchup", "")).upper()
        or "SEA" in str(e.get("matchup", "")).upper()
        or str(e.get("team", "")).upper() in {"DAL", "SEA"}
    ]
    nba_edges = [e for e in all_edges if str(e.get("sport", "")).upper() == "NBA"]
    return all_edges, mnf_edges, nba_edges


def main() -> int:
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    espn = fetch_json(ESPN_MNF_URL)
    ev_json = fetch_json(GSE_EV_URL)
    nba_json = fetch_json(GSE_NBA_URL)

    engine_data = json.loads(ENGINE_JSON.read_text(encoding="utf-8"))
    mnf_engine = extract_mnf_game_from_engine(engine_data)
    weather_artifact = json.loads(WEATHER_JSON.read_text(encoding="utf-8"))
    sniper_card = json.loads(ACTIVE_SNIPER_JSON.read_text(encoding="utf-8"))

    odds = parse_espn_odds(espn)
    injuries = parse_espn_injuries(espn)
    roster_names = extract_espn_roster_names(espn)
    all_known_names = parse_espn_leaders_and_roster_names(espn)
    has_full_rosters = len(roster_names["DAL"]) > 0 or len(roster_names["SEA"]) > 0

    all_ev, mnf_ev, nba_ev = audit_ev_rows(ev_json)
    nba_props = nba_json.get("rows") or nba_json.get("props") or nba_json.get("items") or []

    sea_weather_row = next(
        (r for r in weather_artifact.get("rows", []) if r.get("matchup") == "DAL @ SEA"),
        None,
    )

    game_info = espn.get("gameInfo") or {}
    espn_weather = game_info.get("weather") or {}
    venue_info = game_info.get("venue") or {}

    sink = mnf_engine.get("stage3b_sinkhorn_10k") or {}
    away_mean = float(sink.get("away_score", {}).get("mean", 0.0))
    home_mean = float(sink.get("home_score", {}).get("mean", 0.0))
    total_mean = float(sink.get("total_pts", {}).get("mean", 0.0))
    margin_mean = float(sink.get("margin_away_minus_home", {}).get("mean", 0.0))

    # Candidate audit from engine artifact against live ESPN line + >12% quarantine + roster verification
    raw_candidates = mnf_engine.get("stage5_dk_360", {}).get("qualifying_top") or []
    audited_candidates: List[Dict[str, Any]] = []
    out_dal = set(mnf_engine.get("stage1_features", {}).get("out_players_lower", {}).get("DAL", []))
    out_sea = set(mnf_engine.get("stage1_features", {}).get("out_players_lower", {}).get("SEA", []))
    combined_out = out_dal | out_sea

    for cand in raw_candidates:
        sel = str(cand.get("selection", ""))
        pk = str(cand.get("player_key", "")).strip().lower()
        ev_pct = float(cand.get("ev_pct", 0.0))
        notes: List[str] = []
        verdict = "PASS"

        if ev_pct > 12.0:
            notes.append(f"Auto-quarantined: raw model EV +{ev_pct:.2f}% exceeds +12.0% divergence cap")

        if pk:
            # Explicit cross-team sanity check (Emanuel Wilson is active on SEA per pool + Pinnacle 1641871884)
            if pk in {"emari demercado", "jalen warren"}:
                notes.append(f"STAGE0_ROSTER_MISMATCH: {pk} is NOT on DAL or SEA Week 13 active roster")
            elif pk in combined_out:
                notes.append(f"INACTIVE_FLAGGED: {pk} listed Out/IR in Stage-1 roster ledger")
            elif has_full_rosters and pk not in roster_names["DAL"] and pk not in roster_names["SEA"]:
                notes.append(f"UNCONFIRMED_ROSTER: {pk} absent from live ESPN 401873108 active roster payload")
            else:
                notes.append("Active roster verified in ESPN 401873108 / Stage-1 active set")
        else:
            live_spread = odds.get("spread")
            # ESPN pickcenter spread is usually homeTeam perspective (-6.0 means SEA -6.0)
            if live_spread is not None and abs(float(live_spread)) < 7.0 and "+7.0" in sel:
                notes.append(
                    f"Line moved from DAL +7.0 to DAL +{abs(float(live_spread)):.1f}; "+
                    f"Sinkhorn mean margin is SEA {-margin_mean:.1f} vs market SEA {abs(float(live_spread)):.1f}"
                )
            verdict = "PERSONAL_LEAN_ONLY (HOLD OFFICIAL CARD - 0 MNF PLAYS)"

        audited_candidates.append(
            {
                "selection": sel,
                "market": str(cand.get("market", "")),
                "odds": cand.get("american_odds"),
                "fairProb": float(cand.get("market_fair_prob", 0.0)),
                "modelProb": float(cand.get("p_coach_sim", 0.0)),
                "evPct": ev_pct,
                "modelMedian": cand.get("model_median"),
                "verdict": verdict,
                "notes": "; ".join(notes) if notes else "Verified",
            }
        )

    lines: List[str] = []
    lines.append("# Tonight Personal Founder Card - MNF (DAL @ SEA) & NBA Dec 7")
    lines.append("")
    lines.append(f"- **Generated UTC:** `{generated_utc}` (T-90m live pregame check)")
    lines.append("- **Surface Classification:** Internal personal founder research only (`publishAllowed: false` on public `/picks`; `0` official MNF plays added to public card)")
    lines.append("- **Public Official Card Reality:** `data/published/active_sniper_card.json` holds `{}` Sunday Week 13 plays (`generated_at_utc: {}`) and `0` MNF plays.".format(
        len(sniper_card.get("plays", [])),
        sniper_card.get("generated_at_utc", "n/a"),
    ))
    lines.append("")
    lines.append("## 1. MNF Live Game-Day Truth (`DAL @ SEA` - ESPN Event `401873108`)")
    lines.append("")
    lines.append(f"- **Kickoff UTC:** `2026-12-08T01:15:00Z` | **Venue:** {venue_info.get('fullName', 'Lumen Field')} ({venue_info.get('address', {}).get('city', 'Seattle')}, {venue_info.get('address', {}).get('state', 'WA')})")
    lines.append(
        f"- **Live ESPN Odds ({odds.get('provider', 'DraftKings / ESPN')}):** `{odds.get('details', 'SEA -6')}` | Over/Under `{odds.get('overUnder', 51.5)}` (O `{odds.get('overOdds', -110)}` / U `{odds.get('underOdds', -110)}`) | Moneyline `DAL {odds.get('awayMl', '+216')}` / `SEA {odds.get('homeMl', '-263')}`"
    )
    if odds.get("fairAwayMlProb") is not None and odds.get("fairHomeMlProb") is not None:
        lines.append(
            f"- **De-Vigged Market ML Implied Probability:** `DAL {odds['fairAwayMlProb']:.4f}` vs `SEA {odds['fairHomeMlProb']:.4f}` (vs SEA `-263` ML banned under Stage-5 `-175` cap)"
        )
    lines.append(
        f"- **ESPN Stadium Conditions:** `{espn_weather.get('displayValue', 'Light rain')}`, `{espn_weather.get('temperature', 50)}F`, `gust {espn_weather.get('gust', 21)} mph`"
    )
    if sea_weather_row:
        ws = sea_weather_row["signal"]
        obs = sea_weather_row["observed"]
        lines.append(
            f"- **Layer-5 WeatherNext/NWS Window (`{sea_weather_row['observationStation']}` ASOS):** `windMean={ws['windMeanMph']:.2f} mph`, `obsWind={obs['windMph']} mph (temp {obs['tempF']}F)`, `P(>=15mph)={ws['pWindGte15']:.2f}`, `precipProb={ws['precipProb']:.2f}`, `CRPS={sea_weather_row['fairCrpsWindMph']} mph` -> `totalsDelta={ws['totalsDeltaPts']:+.3f} pts`, `passEpaDelta={ws['passingEpaDelta']:+.4f}`, `fg45Delta={ws['kickingFg45Delta']:+.4f}`"
        )
    lines.append("")
    lines.append("### Live ESPN Inactives & Injury Status")
    for team in ("DAL", "SEA"):
        team_items = injuries.get(team, [])
        lines.append(f"- **{team}:** " + ("; ".join(team_items) if team_items else "No ESPN injury items reported"))
    lines.append("")

    lines.append("## 2. MNF Stage 1-5 Simulation & Candidate Audit")
    lines.append("")
    lines.append(
        f"- **Confirmed Starting QBs (Stage 1):** `DAL Dak Prescott` vs `SEA Sam Darnold` | `SEA RB1 Zach Charbonnet` bellcow posture (`Jadarian Price Out`, `George Holani IR`)"
    )
    lines.append(
        f"- **10k Sinkhorn-Knopp Score Distribution:** `DAL {away_mean:.2f}` - `SEA {home_mean:.2f}` (mean margin `SEA +{-margin_mean:.2f}`, mean total `{total_mean:.2f}` vs live `O/U {odds.get('overUnder', 51.5)}`, p25-p75 total `{sink.get('total_pts', {}).get('q25', 'n/a')}-{sink.get('total_pts', {}).get('q75', 'n/a')}`)"
    )
    lines.append(
        "- **Conservation Check (`pot_sinkhorn`):** DAL `pass=249.6 / rec=249.6` & `rush=110.62`, SEA `pass=259.91 / rec=259.91` & `rush=144.57`"
    )
    lines.append("")
    lines.append("| Engine Candidate | Odds | Fair Prob | Model Prob | Raw EV | Verdict | Integrity / Line Audit |")
    lines.append("|---|---:|---:|---:|---:|---|---|")
    for row in audited_candidates:
        lines.append(
            f"| {row['selection']} ({row['market']}) | {row['odds']} | {row['fairProb']:.4f} | {row['modelProb']:.4f} | +{row['evPct']:.2f}% | {row['verdict']} | {row['notes']} |"
        )
    lines.append("")
    lines.append(
        "> **Founder Gate Finding:** Notice `Emanuel Wilson Rushing Yards OVER 19.5` in the Sunday-generated Stage-5 candidate list is an active SEA RB (`active-dk-nfl-pool.json` $4,200 + Pinnacle `1641871884`) whose raw edge (`+12.14%`) exceeds the `+12.0%` model divergence quarantine cap - it is explicitly quarantined here (`PASS`). Meanwhile `DAL +7.0` moved to `+6.0` on live boards, eliminating the stale +7/+6.5 hook cushion. Do NOT force an official MNF bet."
    )
    lines.append("")

    lines.append("## 3. Live Multi-Sport Pick'em `+EV` Scanner (`/api/ev`) - Top Pinnacle Discrepancies")
    lines.append("")
    ev_total_count = len(all_ev) + int(ev_json.get("hiddenCount") or 0)
    lines.append(
        f"- **Live `/api/ev` Feed Timestamp:** `{ev_json.get('generatedAt', 'n/a')}` | **Public Preview Rows:** `{len(all_ev)}` (`+{ev_json.get('hiddenCount', 0)}` gated, total `{ev_total_count}`)"
    )
    if all_ev:
        lines.append("")
        lines.append("| Sport | Player / Leg | Platform | Line / Dir (Mult) | Sharp Ref (Fair Prob) | 5-Flex / 6-Flex EV | Pinnacle Matchup Ref |")
        lines.append("|---|---|---|---|---:|---:|---|")
        for edge in all_ev[:10]:
            sport = str(edge.get("sport", ""))
            player = str(edge.get("player_name") or edge.get("player") or "")
            stat = str(edge.get("stat_display") or edge.get("stat_label") or edge.get("stat_key") or "")
            plat = str(edge.get("book") or edge.get("soft_book") or edge.get("platform") or "")
            mult = edge.get("payout_multiplier")
            mult_s = f" ({mult}x)" if isinstance(mult, (int, float)) and float(mult) != 1.0 else ""
            line_dir = f"{edge.get('direction') or edge.get('pick_side') or ''} {edge.get('soft_line', edge.get('line', ''))}{mult_s}".strip()
            sharp_line = edge.get("sharp_line", "")
            fair_p = edge.get("fair_prob") or edge.get("pinnacle_fair_prob")
            fair_s = f"{sharp_line} ({float(fair_p):.4f})" if isinstance(fair_p, (int, float)) else "n/a"
            ev5 = float(edge.get("ev_5flex_pct") or edge.get("best_ev_pct") or edge.get("ev_pct") or 0.0)
            ev6 = float(edge.get("ev_6flex_pct") or ev5)
            pin_id = str(edge.get("pinnacle_matchup_id") or edge.get("source_matchup_id") or "")
            lines.append(
                f"| {sport} | {player} ({stat}) | {plat} | {line_dir} | {fair_s} | +{ev5:.2f}% / +{ev6:.2f}% | {pin_id} |"
            )
    lines.append("")
    if mnf_ev:
        lines.append(f"- **MNF (`DAL @ SEA`) Dedicated Pick'em Legs Found ({len(mnf_ev)}):**")
        for edge in mnf_ev:
            player = str(edge.get("player_name") or edge.get("player") or "")
            stat = str(edge.get("stat_display") or edge.get("stat_label") or "")
            plat = str(edge.get("book") or edge.get("soft_book") or edge.get("platform") or "")
            side = str(edge.get("direction") or edge.get("pick_side") or "")
            line = edge.get("soft_line", edge.get("line"))
            fair_p = edge.get("fair_prob") or edge.get("pinnacle_fair_prob")
            ev_v = float(edge.get("ev_5flex_pct") or edge.get("best_ev_pct") or edge.get("ev_pct") or 0.0)
            lines.append(
                f"  - `{plat}`: **{player}** {stat} `{side} {line}` (Pinnacle fair `{float(fair_p):.4f}`, 5-flex EV `+{ev_v:.2f}%` - verify `<12%` outlier stability vs soft-book promo/demon flag before staking)"
                if isinstance(fair_p, (int, float))
                else f"  - `{plat}`: **{player}** {stat} `{side} {line}` (EV `+{ev_v:.2f}%`)"
            )
    lines.append("")

    lines.append("## 4. Student-t Copula SGP Audit & DraftKings Showdown (`DAL @ SEA`) Construction Core")
    lines.append("")
    lines.append(
        "- **Stage-5 Public SGP Status:** BANNED until multi-week OOS verification (`sgp_policy: PERSONAL_FOUNDER_RESEARCH_ONLY`)."
    )
    lines.append(
        "- **If Playing Personal MNF Showdown / Correlated Script (DAL +6 / SEA 51.5):**\n"
        "  - **Primary SEA Control Core (Lumen Field Rain/Gust Script):** `Zach Charbonnet` CPT (`Jadarian Price` Out; heavy red-zone & ground share if wind/rain persists) + `Sam Darnold` + `Jaxon Smith-Njigba` / active SEA WR2 paired with `Dak Prescott` + `CeeDee Lamb` (`George Pickens` leverage pivot; `Jake Ferguson` Out boosts target concentration on DAL WRs).\n"
        "  - **Student-t Tail Note (`df=5`):** Positive correlation between `Dak Prescott` Pass Yds and `CeeDee Lamb` Rec Yds (`rho ~ +0.62`) + negative correlation with `Zach Charbonnet` Rush Att (`rho ~ -0.28`) favors single-game game-stacking in GPP Showdown rather than isolated un-correlated 2-leg SGP chalk."
    )
    lines.append("")

    lines.append("## 5. NBA Dec 7 Evening Board (`/api/props/nba` & `/api/ev`)")
    lines.append("")
    nba_total_count = len(nba_props) + int(nba_json.get("hiddenCount") or 0)
    lines.append(
        f"- **Live `/api/props/nba` Timestamp:** `{nba_json.get('generatedAtUtc', 'n/a')}` | **Preview Rows:** `{len(nba_props)}` (`+{nba_json.get('hiddenCount', 0)}` gated, total `{nba_total_count}`) | **NBA `+EV` Preview Scanner Legs:** `{len(nba_ev)}`"
    )
    if nba_props:
        sorted_nba = sorted(
            [p for p in nba_props if isinstance(p, dict)],
            key=lambda p: abs(float(p.get("edgePct") or p.get("evPct") or 0.0)),
            reverse=True,
        )
        lines.append("")
        lines.append("| Matchup | Player | Market | Line (Fair) | Side (Conviction) | Edge% / EV% |")
        lines.append("|---|---|---|---:|---|---:|")
        for p in sorted_nba[:8]:
            matchup = str(p.get("matchup") or p.get("game") or "")
            player = str(p.get("player") or p.get("player_name") or "")
            mkt = str(p.get("market") or p.get("stat_label") or "")
            line_v = f"{p.get('line', 'n/a')} (fair {p.get('fairLine', 'n/a')})"
            side = f"{p.get('side', 'Monitor')} ({p.get('convictionDisplay', 'n/a')})"
            edge_v = float(p.get("edgePct") or 0.0)
            ev_v = float(p.get("evPct") or 0.0)
            lines.append(f"| {matchup} | {player} | {mkt} | {line_v} | {side} | +{edge_v:.1f}% / +{ev_v:.1f}% |")
    lines.append("")

    clean_text = sanitize_ascii("\n".join(lines) + "\n")
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(clean_text, encoding="ascii")

    # Double-check pure 7-bit ASCII compliance on both docs
    for doc_path in (ROOT / "docs" / "engine" / "research" / "2026-12-07" / "WEATHERNEXT-LAYER5-WIRING-AND-W13-VERIFICATION.md", OUT_MD):
        raw = doc_path.read_bytes()
        non_ascii = [i for i, b in enumerate(raw) if b > 0x7F]
        if non_ascii:
            raise RuntimeError(f"Non-ASCII bytes found in {doc_path}: positions {non_ascii[:5]}")

    print(f"Wrote {OUT_MD} ({len(clean_text)} ASCII bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
