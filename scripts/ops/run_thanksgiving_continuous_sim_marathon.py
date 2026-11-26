#!/usr/bin/env python3
"""
Thanksgiving 2026 Continuous 3-Game Simulation Marathon (`CHI@DET`, `PHI@DAL`, `KC@BUF`).

Runs iterative Monte Carlo rounds over the 3 Thanksgiving NFL matchups using the
connected Stage 0-5 coach-first workflow (`execute_connected_game_workflow`),
accumulating multi-seed trajectory worlds across rounds until 10:00 AM CT (`16:00Z`)
or a caller-specified `--rounds` budget, with optional live ESPN/Bovada board refresh
and Stage-5 official confidence card compilation on finalization.

Pure 7-bit ASCII. Atomic JSON persistence (`tmp` + `os.replace`).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

DEFAULT_THANKSGIVING_GAMES: tuple[tuple[str, str], ...] = (
    ("CHI", "DET"),
    ("PHI", "DAL"),
    ("KC", "BUF"),
)
DEFAULT_MARATHON_OUT = (
    REPO_ROOT / "data" / "engine" / "thanksgiving_2026_continuous_sim_marathon_latest.json"
)
DEFAULT_ESPN_SCOREBOARD_PATH = (
    REPO_ROOT / "data" / "engine" / "espn_2026_week12_scoreboard.json"
)
ESPN_WEEK12_SCOREBOARD_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
    "?dates=2026&week=12&seasontype=2"
)


def parse_games_arg(raw: str | Sequence[tuple[str, str]] | None) -> list[tuple[str, str]]:
    """Normalize `--games CHI@DET,PHI@DAL,KC@BUF` or tuple pairs into uppercase `(AWAY, HOME)` pairs."""
    if raw is None or raw == "":
        return list(DEFAULT_THANKSGIVING_GAMES)
    if not isinstance(raw, str):
        return [(str(a).strip().upper(), str(h).strip().upper()) for a, h in raw]
    out: list[tuple[str, str]] = []
    for tok in raw.split(","):
        clean = tok.strip().upper().replace(" ", "")
        if not clean:
            continue
        if "@" not in clean:
            raise ValueError(f"Expected AWAY@HOME token, got '{tok}'")
        away, home = clean.split("@", 1)
        if not away or not home:
            raise ValueError(f"Invalid matchup token '{tok}'")
        out.append((away, home))
    if not out:
        raise ValueError("No valid matchups provided")
    return out


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    """Write ASCII JSON atomically via temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
    os.replace(tmp_path, path)


def refresh_espn_scoreboard_snapshot(
    out_path: Path = DEFAULT_ESPN_SCOREBOARD_PATH,
    *,
    timeout: int = 15,
) -> dict[str, Any]:
    """Fetch live Week 12 ESPN scoreboard snapshot; fail soft with status dict if offline."""
    try:
        req = urllib.request.Request(
            ESPN_WEEK12_SCOREBOARD_URL,
            headers={"User-Agent": "GSE-Thanksgiving-Sim-Marathon/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("events"), list):
            return {"ok": False, "error": "unexpected_scoreboard_shape", "events_count": 0}
        _write_json_atomic(out_path, data)
        return {
            "ok": True,
            "events_count": len(data.get("events") or []),
            "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:140]}", "events_count": 0}


def extract_bundle_game_metrics(bundle: dict[str, Any]) -> dict[str, Any]:
    """Extract compact trajectory, win-prob, total, and Stage-5 eligibility metrics from one run."""
    stage2 = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
    branch_a = stage2.get("branch_a_tuten_out_primary") or {}
    stage5 = bundle.get("stage5_360_conjunction_gate") or {}
    cf = stage5.get("coach_first_books_last_and_anchor_parlays") or {}
    game_cmp = cf.get("game_line_comparison") or {}
    ranked = [r for r in (cf.get("ranked_prop_comparisons") or []) if isinstance(r, dict)]
    eligible = [
        r for r in ranked if r.get("antigrift_passed") is True and r.get("sniper_stage5_eligible") is True
    ]

    margin_obj = branch_a.get("home_margin_bal_minus_jax")
    total_obj = branch_a.get("total_points")
    mean_margin = (
        float(margin_obj["mean"])
        if isinstance(margin_obj, dict) and "mean" in margin_obj
        else float(branch_a.get("margin_mean", 0.0) or 0.0)
    )
    mean_total = (
        float(total_obj["mean"])
        if isinstance(total_obj, dict) and "mean" in total_obj
        else float(branch_a.get("total_mean", 44.5) or 44.5)
    )
    home_win_prob = float(branch_a.get("home_win_prob", 0.5) or 0.5)
    away_win_prob = float(branch_a.get("away_win_prob", 1.0 - home_win_prob) or (1.0 - home_win_prob))
    n_sims = int(bundle.get("n_sims") or branch_a.get("n_sims") or 10000)
    snaps_sim = int(branch_a.get("total_snaps_simulated") or (n_sims * 175))

    top_eligible = []
    for item in eligible[:5]:
        top_eligible.append(
            {
                "athlete": str(item.get("athlete") or ""),
                "team": str(item.get("team") or ""),
                "market": str(item.get("market") or ""),
                "lean": str(item.get("lean") or ""),
                "line": item.get("book_line") if item.get("book_line") is not None else item.get("line"),
                "american_odds": item.get("american_odds"),
                "win_prob": item.get("win_prob"),
                "edge_vs_devig": item.get("edge_vs_devig"),
            }
        )

    return {
        "matchup": str(bundle.get("matchup") or ""),
        "n_sims": n_sims,
        "snaps_simulated": snaps_sim,
        "seed_offset": int(bundle.get("seed_offset") or 0),
        "home_win_prob": round(home_win_prob, 6),
        "away_win_prob": round(away_win_prob, 6),
        "projected_home_margin": round(mean_margin, 4),
        "projected_total_points": round(mean_total, 4),
        "book_home_spread": game_cmp.get("book_home_spread"),
        "book_total": game_cmp.get("book_total"),
        "gse_fair_home_spread": game_cmp.get("gse_fair_home_spread"),
        "gse_fair_total": game_cmp.get("gse_fair_total"),
        "ranked_props_count": len(ranked),
        "stage5_eligible_props_count": len(eligible),
        "max_prop_win_prob": round(float(stage5.get("max_prop_win_prob") or 0.0), 4),
        "top_stage5_eligible": top_eligible,
        "master_bundle_sha256": str(bundle.get("master_bundle_sha256") or "")[:16],
    }


class StreamingMatchupAccumulator:
    """Online Welford-style weighted accumulator across simulation rounds for one game."""

    def __init__(self, matchup: str) -> None:
        self.matchup = matchup
        self.rounds = 0
        self.worlds = 0
        self.snaps = 0
        self.sum_home_wp_weighted = 0.0
        self.sum_margin_weighted = 0.0
        self.sum_total_weighted = 0.0
        self.round_margins: list[float] = []
        self.round_totals: list[float] = []
        self.last_metrics: dict[str, Any] = {}

    def update(self, metrics: dict[str, Any]) -> None:
        w = max(1, int(metrics.get("n_sims") or 1))
        self.rounds += 1
        self.worlds += w
        self.snaps += int(metrics.get("snaps_simulated") or (w * 175))
        self.sum_home_wp_weighted += float(metrics.get("home_win_prob", 0.5)) * w
        m = float(metrics.get("projected_home_margin", 0.0))
        t = float(metrics.get("projected_total_points", 44.5))
        self.sum_margin_weighted += m * w
        self.sum_total_weighted += t * w
        self.round_margins.append(m)
        self.round_totals.append(t)
        self.last_metrics = dict(metrics)

    def summary(self) -> dict[str, Any]:
        denom = max(1, self.worlds)
        p_home = self.sum_home_wp_weighted / denom
        mean_m = self.sum_margin_weighted / denom
        mean_t = self.sum_total_weighted / denom
        mc_se_wp = math.sqrt(max(0.0, p_home * (1.0 - p_home)) / denom)
        std_m = (
            math.sqrt(sum((x - mean_m) ** 2 for x in self.round_margins) / len(self.round_margins))
            if len(self.round_margins) > 1
            else 0.0
        )
        std_t = (
            math.sqrt(sum((x - mean_t) ** 2 for x in self.round_totals) / len(self.round_totals))
            if len(self.round_totals) > 1
            else 0.0
        )
        return {
            "matchup": self.matchup,
            "rounds_completed": self.rounds,
            "total_worlds_accumulated": self.worlds,
            "total_snaps_accumulated": self.snaps,
            "mean_home_win_prob": round(p_home, 6),
            "mean_away_win_prob": round(1.0 - p_home, 6),
            "mc_standard_error_win_prob": round(mc_se_wp, 6),
            "mean_projected_home_margin": round(mean_m, 4),
            "cross_round_margin_sd": round(std_m, 4),
            "mean_projected_total_points": round(mean_t, 4),
            "cross_round_total_sd": round(std_t, 4),
            "latest_round": self.last_metrics,
        }


def _default_sim_runner(
    *,
    away: str,
    home: str,
    week: int,
    n_sims: int,
    seed_offset: int,
    persist_outputs: bool,
) -> dict[str, Any]:
    from scripts.ops.gse_connected_game_workflow import execute_connected_game_workflow

    return execute_connected_game_workflow(
        away=away,
        home=home,
        week=week,
        n_sims=n_sims,
        seed_offset=seed_offset,
        persist_outputs=persist_outputs,
        pure_coach_first=True,
    )


def _persist_and_compile_cards(
    games: Sequence[tuple[str, str]],
    *,
    week: int,
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    from scripts.ops.compile_official_confidence_card import compile_official_card_from_dossier

    compiled: list[dict[str, Any]] = []
    for away, home in games:
        dossier_path = (
            REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{away.lower()}_{home.lower()}_week{week}.json"
        )
        if not dossier_path.is_file():
            continue
        card = compile_official_card_from_dossier(dossier_path, dry_run=dry_run)
        compiled.append(
            {
                "matchup": f"{away} @ {home}",
                "schema": card.get("schema"),
                "singles_count": len(card.get("official_tracked_single_confidence_picks") or []),
                "parlays_count": len(card.get("official_tracked_giveaway_x_high_conf_parlays") or []),
                "compiler_card_sha256": str(card.get("compiler_card_sha256") or "")[:16],
            }
        )
    return compiled


def run_marathon(
    *,
    games: Sequence[tuple[str, str]] = DEFAULT_THANKSGIVING_GAMES,
    week: int = 12,
    n_sims_per_round: int = 10000,
    max_rounds: int | None = 3,
    until_utc: datetime | None = None,
    interval_sec: float = 0.0,
    persist_first_and_last: bool = True,
    refresh_live_scoreboard: bool = False,
    out_path: Path = DEFAULT_MARATHON_OUT,
    runner_fn: Any = None,
) -> dict[str, Any]:
    """Run iterative multi-seed simulation marathon and emit cumulative convergence JSON."""
    sim_fn = runner_fn or _default_sim_runner
    accumulators: dict[str, StreamingMatchupAccumulator] = {
        f"{away} @ {home}": StreamingMatchupAccumulator(f"{away} @ {home}")
        for away, home in games
    }
    recent_rounds: list[dict[str, Any]] = []
    sb_status: dict[str, Any] = {"ok": False, "skipped": True}
    if refresh_live_scoreboard:
        sb_status = refresh_espn_scoreboard_snapshot()

    started_utc = datetime.now(timezone.utc)
    round_idx = 0
    compiled_cards: list[dict[str, Any]] = []

    while True:
        if max_rounds is not None and round_idx >= max_rounds:
            break
        if until_utc is not None and datetime.now(timezone.utc) >= until_utc and round_idx >= 1:
            break

        round_idx += 1
        will_persist = bool(persist_first_and_last and round_idx == 1)
        round_rows: list[dict[str, Any]] = []

        for game_idx, (away, home) in enumerate(games):
            seed_offset = round_idx * 1000 + game_idx * 17
            bundle = sim_fn(
                away=away,
                home=home,
                week=week,
                n_sims=n_sims_per_round,
                seed_offset=seed_offset,
                persist_outputs=will_persist,
            )
            metrics = extract_bundle_game_metrics(bundle)
            m_label = f"{away} @ {home}"
            accumulators[m_label].update(metrics)
            round_rows.append(metrics)

        if will_persist and runner_fn is None:
            compiled_cards = _persist_and_compile_cards(games, week=week, dry_run=False)

        recent_rounds.append(
            {
                "round_idx": round_idx,
                "completed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "persisted_dossiers": will_persist,
                "games": round_rows,
            }
        )
        recent_rounds = recent_rounds[-12:]

        snapshot = {
            "schema": "gse_thanksgiving_continuous_sim_marathon_v1",
            "season": 2026,
            "week": week,
            "started_at_utc": started_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "target_finalize_utc": until_utc.strftime("%Y-%m-%dT%H:%M:%SZ") if until_utc else None,
            "rounds_completed": round_idx,
            "n_sims_per_round_per_game": n_sims_per_round,
            "total_worlds_all_games": sum(acc.worlds for acc in accumulators.values()),
            "total_snaps_all_games": sum(acc.snaps for acc in accumulators.values()),
            "live_scoreboard_refresh": sb_status,
            "compiled_official_cards": compiled_cards,
            "games_convergence_summary": {k: acc.summary() for k, acc in accumulators.items()},
            "recent_rounds": recent_rounds,
        }
        _write_json_atomic(out_path, snapshot)

        if max_rounds is not None and round_idx >= max_rounds:
            break
        if until_utc is not None and datetime.now(timezone.utc) >= until_utc:
            break
        if interval_sec > 0.0:
            time.sleep(interval_sec)

    # Finalize pass: persist latest dossiers & compile Stage-5 official cards if requested
    if persist_first_and_last and round_idx > 1 and runner_fn is None:
        if refresh_live_scoreboard:
            sb_status = refresh_espn_scoreboard_snapshot()
        final_rows: list[dict[str, Any]] = []
        for game_idx, (away, home) in enumerate(games):
            seed_offset = (round_idx + 1) * 1000 + game_idx * 17
            bundle = sim_fn(
                away=away,
                home=home,
                week=week,
                n_sims=n_sims_per_round,
                seed_offset=seed_offset,
                persist_outputs=True,
            )
            metrics = extract_bundle_game_metrics(bundle)
            accumulators[f"{away} @ {home}"].update(metrics)
            final_rows.append(metrics)
        compiled_cards = _persist_and_compile_cards(games, week=week, dry_run=False)
        round_idx += 1
        recent_rounds.append(
            {
                "round_idx": round_idx,
                "completed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "persisted_dossiers": True,
                "finalized": True,
                "games": final_rows,
            }
        )
        recent_rounds = recent_rounds[-12:]
        snapshot = {
            "schema": "gse_thanksgiving_continuous_sim_marathon_v1",
            "season": 2026,
            "week": week,
            "started_at_utc": started_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "target_finalize_utc": until_utc.strftime("%Y-%m-%dT%H:%M:%SZ") if until_utc else None,
            "rounds_completed": round_idx,
            "n_sims_per_round_per_game": n_sims_per_round,
            "total_worlds_all_games": sum(acc.worlds for acc in accumulators.values()),
            "total_snaps_all_games": sum(acc.snaps for acc in accumulators.values()),
            "live_scoreboard_refresh": sb_status,
            "compiled_official_cards": compiled_cards,
            "games_convergence_summary": {k: acc.summary() for k, acc in accumulators.items()},
            "recent_rounds": recent_rounds,
        }
        _write_json_atomic(out_path, snapshot)

    return snapshot


def _parse_until_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    clean = raw.strip()
    if clean.endswith("Z"):
        clean = clean[:-1] + "+00:00"
    dt = datetime.fromisoformat(clean)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run continuous Thanksgiving 3-game Monte Carlo simulation marathon."
    )
    parser.add_argument("--games", default="CHI@DET,PHI@DAL,KC@BUF", help="Comma-separated AWAY@HOME games")
    parser.add_argument("--week", type=int, default=12, help="NFL week number (default: 12)")
    parser.add_argument("--n-sims-per-round", type=int, default=10000, help="Simulations per game per round")
    parser.add_argument("--rounds", type=int, default=0, help="Fixed rounds count (0 = run until --until-utc)")
    parser.add_argument("--until-utc", default="", help="ISO UTC stop timestamp, e.g. 2026-11-26T16:00:00Z")
    parser.add_argument("--interval-sec", type=float, default=0.0, help="Sleep seconds between rounds")
    parser.add_argument("--refresh-scoreboard", action="store_true", help="Refresh live ESPN scoreboard before persistence")
    parser.add_argument("--no-persist", action="store_true", help="Skip persisting connected dossiers/cards")
    parser.add_argument("--out", default=str(DEFAULT_MARATHON_OUT), help="Output convergence JSON path")
    args = parser.parse_args(list(argv) if argv is not None else None)

    games = parse_games_arg(args.games)
    until_dt = _parse_until_utc(args.until_utc) if args.until_utc else None
    max_rounds: int | None = int(args.rounds) if int(args.rounds) > 0 else None
    if max_rounds is None and until_dt is None:
        max_rounds = 3

    summary = run_marathon(
        games=games,
        week=int(args.week),
        n_sims_per_round=int(args.n_sims_per_round),
        max_rounds=max_rounds,
        until_utc=until_dt,
        interval_sec=float(args.interval_sec),
        persist_first_and_last=not args.no_persist,
        refresh_live_scoreboard=bool(args.refresh_scoreboard),
        out_path=Path(args.out),
    )
    print(
        f"[THANKSGIVING SIM MARATHON] rounds={summary['rounds_completed']} "
        f"worlds={summary['total_worlds_all_games']:,} "
        f"snaps={summary['total_snaps_all_games']:,} -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
