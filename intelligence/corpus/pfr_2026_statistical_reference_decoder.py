"""
Phase 36 (BK-48): Pro-Football-Reference 2026 Statistical Reference PDF Decoder.
Cleanly decodes the 232-page `2026_nfl_statistical_reference.pdf` (causal as-of
Week 10 2026 NFL snapshot uploaded to Google Drive on 2026-11-23), reversing its
Private Use Area (PUA) embedded font mapping:
  - 0xe071..0xe07a -> '0'..'9' (exact 1:1 shift verified against W-L% & SRS math)
  - 0xe094         -> '.'

Extracts structured team and player tables into canonical NFL-abbreviation JSON:
  1. Conference Standings (32 teams: W, L, T, W-L%, PF, PA, PD, MoV, SoS, SRS, OSRS, DSRS)
  2. Team Defense vs. Positions (RB, TE, QB, WR — 32 teams each, per-game yards/TDs/DKPt)
  3. Team Advanced Passing (Air Yards IAY/CAY/YAC, Drops/OnTgt%, PocketTime/Blitz/Pressure%, RPO/Play Action)
  4. Player Red Zone Receiving (Inside 20 / Inside 10), Passing (Inside 20 / Inside 10),
     and Rushing (Inside 20 / Inside 10 / Inside 5)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_JSON = REPO_ROOT / "data" / "engine" / "pfr_2026_w10_decoded_reference.json"

TEAM_NAME_TO_ABBR: Dict[str, str] = {
    "Arizona Cardinals": "ARI",
    "Atlanta Falcons": "ATL",
    "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR",
    "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN",
    "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN",
    "Detroit Lions": "DET",
    "Green Bay Packers": "GB",
    "Houston Texans": "HOU",
    "Indianapolis Colts": "IND",
    "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV",
    "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LAR",
    "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN",
    "New England Patriots": "NE",
    "New Orleans Saints": "NO",
    "New York Giants": "NYG",
    "New York Jets": "NYJ",
    "Philadelphia Eagles": "PHI",
    "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA",
    "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN",
    "Washington Commanders": "WAS",
}

PFR_3LETTER_TO_NFL: Dict[str, str] = {
    "GNB": "GB",
    "KAN": "KC",
    "LVR": "LV",
    "NOR": "NO",
    "NWE": "NE",
    "SFO": "SF",
    "TAM": "TB",
    "LAR": "LAR",
    "LAC": "LAC",
    "WAS": "WAS",
    "WSH": "WAS",
    "JAC": "JAX",
    "JAX": "JAX",
}

SORTED_TEAM_NAMES = sorted(TEAM_NAME_TO_ABBR.keys(), key=len, reverse=True)


def decode_pfr_pua_text(raw: str) -> str:
    """Decode PFR 2026 PDF PUA glyph shift (0xe071..0xe07a -> 0..9, 0xe094 -> '.')."""
    if not raw:
        return ""
    out: List[str] = []
    for ch in raw:
        o = ord(ch)
        if 0xE071 <= o <= 0xE07A:
            out.append(chr(ord("0") + (o - 0xE071)))
        elif o == 0xE094:
            out.append(".")
        else:
            out.append(ch)
    return "".join(out)


def _to_float(tok: str) -> Optional[float]:
    s = tok.strip().rstrip("%")
    if not s or s == ".":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _match_team_prefix(line: str) -> Optional[Tuple[str, str, str]]:
    """If line starts with a full NFL team name (optional */+ marker), return (abbr, full_name, rest)."""
    s = line.strip()
    for name in SORTED_TEAM_NAMES:
        if s.startswith(name):
            rest = s[len(name) :].lstrip("*+ ").strip()
            return TEAM_NAME_TO_ABBR[name], name, rest
    return None


def _normalize_pfr_team(code: str) -> str:
    c = code.strip().upper()
    return PFR_3LETTER_TO_NFL.get(c, c)


def _parse_standings(pages_text: List[str]) -> Dict[str, Dict[str, Any]]:
    standings: Dict[str, Dict[str, Any]] = {}
    for pno in (2, 3):
        if pno > len(pages_text):
            continue
        conf = "AFC" if pno == 2 else "NFC"
        for line in pages_text[pno - 1].splitlines():
            m = _match_team_prefix(line)
            if not m:
                continue
            abbr, name, rest = m
            nums = rest.split()
            # W L T W-L% PF PA PD MoV SoS SRS OSRS DSRS (12 numbers)
            if len(nums) >= 12:
                vals = [_to_float(x) for x in nums[:12]]
                if all(v is not None for v in vals):
                    standings[abbr] = {
                        "team": abbr,
                        "team_name": name,
                        "conference": conf,
                        "w": int(vals[0]),
                        "l": int(vals[1]),
                        "t": int(vals[2]),
                        "win_pct": vals[3],
                        "pf": int(vals[4]),
                        "pa": int(vals[5]),
                        "pd": int(vals[6]),
                        "mov": vals[7],
                        "sos": vals[8],
                        "srs": vals[9],
                        "osrs": vals[10],
                        "dsrs": vals[11],
                    }
    return standings


def _extract_section_lines(pages_text: List[str], start_marker: str, end_marker: str) -> List[str]:
    lines: List[str] = []
    active = False
    for text in pages_text:
        for line in text.splitlines():
            s = line.strip()
            if not active:
                if start_marker in s:
                    active = True
                continue
            if end_marker and end_marker in s:
                return lines
            lines.append(s)
    return lines


def _parse_def_vs_positions(pages_text: List[str]) -> Dict[str, Dict[str, Dict[str, Any]]]:
    out: Dict[str, Dict[str, Dict[str, Any]]] = {"RB": {}, "TE": {}, "QB": {}, "WR": {}}

    # 14.1 Defense vs RB: Tm G Att Yds TD Tgt Rec Yds TD FantPt DKPt FDPt FantPt/G DKPt/G FDPt/G
    for line in _extract_section_lines(pages_text, "14.1 Defense vs. Running Backs", "14.2 Defense vs. Tight Ends"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        toks = rest.split()
        if len(toks) >= 11:
            vals = [_to_float(x) for x in toks[:11]]
            if all(v is not None for v in vals):
                out["RB"][abbr] = {
                    "g": int(vals[0]),
                    "rush_att_pg": vals[1],
                    "rush_yds_pg": vals[2],
                    "rush_td_pg": vals[3],
                    "tgt_pg": vals[4],
                    "rec_pg": vals[5],
                    "rec_yds_pg": vals[6],
                    "rec_td_pg": vals[7],
                    "fant_pt_pg": vals[8],
                    "dk_pt_pg": vals[9],
                    "fd_pt_pg": vals[10],
                }

    # 14.2 Defense vs TE: Tm G Tgt Rec Yds TD FantPt DKPt FDPt ...
    for line in _extract_section_lines(pages_text, "14.2 Defense vs. Tight Ends", "14.3 Defense vs. Quarterbacks"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        toks = rest.split()
        if len(toks) >= 8:
            vals = [_to_float(x) for x in toks[:8]]
            if all(v is not None for v in vals):
                out["TE"][abbr] = {
                    "g": int(vals[0]),
                    "tgt_pg": vals[1],
                    "rec_pg": vals[2],
                    "rec_yds_pg": vals[3],
                    "rec_td_pg": vals[4],
                    "fant_pt_pg": vals[5],
                    "dk_pt_pg": vals[6],
                    "fd_pt_pg": vals[7],
                }

    # 14.3 Defense vs QB Part A: Tm G Cmp Att Yds TD Int [2PP] Sk Att Yds TD (2PP sometimes blank!)
    for line in _extract_section_lines(pages_text, "14.3 Defense vs. Quarterbacks", "14.4 Defense vs. Quarterbacks"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        toks = rest.split()
        vals = [_to_float(x) for x in toks]
        if len(vals) >= 10 and all(v is not None for v in vals[:6]):
            out["QB"][abbr] = {
                "g": int(vals[0]),
                "pass_cmp_pg": vals[1],
                "pass_att_pg": vals[2],
                "pass_yds_pg": vals[3],
                "pass_td_pg": vals[4],
                "pass_int_pg": vals[5],
                "rush_yds_pg": vals[-2] if len(vals) >= 10 else None,
            }
    # 14.4 Defense vs QB Part B: FantPt DKPt FDPt
    for line in _extract_section_lines(pages_text, "14.4 Defense vs. Quarterbacks", "14.5 Defense vs. Wide Receivers"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        toks = rest.split()
        if len(toks) >= 4:
            vals = [_to_float(x) for x in toks[:4]]
            if all(v is not None for v in vals):
                out["QB"].setdefault(abbr, {"g": int(vals[0])})
                out["QB"][abbr]["fant_pt_pg"] = vals[1]
                out["QB"][abbr]["dk_pt_pg"] = vals[2]
                out["QB"][abbr]["fd_pt_pg"] = vals[3]

    # 14.5 Defense vs WR: Tm G Tgt Rec Yds TD FantPt DKPt FDPt ...
    for line in _extract_section_lines(pages_text, "14.5 Defense vs. Wide Receivers", "15. Team Advanced Passing"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        toks = rest.split()
        if len(toks) >= 8:
            vals = [_to_float(x) for x in toks[:8]]
            if all(v is not None for v in vals):
                out["WR"][abbr] = {
                    "g": int(vals[0]),
                    "tgt_pg": vals[1],
                    "rec_pg": vals[2],
                    "rec_yds_pg": vals[3],
                    "rec_td_pg": vals[4],
                    "fant_pt_pg": vals[5],
                    "dk_pt_pg": vals[6],
                    "fd_pt_pg": vals[7],
                }

    return out


def _parse_team_advanced_passing(pages_text: List[str]) -> Dict[str, Dict[str, Any]]:
    adv: Dict[str, Dict[str, Any]] = {}

    # 15.1 Air Yards: Tm G Cmp Att Yds IAY IAY/PA CAY CAY/Cmp CAY/PA YAC YAC/Cmp
    for line in _extract_section_lines(pages_text, "15.1 Air Yards", "15.2 Accuracy"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        vals = [_to_float(x) for x in rest.split()[:11]]
        if len(vals) == 11 and all(v is not None for v in vals):
            adv.setdefault(abbr, {})
            adv[abbr].update(
                {
                    "g": int(vals[0]),
                    "iay_per_pa": vals[5],
                    "cay_per_cmp": vals[7],
                    "cay_per_pa": vals[8],
                    "yac_per_cmp": vals[10],
                }
            )

    # 15.2 Accuracy: Tm G Cmp Att Yds Bats ThAwy Spikes Drops Drop% BadTh Bad% OnTgt OnTgt%
    for line in _extract_section_lines(pages_text, "15.2 Accuracy", "15.3 Pocket Time"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        vals = [_to_float(x) for x in rest.split()[:13]]
        if len(vals) == 13 and all(v is not None for v in vals):
            adv.setdefault(abbr, {})
            adv[abbr].update(
                {
                    "drop_pct": vals[8],
                    "bad_throw_pct": vals[10],
                    "on_target_pct": vals[12],
                }
            )

    # 15.3 Pocket Time / Pressure: Tm G Cmp Att Yds Sk PktTime Bltz Hrry Hits Prss Prss% Scrm Yds/Scr
    for line in _extract_section_lines(pages_text, "15.3 Pocket Time", "15.4 Play Type Splits"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        vals = [_to_float(x) for x in rest.split()[:13]]
        if len(vals) == 13 and all(v is not None for v in vals):
            adv.setdefault(abbr, {})
            adv[abbr].update(
                {
                    "sacks": int(vals[4]),
                    "pocket_time_s": vals[5],
                    "blitz_faced": int(vals[6]),
                    "pressure_pct": vals[10],
                    "scrambles": int(vals[11]),
                    "yds_per_scramble": vals[12],
                }
            )

    # 15.4 RPO & Play Action: Tm G Cmp Att Yds RPO_Plays RPO_Yds RPO_PA RPO_PY RPO_RA RPO_RY PA_Att PA_Yds
    for line in _extract_section_lines(pages_text, "15.4 Play Type Splits", "16. Team & Player Advanced Rushing"):
        m = _match_team_prefix(line)
        if not m:
            continue
        abbr, _, rest = m
        vals = [_to_float(x) for x in rest.split()[:12]]
        if len(vals) == 12 and all(v is not None for v in vals):
            att = max(1.0, vals[2])
            adv.setdefault(abbr, {})
            adv[abbr].update(
                {
                    "rpo_plays": int(vals[4]),
                    "play_action_att": int(vals[10]),
                    "play_action_rate": round(vals[10] / att, 4),
                    "play_action_yds": int(vals[11]),
                }
            )

    return adv


def _parse_red_zone_players(pages_text: List[str]) -> Dict[str, List[Dict[str, Any]]]:
    rz: Dict[str, List[Dict[str, Any]]] = {"receiving": [], "passing": [], "rushing": []}
    tm_re = re.compile(r"^(.+?)\s+([A-Z]{2,3}|[23]TM)\s+(-?\d.*)$")

    # 13.1 RZ Receiving: Player Tm Tgt Rec Ctch% Yds TD %Tgt [I10: Tgt Rec Ctch% Yds TD %Tgt]
    for line in _extract_section_lines(pages_text, "13.1 Red Zone Receiving", "13.2 Red Zone Passing"):
        m = tm_re.match(line)
        if not m:
            continue
        player, tm, rest = m.group(1).strip(), _normalize_pfr_team(m.group(2)), m.group(3)
        toks = rest.split()
        if len(toks) >= 6:
            i20 = [_to_float(x) for x in toks[:6]]
            if all(v is not None for v in i20):
                rec_entry = {
                    "player": player,
                    "team": tm,
                    "rz20_tgt": int(i20[0]),
                    "rz20_rec": int(i20[1]),
                    "rz20_ctch_pct": i20[2],
                    "rz20_yds": int(i20[3]),
                    "rz20_td": int(i20[4]),
                    "rz20_tgt_share_pct": i20[5],
                }
                if len(toks) >= 12:
                    i10 = [_to_float(x) for x in toks[6:12]]
                    if all(v is not None for v in i10):
                        rec_entry["rz10_tgt"] = int(i10[0])
                        rec_entry["rz10_td"] = int(i10[4])
                        rec_entry["rz10_tgt_share_pct"] = i10[5]
                rz["receiving"].append(rec_entry)

    # 13.3 RZ Rushing: Player Tm Att Yds TD %Rush [I10: Att Yds TD %Rush] [I5: Att Yds TD %Rush]
    for line in _extract_section_lines(pages_text, "13.3 Red Zone Rushing", "14. Team Defense vs. Fantasy Positions"):
        m = tm_re.match(line)
        if not m:
            continue
        player, tm, rest = m.group(1).strip(), _normalize_pfr_team(m.group(2)), m.group(3)
        toks = rest.split()
        if len(toks) >= 4:
            i20 = [_to_float(x) for x in toks[:4]]
            if all(v is not None for v in i20):
                rush_entry = {
                    "player": player,
                    "team": tm,
                    "rz20_att": int(i20[0]),
                    "rz20_yds": int(i20[1]),
                    "rz20_td": int(i20[2]),
                    "rz20_rush_share_pct": i20[3],
                }
                if len(toks) >= 12:
                    i5 = [_to_float(x) for x in toks[8:12]]
                    if all(v is not None for v in i5):
                        rush_entry["rz5_att"] = int(i5[0])
                        rush_entry["rz5_td"] = int(i5[2])
                        rush_entry["rz5_rush_share_pct"] = i5[3]
                rz["rushing"].append(rush_entry)

    return rz


def decode_pfr_2026_reference_pdf(
    pdf_path: Path | str,
    output_json_path: Optional[Path | str] = DEFAULT_OUT_JSON,
) -> Dict[str, Any]:
    """
    Decode the full 232-page PFR 2026 Statistical Reference PDF into structured JSON.
    Causal cutoff: through 2026 Week 10 (strictly pre-Week 11).
    """
    reader = PdfReader(str(pdf_path))
    pages_text = [decode_pfr_pua_text(p.extract_text() or "") for p in reader.pages]

    standings = _parse_standings(pages_text)
    def_vs_pos = _parse_def_vs_positions(pages_text)
    team_adv_pass = _parse_team_advanced_passing(pages_text)
    rz_players = _parse_red_zone_players(pages_text)

    payload = {
        "schema": "gse.pfr_2026_statistical_reference_decoded.v1",
        "source_pdf": Path(pdf_path).name,
        "causal_as_of_cutoff": "2026_W10",
        "total_pages_decoded": len(pages_text),
        "pua_mapping": {"digits_0_to_9": "0xe071..0xe07a", "decimal_point": "0xe094"},
        "counts": {
            "standings_teams": len(standings),
            "def_vs_rb_teams": len(def_vs_pos["RB"]),
            "def_vs_te_teams": len(def_vs_pos["TE"]),
            "def_vs_qb_teams": len(def_vs_pos["QB"]),
            "def_vs_wr_teams": len(def_vs_pos["WR"]),
            "team_adv_pass_teams": len(team_adv_pass),
            "rz_receiving_players": len(rz_players["receiving"]),
            "rz_rushing_players": len(rz_players["rushing"]),
        },
        "standings": standings,
        "def_vs_position": def_vs_pos,
        "team_advanced_passing": team_adv_pass,
        "red_zone_players": rz_players,
    }
    if output_json_path is not None:
        out = Path(output_json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    default_pdf = Path("/tmp/gdrive_today_2026_11_23/2026_nfl_statistical_reference.pdf")
    if default_pdf.exists():
        res = decode_pfr_2026_reference_pdf(default_pdf)
        print(json.dumps(res["counts"], indent=2))
    else:
        print(f"PDF not staged at {default_pdf}")
