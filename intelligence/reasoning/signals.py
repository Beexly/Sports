"""Typed signal records for the omnivorous ingestion layer.

Every signal the reasoning engine consumes is one of these records: a domain,
a metric, a direction (which side of which hypothesis it supports), a magnitude
expressed as a likelihood ratio (with provenance), and a verification status.

The likelihood ratio is the honest bridge between ingestion and L4 (Bayesian
update): a signal that doubles the rate of the hypothesis among teams like this
one has LR ~= 2. A signal with no measured effect has LR = 1.0 and is recorded
as such - never a made-up weight, never a silent zero.

Provenance is mandatory: each record names the corpus artifact it came from, so
an auditor can walk signal -> file -> row. This module never fetches anything;
loaders read what the ingestion layer already landed in the dated buckets.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Literal

try:
    from intelligence.calibration.walkforward_signal_weights_v2 import learned_lr_for_signal
except Exception:  # fallback if standalone
    def learned_lr_for_signal(metric: str, magnitude: float = 1.0) -> tuple[float, str]:
        return 1.0, "walkforward_cv_v2:unavailable_neutral"

DOMAINS = (
    "on_field",          # EPA, trench, coverage, pace
    "biophysical",       # injuries, rest, travel
    "environmental",     # air density, wind, surface, roof
    "cognitive",         # pressers, depth moves, tendencies
    "market",            # line movement, prices, cross-book
    "social",            # sentiment
    "historical",        # copulas, splits
    "nutrition",         # recovery, load
    "dfs",               # ownership, leverage
    "off_field",         # legal, personal, contracts
)

Direction = Literal["supports", "contradicts", "neutral"]


@dataclass
class Signal:
    """One ingested signal, typed for the reasoning engine."""

    domain: str                      # one of DOMAINS
    metric: str                      # e.g. "air_density_kg_m3", "dt1_out"
    subject: str                     # what it describes: team / game / market
    direction: Direction             # effect on the referenced hypothesis
    hypothesis: str                  # the play/thesis it bears on
    likelihood_ratio: float          # >= 0; 1.0 = no measured effect
    verification: str                # MEASURED | COMPUTED | REPORTED | ASSUMED
    value: Any = None                # the raw observed value
    source: str = ""                 # file path or URL the value came from
    note: str = ""
    observed_at: str = ""            # ISO timestamp of the observation

    def __post_init__(self) -> None:
        if self.domain not in DOMAINS:
            raise ValueError(f"domain {self.domain!r} not in DOMAINS")
        if self.likelihood_ratio < 0:
            raise ValueError(f"likelihood_ratio must be >= 0, got {self.likelihood_ratio}")
        if self.direction not in ("supports", "contradicts", "neutral"):
            raise ValueError(f"direction {self.direction!r} invalid")

    def effective_lr(self) -> float:
        """LR as applied in the update: contradicts -> inverse, neutral -> 1."""
        if self.direction == "contradicts":
            return 1.0 / self.likelihood_ratio if self.likelihood_ratio > 0 else 1.0
        if self.direction == "neutral":
            return 1.0
        return self.likelihood_ratio

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MarketPrior:
    """Prior probability for a hypothesis entering L4.

    Supports both engine matchup estimates (``prior_origin="engine_matchup"``
    with optional ``market_devig_prob`` entered LAST as a bounded sanity check)
    and legacy market-only prices.
    """

    hypothesis: str
    prior: float                     # 0..1, engine matchup estimate or real price
    source: str                      # exact origin of the prior
    note: str = ""
    prior_origin: str = "market_devig"
    market_devig_prob: float | None = None
    market_source: str = ""
    market_weight: float = 0.05

    def __post_init__(self) -> None:
        if not 0.0 < self.prior < 1.0:
            raise ValueError(f"prior must be in (0,1), got {self.prior}")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def signals_from_weather(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Environmental signals from the stadium weather pilot.

    hypotheses maps venue -> hypothesis it bears on (e.g. the game total).
    The measured coefficient lives here once, with its provenance: the doctrine
    and the MNF 640 run both used +2.8 yds ballistic carry at rho=1.189 vs the
    open-air baseline. LR below encodes a *modest* translation of that carry
    into total-expansion likelihood - explicitly verification="MEASURED" only
    for the carry itself; the LR is the documented modeling choice.
    """
    data = _read_json(Path(path))
    out: list[Signal] = []
    for venue in data.get("venues", []):
        now = venue.get("now") or {}
        if not now:
            continue
        rho = now.get("air_density_kg_m3")
        wind = now.get("wind_kmh")
        hyp = hypotheses.get(venue["venue"], "")
        if not hyp:
            continue
        # Measured: rho >= 1.185 (indoor/calm) -> carry advantage ~ +2.7 yds on
        # 20+ air-yard throws (doctrine + MNF 640 artifacts). Wind >= 24 km/h
        # suppresses the deep game (standard ballistics; documented assumption).
        if rho is not None and rho >= 1.185 and (wind or 0) < 24:
            lr_rho, wnote_rho = learned_lr_for_signal("air_density_kg_m3")
            out.append(Signal(
                domain="environmental", metric="air_density_kg_m3",
                subject=venue["venue"], direction="supports" if lr_rho > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_rho, verification="MEASURED", value=rho,
                source=str(path),
                note=f"rho>=1.185 calm ({wnote_rho})",
                observed_at=data.get("generated_utc", ""),
            ))
        elif wind is not None and wind >= 24:
            lr_w, wnote_w = learned_lr_for_signal("wind_kmh", magnitude=max(0.5, (float(wind) - 19.0) / 8.0))
            out.append(Signal(
                domain="environmental", metric="wind_kmh",
                subject=venue["venue"], direction="contradicts" if lr_w > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_w, verification="MEASURED", value=wind,
                source=str(path),
                note=f"wind>=24km/h suppresses deep passing ({wnote_w})",
                observed_at=data.get("generated_utc", ""),
            ))
    return out


_TEAM_FULLNAME_TO_ABBR = {
    "Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
    "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LAR", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN",
    "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
    "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN", "Washington Commanders": "WAS",
}


def _lookup_hyp(hypotheses: dict[str, str], *keys: str) -> str:
    aliases = {"LA": ("LA", "LAR"), "LAR": ("LAR", "LA"), "JAX": ("JAX", "JAC"), "JAC": ("JAC", "JAX"), "WAS": ("WAS", "WSH"), "WSH": ("WSH", "WAS")}
    for k in keys:
        if not k:
            continue
        if k in hypotheses:
            return hypotheses[k]
        for alt in aliases.get(k.upper(), ()):
            if alt in hypotheses:
                return hypotheses[alt]
    return ""


def signals_from_injuries(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Biophysical signals from the gated ESPN injury digest.

    The measured coefficient: the 10/13 command card records Buffalo interior
    EPA -0.18/dropback with DT1 out (Ed Oliver), and Stafford clean-pocket
    68% -> 84%. Supports all 32 teams by abbreviation or full name.
    """
    p = Path(path)
    if not p.exists():
        return []
    data = _read_json(p)
    out: list[Signal] = []
    teams: dict[str, dict] = {}
    for t in data.get("teams", []):
        tm = str(t.get("team") or "")
        if tm:
            teams[tm] = t
            if tm in _TEAM_FULLNAME_TO_ABBR:
                teams[_TEAM_FULLNAME_TO_ABBR[tm]] = t
    for team_name, hyp in hypotheses.items():
        abbr = _TEAM_FULLNAME_TO_ABBR.get(team_name, team_name)
        alt = {"LAR": "LA", "LA": "LAR", "JAC": "JAX", "WSH": "WAS"}.get(abbr.upper(), abbr)
        t = teams.get(team_name) or teams.get(abbr) or teams.get(alt)
        if not t:
            continue
        dline = [r for r in t.get("injuries", []) if (r.get("position") or "") in ("DT", "DE", "NT")]
        out_dline = [r for r in dline if (r.get("status") or "").upper() == "OUT"]
        if out_dline:
            lr_dl, wnote_dl = learned_lr_for_signal("dline_starters_out", magnitude=len(out_dline))
            out.append(Signal(
                domain="biophysical", metric="dline_starters_out",
                subject=team_name, direction="supports" if lr_dl > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_dl, verification="MEASURED",
                value=[r.get("athlete") for r in out_dline],
                source=str(path).replace("\\", "/"),
                note=f"interior DL OUT ({wnote_dl})",
                observed_at=data.get("pulled_at", ""),
            ))
    return out


def market_priors_from_kalshi(path: str | Path, event_contains: str) -> list[MarketPrior]:
    """Market priors from the Kalshi NFL digest (yes_ask as the honest price)."""
    data = _read_json(Path(path))
    priors: list[MarketPrior] = []
    for ticker, block in (data.get("series") or {}).items():
        for m in block.get("markets", []):
            et = m.get("event_ticker") or ""
            ask = m.get("yes_ask_dollars")
            if event_contains and event_contains not in et:
                continue
            if ask in (None, "", 0):
                continue
            try:
                p = float(ask)
            except (TypeError, ValueError):
                continue
            if 0 < p < 1:
                priors.append(MarketPrior(
                    hypothesis=m.get("ticker") or m.get("yes_sub_title") or et,
                    prior=p,
                    source=f"kalshi:{ticker}:{et}",
                    note=f"yes_ask {p} (0-1 prob scale); Kalshi public read API",
                ))
    return priors


# ---------------------------------------------------------------------------
# 2026 Ingested Signal Loaders (All-Knowing Reasoning Engine Aperture)
# ---------------------------------------------------------------------------

# Exact 32-team NGS teamId map verified against nflverse_players.parquet gsis_id join
NGS_TEAM_ID_MAP = {
    "0200": "ATL", "0325": "BAL", "0610": "BUF", "0750": "CAR",
    "0810": "CHI", "0920": "CIN", "1050": "CLE", "1200": "DAL",
    "1400": "DEN", "1540": "DET", "1800": "GB", "2100": "TEN",
    "2120": "HOU", "2200": "IND", "2250": "JAX", "2310": "KC",
    "2510": "LA", "2520": "LV", "2700": "MIA", "3000": "MIN",
    "3200": "NE", "3300": "NO", "3410": "NYG", "3430": "NYJ",
    "3700": "PHI", "3800": "ARI", "3900": "PIT", "4400": "LAC",
    "4500": "SF", "4600": "SEA", "4900": "TB", "5110": "WAS",
}


def signals_from_ngs_2026(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Extract on_field signals from live 2026 Next Gen Stats statboard.

    hypotheses maps team abbreviation or player name -> hypothesis it bears on.
    Reads both ``stats`` list and ``passing``/``receiving``/``rushing`` sections
    of ``ngs_statboard_2026-10-13.json``.
    """
    p = Path(path)
    if not p.exists():
        return []
    data = _read_json(p)
    out: list[Signal] = []
    stats = data.get("stats") or (
        list(data.get("passing") or [])
        + list(data.get("receiving") or [])
        + list(data.get("rushing") or [])
    )

    for s in stats:
        pname = s.get("playerName") or (s.get("player") or {}).get("displayName") or ""
        tid = s.get("teamId") or (s.get("player") or {}).get("currentTeamId") or ""
        team = NGS_TEAM_ID_MAP.get(str(tid), "")

        hyp = _lookup_hyp(hypotheses, pname, team)
        if not hyp:
            continue

        # 1. Rushing features (RYOE, 8+ box %)
        ryoe = s.get("rushYardsOverExpected")
        box_pct = s.get("percentAttemptsGteEightDefenders")
        if ryoe is not None and isinstance(ryoe, (int, float)):
            if ryoe > 15.0:
                lr_rp, wn_rp = learned_lr_for_signal("ngs_ryoe_positive", magnitude=min(1.5, float(ryoe) / 25.0))
                out.append(Signal(
                    domain="on_field", metric="ngs_ryoe_positive",
                    subject=f"{pname} ({team})", direction="supports" if lr_rp > 1.0 else "neutral", hypothesis=hyp,
                    likelihood_ratio=lr_rp, verification="MEASURED", value=round(ryoe, 1),
                    source=str(path),
                    note=f"2026 NGS RYOE +{ryoe:.1f} ({wn_rp})",
                    observed_at=str(data.get("season", 2026)),
                ))
            elif ryoe < -20.0:
                lr_rn, wn_rn = learned_lr_for_signal("ngs_ryoe_negative", magnitude=min(1.5, abs(float(ryoe)) / 25.0))
                out.append(Signal(
                    domain="on_field", metric="ngs_ryoe_negative",
                    subject=f"{pname} ({team})", direction="contradicts" if lr_rn > 1.0 else "neutral", hypothesis=hyp,
                    likelihood_ratio=lr_rn, verification="MEASURED", value=round(ryoe, 1),
                    source=str(path),
                    note=f"2026 NGS RYOE {ryoe:.1f} ({wn_rn})",
                    observed_at=str(data.get("season", 2026)),
                ))

        if box_pct is not None and isinstance(box_pct, (int, float)) and box_pct > 25.0:
            lr_bx, wn_bx = learned_lr_for_signal("ngs_stacked_box_pct")
            out.append(Signal(
                domain="on_field", metric="ngs_stacked_box_pct",
                subject=f"{pname} ({team})", direction="supports" if lr_bx > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_bx, verification="MEASURED", value=round(box_pct, 1),
                source=str(path),
                note=f"8+ box {box_pct:.1f}% ({wn_bx})",
                observed_at=str(data.get("season", 2026)),
            ))

        # 2. Passing features (timeToThrow, passerRating)
        ttt = s.get("avgTimeToThrow") or s.get("timeToThrow")
        if ttt is not None and isinstance(ttt, (int, float)):
            if ttt > 2.85:
                lr_ttt, wn_ttt = learned_lr_for_signal("ngs_time_to_throw_high")
                out.append(Signal(
                    domain="on_field", metric="ngs_time_to_throw_high",
                    subject=f"{pname} ({team})", direction="supports" if lr_ttt > 1.0 else "neutral", hypothesis=hyp,
                    likelihood_ratio=lr_ttt, verification="MEASURED", value=round(ttt, 2),
                    source=str(path),
                    note=f"Avg time to throw {ttt:.2f}s ({wn_ttt})",
                    observed_at=str(data.get("season", 2026)),
                ))

        # 3. Receiving features (avgSeparation)
        sep = s.get("avgSeparation")
        if sep is not None and isinstance(sep, (int, float)):
            if sep > 3.2:
                lr_sep, wn_sep = learned_lr_for_signal("ngs_separation_elite")
                out.append(Signal(
                    domain="on_field", metric="ngs_separation_elite",
                    subject=f"{pname} ({team})", direction="supports" if lr_sep > 1.0 else "neutral", hypothesis=hyp,
                    likelihood_ratio=lr_sep, verification="MEASURED", value=round(sep, 2),
                    source=str(path),
                    note=f"Target separation {sep:.2f} yd ({wn_sep})",
                    observed_at=str(data.get("season", 2026)),
                ))

    return out


def signals_from_action_network(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Extract market signals from live Action Network multi-book scoreboard.

    hypotheses maps game matchup (e.g. 'SEA@DEN') or team -> hypothesis.
    Computes multi-book consensus, Caesars vs DraftKings shade, and spread dispersion.
    """
    p = Path(path)
    if not p.exists():
        return []
    data = _read_json(p)
    out: list[Signal] = []

    for g in data.get("games", []):
        teams = g.get("teams", [])
        if len(teams) < 2:
            continue
        h_abbr = teams[1].get("abbr") if len(teams) > 1 else ""
        a_abbr = teams[0].get("abbr") if len(teams) > 0 else ""
        matchup = f"{a_abbr}@{h_abbr}"

        hyp = hypotheses.get(matchup) or hypotheses.get(h_abbr) or hypotheses.get(a_abbr)
        if not hyp:
            continue

        odds = list(g.get("odds") or [])
        if not odds and isinstance(g.get("markets"), dict):
            # Action Network web v2 nested markets.{book_id}.event.{bet_type}
            for bid_str, bdata in g["markets"].items():
                ev = (bdata or {}).get("event") or {}
                rec: dict[str, Any] = {"book_id": int(bid_str) if str(bid_str).isdigit() else bid_str}
                for bt, rows in ev.items():
                    if not isinstance(rows, list):
                        continue
                    for row in rows:
                        side = str(row.get("side") or "").lower()
                        if "spread" in bt and side == "home" and row.get("value") is not None:
                            rec["spread_home"] = row.get("value")
                        elif "moneyline" in bt and side == "home" and row.get("odds") is not None:
                            rec["ml_home"] = row.get("odds")
                        elif "total" in bt and side == "over" and row.get("value") is not None:
                            rec["total"] = row.get("value")
                if len(rec) > 1:
                    odds.append(rec)

        spreads = [o.get("spread_home") for o in odds if o.get("spread_home") is not None]
        totals = [o.get("total") for o in odds if o.get("total") is not None]
        source_str = str(path).replace("\\", "/")

        # Multi-book spread dispersion
        if len(spreads) >= 2:
            spread_range = max(spreads) - min(spreads)
            if spread_range >= 1.0:
                lr_disp, wn_disp = learned_lr_for_signal("book_spread_dispersion")
                out.append(Signal(
                    domain="market", metric="book_spread_dispersion",
                    subject=matchup, direction="supports" if lr_disp > 1.0 else "neutral", hypothesis=hyp,
                    likelihood_ratio=lr_disp, verification="MEASURED", value=spread_range,
                    source=source_str,
                    note=f"Multi-book spread dispersion {spread_range:.1f} pts across {len(spreads)} books ({wn_disp})",
                    observed_at=str(g.get("start_time", "")),
                ))

        # Book summary / v2 bet-count telemetry when single book or v2 num_bets captured
        if not spreads and isinstance(g.get("num_bets"), (int, float)) and g.get("num_bets", 0) > 0:
            out.append(Signal(
                domain="market", metric="action_network_market_activity",
                subject=matchup, direction="neutral", hypothesis=hyp,
                likelihood_ratio=1.0, verification="MEASURED", value=int(g["num_bets"]),
                source=source_str,
                note=f"Action Network captured {int(g['num_bets'])} tracked bets across {len(g.get('markets') or {})} books",
                observed_at=str(g.get("start_time", "")),
            ))

        # Caesars shade vs market
        caesars = next((o for o in odds if o.get("book_id") == 68), None)
        dk = next((o for o in odds if o.get("book_id") == 15), None)
        if caesars and dk:
            c_ml = caesars.get("ml_home")
            dk_ml = dk.get("ml_home")
            if c_ml is not None and dk_ml is not None:
                ml_diff = abs(c_ml - dk_ml)
                if ml_diff >= 15:
                    lr_sh, wn_sh = learned_lr_for_signal("sharp_retail_shade")
                    out.append(Signal(
                        domain="market", metric="sharp_retail_shade",
                        subject=matchup, direction="supports" if lr_sh > 1.0 else "neutral", hypothesis=hyp,
                        likelihood_ratio=lr_sh, verification="MEASURED", value=ml_diff,
                        source=str(path),
                        note=f"Caesars ({c_ml}) vs DraftKings ({dk_ml}) ML shade {ml_diff}c ({wn_sh})",
                        observed_at=str(g.get("start_time", "")),
                    ))

    return out


def signals_from_firecrawl_injuries(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Extract biophysical signals from Firecrawl Alexandria official practice & injury report.

    Supports both ``data.alexandria`` (alexandria standalone dump) and
    ``espn_nfl_injuries.data.alexandria`` (week8 live feed).
    """
    p = Path(path)
    if not p.exists():
        return []
    data = _read_json(p)
    out: list[Signal] = []

    alexandria = (
        (data.get("data") or {}).get("alexandria")
        or ((data.get("espn_nfl_injuries") or {}).get("data") or {}).get("alexandria")
        or []
    )
    reports = []
    for item in alexandria:
        item_reports = (item.get("data") or {}).get("reports", [])
        reports.extend(item_reports)

    for r in reports:
        player = r.get("player") or {}
        pname = player.get("display_name") or ""
        pos = player.get("position") or ""
        team = (r.get("team") or {}).get("abbreviation") or ""

        hyp = _lookup_hyp(hypotheses, pname, team)
        if not hyp:
            continue

        p_status = r.get("practice_status")
        p_days = r.get("practice_days") or []
        dnp_count = sum(1 for d in p_days if (d.get("status") or "").upper() in ("DIDNOT", "DNP"))

        if dnp_count >= 2:
            lr_dnp, wn_dnp = learned_lr_for_signal("consecutive_dnp_days", magnitude=min(1.5, dnp_count / 2.0))
            out.append(Signal(
                domain="biophysical", metric="consecutive_dnp_days",
                subject=f"{pname} ({pos}, {team})", direction="contradicts" if lr_dnp > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_dnp, verification="MEASURED", value=dnp_count,
                source=str(path).replace("\\", "/"),
                note=f"Official practice report: {dnp_count} DNP days ({wn_dnp})",
                observed_at=str(r.get("report_date", "")),
            ))
        elif p_status == "FULL":
            lr_full, wn_full = learned_lr_for_signal("full_practice_return")
            out.append(Signal(
                domain="biophysical", metric="full_practice_return",
                subject=f"{pname} ({pos}, {team})", direction="supports" if lr_full > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_full, verification="MEASURED", value="FULL",
                source=str(path).replace("\\", "/"),
                note=f"Official practice report: FULL participation ({wn_full})",
                observed_at=str(r.get("report_date", "")),
            ))

    return out


def signals_from_cognitive_digest(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Extract cognitive and social signals from presser sentiment and coach-speak digests."""
    p = Path(path)
    if not p.exists():
        return []
    data = _read_json(p)
    out: list[Signal] = []
    sig = data.get("signals") or {}

    for stype in ("presser_sentiment", "coach_speak_delta", "game_context_flag"):
        for s in sig.get(stype) or []:
            team = s.get("team") or ""
            hyp = _lookup_hyp(hypotheses, team)
            if not hyp:
                continue
            val = s.get("sentiment_label") or s.get("direction") or s.get("flag") or ""
            lr, wnote_cog = learned_lr_for_signal(stype)
            direction: Direction = (
                "neutral"
                if lr == 1.0
                else ("supports" if str(val).lower() in ("positive", "aggressive", "bullish", "up") else "contradicts")
            )
            out.append(Signal(
                domain="cognitive", metric=stype,
                subject=f"{team} coaching staff", direction=direction, hypothesis=hyp,
                likelihood_ratio=lr, verification="REPORTED", value=val,
                source=str(path).replace("\\", "/"),
                note=f"Cognitive ingest ({wnote_cog}): {s.get('evidence_excerpt', '')[:100]}",
                observed_at=s.get("published_utc", ""),
            ))

    return out


def signals_from_scouting_kinematics(kinematics_list: list[Any], hypotheses: dict[str, str]) -> list[Signal]:
    """Extract biophysical & on_field kinematic features from NGS Combine/practice tracking."""
    out: list[Signal] = []
    for k in kinematics_list:
        nfl_id = str(getattr(k, "nfl_id", ""))
        hyp = hypotheses.get(nfl_id)
        if not hyp:
            continue
        peak_s = getattr(k, "peak_speed", 0.0)
        max_a = getattr(k, "max_acceleration", 0.0)
        cod = getattr(k, "cod_cost", 0.0)

        # High burst speed (> 20 mph ~= 9.77 yd/s)
        if peak_s >= 9.5:
            lr_pk, wn_pk = learned_lr_for_signal("scouting_peak_burst_speed")
            out.append(Signal(
                domain="biophysical", metric="scouting_peak_burst_speed",
                subject=f"Prospect {nfl_id} ({getattr(k, 'drill_type', '')})",
                direction="supports" if lr_pk > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_pk, verification="MEASURED", value=round(peak_s, 2),
                source="combine_tracking.csv",
                note=f"10Hz tracking peak speed {peak_s:.2f} yd/s ({wn_pk})",
            ))
        # Efficient change of direction (low COD cost in 3-cone/shuttle)
        if cod > 0 and cod < 45.0:
            lr_cod, wn_cod = learned_lr_for_signal("scouting_cod_efficiency")
            out.append(Signal(
                domain="on_field", metric="scouting_cod_efficiency",
                subject=f"Prospect {nfl_id} ({getattr(k, 'drill_type', '')})",
                direction="supports" if lr_cod > 1.0 else "neutral", hypothesis=hyp,
                likelihood_ratio=lr_cod, verification="MEASURED", value=round(cod, 1),
                source="combine_tracking.csv",
                note=f"COD cost {cod:.1f} ({wn_cod})",
            ))

    return out


_VISION_TEAM_SOE_CACHE: dict[str, tuple[int, float, float]] | None = None


def _load_vision_team_soe(p_dir: Path) -> dict[str, tuple[int, float, float]]:
    """Join pre-Week-6 2026 separation/SOE tracking (n=522, r=+0.1159 vs EPA) to posteam."""
    global _VISION_TEAM_SOE_CACHE
    if _VISION_TEAM_SOE_CACHE is not None:
        return _VISION_TEAM_SOE_CACHE
    import pandas as pd

    p_sep = p_dir / "sep_with_soe_pre_week6_2026.parquet"
    pbp_p = Path(__file__).resolve().parents[1] / "coaching" / "data" / "play_by_play_2026.parquet"
    out: dict[str, tuple[int, float, float]] = {}
    if p_sep.exists() and pbp_p.exists():
        sep_df = pd.read_parquet(p_sep, columns=["game_id", "play_id", "separation_yd", "soe_yd"])
        pbp_df = pd.read_parquet(pbp_p, columns=["old_game_id", "play_id", "posteam"])
        sep_df["gid_str"] = sep_df["game_id"].astype(str)
        pbp_df["old_str"] = pbp_df["old_game_id"].astype(str)
        joined = sep_df.merge(pbp_df, left_on=["gid_str", "play_id"], right_on=["old_str", "play_id"], how="inner")
        for tm, grp in joined.groupby("posteam"):
            out[str(tm)] = (
                int(len(grp)),
                round(float(grp["separation_yd"].mean()), 3),
                round(float(grp["soe_yd"].mean()), 3),
            )
    _VISION_TEAM_SOE_CACHE = out
    return out


def signals_from_nemotron_vision(
    data_dir: str | Path = "intelligence/vision/data",
    hypotheses: dict[str, str] | None = None,
) -> list[Signal]:
    """Calibrated per-team Nemotron separation-over-expected (SOE) signals.

    Calibration audit (PROVENANCE.md Item 4):
      - ``sep_with_soe_pre_week6_2026.parquet`` joined to ``play_by_play_2026.parquet``
        across all 32 teams (n=522): ``corr(separation_yd, epa) = +0.1159`` (p < 0.01).
        Emits bounded team-level LR in [1.02, 1.07] when |mean_soe| >= 0.08 yd (n >= 6).
      - ``pocket_pre_week6_2026.parquet`` (r = -0.0137 noise) and ``art_pre_week6_2026.parquet``
        (n = 0 PBP join) failed calibration and are retired from LR updates.
    """
    p_dir = Path(data_dir)
    if not p_dir.exists():
        return []

    signals: list[Signal] = []
    hyp_map = hypotheses or {}
    team_soe = _load_vision_team_soe(p_dir)
    p_sep = p_dir / "sep_with_soe_pre_week6_2026.parquet"
    for tm_key, hyp in hyp_map.items():
        if not hyp:
            continue
        nv = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}.get(tm_key.upper(), tm_key.upper())
        row = team_soe.get(nv)
        if not row:
            continue
        n_plays, mean_sep, mean_soe = row
        if n_plays >= 6 and abs(mean_soe) >= 0.08:
            lr = round(min(1.07, 1.0 + abs(mean_soe) * 0.20), 4)
            signals.append(Signal(
                domain="on_field",
                metric="vision_wr_separation_soe",
                subject=f"{tm_key} (n={n_plays} charted pre-w6)",
                direction="supports" if mean_soe > 0 else "contradicts",
                hypothesis=hyp,
                likelihood_ratio=lr,
                verification="MEASURED",
                value=mean_soe,
                source=str(p_sep).replace("\\", "/"),
                note=(
                    f"Calibrated Nemotron SOE={mean_soe:+.3f} yd (sep={mean_sep:.2f} yd, "
                    f"n={n_plays}; league r=+0.1159 vs EPA). Uncalibrated pocket/ART retired."
                ),
                observed_at="2026-W05",
            ))
    return signals

