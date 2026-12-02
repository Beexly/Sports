"""Galaxy Sports Edge FIELD Redline Editorial 2-Page Matchup Briefing PDF & PNG Generator."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

OPS_DIR = Path(__file__).resolve().parent
WT = OPS_DIR.parent.parent
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

from generate_gse_game_blueprint import (  # noqa: E402
    CLINICAL_BAN_RE,
    build_all_team_metrics,
    build_game_packet,
    clean_ascii,
    ordinal,
)

# Extra hard firewall matching test_gse_game_blueprint.py to guarantee zero jargon ever leaks.
JARGON_FIREWALL_RE = re.compile(
    r"\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|sinkhorn|cholesky|romano|smece|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|log-?odds",
    re.IGNORECASE,
)


def _assert_clean_text(txt: str, context: str) -> str:
    cleaned = clean_ascii(txt)
    if CLINICAL_BAN_RE.search(cleaned):
        raise ValueError(f"Clean-room violation in {context}: {cleaned[:160]}")
    if JARGON_FIREWALL_RE.search(cleaned):
        raise ValueError(f"Jargon violation in {context}: {cleaned[:160]}")
    return cleaned


def _gse_redline_logo_svg() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="32" height="32" aria-label="GSE Mark">'
        '<rect x="1" y="1" width="38" height="38" rx="8" fill="#12141A" stroke="#23262E" stroke-width="1.5"/>'
        '<path d="M9 24 A12 12 0 1 1 29 24" fill="none" stroke="#EDE8E0" stroke-width="2.6" stroke-linecap="round"/>'
        '<line x1="8" y1="29" x2="32" y2="11" stroke="#FF4D2E" stroke-width="2.8" stroke-linecap="round"/>'
        '<circle cx="20" cy="20" r="3.4" fill="#FF4D2E"/>'
        "</svg>"
    )


def _redline_chaos_arc_svg(score: int, label: str) -> str:
    """Clean dark-mode Field Redline chaos meter (0-100) with outer tick marker."""
    import math

    pct = max(0.0, min(1.0, score / 100.0))
    angle = math.pi * (1.0 - pct)
    r = 46.0
    cx, cy = 62.0, 58.0
    mx = cx + r * math.cos(angle)
    my = cy - r * math.sin(angle)
    accent = "#FF4D2E" if score >= 65 else ("#F5B700" if score >= 45 else "#22C55E")
    return (
        f'<svg viewBox="0 0 124 72" width="124" height="72" aria-label="Game Chaos Meter">'
        f'<path d="M 16 58 A 46 46 0 0 1 108 58" fill="none" stroke="#23262E" stroke-width="9" stroke-linecap="round"/>'
        f'<path d="M 16 58 A 46 46 0 0 1 {mx:.1f} {my:.1f}" fill="none" stroke="{accent}" stroke-width="9" stroke-linecap="round"/>'
        f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="5" fill="#EDE8E0" stroke="#08090C" stroke-width="2"/>'
        f'<text x="62" y="54" text-anchor="middle" font-size="25" font-weight="800" fill="#EDE8E0">{score}</text>'
        f'<text x="62" y="68" text-anchor="middle" font-size="8.5" font-weight="700" letter-spacing="0.08em" fill="{accent}">{html.escape(label)}</text>'
        f"</svg>"
    )


def _best_trench_lane(trench: dict[str, Any]) -> dict[str, Any]:
    lanes = trench.get("lanes") or []
    target = str(trench.get("target_lane") or "")
    for ln in lanes:
        lbl = str(ln.get("label") or ln.get("lane") or "")
        if lbl and target.startswith(lbl):
            return ln
    if lanes:
        return max(lanes, key=lambda ln: int(ln.get("def_rank") or 16) - int(ln.get("off_rank") or 16))
    return {"label": "Middle", "off_ypc": 4.2, "off_rank": 16, "def_rank": 16}


def _zone_spotlight_html(team: str, trench: dict[str, Any], opp: str) -> str:
    """Simplified 5-zone offensive line spotlight showing ONLY where easy yards live."""
    best = _best_trench_lane(trench)
    best_name = str(best.get("label") or best.get("lane") or "Middle")
    # Map 7 fine-grained lanes onto 5 dad-friendly OL zones
    zone_map = {
        "L Edge": "LEFT OUT",
        "L Tackle": "LEFT IN",
        "L Guard": "LEFT IN",
        "Middle": "MIDDLE",
        "R Guard": "RIGHT IN",
        "R Tackle": "RIGHT IN",
        "R Edge": "RIGHT OUT",
    }
    hot_zone = zone_map.get(best_name, "MIDDLE")
    zones = ["LEFT OUT", "LEFT IN", "MIDDLE", "RIGHT IN", "RIGHT OUT"]
    pills = []
    for z in zones:
        if z == hot_zone:
            pills.append(f'<div class="ol-zone hot">{html.escape(z)}</div>')
        else:
            pills.append(f'<div class="ol-zone">{html.escape(z)}</div>')

    return (
        f'<div class="trench-spot">'
        f'<div class="trench-hdr"><span class="team-tag">{html.escape(team)} RUN GAME</span>'
        f'<span class="spot-call">Best Crease: {html.escape(best_name)} ({best["off_ypc"]:.1f} yds/carry, {ordinal(int(best["off_rank"]))} vs {html.escape(opp)} {ordinal(int(best["def_rank"]))} stop)</span></div>'
        f'<div class="ol-bar">{"".join(pills)}</div>'
        f"</div>"
    )


def _board_metric(board: list[dict[str, Any]], label_substr: str) -> dict[str, Any]:
    for row in board:
        if label_substr.lower() in str(row.get("label", "")).lower():
            return row
    return {"atk_val": "-", "atk_rank": 16, "def_val": "-", "def_rank": 16}


def _headline_story(pkt: dict[str, Any]) -> str:
    aw, hm = pkt["away"], pkt["home"]
    wx = pkt["weather"]
    chaos = pkt["chaos"]
    q_aw = pkt["quarters"]["away_scored"]
    q_hm = pkt["quarters"]["home_scored"]
    h1_avg = round(q_aw[0] + q_aw[1] + q_hm[0] + q_hm[1], 1)
    h2_avg = round(q_aw[2] + q_aw[3] + q_hm[2] + q_hm[3], 1)

    if not wx["is_dome"] and (wx["precip_max_pct"] >= 50 or wx["wind_avg_mph"] >= 14):
        return (
            f"Weather, crowd noise, and ball security control this script -- "
            f"outdoor kickers and deep throws face real friction, making early quarters ({h1_avg} combined 1H avg) "
            f"and smart cashout windows cleaner than sweating the 4th."
        )
    if chaos["score"] >= 65:
        return (
            f"High volatility matchup ({chaos['score']}/100 Chaos) driven by turnover luck swings and protection pressure -- "
            f"safer alternate lines, player props, and locking in early green beat riding a roller-coaster finish."
        )
    if h1_avg >= h2_avg + 2.0:
        return (
            f"Fast-starting offenses meet here ({h1_avg} combined 1st-half pts vs {h2_avg} after halftime) -- "
            f"1Q/1H timing and star receiver space offer sharper angles than full-game coin flips."
        )
    return (
        f"{pkt['away_name']} ({pkt['away_off_grade']}/100 attack) visits {pkt['home_name']} ({pkt['home_def_grade']}/100 defense) -- "
        f"late-game coaching discipline, trench matchups, and targeted player props separate value from public noise."
    )


def _format_injury_line(items: list[dict[str, Any]]) -> str:
    if not items:
        return "Clean recent report"
    out = []
    for it in items[:2]:
        out.append(f"{it['name']} ({it['pos']} - {it['status']})")
    return ", ".join(out)


def render_redline_html(pkt: dict[str, Any]) -> str:
    aw = pkt["away"]
    hm = pkt["home"]
    aw_name = pkt["away_name"]
    hm_name = pkt["home_name"]
    wx = pkt["weather"]
    he = pkt["hidden_edges"]
    q = pkt["quarters"]
    st = pkt["special_teams"]
    aw_pr = pkt["away_pass_rush"]
    hm_pr = pkt["home_pass_rush"]
    aw_tr = pkt["away_trench"]
    hm_tr = pkt["home_trench"]

    aw_3d = _board_metric(pkt["away_atk_board"], "3rd-Down")
    aw_rz = _board_metric(pkt["away_atk_board"], "Red-Zone")
    hm_3d = _board_metric(pkt["home_atk_board"], "3rd-Down")
    hm_rz = _board_metric(pkt["home_atk_board"], "Red-Zone")

    # Scoring clock math
    q_combined = [round(q["away_scored"][i] + q["home_scored"][i], 1) for i in range(4)]
    q_labels = ["Q1", "Q2", "Q3", "Q4"]
    hot_idx = max(range(4), key=lambda i: q_combined[i])
    q_max = max(1.0, max(q_combined))
    h1_pts = round(q_combined[0] + q_combined[1], 1)
    h2_pts = round(q_combined[2] + q_combined[3], 1)

    q_bars_html = []
    for i, val in enumerate(q_combined):
        pct = max(24, int(round(val / q_max * 100)))
        hot_cls = " hot" if i == hot_idx else ""
        q_bars_html.append(
            f'<div class="q-col">'
            f'<div class="q-val">{val:.1f}</div>'
            f'<div class="q-track"><div class="q-fill{hot_cls}" style="height:{pct}%"></div></div>'
            f'<div class="q-lbl">{q_labels[i]}</div>'
            f"</div>"
        )

    # Weather intel text (Intel 01)
    if wx["is_dome"]:
        wx_badge_html = (
            "RETRACTABLE ROOF CLOSED"
            if "RETRACTABLE" in str(wx.get("roof_label", "")).upper()
            else "CLIMATE-CONTROLLED DOME"
        )
        wx_metric = "0.0 pts indoor fast track"
        wx_explain = (
            f"Roof closed at {html.escape(str(he['crowd_stadium']))} -- zero wind, rain, or cold friction. "
            f"Kickers and speed routes keep clean footing all 4 quarters."
        )
    else:
        hrs = wx.get("hours") or []
        t0 = hrs[0]["temp_f"] if hrs else int(round(wx["temp_avg_f"]))
        wx_badge_html = f"OUTDOOR {wx['temp_avg_f']:.0f}&deg;F | {wx['wind_avg_mph']:.0f} MPH WIND | {wx['precip_max_pct']}% RAIN"
        wx_metric = f"{he['weather_impact']}"
        twin = pkt.get("weather_twin")
        twin_txt = f" Weather Twin: {html.escape(str(twin['matchup']))} ({html.escape(str(twin['meta']))})." if twin else ""
        wx_explain = (
            f"Kickoff near {t0}&deg;F with {wx['wind_avg_mph']:.0f} mph wind and up to {wx['precip_max_pct']}% rain.{twin_txt} "
            f"Crosswinds squeeze long field goals and deep passes, tilting action toward the run."
        )

    # Crowd intel text (Intel 02)
    cz = float(he["crowd_z"])
    if cz >= 1.5:
        crowd_explain = f"{he['crowd_stadium']} ranks among the loudest venues in football -- visitors face real cadence and false-start disruption on 3rd down."
    elif cz >= 0.5:
        crowd_explain = f"{he['crowd_stadium']} carries an above-average home roar that raises communication stress on silent counts."
    else:
        crowd_explain = f"Moderate venue noise ({cz:+.2f} baseline) -- visiting offense can still hear audibles cleanly at the line."

    # Healthy payroll (Intel 03)
    ap = he["away_paid"]
    hp = he["home_paid"]
    aw_inj = _format_injury_line(pkt["injuries"]["away"])
    hm_inj = _format_injury_line(pkt["injuries"]["home"])
    pay_explain = (
        f"Key absences -- {aw}: {aw_inj}. {hm}: {hm_inj}. "
        f"Most casual fans only check who plays QB; missing guards, edge rushers, or tight ends quietly swing the trenches."
    )

    # Luck detector (Intel 04)
    lk = pkt["luck"]
    aw_luck_diff = lk["away_int_worthy"] - lk["away_ints"]
    hm_luck_diff = lk["home_int_worthy"] - lk["home_ints"]
    if max(aw_luck_diff, hm_luck_diff) >= 4:
        luck_tag = "Overdue for a turnover swing"
    else:
        luck_tag = "Risky throws match INT totals closely"
    luck_explain = (
        f"We count actual near-interceptions thrown and dropped passes -- not just box-score luck. "
        f"Status: {luck_tag} ({aw} drops {lk['away_drop_pct']}%, {hm} drops {lk['home_drop_pct']}%)."
    )

    # Clock IQ (Intel 05)
    ac = he["away_clock"]
    hc = he["home_clock"]
    if abs(ac["iq"] - hc["iq"]) >= 18:
        better_coach = ac["coach"] if ac["iq"] > hc["iq"] else hc["coach"]
        clk_explain = f"{better_coach} holds a real endgame timeout and two-minute edge if this stays inside one score late."
    else:
        clk_explain = "Even late-game coaching battle -- neither sideline regularly throws away free yards or clock stops."

    # Chaos text
    cs = pkt["chaos"]["score"]
    if cs >= 65:
        chaos_note = "Wild swing risk: weather, near-INTs, or missing starters can flip a 4th-quarter lead fast."
    elif cs >= 45:
        chaos_note = "Balanced swing script: key trench wins and two-minute clock discipline decide the finish."
    else:
        chaos_note = "Clean, predictable environment: talent, quarterback poise, and scheme usually hold up cleanly."

    # Beyond the spread dynamic notes (Page 2)
    p1q_note = (
        f"These two teams average <b>{h1_pts:.1f} combined points before halftime</b> (hottest window: <b>{q_labels[hot_idx]} at {q_combined[hot_idx]:.1f} avg</b>) "
        f"vs {h2_pts:.1f} in the 2nd half. Early quarters follow scripted plays and fresh legs -- letting you avoid messy 4th-quarter fluke swings."
    )
    prop_note = (
        f"Watch <b>{html.escape(aw_pr['qb_name'])}</b> ({aw_pr['qb_blitz_grade']}/100 vs blitz) targeting <b>{html.escape(aw_pr['wr_name'])}</b> ({aw_pr['wr_sep']:.1f} yds open space) "
        f"and <b>{html.escape(hm_pr['qb_name'])}</b> targeting <b>{html.escape(hm_pr['wr_name'])}</b> ({hm_pr['wr_sep']:.1f} yds). "
        f"Even when a winner feels tight, one reliable target matchup stays steady all game."
    )
    if cs >= 65 or (not wx["is_dome"] and wx["wind_avg_mph"] >= 14):
        alt_note = (
            f"With a <b>{cs}/100 Chaos rating</b>, trading a little payout for a safer alternate line cushion turns 1-point hook heartbreaks into high-percentage wins."
        )
    else:
        alt_note = (
            f"With a steadier <b>{cs}/100 Chaos rating</b>, alternate floors or ladder rungs let you buy safety around key numbers (3 and 7) instead of laying fragile chalk."
        )
    cash_note = (
        f"Hottest burst hits in <b>{q_labels[hot_idx]}</b> while closing quarters can swing fast. "
        f"Taking a smart, modest early cashout when your 1st-half read hits locks real green into your bankroll instead of gambling on a late fluke bounce."
    )

    # Strength bars (Moving ball, stopping opponent, special teams)
    def tug_row(label: str, lv: int, rv: int) -> str:
        l_win = lv >= rv
        l_col = "#22C55E" if l_win else "#8F8A82"
        r_col = "#22C55E" if not l_win else "#8F8A82"
        return (
            f'<div class="tug-row">'
            f'<div class="tug-head"><span>{html.escape(aw)} <b style="color:{l_col}">{lv}</b></span>'
            f'<span class="tug-lbl">{html.escape(label)}</span>'
            f'<span><b style="color:{r_col}">{rv}</b> {html.escape(hm)}</span></div>'
            f'<div class="tug-bars"><div class="tb-left"><div class="tb-fill" style="width:{lv}%;background:{l_col}"></div></div>'
            f'<div class="tb-right"><div class="tb-fill" style="width:{rv}%;background:{r_col}"></div></div></div>'
            f"</div>"
        )

    strength_verdict = (
        f"{aw} brings the higher attack ({pkt['away_off_grade']} vs {pkt['home_off_grade']})"
        if pkt["away_off_grade"] > pkt["home_off_grade"]
        else f"{hm} carries the higher attack ({pkt['home_off_grade']} vs {pkt['away_off_grade']})"
    )

    # Pass protection verdict
    if aw_pr["qb_blitz_grade"] >= hm_pr["qb_blitz_grade"] + 15:
        qb_verdict = f"Clear QB edge: {aw_pr['qb_name']} grades {aw_pr['qb_blitz_grade']}/100 under pressure vs {hm_pr['qb_name']} at {hm_pr['qb_blitz_grade']}/100."
    elif hm_pr["qb_blitz_grade"] >= aw_pr["qb_blitz_grade"] + 15:
        qb_verdict = f"Clear QB edge: {hm_pr['qb_name']} grades {hm_pr['qb_blitz_grade']}/100 under pressure vs {aw_pr['qb_name']} at {aw_pr['qb_blitz_grade']}/100."
    else:
        qb_verdict = f"Even pocket battle -- protect the edge against {hm} ({hm_pr['press_pct']}% pressure) and {aw} ({aw_pr['press_pct']}% pressure)."

    # Red zone & 3rd down verdict
    aw_rz_num = float(str(aw_rz["atk_val"]).rstrip("%") or 55)
    hm_rz_num = float(str(hm_rz["atk_val"]).rstrip("%") or 55)
    if aw_rz_num >= hm_rz_num + 6:
        rz_verdict = f"{aw} finishes drives cleanly inside the 20 ({aw_rz['atk_val']} TD rate vs {hm} {hm_rz['atk_val']})."
    elif hm_rz_num >= aw_rz_num + 6:
        rz_verdict = f"{hm} finishes drives cleanly inside the 20 ({hm_rz['atk_val']} TD rate vs {aw} {aw_rz['atk_val']})."
    else:
        rz_verdict = f"Red-zone efficiency is nearly dead even -- kicking accuracy and 3rd-down stops decide TD vs field goal."

    aw_c1 = pkt["away_colors"][0]
    hm_c1 = pkt["home_colors"][0]
    story = _headline_story(pkt)
    logo_svg = _gse_redline_logo_svg()
    chaos_svg = _redline_chaos_arc_svg(cs, pkt["chaos"]["label"])

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Galaxy Sports Edge | {html.escape(aw)} @ {html.escape(hm)} Briefing</title>
<style>
  @page {{ size: 8.5in 11in; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: #08090C;
    color: #EDE8E0;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .sheet-page {{
    width: 816px;
    height: 1056px;
    overflow: hidden;
    background: #08090C;
    padding: 26px 30px 22px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .page-break {{ page-break-after: always; break-after: page; }}

  /* Masthead & Hero */
  .mast {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 10px;
    border-bottom: 1px solid #23262E;
  }}
  .mast-left {{ display: flex; align-items: center; gap: 10px; }}
  .brand-kicker {{ font-size: 10.5px; font-weight: 800; letter-spacing: 0.16em; color: #FF4D2E; text-transform: uppercase; }}
  .brand-sub {{ font-size: 11px; font-weight: 600; color: #C4BFB6; letter-spacing: 0.04em; }}
  .mast-right {{ text-align: right; font-size: 10.5px; font-weight: 700; color: #C4BFB6; letter-spacing: 0.06em; font-variant-numeric: tabular-nums; }}

  .hero {{ margin-top: 12px; }}
  .hero-top {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; }}
  .hero-matchup {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Arial Narrow', sans-serif;
    font-size: 27px;
    font-weight: 800;
    letter-spacing: 0.01em;
    line-height: 1.08;
    text-transform: uppercase;
    color: #EDE8E0;
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 6px;
  }}
  .team-chip {{ display: inline-block; padding-bottom: 2px; white-space: nowrap; }}
  .at-mark {{ color: #FF4D2E; margin: 0 3px; }}
  .hero-badges {{ display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; flex-shrink: 0; max-width: 280px; }}
  .tag-pill {{
    background: #12141A;
    border: 1px solid #23262E;
    color: #EDE8E0;
    font-size: 9.5px;
    font-weight: 800;
    letter-spacing: 0.07em;
    padding: 4px 8px;
    border-radius: 4px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .tag-pill.ember {{ border-color: #FF4D2E; color: #FF4D2E; }}
  .hero-meta {{
    display: flex;
    justify-content: space-between;
    font-size: 11.2px;
    color: #C4BFB6;
    margin-top: 7px;
    font-variant-numeric: tabular-nums;
  }}
  .line-to-gain {{
    height: 3px;
    background: #FF4D2E;
    margin: 10px 0 9px;
    width: 100%;
  }}
  .one-liner {{
    background: #12141A;
    border-left: 3px solid #FF4D2E;
    border-radius: 0 6px 6px 0;
    padding: 10px 13px;
    font-size: 12.2px;
    line-height: 1.4;
    color: #EDE8E0;
  }}
  .one-liner b {{ color: #FF4D2E; text-transform: uppercase; font-size: 10.5px; letter-spacing: 0.08em; margin-right: 6px; }}

  /* Big 3 At-a-Glance */
  .grid-3 {{ display: grid; grid-template-columns: 1.15fr 0.9fr 0.95fr; gap: 11px; margin-top: 12px; }}
  .panel {{
    background: #12141A;
    border: 1px solid #23262E;
    border-radius: 8px;
    padding: 12px 13px;
  }}
  .sec-eyebrow {{
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #8F8A82;
    margin-bottom: 8px;
  }}
  .tug-row {{ margin-bottom: 7px; }}
  .tug-head {{ display: flex; justify-content: space-between; font-size: 10.8px; color: #C4BFB6; margin-bottom: 3px; font-variant-numeric: tabular-nums; }}
  .tug-lbl {{ font-weight: 700; color: #EDE8E0; font-size: 10.2px; }}
  .tug-bars {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4px; height: 7px; }}
  .tb-left {{ background: #191C23; border-radius: 3px; display: flex; justify-content: flex-end; overflow: hidden; }}
  .tb-right {{ background: #191C23; border-radius: 3px; overflow: hidden; }}
  .tb-fill {{ height: 100%; border-radius: 3px; }}
  .mini-note {{ font-size: 11px; line-height: 1.35; color: #C4BFB6; margin-top: 7px; }}

  .chaos-wrap {{ display: flex; flex-direction: column; align-items: center; text-align: center; }}
  .q-chart {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; align-items: end; height: 80px; margin-top: 2px; }}
  .q-col {{ display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; }}
  .q-val {{ font-size: 10.5px; font-weight: 800; color: #EDE8E0; margin-bottom: 3px; font-variant-numeric: tabular-nums; }}
  .q-track {{ width: 100%; height: 46px; background: #191C23; border-radius: 4px; display: flex; align-items: flex-end; overflow: hidden; }}
  .q-fill {{ width: 100%; background: #5B6678; border-radius: 4px 4px 0 0; }}
  .q-fill.hot {{ background: #FF4D2E; }}
  .q-lbl {{ font-size: 10px; font-weight: 800; color: #C4BFB6; margin-top: 4px; }}

  /* Signature 5 Intel Rows */
  .intel-sec {{ margin-top: 14px; }}
  .intel-title {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Arial Narrow', sans-serif;
    font-size: 15.5px;
    font-weight: 800;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #EDE8E0;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .intel-title span.sub {{ font-family: 'Segoe UI', system-ui, sans-serif; font-size: 10px; font-weight: 600; color: #FF4D2E; letter-spacing: 0.04em; }}
  .intel-list {{ display: flex; flex-direction: column; gap: 9px; }}
  .intel-row {{
    background: #12141A;
    border: 1px solid #23262E;
    border-radius: 7px;
    padding: 11px 13px;
    display: grid;
    grid-template-columns: 32px 220px 1fr;
    gap: 11px;
    align-items: center;
  }}
  .intel-num {{
    width: 30px;
    height: 30px;
    border-radius: 6px;
    background: #191C23;
    border: 1px solid #FF4D2E;
    color: #FF4D2E;
    font-size: 11.5px;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: center;
    font-variant-numeric: tabular-nums;
  }}
  .intel-left .k {{ font-size: 9.2px; font-weight: 800; letter-spacing: 0.09em; text-transform: uppercase; color: #8F8A82; }}
  .intel-left .v {{ font-size: 12.2px; font-weight: 800; color: #EDE8E0; margin-top: 2px; font-variant-numeric: tabular-nums; }}
  .intel-right {{ font-size: 11.5px; line-height: 1.38; color: #C4BFB6; }}

  /* Page 2 */
  .value-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 8px; }}
  .val-card {{
    background: #12141A;
    border: 1px solid #23262E;
    border-top: 3px solid #FF4D2E;
    border-radius: 8px;
    padding: 10px 13px;
  }}
  .val-kicker {{ font-size: 9.5px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: #FF4D2E; }}
  .val-title {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Arial Narrow', sans-serif;
    font-size: 16px;
    font-weight: 800;
    color: #EDE8E0;
    margin: 2px 0 5px;
    letter-spacing: 0.02em;
  }}
  .val-body {{ font-size: 11.3px; line-height: 1.38; color: #C4BFB6; }}
  .val-body b {{ color: #EDE8E0; }}

  .battles-stack {{ display: flex; flex-direction: column; gap: 9px; margin-top: 8px; }}
  .battle-card {{
    background: #12141A;
    border: 1px solid #23262E;
    border-radius: 8px;
    padding: 10px 13px;
  }}
  .battle-hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 7px; }}
  .battle-hdr .ttl {{ font-size: 11px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: #EDE8E0; }}
  .battle-hdr .tag {{ font-size: 10px; font-weight: 700; color: #22C55E; }}

  .qb-duel {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .qb-box {{ background: #191C23; border: 1px solid #23262E; border-radius: 6px; padding: 7px 10px; }}
  .qb-name {{ font-size: 12px; font-weight: 800; color: #EDE8E0; margin-bottom: 4px; display: flex; justify-content: space-between; }}
  .qb-line {{ display: flex; justify-content: space-between; font-size: 10.8px; color: #C4BFB6; padding: 2px 0; font-variant-numeric: tabular-nums; }}
  .qb-line b {{ color: #EDE8E0; }}

  .trench-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .trench-spot {{ background: #191C23; border: 1px solid #23262E; border-radius: 6px; padding: 7px 10px; }}
  .trench-hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; gap: 6px; }}
  .team-tag {{ font-size: 10px; font-weight: 800; color: #FF4D2E; letter-spacing: 0.06em; }}
  .spot-call {{ font-size: 10px; font-weight: 700; color: #EDE8E0; }}
  .ol-bar {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; }}
  .ol-zone {{
    background: #12141A;
    border: 1px solid #23262E;
    color: #8F8A82;
    font-size: 8.5px;
    font-weight: 800;
    text-align: center;
    padding: 5px 2px;
    border-radius: 4px;
    letter-spacing: 0.04em;
  }}
  .ol-zone.hot {{
    background: #163022;
    border-color: #22C55E;
    color: #22C55E;
  }}

  .rz-duel {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .rz-box {{
    background: #191C23;
    border: 1px solid #23262E;
    border-radius: 6px;
    padding: 7px 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-variant-numeric: tabular-nums;
  }}
  .rz-big {{ font-size: 15px; font-weight: 800; color: #EDE8E0; }}
  .rz-sub {{ font-size: 10px; color: #8F8A82; font-weight: 700; text-transform: uppercase; }}
  .verdict-bar {{ margin-top: 6px; font-size: 10.8px; color: #C4BFB6; padding-top: 5px; border-top: 1px solid #23262E; }}
  .verdict-bar b {{ color: #EDE8E0; }}

  /* CTA & Footers */
  .cta-banner {{
    margin-top: 8px;
    background: #12141A;
    border: 1px solid #23262E;
    border-top: 3px solid #FF4D2E;
    border-radius: 8px;
    padding: 10px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
  }}
  .cta-left .h {{ font-size: 12px; font-weight: 800; color: #EDE8E0; }}
  .cta-left .s {{ font-size: 10px; color: #8F8A82; margin-top: 2px; }}
  .cta-btn {{
    background: #FF4D2E;
    color: #08090C;
    font-size: 10.5px;
    font-weight: 900;
    letter-spacing: 0.06em;
    padding: 8px 12px;
    border-radius: 5px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .footer {{
    border-top: 1px solid #23262E;
    padding-top: 6px;
    margin-top: 6px;
    display: flex;
    justify-content: space-between;
    font-size: 9.5px;
    color: #8F8A82;
    font-weight: 600;
  }}
</style>
</head>
<body>

<section class="sheet-page page-break">
  <div>
    <div class="mast">
      <div class="mast-left">
        {logo_svg}
        <div>
          <div class="brand-kicker">Galaxy Sports Edge</div>
          <div class="brand-sub">Field Redline Matchup Briefing &bull; Zero Jargon Edition</div>
        </div>
      </div>
      <div class="mast-right">
        <div>{html.escape(pkt['date_line'])}</div>
        <div>{html.escape(pkt['h2h'])}</div>
      </div>
    </div>

    <div class="hero">
      <div class="hero-top">
        <div class="hero-matchup">
          <span class="team-chip" style="border-bottom:3px solid {aw_c1}">{html.escape(aw_name)}</span>
          <span class="at-mark">@</span>
          <span class="team-chip" style="border-bottom:3px solid {hm_c1}">{html.escape(hm_name)}</span>
        </div>
        <div class="hero-badges">
          <span class="tag-pill ember">{html.escape(pkt['archetype'])}</span>
          <span class="tag-pill">{html.escape(pkt['tempo_label'])}</span>
          <span class="tag-pill">{wx_badge_html}</span>
        </div>
      </div>
      <div class="hero-meta">
        <span>{html.escape(aw)} {html.escape(pkt['away_record'].replace('2026: ', 'Record: '))} ({html.escape(pkt['away_l4'])})</span>
        <span>{html.escape(hm)} {html.escape(pkt['home_record'].replace('2026: ', 'Record: '))} ({html.escape(pkt['home_l4'])})</span>
      </div>
      <div class="line-to-gain"></div>
      <div class="one-liner"><b>60-Second Story</b>{html.escape(story)}</div>
    </div>

    <div class="grid-3">
      <div class="panel">
        <div class="sec-eyebrow">Overall Strength (0-100 Simple Scale)</div>
        {tug_row("Moving the Ball (Attack)", pkt["away_off_grade"], pkt["home_off_grade"])}
        {tug_row("Stopping Opponent (Defense)", pkt["away_def_grade"], pkt["home_def_grade"])}
        {tug_row("Kicking & Special Teams", st["away_grade"], st["home_grade"])}
        <div class="mini-note">{html.escape(strength_verdict)}.</div>
      </div>

      <div class="panel chaos-wrap">
        <div class="sec-eyebrow">Game Chaos &amp; Upset Risk</div>
        {chaos_svg}
        <div class="mini-note">{html.escape(chaos_note)}</div>
      </div>

      <div class="panel">
        <div class="sec-eyebrow">Scoring Clock (Avg Pts / Quarter)</div>
        <div class="q-chart">{"".join(q_bars_html)}</div>
        <div class="mini-note"><b>1st Half Avg: {h1_pts:.1f}</b> | 2nd Half: {h2_pts:.1f} ({q_labels[hot_idx]} hottest)</div>
      </div>
    </div>

    <div class="intel-sec">
      <div class="intel-title">
        <span>5 Things No Other Company Checks For This Game</span>
        <span class="sub">Real 2026 Tracking, Weather &amp; Lineup Data</span>
      </div>
      <div class="intel-list">
        <div class="intel-row">
          <div class="intel-num">01</div>
          <div class="intel-left">
            <div class="k">Weather &amp; Field Physics</div>
            <div class="v">{html.escape(wx_metric)}</div>
          </div>
          <div class="intel-right">{wx_explain}</div>
        </div>
        <div class="intel-row">
          <div class="intel-num">02</div>
          <div class="intel-left">
            <div class="k">Crowd Noise Disruption</div>
            <div class="v">Index {he['crowd_noise_idx']:.2f} (Score {cz:+.2f})</div>
          </div>
          <div class="intel-right">{html.escape(crowd_explain)}</div>
        </div>
        <div class="intel-row">
          <div class="intel-num">03</div>
          <div class="intel-left">
            <div class="k">Healthy Payroll On Field</div>
            <div class="v">{html.escape(aw)} {ap['on_field_pct']:.0f}% | {html.escape(hm)} {hp['on_field_pct']:.0f}%</div>
          </div>
          <div class="intel-right">{html.escape(pay_explain)}</div>
        </div>
        <div class="intel-row">
          <div class="intel-num">04</div>
          <div class="intel-left">
            <div class="k">Turnover Luck Detector</div>
            <div class="v">{html.escape(aw)} {lk['away_int_worthy']} risky/{lk['away_ints']} INT | {html.escape(hm)} {lk['home_int_worthy']}/{lk['home_ints']}</div>
          </div>
          <div class="intel-right">{html.escape(luck_explain)}</div>
        </div>
        <div class="intel-row">
          <div class="intel-num">05</div>
          <div class="intel-left">
            <div class="k">Coach Final-2-Min Clock IQ</div>
            <div class="v">{html.escape(aw)} {ac['iq']}/100 ({ordinal(ac['rank'])}) | {html.escape(hm)} {hc['iq']}/100 ({ordinal(hc['rank'])})</div>
          </div>
          <div class="intel-right">{html.escape(clk_explain)}</div>
        </div>
      </div>
    </div>
  </div>

  <div class="footer">
    <span>Page 1 of 2 &bull; Galaxy Sports Edge Field Redline Intelligence</span>
    <span>Turn page for Smart Value Angles (1Q/1H, Props, Alt Lines, Cashouts) &amp; On-Field Battles &rarr;</span>
  </div>
</section>

<section class="sheet-page">
  <div>
    <div class="mast">
      <div class="mast-left">
        {logo_svg}
        <div>
          <div class="brand-kicker">Galaxy Sports Edge &bull; {html.escape(aw)} @ {html.escape(hm)}</div>
          <div class="brand-sub">Smart Value Playbook &amp; Plain-English Matchup Map</div>
        </div>
      </div>
      <div class="mast-right">
        <div>Page 2 of 2</div>
        <div>Through Week {pkt['max_week']} Live Data</div>
      </div>
    </div>

    <div class="intel-sec" style="margin-top:8px;">
      <div class="intel-title">
        <span>Beyond The Spread: 4 Smarter Ways To Play This Matchup</span>
        <span class="sub">Why Pros Look Past Full-Game Sides</span>
      </div>
      <div class="value-grid">
        <div class="val-card">
          <div class="val-kicker">Angle 01 &bull; Early Windows</div>
          <div class="val-title">1st Quarter &amp; 1st Half (1Q / 1H)</div>
          <div class="val-body">{p1q_note}</div>
        </div>
        <div class="val-card">
          <div class="val-kicker">Angle 02 &bull; Player Focus</div>
          <div class="val-title">Player Props &amp; Open Space</div>
          <div class="val-body">{prop_note}</div>
        </div>
        <div class="val-card">
          <div class="val-kicker">Angle 03 &bull; Margin Safety</div>
          <div class="val-title">Alt Lines &amp; Safer Cushions</div>
          <div class="val-body">{alt_note}</div>
        </div>
        <div class="val-card">
          <div class="val-kicker">Angle 04 &bull; Bankroll Discipline</div>
          <div class="val-title">Smart Small Cashouts</div>
          <div class="val-body">{cash_note}</div>
        </div>
      </div>
    </div>

    <div class="battles-stack">
      <div class="battle-card">
        <div class="battle-hdr">
          <span class="ttl">Battle 1 &bull; Quarterbacks Under Pressure</span>
          <span class="tag">{html.escape(qb_verdict)}</span>
        </div>
        <div class="qb-duel">
          <div class="qb-box">
            <div class="qb-name"><span>{html.escape(aw_pr['qb_name'])} ({html.escape(aw)})</span><span style="color:#FF4D2E">{aw_pr['qb_blitz_grade']}/100 vs Blitz</span></div>
            <div class="qb-line"><span>Line Sack Protection</span><b>{aw_pr['off_sack_pct']}% sacks allowed ({ordinal(aw_pr['off_sack_rank'])})</b></div>
            <div class="qb-line"><span>#1 Open Target</span><b>{html.escape(aw_pr['wr_name'])} ({aw_pr['wr_sep']:.1f} yds open space)</b></div>
            <div class="qb-line"><span>Facing {html.escape(hm)} Rush</span><b>{hm_pr['press_pct']}% pressure ({ordinal(hm_pr['press_rank'])})</b></div>
          </div>
          <div class="qb-box">
            <div class="qb-name"><span>{html.escape(hm_pr['qb_name'])} ({html.escape(hm)})</span><span style="color:#FF4D2E">{hm_pr['qb_blitz_grade']}/100 vs Blitz</span></div>
            <div class="qb-line"><span>Line Sack Protection</span><b>{hm_pr['off_sack_pct']}% sacks allowed ({ordinal(hm_pr['off_sack_rank'])})</b></div>
            <div class="qb-line"><span>#1 Open Target</span><b>{html.escape(hm_pr['wr_name'])} ({hm_pr['wr_sep']:.1f} yds open space)</b></div>
            <div class="qb-line"><span>Facing {html.escape(aw)} Rush</span><b>{aw_pr['press_pct']}% pressure ({ordinal(aw_pr['press_rank'])})</b></div>
          </div>
        </div>
      </div>

      <div class="battle-card">
        <div class="battle-hdr">
          <span class="ttl">Battle 2 &bull; Where Each Run Game Finds Easy Yards</span>
          <span class="tag">Highlighted Green = Strongest Lane Edge</span>
        </div>
        <div class="trench-grid">
          {_zone_spotlight_html(aw, aw_tr, hm)}
          {_zone_spotlight_html(hm, hm_tr, aw)}
        </div>
        <div class="verdict-bar"><b>Why This Beats Generic Ranks:</b> A defense ranked "average" overall often leaks explosive yards in one exact gap (green above) where a star lineman or runner thrives.</div>
      </div>

      <div class="battle-card">
        <div class="battle-hdr">
          <span class="ttl">Battle 3 &bull; Touchdown Finish vs. Field Goals</span>
          <span class="tag">{html.escape(rz_verdict)}</span>
        </div>
        <div class="rz-duel">
          <div class="rz-box">
            <div><div class="rz-sub">{html.escape(aw)} Attack Finishing</div><div class="rz-big">TD inside 20: {html.escape(str(aw_rz['atk_val']))} ({ordinal(int(aw_rz['atk_rank']))})</div></div>
            <div style="text-align:right"><div class="rz-sub">3rd Downs</div><div class="rz-big">{html.escape(str(aw_3d['atk_val']))} ({ordinal(int(aw_3d['atk_rank']))})</div></div>
          </div>
          <div class="rz-box">
            <div><div class="rz-sub">{html.escape(hm)} Attack Finishing</div><div class="rz-big">TD inside 20: {html.escape(str(hm_rz['atk_val']))} ({ordinal(int(hm_rz['atk_rank']))})</div></div>
            <div style="text-align:right"><div class="rz-sub">3rd Downs</div><div class="rz-big">{html.escape(str(hm_3d['atk_val']))} ({ordinal(int(hm_3d['atk_rank']))})</div></div>
          </div>
        </div>
      </div>
    </div>

    <div class="cta-banner">
      <div class="cta-left">
        <div class="h">Want our verified official sides, 1Q/1H positions, player props &amp; correlated parlays for {html.escape(aw)} @ {html.escape(hm)}?</div>
        <div class="s">Built from real 2026 play-by-play, player tracking, coaching charting &amp; hourly field weather. Official picks stay member-gated.</div>
      </div>
      <div class="cta-btn">galaxysportsedge.com/packages</div>
    </div>
  </div>

  <div class="footer">
    <span>Page 2 of 2 &bull; Galaxy Sports Edge &bull; Data: nflfastR, FTN Charting, Next Gen Stats, Open-Meteo</span>
    <span>Official Member Selections: galaxysportsedge.com/packages</span>
  </div>
</section>

</body>
</html>"""
    return _assert_clean_text(doc, pkt["game_id"])


def render_pdf_and_pngs(
    html_path: Path,
    pdf_path: Path,
    page1_png: Path | None = None,
    page2_png: Path | None = None,
) -> None:
    from playwright.sync_api import sync_playwright

    chrome_candidates = [
        None,
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    uri = html_path.resolve().as_uri()
    with sync_playwright() as p:
        browser = None
        last_err = None
        for exe in chrome_candidates:
            try:
                if exe is None:
                    browser = p.chromium.launch(headless=True)
                elif Path(exe).is_file():
                    browser = p.chromium.launch(headless=True, executable_path=exe)
                if browser is not None:
                    break
            except Exception as exc:
                last_err = exc
        if browser is None:
            raise RuntimeError(f"Could not launch Chromium/Chrome/Edge: {last_err}")
        try:
            page = browser.new_page(viewport={"width": 816, "height": 1056}, device_scale_factor=2)
            page.goto(uri, wait_until="load")
            page.wait_for_timeout(150)

            pdf_path.parent.mkdir(parents=True, exist_ok=True)
            page.pdf(
                path=str(pdf_path),
                format="Letter",
                print_background=True,
                margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            )

            sheets = page.locator(".sheet-page")
            if page1_png is not None:
                page1_png.parent.mkdir(parents=True, exist_ok=True)
                sheets.nth(0).screenshot(path=str(page1_png))
            if page2_png is not None:
                page2_png.parent.mkdir(parents=True, exist_ok=True)
                sheets.nth(1).screenshot(path=str(page2_png))
        finally:
            browser.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSE FIELD Redline 2-Page Matchup Briefing PDF Generator")
    ap.add_argument("--week", type=int, default=13)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--png-games", default="")
    ap.add_argument("--pdf-games", default="ALL")
    ap.add_argument("--out-dir", default="reports/redline-briefings/week13")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = WT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    ctx = build_all_team_metrics()
    week_games = [g for g in ctx["sched_2026"] if int(g.get("week") or 0) == args.week]
    week_games.sort(key=lambda g: (str(g.get("gameday")), str(g.get("gametime") or ""), str(g.get("game_id"))))

    selected_ids = set(args.game)
    target_games = week_games if (args.all or not selected_ids) else [g for g in week_games if g["game_id"] in selected_ids]

    png_set = {x.strip() for x in args.png_games.split(",") if x.strip()}
    pdf_all = args.pdf_games.strip().upper() == "ALL"
    pdf_set = {g["game_id"] for g in target_games} if pdf_all else {x.strip() for x in args.pdf_games.split(",") if x.strip()}

    summary = []
    for g in target_games:
        gid = str(g["game_id"])
        pkt = build_game_packet(g, ctx)
        html_str = render_redline_html(pkt)
        html_path = out_dir / f"{gid}_redline_briefing.html"
        html_path.write_text(html_str, encoding="utf-8")

        pdf_out: str | None = None
        png1_out: str | None = None
        png2_out: str | None = None
        if gid in pdf_set or gid in png_set:
            pdf_path = out_dir / f"{gid}_redline_briefing.pdf"
            p1 = (out_dir / f"{gid}_redline_page1.png") if gid in png_set else None
            p2 = (out_dir / f"{gid}_redline_page2.png") if gid in png_set else None
            render_pdf_and_pngs(html_path, pdf_path, page1_png=p1, page2_png=p2)
            pdf_out = pdf_path.name
            if p1 is not None:
                png1_out = p1.name
            if p2 is not None:
                png2_out = p2.name

        summary.append(
            {
                "game_id": gid,
                "matchup": f"{pkt['away']} @ {pkt['home']}",
                "chaos": pkt["chaos"],
                "archetype": pkt["archetype"],
                "pdf": pdf_out,
                "pngs": [x for x in (png1_out, png2_out) if x],
            }
        )

    print(json.dumps({"week": args.week, "generated": len(summary), "games": summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
