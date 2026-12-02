"""Galaxy Sports Edge Luxury Print-Editorial 1-Page Matchup Briefing PDF & PNG Generator."""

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

JARGON_FIREWALL_RE = re.compile(
    r"\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|sinkhorn|cholesky|romano|smece|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|log-?odds",
    re.IGNORECASE,
)

RAW_NOISE_Z_RE = re.compile(r"[+-]\d+\.\d{2}\s+noise", re.IGNORECASE)

FORBIDDEN_EDITORIAL_PHRASES: tuple[str, ...] = (
    "field redline matchup briefing",
    "zero jargon",
    "ground & clock control",
    "grind pace",
    "real 2026 tracking, weather & lineup data",
    "no other company checks",
    "turn page for smart value angles",
    "smart value playbook",
    "plain-english matchup map",
    "simple scale",
    "angle 01",
    "angle 02",
    "angle 03",
    "angle 04",
    "battle 1",
    "battle 2",
    "battle 3",
    "open room",
    "noise rating",
    "nflfastr",
    "ftn charting",
    "trench protection",
    "half-point hook",
    "backdoor scores",
)

PLAIN_LANE_NAMES: dict[str, str] = {
    "L Edge": "Outside Left",
    "L Tackle": "Left Tackle",
    "L Guard": "Left Guard",
    "Middle": "Up the Middle",
    "R Guard": "Right Guard",
    "R Tackle": "Right Tackle",
    "R Edge": "Outside Right",
}


def _visible_html_text(raw_html: str) -> str:
    no_style = re.sub(r"<style[^>]*>.*?</style>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", " ", no_style)
    return re.sub(r"\s+", " ", no_tags).strip()


def _assert_clean_text(raw_html: str, context: str) -> str:
    cleaned = clean_ascii(raw_html)
    if "&amp;deg;" in cleaned:
        raise ValueError(f"Double-escaped degree entity in {context}")
    visible = _visible_html_text(cleaned)
    if CLINICAL_BAN_RE.search(visible):
        raise ValueError(f"Clean-room violation in {context}")
    if JARGON_FIREWALL_RE.search(visible):
        raise ValueError(f"Jargon violation in {context}")
    if RAW_NOISE_Z_RE.search(visible):
        raise ValueError(f"Raw noise z-score leaked into {context}")
    if " -- " in visible or "--" in visible:
        raise ValueError(f"Double hyphen found in visible copy for {context}")
    low = visible.lower()
    for phrase in FORBIDDEN_EDITORIAL_PHRASES:
        if phrase in low:
            raise ValueError(f"Forbidden editorial buzzword {phrase!r} in {context}")
    return cleaned


def _gse_crown_mark_svg() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36" width="24" height="24" aria-label="Galaxy Sports Edge">'
        '<rect x="1" y="1" width="34" height="34" rx="7" fill="#12141A" stroke="#23262E" stroke-width="1.4"/>'
        '<path d="M8 22 A11 11 0 1 1 26 22" fill="none" stroke="#EDE8E0" stroke-width="2.3" stroke-linecap="round"/>'
        '<line x1="7" y1="26" x2="29" y2="10" stroke="#FF4D2E" stroke-width="2.5" stroke-linecap="round"/>'
        '<circle cx="18" cy="18" r="3" fill="#FF4D2E"/>'
        "</svg>"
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
    best = _best_trench_lane(trench)
    raw_name = str(best.get("label") or best.get("lane") or "Middle")
    plain_name = PLAIN_LANE_NAMES.get(raw_name, raw_name)
    zone_map = {
        "L Edge": "Out L",
        "L Tackle": "In L",
        "L Guard": "In L",
        "Middle": "Middle",
        "R Guard": "In R",
        "R Tackle": "In R",
        "R Edge": "Out R",
    }
    hot_zone = zone_map.get(raw_name, "Middle")
    zones = ["Out L", "In L", "Middle", "In R", "Out R"]
    cells = []
    for z in zones:
        cls = "zone-cell hot" if z == hot_zone else "zone-cell"
        cells.append(f'<div class="{cls}">{html.escape(z)}</div>')

    return (
        f'<div class="run-lane">'
        f'<div class="run-lane-top"><span class="rl-team">{html.escape(team)}: {html.escape(plain_name)}</span>'
        f'<span class="rl-best">{best["off_ypc"]:.1f} yds/carry ({ordinal(int(best["off_rank"]))} vs {ordinal(int(best["def_rank"]))})</span></div>'
        f'<div class="zone-strip">{"".join(cells)}</div>'
        f"</div>"
    )


def _board_metric(board: list[dict[str, Any]], label_substr: str) -> dict[str, Any]:
    for row in board:
        if label_substr.lower() in str(row.get("label", "")).lower():
            return row
    return {"atk_val": "-", "atk_rank": 16, "def_val": "-", "def_rank": 16}


def _editorial_lead(pkt: dict[str, Any], h1_pts: float, h2_pts: float) -> str:
    wx = pkt["weather"]
    cs = int(pkt["chaos"]["score"])
    aw_name = pkt["away_name"]
    hm_name = pkt["home_name"]
    if not wx["is_dome"] and (wx["precip_max_pct"] >= 50 or wx["wind_avg_mph"] >= 14):
        return (
            f"Wind, rain, and ball security shape this matchup before kickoff. With deep throws and long kicks facing outdoor drag, "
            f"rehearsed opening drives ({h1_pts:.1f} combined first-half points) offer steadier footing than a tense fourth quarter."
        )
    if cs >= 65:
        return (
            f"Two evenly matched rosters meet with high swing risk ({cs} out of 100 on our surprise scale). "
            f"Safer alternate cushions, individual player stats, and early cashouts stand out over sweating a narrow final margin."
        )
    if h1_pts >= h2_pts + 2.0:
        return (
            f"The {aw_name} bring a {pkt['away_off_grade']}-rated offense against the {hm_name}'s {pkt['home_def_grade']}-rated defense, "
            f"with teams averaging {h1_pts:.1f} first-half points before halftime versus {h2_pts:.1f} afterward."
        )
    return (
        f"The {aw_name} visit the {hm_name} in a matchup driven by pass protection, crowd volume, and finishing drives inside the 20. "
        f"Pairing early-quarter scoring trends, receiver cushion against defenders, and safer alternate numbers gives clearer angles than one closing spread."
    )


def _clean_injury_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "None listed early"
    return ", ".join(f"{it['name']} ({it['pos']}, {it['status']})" for it in items[:2])


def _normalize_record(rec_str: str) -> str:
    return str(rec_str or "").replace("2026: ", "").strip()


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

    q_combined = [round(q["away_scored"][i] + q["home_scored"][i], 1) for i in range(4)]
    q_labels = ["Q1", "Q2", "Q3", "Q4"]
    hot_idx = max(range(4), key=lambda i: q_combined[i])
    q_max = max(1.0, max(q_combined))
    h1_pts = round(q_combined[0] + q_combined[1], 1)
    h2_pts = round(q_combined[2] + q_combined[3], 1)

    q_bars = []
    for i, val in enumerate(q_combined):
        pct = max(22, int(round(val / q_max * 100)))
        fill_cls = "q-bar-fill hot" if i == hot_idx else "q-bar-fill"
        q_bars.append(
            f'<div class="q-item">'
            f'<div class="q-num">{val:.1f}</div>'
            f'<div class="q-well"><div class="{fill_cls}" style="height:{pct}%"></div></div>'
            f'<div class="q-tag">{q_labels[i]}</div>'
            f"</div>"
        )

    # Weather summary (clean raw HTML degree formatting without double escaping)
    hrs = wx.get("hours") or []
    t0 = int(hrs[0]["temp_f"]) if hrs else int(round(wx["temp_avg_f"]))
    stadium_clean = html.escape(str(he["crowd_stadium"]))
    if wx["is_dome"]:
        roof_note = "Retractable roof closed" if "RETRACTABLE" in str(wx.get("roof_label", "")).upper() else "Indoor stadium"
        wx_subtitle = f"{roof_note}, calm 70&deg;F track"
        wx_callout = "Indoor Stadium: Calm 70&deg;F, Zero Wind or Rain"
        wx_prose = (
            f"Playing indoors at {stadium_clean} removes wind and wet-ball drag, keeping field goals and long passes predictable all game."
        )
    else:
        wind_mph = float(wx["wind_avg_mph"])
        rain_pct = int(wx["precip_max_pct"])
        wx_subtitle = f"Outdoors: {t0}&deg;F, {wind_mph:.0f} mph wind, {rain_pct}% rain"
        twin = pkt.get("weather_twin")
        if twin:
            twin_meta = html.escape(str(twin["meta"])).replace(" deg ", "&deg;F ")
            twin_note = f" Closest past weather match: {html.escape(str(twin['matchup']))} ({twin_meta})."
        else:
            twin_note = ""
        if wind_mph < 8.0 and rain_pct < 30:
            wx_callout = f"No Weather Drag ({t0}&deg;F, calm {wind_mph:.0f} mph breeze, dry skies)"
            wx_prose = f"Calm, dry air lets kickers and deep passers operate cleanly without weather trouble.{twin_note}"
        else:
            clean_imp = html.escape(str(he["weather_impact"]).replace("Under", "lower-scoring"))
            wx_callout = f"Weather Drag: {clean_imp} ({t0}&deg;F, {wind_mph:.0f} mph wind, {rain_pct}% rain)"
            wx_prose = f"Heavy wind or rain trims long field-goal range and pushes offenses toward shorter throws and runs.{twin_note}"

    # Stadium noise prose (plain English, no raw z-score)
    cz = float(he["crowd_z"])
    if cz >= 1.5:
        crowd_callout = f"{stadium_clean}: Top-5 Loudest NFL Stadium"
        crowd_prose = (
            "Deafening third-down roars force the visiting offense onto silent snap counts, creating false starts and rushed throws."
        )
    elif cz >= 0.5:
        crowd_callout = f"{stadium_clean}: Louder-Than-Average Home Crowd"
        crowd_prose = (
            "Steady home noise forces extra hand signals at the line of scrimmage and disrupts timing on key third downs."
        )
    else:
        crowd_callout = f"{stadium_clean}: Normal Stadium Volume"
        crowd_prose = (
            "Visiting quarterbacks can call audible checks cleanly at the line without heavy crowd interference."
        )

    # Healthy payroll & injuries (combined in one place)
    ap = he["away_paid"]
    hp = he["home_paid"]
    aw_inj = _clean_injury_list(pkt["injuries"]["away"])
    hm_inj = _clean_injury_list(pkt["injuries"]["home"])
    pay_callout = f"Healthy Roster Value: {html.escape(aw)} {ap['on_field_pct']:.0f}% active | {html.escape(hm)} {hp['on_field_pct']:.0f}% active"
    pay_prose = (
        f"Tracking how much of the salary cap is actually healthy spots hidden damage to linemen and defenders beyond the quarterback. "
        f"Early report: <b>{html.escape(aw)}</b> ({html.escape(aw_inj)}); <b>{html.escape(hm)}</b> ({html.escape(hm_inj)})."
    )

    # Turnover luck & late coaching IQ
    lk = pkt["luck"]
    ac = he["away_clock"]
    hc = he["home_clock"]
    aw_iw, aw_i = int(lk["away_int_worthy"]), int(lk["away_ints"])
    hm_iw, hm_i = int(lk["home_int_worthy"]), int(lk["home_ints"])
    luck_callout = (
        f"Almost-Intercepted Throws vs. Actual INTs: {html.escape(aw)} {aw_iw} vs. {aw_i} | {html.escape(hm)} {hm_iw} vs. {hm_i}"
    )
    clock_callout = (
        f"Final-2-Min Clock Score (50 = NFL avg): {html.escape(ac['coach'])} {ac['iq']}/100 ({ordinal(ac['rank'])}) "
        f"vs. {html.escape(hc['coach'])} {hc['iq']}/100 ({ordinal(hc['rank'])})"
    )
    aw_gap = aw_iw - aw_i
    hm_gap = hm_iw - hm_i
    if aw_gap > hm_gap and aw_gap >= 2:
        lucky_note = f"{html.escape(aw)} dodged {aw_gap} extra turnover passes recently"
    elif hm_gap > aw_gap and hm_gap >= 2:
        lucky_note = f"{html.escape(hm)} dodged {hm_gap} extra turnover passes recently"
    else:
        lucky_note = "Both teams sit close to their expected interception totals"
    luck_clock_prose = (
        f"{lucky_note} (dropped passes: {html.escape(aw)} {lk['away_drop_pct']}%, {html.escape(hm)} {lk['home_drop_pct']}%). "
        f"In a one-score finish, coaches' late timeout choices often decide who kicks last."
    )

    # Chaos / Surprise Risk readout
    cs = int(pkt["chaos"]["score"])
    if cs >= 65:
        vol_label = "High Swing Risk"
        vol_note = "Weather, turnover risk, or missing starters make late fourth-quarter swings much more likely."
    elif cs >= 45:
        vol_label = "Moderate Swing Risk"
        vol_note = "Even matchup where pocket pressure and late-game decisions usually settle a tight finish."
    else:
        vol_label = "Steady Script"
        vol_note = "Clean weather and healthier depth favor steadier game scripts and reliable player touches."

    def strength_bar(label: str, lv: int, rv: int) -> str:
        l_col = "#0E1320" if lv >= rv else "#949AA6"
        r_col = "#0E1320" if rv > lv else "#949AA6"
        return (
            f'<div class="sb-row">'
            f'<div class="sb-meta"><span>{html.escape(aw)} <b>{lv}</b></span><span class="sb-name">{html.escape(label)}</span><span><b>{rv}</b> {html.escape(hm)}</span></div>'
            f'<div class="sb-track"><div class="sb-half-l"><div style="width:{lv}%;background:{l_col};height:100%"></div></div>'
            f'<div class="sb-half-r"><div style="width:{rv}%;background:{r_col};height:100%"></div></div></div>'
            f"</div>"
        )

    # Four Non-Spread Angles (plain English, zero jargon)
    p1q_text = (
        f"Both teams average <b>{h1_pts:.1f} points before halftime</b> ({q_labels[hot_idx]} highest at {q_combined[hot_idx]:.1f}). "
        f"Coaches script their first ~15 plays all week, making 1Q/1H cleaner than a wild finish."
    )
    prop_text = (
        f"Focus on individual stats like yards or catches for <b>{html.escape(aw_pr['wr_name'])}</b> ({aw_pr['wr_sep']:.1f} yds clear) or "
        f"<b>{html.escape(hm_pr['wr_name'])}</b> ({hm_pr['wr_sep']:.1f} yds clear), which cash even in tight games."
    )
    if cs >= 65 or (not wx["is_dome"] and float(wx["wind_avg_mph"]) >= 14):
        alt_text = (
            f"With surprise risk at <b>{cs}/100</b>, picking an easier alternate number (like -2.5 instead of -3.5, or a lower yard line) "
            f"keeps one late bounce from spoiling a good read."
        )
    else:
        alt_text = (
            f"Trading slightly lower payout for a safer alternate spread cushion around key numbers like 3 and 7 protects against winning by just a field goal."
        )
    if hot_idx <= 1:
        cash_text = (
            f"Peak scoring arrives early in <b>{q_labels[hot_idx]}</b>. Cashing out a smaller guaranteed win once an early ticket turns green "
            f"locks profit instead of trusting late luck."
        )
    else:
        cash_text = (
            f"Late scoring spikes in <b>{q_labels[hot_idx]} ({q_combined[hot_idx]:.1f} avg)</b>. Banking an early cashout when your opening read leads "
            f"protects steady gains before late swings hit."
        )

    # Accurate QB / Pass Rush verdict
    aw_blitz, hm_blitz = int(aw_pr["qb_blitz_grade"]), int(hm_pr["qb_blitz_grade"])
    aw_press, hm_press = float(aw_pr["press_pct"]), float(hm_pr["press_pct"])
    aw_sack, hm_sack = float(aw_pr["off_sack_pct"]), float(hm_pr["off_sack_pct"])
    if aw_press >= hm_press + 4.0 and hm_sack >= aw_sack + 2.0:
        qb_summary = f"{aw} brings sharper pressure ({aw_press:.1f}%) against a {hm} line allowing {hm_sack:.1f}% sacks."
    elif hm_press >= aw_press + 4.0 and aw_sack >= hm_sack + 2.0:
        qb_summary = f"{hm} brings sharper pressure ({hm_press:.1f}%) against a {aw} line allowing {aw_sack:.1f}% sacks."
    elif aw_blitz >= hm_blitz + 15:
        qb_summary = f"{aw_pr['qb_name']} holds the clear edge against blitz pressure ({aw_blitz} vs. {hm_blitz})."
    elif hm_blitz >= aw_blitz + 15:
        qb_summary = f"{hm_pr['qb_name']} holds the clear edge against blitz pressure ({hm_blitz} vs. {aw_blitz})."
    elif abs(aw_press - hm_press) >= 4.0:
        leader = aw if aw_press > hm_press else hm
        qb_summary = f"{leader} creates more pocket pressure ({aw} {aw_press:.1f}% vs. {hm} {hm_press:.1f}%)."
    else:
        qb_summary = f"Both offensive lines face similar pocket pressure ({hm} {hm_press:.1f}% vs. {aw} {aw_press:.1f}%)."

    aw_rz_val = float(str(aw_rz["atk_val"]).rstrip("%") or 55)
    hm_rz_val = float(str(hm_rz["atk_val"]).rstrip("%") or 55)
    if aw_rz_val >= hm_rz_val + 6:
        rz_summary = f"{aw} turns inside-the-20 trips into TDs far more often ({aw_rz['atk_val']} vs. {hm_rz['atk_val']})."
    elif hm_rz_val >= aw_rz_val + 6:
        rz_summary = f"{hm} turns inside-the-20 trips into TDs far more often ({hm_rz['atk_val']} vs. {aw_rz['atk_val']})."
    else:
        rz_summary = "Both teams convert inside-the-20 drives at a similar clip, putting extra weight on kickers."

    lead_para = _editorial_lead(pkt, h1_pts, h2_pts)
    logo_svg = _gse_crown_mark_svg()
    date_parts = str(pkt["date_line"]).split("|")
    clean_date = "  &middot;  ".join(p.strip() for p in date_parts[:3]) if len(date_parts) >= 3 else str(pkt["date_line"])

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Galaxy Sports Edge | {html.escape(aw)} at {html.escape(hm)} One-Page Matchup Guide</title>
<style>
  @page {{ size: 8.5in 11in; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: #FAF8F4;
    color: #0E1320;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .sheet-page {{
    width: 816px;
    height: 1056px;
    overflow: hidden;
    background: #FAF8F4;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* Top Obsidian Brand Crown */
  .crown {{
    background: #08090C;
    color: #EDE8E0;
    padding: 12px 28px 10px;
    border-bottom: 3px solid #FF4D2E;
  }}
  .crown-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 6px;
    border-bottom: 1px solid #23262E;
  }}
  .crown-brand {{ display: flex; align-items: center; gap: 9px; }}
  .crown-name {{ font-size: 10.5px; font-weight: 800; letter-spacing: 0.15em; text-transform: uppercase; color: #EDE8E0; }}
  .crown-sub {{ font-size: 9.8px; color: #8F8A82; }}
  .crown-date {{ font-size: 9.8px; color: #C4BFB6; font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }}
  .crown-title {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Arial Narrow', sans-serif;
    font-size: 25.5px;
    font-weight: 800;
    letter-spacing: 0.015em;
    line-height: 1.06;
    text-transform: uppercase;
    color: #EDE8E0;
    margin-top: 7px;
  }}
  .crown-at {{ color: #FF4D2E; margin: 0 6px; }}
  .crown-meta {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 10.3px;
    color: #C4BFB6;
    margin-top: 4px;
    font-variant-numeric: tabular-nums;
  }}

  /* Single-Page Editorial Body */
  .sheet-body {{
    flex: 1;
    padding: 11px 28px 9px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 0;
  }}
  .lead-block {{
    padding-bottom: 8px;
    border-bottom: 1px solid #DDD7CC;
  }}
  .eyebrow {{
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #B33D22;
    margin-bottom: 3px;
  }}
  .lead-prose {{
    font-family: 'Georgia', 'Times New Roman', serif;
    font-size: 12.2px;
    line-height: 1.42;
    color: #0E1320;
  }}

  /* Top Two-Column Editorial Spread */
  .spread {{
    display: grid;
    grid-template-columns: 1.44fr 1fr;
    gap: 18px;
    padding: 8px 0;
  }}
  .col-left {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .ed-item {{
    padding: 6px 0 7px;
    border-bottom: 1px solid #DDD7CC;
  }}
  .ed-item:first-child {{ padding-top: 0; }}
  .ed-item:last-child {{ border-bottom: none; padding-bottom: 0; }}
  .ed-head {{
    font-size: 11.6px;
    font-weight: 800;
    color: #0E1320;
    margin-bottom: 2px;
  }}
  .ed-stat {{
    font-size: 10px;
    font-weight: 700;
    color: #B33D22;
    margin-bottom: 3px;
    font-variant-numeric: tabular-nums;
  }}
  .ed-stat.slate {{ color: #3A4356; margin-top: -1px; }}
  .ed-prose {{
    font-family: 'Georgia', 'Times New Roman', serif;
    font-size: 10.6px;
    line-height: 1.4;
    color: #3A4356;
  }}
  .ed-prose b {{ color: #0E1320; }}

  /* Sunken Ivory Right Reference Column */
  .col-right {{
    background: #F2EFE8;
    border-left: 1px solid #DDD7CC;
    padding: 10px 14px;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .side-sec {{
    padding-bottom: 8px;
    border-bottom: 1px solid #DDD7CC;
  }}
  .side-sec:last-child {{ border-bottom: none; padding-bottom: 0; }}
  .side-ttl {{
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #5B6678;
    margin-bottom: 3px;
  }}
  .scale-key {{
    font-size: 9.2px;
    line-height: 1.35;
    color: #3A4356;
    margin-bottom: 6px;
  }}
  .sb-row {{ margin-bottom: 6px; }}
  .sb-row:last-child {{ margin-bottom: 0; }}
  .sb-meta {{
    display: flex;
    justify-content: space-between;
    font-size: 10px;
    color: #3A4356;
    margin-bottom: 2px;
    font-variant-numeric: tabular-nums;
  }}
  .sb-name {{ font-weight: 700; color: #0E1320; font-size: 9.8px; }}
  .sb-track {{ display: grid; grid-template-columns: 1fr 1fr; gap: 3px; height: 4.5px; }}
  .sb-half-l {{ background: #E2DDD3; display: flex; justify-content: flex-end; border-radius: 2px; overflow: hidden; }}
  .sb-half-r {{ background: #E2DDD3; border-radius: 2px; overflow: hidden; }}

  .q-strip {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; align-items: end; height: 58px; margin-top: 4px; }}
  .q-item {{ display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; }}
  .q-num {{ font-size: 9.8px; font-weight: 700; color: #0E1320; margin-bottom: 2px; font-variant-numeric: tabular-nums; }}
  .q-well {{ width: 100%; height: 32px; background: #E5E0D6; border-radius: 3px; display: flex; align-items: flex-end; overflow: hidden; }}
  .q-bar-fill {{ width: 100%; background: #949AA6; }}
  .q-bar-fill.hot {{ background: #B33D22; }}
  .q-tag {{ font-size: 9px; font-weight: 700; color: #5B6678; margin-top: 2px; }}
  .q-caption {{ font-size: 9.6px; color: #3A4356; margin-top: 5px; line-height: 1.32; font-variant-numeric: tabular-nums; }}

  .vol-num-row {{ display: flex; align-items: baseline; gap: 7px; margin-bottom: 2px; }}
  .vol-big {{ font-size: 22px; font-weight: 800; color: #0E1320; line-height: 1; font-variant-numeric: tabular-nums; }}
  .vol-out {{ font-size: 10px; font-weight: 700; color: #5B6678; }}
  .vol-pill {{ font-size: 9.4px; font-weight: 800; color: #B33D22; text-transform: uppercase; letter-spacing: 0.05em; }}
  .side-prose {{ font-family: 'Georgia', 'Times New Roman', serif; font-size: 9.8px; line-height: 1.36; color: #3A4356; }}

  /* Middle Horizontal Field Matchups (3 Columns) */
  .field-sec {{
    border-top: 1px solid #DDD7CC;
    padding-top: 8px;
  }}
  .sec-bar {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
    margin-bottom: 6px;
  }}
  .sec-title {{
    font-family: 'Bahnschrift SemiCondensed', 'Bahnschrift', 'Arial Narrow', sans-serif;
    font-size: 14.5px;
    font-weight: 800;
    color: #0E1320;
    letter-spacing: 0.01em;
    white-space: nowrap;
  }}
  .sec-key {{
    font-size: 9.2px;
    color: #5B6678;
    text-align: right;
  }}
  .field-grid {{
    display: grid;
    grid-template-columns: 1.24fr 1.02fr 0.84fr;
    gap: 10px;
  }}
  .f-panel {{
    background: #F2EFE8;
    padding: 8px 10px;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .f-head {{ font-size: 10.6px; font-weight: 800; color: #0E1320; margin-bottom: 2px; }}
  .f-sub {{ font-size: 9px; color: #5B6678; line-height: 1.32; margin-bottom: 5px; }}
  .qb-team {{
    padding: 4px 0;
    border-top: 1px solid #DDD7CC;
    font-size: 9.4px;
    line-height: 1.36;
    color: #3A4356;
    font-variant-numeric: tabular-nums;
  }}
  .qb-team b {{ color: #0E1320; }}
  .qb-top {{ display: flex; justify-content: space-between; font-weight: 800; color: #0E1320; margin-bottom: 1px; }}
  .qb-top span.gr {{ color: #B33D22; }}

  .run-lane {{ margin-top: 4px; }}
  .run-lane-top {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 3px; gap: 4px; font-variant-numeric: tabular-nums; }}
  .rl-team {{ font-size: 9px; font-weight: 800; color: #0E1320; text-transform: uppercase; }}
  .rl-best {{ font-size: 8.8px; font-weight: 700; color: #0B6B46; }}
  .zone-strip {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 3px; }}
  .zone-cell {{
    text-align: center;
    padding: 3px 1px;
    font-size: 8.2px;
    font-weight: 700;
    color: #5B6678;
    background: #FAF8F4;
    border: 1px solid #DDD7CC;
    border-radius: 2px;
  }}
  .zone-cell.hot {{
    background: #E4F2EC;
    border-color: #0B6B46;
    color: #0B6B46;
    font-weight: 800;
  }}

  .rz-block {{ border-top: 1px solid #DDD7CC; padding: 5px 0; font-variant-numeric: tabular-nums; }}
  .rz-team {{ font-size: 9.4px; font-weight: 800; color: #0E1320; margin-bottom: 2px; }}
  .rz-row {{ display: flex; justify-content: space-between; font-size: 9.3px; color: #3A4356; line-height: 1.38; }}
  .rz-row b {{ color: #0E1320; }}

  /* Bottom 4-Column Non-Spread Angles */
  .angles-sec {{
    border-top: 1px solid #DDD7CC;
    padding-top: 7px;
  }}
  .angles-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    border-top: 1px solid #DDD7CC;
  }}
  .ang-col {{
    padding: 6px 10px 2px 0;
  }}
  .ang-col + .ang-col {{
    padding: 6px 8px 2px 10px;
    border-left: 1px solid #DDD7CC;
  }}
  .ang-col:last-child {{ padding-right: 0; }}
  .ang-h {{ font-size: 10.6px; font-weight: 800; color: #0E1320; margin-bottom: 2px; }}
  .ang-p {{ font-family: 'Georgia', 'Times New Roman', serif; font-size: 9.8px; line-height: 1.38; color: #3A4356; }}
  .ang-p b {{ color: #0E1320; }}

  /* Bottom Obsidian Member CTA Band */
  .cta-obsidian {{
    background: #08090C;
    border-top: 3px solid #FF4D2E;
    padding: 10px 28px 9px;
    color: #EDE8E0;
  }}
  .cta-row {{ display: flex; justify-content: space-between; align-items: center; gap: 14px; }}
  .cta-title {{ font-size: 11.4px; font-weight: 700; color: #EDE8E0; }}
  .cta-sub {{ font-size: 9.2px; color: #8F8A82; margin-top: 2px; }}
  .cta-btn {{
    background: #FF4D2E;
    color: #08090C;
    font-size: 9.8px;
    font-weight: 800;
    letter-spacing: 0.05em;
    padding: 7px 12px;
    border-radius: 4px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .cta-foot {{
    margin-top: 6px;
    padding-top: 5px;
    border-top: 1px solid #23262E;
    display: flex;
    justify-content: space-between;
    font-size: 8.8px;
    color: #8F8A82;
  }}
</style>
</head>
<body>

<section class="sheet-page">
  <div class="crown">
    <div class="crown-top">
      <div class="crown-brand">
        {logo_svg}
        <div>
          <div class="crown-name">Galaxy Sports Edge</div>
          <div class="crown-sub">NFL Week {pkt['week']} Matchup Guide</div>
        </div>
      </div>
      <div class="crown-date">
        <div>{clean_date}</div>
        <div>{html.escape(pkt['h2h'])}</div>
      </div>
    </div>
    <div class="crown-title">
      <span>{html.escape(aw_name)}</span>
      <span class="crown-at">AT</span>
      <span>{html.escape(hm_name)}</span>
    </div>
    <div class="crown-meta">
      <span>{html.escape(aw)} ({html.escape(_normalize_record(pkt['away_record']))}) at {html.escape(hm)} ({html.escape(_normalize_record(pkt['home_record']))})  &middot;  {stadium_clean}</span>
      <span>{wx_subtitle}</span>
    </div>
  </div>

  <div class="sheet-body">
    <div class="lead-block">
      <div class="eyebrow">The Read</div>
      <div class="lead-prose">{html.escape(lead_para)}</div>
    </div>

    <div class="spread">
      <div class="col-left">
        <div class="ed-item">
          <div class="ed-head">Weather &amp; Kicking Air</div>
          <div class="ed-stat">{wx_callout}</div>
          <div class="ed-prose">{wx_prose}</div>
        </div>

        <div class="ed-item">
          <div class="ed-head">Stadium Crowd Noise &amp; Snap Timing</div>
          <div class="ed-stat">{crowd_callout}</div>
          <div class="ed-prose">{crowd_prose}</div>
        </div>

        <div class="ed-item">
          <div class="ed-head">Healthy Payroll on the Field &amp; Injuries</div>
          <div class="ed-stat">{pay_callout}</div>
          <div class="ed-prose">{pay_prose}</div>
        </div>

        <div class="ed-item">
          <div class="ed-head">Turnover Luck &amp; Late-Game Coaching</div>
          <div class="ed-stat">{luck_callout}</div>
          <div class="ed-stat slate">{clock_callout}</div>
          <div class="ed-prose">{luck_clock_prose}</div>
        </div>
      </div>

      <div class="col-right">
        <div class="side-sec">
          <div class="side-ttl">Team Ratings (0 to 100 Scale)</div>
          <div class="scale-key"><b>50 = NFL average</b>, 75+ = playoff level, 85+ = elite top-5 (scoring, yards per play &amp; 3rd downs; Special Teams = kicking &amp; returns).</div>
          {strength_bar("Offense", pkt["away_off_grade"], pkt["home_off_grade"])}
          {strength_bar("Defense", pkt["away_def_grade"], pkt["home_def_grade"])}
          {strength_bar("Special Teams", st["away_grade"], st["home_grade"])}
        </div>

        <div class="side-sec">
          <div class="side-ttl">Average Combined Points by Quarter</div>
          <div class="q-strip">{"".join(q_bars)}</div>
          <div class="q-caption"><b>First half avg: {h1_pts:.1f} pts</b> &middot; Second half avg: {h2_pts:.1f} pts ({q_labels[hot_idx]} highest)</div>
        </div>

        <div class="side-sec">
          <div class="side-ttl">Late-Game Surprise Risk</div>
          <div class="vol-num-row">
            <span class="vol-big">{cs}</span>
            <span class="vol-out">/ 100</span>
            <span class="vol-pill">{html.escape(vol_label)}</span>
          </div>
          <div class="scale-key" style="margin-bottom:3px">0 = predictable game &middot; 100 = wild swing risk from weather, turnovers, or injuries.</div>
          <div class="side-prose">{html.escape(vol_note)}</div>
        </div>
      </div>
    </div>

    <div class="field-sec">
      <div class="sec-bar">
        <div class="sec-title">Where This Game Is Won on the Field</div>
        <div class="sec-key"><b>Blitz score:</b> 50 = avg QB vs extra rush &middot; <b>Defender cushion:</b> avg yards from nearest defender on catches (~2.8 is NFL avg).</div>
      </div>
      <div class="field-grid">
        <div class="f-panel">
          <div>
            <div class="f-head">QB Protection &amp; Open Targets</div>
            <div class="f-sub">{html.escape(qb_summary)}</div>
          </div>
          <div>
            <div class="qb-team">
              <div class="qb-top"><span>{html.escape(aw_pr['qb_name'])} ({html.escape(aw)})</span><span class="gr">{aw_pr['qb_blitz_grade']}/100 vs. Blitz</span></div>
              <div><b>Sacks Allowed:</b> {aw_pr['off_sack_pct']}% ({ordinal(aw_pr['off_sack_rank'])}) &middot; <b>{html.escape(hm)} Rush Hurries:</b> {hm_pr['press_pct']}% ({ordinal(hm_pr['press_rank'])})</div>
              <div><b>Top Target:</b> {html.escape(aw_pr['wr_name'])} ({aw_pr['wr_sep']:.1f} yds clear of nearest defender)</div>
            </div>
            <div class="qb-team">
              <div class="qb-top"><span>{html.escape(hm_pr['qb_name'])} ({html.escape(hm)})</span><span class="gr">{hm_pr['qb_blitz_grade']}/100 vs. Blitz</span></div>
              <div><b>Sacks Allowed:</b> {hm_pr['off_sack_pct']}% ({ordinal(hm_pr['off_sack_rank'])}) &middot; <b>{html.escape(aw)} Rush Hurries:</b> {aw_pr['press_pct']}% ({ordinal(aw_pr['press_rank'])})</div>
              <div><b>Top Target:</b> {html.escape(hm_pr['wr_name'])} ({hm_pr['wr_sep']:.1f} yds clear of nearest defender)</div>
            </div>
          </div>
        </div>

        <div class="f-panel">
          <div>
            <div class="f-head">Weakest Run-Defense Gap</div>
            <div class="f-sub">Green marks the exact rushing lane where each offense gains the most against a weak run defense (O rank vs. D rank).</div>
          </div>
          <div>
            {_zone_spotlight_html(aw, aw_tr, hm)}
            {_zone_spotlight_html(hm, hm_tr, aw)}
          </div>
        </div>

        <div class="f-panel">
          <div>
            <div class="f-head">Inside the 20 &amp; 3rd Downs</div>
            <div class="f-sub">{html.escape(rz_summary)}</div>
          </div>
          <div>
            <div class="rz-block">
              <div class="rz-team">{html.escape(aw)} Drive Finishing</div>
              <div class="rz-row"><span>Inside-20 TD Rate</span><b>{html.escape(str(aw_rz['atk_val']))} ({ordinal(int(aw_rz['atk_rank']))})</b></div>
              <div class="rz-row"><span>3rd-Down Conversions</span><b>{html.escape(str(aw_3d['atk_val']))} ({ordinal(int(aw_3d['atk_rank']))})</b></div>
            </div>
            <div class="rz-block">
              <div class="rz-team">{html.escape(hm)} Drive Finishing</div>
              <div class="rz-row"><span>Inside-20 TD Rate</span><b>{html.escape(str(hm_rz['atk_val']))} ({ordinal(int(hm_rz['atk_rank']))})</b></div>
              <div class="rz-row"><span>3rd-Down Conversions</span><b>{html.escape(str(hm_3d['atk_val']))} ({ordinal(int(hm_3d['atk_rank']))})</b></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="angles-sec">
      <div class="sec-bar" style="margin-bottom:5px">
        <div class="sec-title">Beyond the Point Spread: Four Smarter Angles</div>
        <div class="sec-key">Clearer ways to play quarters, player stats, safer alternate numbers, and early cashouts.</div>
      </div>
      <div class="angles-grid">
        <div class="ang-col">
          <div class="ang-h">1st Quarter &amp; 1st Half</div>
          <div class="ang-p">{p1q_text}</div>
        </div>
        <div class="ang-col">
          <div class="ang-h">Player Stats (Props)</div>
          <div class="ang-p">{prop_text}</div>
        </div>
        <div class="ang-col">
          <div class="ang-h">Safer Alternate Numbers</div>
          <div class="ang-p">{alt_text}</div>
        </div>
        <div class="ang-col">
          <div class="ang-h">Taking Early Cashouts</div>
          <div class="ang-p">{cash_text}</div>
        </div>
      </div>
    </div>
  </div>

  <div class="cta-obsidian">
    <div class="cta-row">
      <div>
        <div class="cta-title">Member Access for {html.escape(aw)} at {html.escape(hm)}: Official Picks, 1Q/1H Positions &amp; Player Props</div>
        <div class="cta-sub">Public matchup preview only. Official verified sides, totals, player props, and correlated parlays remain member-gated.</div>
      </div>
      <div class="cta-btn">galaxysportsedge.com/packages</div>
    </div>
    <div class="cta-foot">
      <span>Galaxy Sports Edge &middot; 2026 NFL Play-by-Play, Player Tracking &amp; Live Stadium Weather (Through Week {pkt['max_week']})</span>
      <span>Page 1 of 1</span>
    </div>
  </div>
</section>

</body>
</html>"""
    return _assert_clean_text(doc, pkt["game_id"])


def render_pdf_and_pngs(
    html_path: Path,
    pdf_path: Path,
    page1_png: Path | None = None,
) -> dict[str, int]:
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

            metrics = page.evaluate(
                "() => { const el = document.querySelector('.sheet-page'); "
                "const body = document.querySelector('.sheet-body'); "
                "return { scrollH: Math.ceil(el.scrollHeight), clientH: Math.ceil(el.clientHeight), "
                "bodyScrollH: body ? Math.ceil(body.scrollHeight) : 0, bodyClientH: body ? Math.ceil(body.clientHeight) : 0 }; }"
            )
            if metrics["scrollH"] > metrics["clientH"] + 1 or metrics["bodyScrollH"] > metrics["bodyClientH"] + 1:
                raise RuntimeError(f"Single-page overflow detected in {html_path.name}: {metrics}")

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
            return metrics
        finally:
            browser.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSE Luxury Editorial 1-Page Matchup Briefing PDF Generator")
    ap.add_argument("--week", type=int, default=13)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--png-games", default="")
    ap.add_argument("--pdf-games", default="ALL")
    ap.add_argument("--out-dir", default="reports/redline-briefings/specimen")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = WT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    ctx = build_all_team_metrics()
    week_games = [g for g in ctx["sched_2026"] if int(g.get("week") or 0) == args.week]
    week_games.sort(key=lambda g: (str(g.get("gameday")), str(g.get("gametime") or ""), str(g.get("game_id"))))

    selected_ids = set(args.game)
    target_games = [g for g in week_games if g["game_id"] in selected_ids] if selected_ids else week_games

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
        layout_metrics: dict[str, int] | None = None
        if gid in pdf_set or gid in png_set:
            pdf_path = out_dir / f"{gid}_redline_briefing.pdf"
            p1 = (out_dir / f"{gid}_redline_page1.png") if gid in png_set else None
            layout_metrics = render_pdf_and_pngs(html_path, pdf_path, page1_png=p1)
            pdf_out = pdf_path.name
            if p1 is not None:
                png1_out = p1.name

        summary.append(
            {
                "game_id": gid,
                "matchup": f"{pkt['away']} @ {pkt['home']}",
                "chaos": pkt["chaos"],
                "pdf": pdf_out,
                "pngs": [x for x in (png1_out,) if x],
                "layout": layout_metrics,
            }
        )

    print(json.dumps({"week": args.week, "generated": len(summary), "games": summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
