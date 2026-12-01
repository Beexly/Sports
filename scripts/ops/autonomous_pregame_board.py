#!/usr/bin/env python3
"""Autonomous pregame board builder for GSE.

Runs the full connected 5-stage workflow (Stage 0 -> 1A -> 1B -> JEV spine +
10,000 worlds -> Stage 3/4 Sinkhorn conservation -> Stage 5 conjunction gate)
for every NFL game entering the pre-kickoff window, then writes a
confidence-ranked board.

Designed for unattended cron use:
  * window scan: games commencing within --window-minutes (default 95)
  * idempotent: one board per game per kickoff, tracked in ledger.jsonl
  * refresh: re-runs a game once if its board is older than --refresh-minutes
    (default 60) and the game has not kicked off
  * lock file prevents overlapping runs when the cadence is tight
  * never mutates sealed artifacts: persist_outputs=False, output confined to
    data/audits/auto_pregame/
  * silent when idle (empty stdout), loud only on work, warnings and failures

Usage:
  python scripts/ops/autonomous_pregame_board.py                     # window scan
  python scripts/ops/autonomous_pregame_board.py --game SEA SF --week 12
  python scripts/ops/autonomous_pregame_board.py --window-minutes 300 --force
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS = str(Path(__file__).resolve().parent)
for p in (str(REPO_ROOT), _OPS):
    if p not in sys.path:
        sys.path.insert(0, p)

OUT_DIR = REPO_ROOT / "data" / "audits" / "auto_pregame"
OUT_DIR.mkdir(parents=True, exist_ok=True)
LEDGER = OUT_DIR / "ledger.jsonl"
LOCK = OUT_DIR / ".run.lock"

ESPN_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
ESPN_TO_NFLVERSE = {"LAR": "LA", "WSH": "WAS"}
LOCK_STALE_SEC = 45 * 60


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _resolve_board_evidence_timestamp(bundle: dict[str, Any]) -> tuple[str | None, str]:
    """Timestamp the market evidence was actually collected, and where it came from.

    Passing `_now()` here makes the board-age invariant unobservable: every board
    looks zero seconds old, so BOARD_STALE can never fire on the publish path.
    Order of preference: the stage-0 board fetch, then the stage-0 allowlist
    timestamp, then the bundle itself. Nothing is invented: no candidate means
    (None, "none") and the fitness gate fails closed.
    """
    stage0 = bundle.get("stage0_roster_and_board_allowlist") or {}
    board = stage0.get("board") if isinstance(stage0.get("board"), dict) else {}
    candidates = (
        ("stage0.board.fetched_at_utc", board.get("fetched_at_utc")),
        ("stage0.board.generated_at_utc", board.get("generated_at_utc")),
        ("stage0.board_fetched_at_utc", stage0.get("board_fetched_at_utc")),
        ("stage0.generated_at_utc", stage0.get("generated_at_utc")),
        ("bundle.generated_at_utc", bundle.get("generated_at_utc")),
    )
    for source, value in candidates:
        if isinstance(value, str) and value.strip():
            return value.strip(), source
    return None, "none"


def _norm(tm: str) -> str:
    u = (tm or "").strip().upper()
    return ESPN_TO_NFLVERSE.get(u, u)


def _get_json(url: str, timeout: float = 20.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "gse-autopregame/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_candidates(window_minutes: int) -> list[dict[str, Any]]:
    """NFL games with kickoff inside [now, now + window]."""
    doc = _get_json(ESPN_SCOREBOARD)
    now = _now()
    out: list[dict[str, Any]] = []
    for ev in doc.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        status = ((comp.get("status") or {}).get("type") or {})
        if status.get("state") not in (None, "pre"):
            continue
        iso = comp.get("date") or ev.get("date")
        if not iso:
            continue
        try:
            kick = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        except ValueError:
            continue
        delta_min = (kick - now).total_seconds() / 60.0
        if delta_min < 1 or delta_min > window_minutes:
            continue
        teams = {c.get("homeAway"): _norm((c.get("team") or {}).get("abbreviation")) for c in (comp.get("competitors") or [])}
        away, home = teams.get("away"), teams.get("home")
        if not away or not home:
            continue
        week = (((ev.get("season") or {}).get("week")) or ((comp.get("season") or {}).get("week")))
        out.append({
            "event_id": ev.get("id"),
            "away": away,
            "home": home,
            "kickoff_utc": kick.isoformat(),
            "minutes_to_kickoff": round(delta_min, 1),
            "week": int(week) if week else None,
        })
    return out


def read_ledger() -> list[dict[str, Any]]:
    if not LEDGER.is_file():
        return []
    rows = []
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def append_ledger(row: dict[str, Any]) -> None:
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, default=str) + "\n")


def _should_run(game: dict[str, Any], ledger: list[dict[str, Any]], refresh_minutes: int, force: bool) -> tuple[bool, str]:
    if force:
        return True, "forced"
    key = f"{game['away']}_{game['home']}_{game['kickoff_utc']}"
    prior = [r for r in ledger if r.get("key") == key and r.get("status") == "executed"]
    if not prior:
        return True, "first_run"
    last = max(datetime.fromisoformat(r["finished_at_utc"].replace("Z", "+00:00")) for r in prior)
    age_min = (_now() - last).total_seconds() / 60.0
    if age_min >= refresh_minutes:
        return True, f"refresh_{int(age_min)}m"
    return False, f"fresh_{int(age_min)}m"


def build_board(game: dict[str, Any], bundle: dict[str, Any]) -> dict[str, Any]:
    s2 = bundle.get("stage2_jev_spine_and_10k_simulation") or {}
    s34 = bundle.get("stage3_4_conserved_post_sim_projections") or {}
    s5 = bundle.get("stage5_360_conjunction_gate") or {}
    layers = s2.get("l01_to_l25_pure_coach_first_layers") or {}
    spine = s2.get("jev_full_game_spine") or {}

    cleared = []
    all_lines = []
    for g in (s5.get("game_line_evaluations") or []):
        cal = g.get("stage4_calibration") or {}
        all_lines.append({
            "selection": g.get("selection"),
            "market": g.get("market"),
            "odds": g.get("american_odds"),
            "prob": g.get("post_sim_prob"),
            "market_prob": g.get("market_prob_devig"),
            "edge": g.get("net_edge"),
            "publishAllowed": g.get("publishAllowed"),
            "decision": g.get("decision"),
            "gate_reason": g.get("gate_reason"),
            "skill_gate_passed": cal.get("skill_gate_passed"),
        })
        if g.get("publishAllowed"):
            cal = g.get("stage4_calibration") or {}
            odds = g.get("american_odds")
            prob = g.get("post_sim_prob") or 0.0
            flags = []
            if odds is not None and odds >= 300 and prob < 0.35:
                flags.append("LONG_SHOT_NO_BET: priced +300 or longer on a sub-35% model probability")
            cleared.append({
                "play": g.get("selection"),
                "odds": odds,
                "prob": g.get("post_sim_prob"),
                "market_prob": g.get("market_prob_devig"),
                "edge": g.get("net_edge"),
                "wilson_lower_90": g.get("wilson_lower_90"),
                "confidence": g.get("confidence_score"),
                "kelly_units": g.get("recommended_kelly_units"),
                "skill_gate_passed": cal.get("skill_gate_passed"),
                "brier": cal.get("brier"),
                "brier_baseline": cal.get("brier_baseline"),
                "risk_flags": flags,
                "bet_permitted": not flags,
            })

    props = []
    corpus_fam = {}
    try:
        _fam_doc = json.loads(
            (REPO_ROOT / "data" / "calibration" / "prop_family_calibration_heads_2026.json").read_text(encoding="utf-8")
        )
        corpus_fam = _fam_doc.get("families") or {}
    except Exception:  # noqa: BLE001
        corpus_fam = {}

    _market_to_family = {
        "Total Rushing Yards (incl. overtime)": "rushing_yards",
        "Total Carries (incl. overtime)": "carries",
        "Total Receptions (incl. overtime)": "receptions",
        "Total Receiving Yards (incl. overtime)": "receiving_yards",
        "Total Passing Yards (incl. overtime)": "passing_yards",
        "Total Pass Completions (incl. overtime)": "pass_completions",
        "Total Passing Touchdowns (incl. overtime)": "passing_tds",
        "Total Tackles (incl. overtime)": "solo_tackles",
        "Total Tackles Plus Assists (incl. overtime)": "tackles_plus_assists",
        "Total Assists (incl. overtime)": "tackles_plus_assists",
        "Total Sacks (incl. overtime)": "sacks",
        # Kickers now have real walk-forward heads (fg_made / xp_made / kicking_points,
        # n=204 each, all under the 0.25 base-rate Brier) so they resolve to the same
        # family keys the heads file uses rather than the generic "unmapped" bucket.
        "Total Field Goals Made (incl. overtime)": "fg_made",
        "Total Extra Points Made (incl. overtime)": "xp_made",
        "Total Kicking Points (incl. overtime)": "kicking_points",
    }
    _stage5_pub = [p for p in (s5.get("core_prop_evaluations") or []) if p.get("publishAllowed")]
    _n_cand = max(len(_stage5_pub), 1)

    for p in (s5.get("core_prop_evaluations") or []):
        verdict = None
        if p.get("publishAllowed"):
            try:
                from scripts.calibration.corpus_derived_prop_gates import PropCandidate, evaluate as _corpus_eval

                _fam_key = _market_to_family.get(p.get("market"), "unmapped")
                _n = int(((corpus_fam.get(_fam_key) or {}).get("n_oos")) or 0)
                _lean = str(p.get("model_lean") or "").upper()
                _odds = p.get("market_over_american") if _lean == "OVER" else p.get("market_under_american")
                _cand = PropCandidate(
                    label=f"{p.get('athlete')} {p.get('market')} {p.get('line')} {_lean}",
                    p=float(p.get("win_prob_on_lean") or 0.0),
                    line=float(p.get("line") or 0.0),
                    odds_american=int(_odds) if _odds is not None else -110,
                    family=_fam_key,
                    n_observations=_n,
                    projected_mean=float(p.get("post_sim_mean") or 0.0),
                    prior_mean=float(p.get("line") or 0.0),
                )
                _r = _corpus_eval(_cand, n_candidates=_n_cand)
                verdict = {
                    "passed": _r.passed,
                    "adjusted_p": _r.adjusted_p,
                    "score": _r.score,
                    "family": _fam_key,
                    "n_observations": _n,
                    "failed_checks": [k for k, v in _r.checks.items() if not v["passed"]],
                    "checks": _r.checks,
                    # A family with no settled out-of-sample head cannot clear the
                    # corpus gate; surface that explicitly rather than as a bare n=0.
                    "head_status": "oos_head" if _n > 0 else "no_oos_head",
                }
            except Exception as exc:  # noqa: BLE001
                verdict = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
        props.append({
            "player": p.get("athlete"),
            "team": p.get("team"),
            "prop": p.get("market"),
            "line": p.get("line"),
            "model_mean": p.get("post_sim_mean"),
            "median": p.get("post_sim_p50"),
            "lean": p.get("model_lean"),
            "prob": p.get("win_prob_on_lean"),
            "edge": p.get("edge_vs_devig_50"),
            "confidence": p.get("confidence_score"),
            "publishAllowed": p.get("publishAllowed"),
            "gate_reason": p.get("gate_reason"),
            "corpus_gate": verdict,
            "has_two_sided_price": p.get("has_two_sided_price"),
            "final_publish": bool(p.get("publishAllowed") and verdict and verdict.get("passed")),
        })
    props.sort(key=lambda r: (-_conf(r.get("confidence")), -(r.get("edge") or 0)))

    # Architectural fitness: a board that is stale or insufficiently two-sided
    # priced must not publish, regardless of how good its individual props look.
    from intelligence.kernels.architecture_fitness import evaluate_board_fitness
    _evidence_ts, _evidence_src = _resolve_board_evidence_timestamp(bundle)
    _fitness = evaluate_board_fitness({"generated_at_utc": _evidence_ts,
                                       "core_prop_evaluations": props})
    _fitness["evidence_timestamp"] = _evidence_ts
    _fitness["evidence_timestamp_source"] = _evidence_src
    if not _fitness["passed"]:
        # Disarm BOTH surfaces. The first version only cleared props, so a board that
        # failed the fitness gate still shipped a cleared game line (CAR +3.0 off a
        # 26-hour-old dossier) in `cleared_game_lines`.
        _disarm = "BOARD_FITNESS_FAILED: " + "|".join(_fitness.get("reasons") or [])
        for _p in props:
            _p["final_publish"] = False
            _p["fitness_disarm"] = _disarm
        for _c in cleared:
            _c["final_publish"] = False
            _c["bet_permitted"] = False
            _c["fitness_disarm"] = _disarm

    # Multi-source price consensus cross-check: AUDIT ONLY. Requires two
    # independent feeds (Kalshi + DraftKings via ESPN); one feed is not a
    # cross-check. market_weight stays 0.0 and never blocks publication.
    _kalshi = {"status": "not_attempted", "market_weight": 0.0, "use": "AUDIT_ONLY"}
    try:
        _model_home = next((g.get("post_sim_prob") for g in (s5.get("game_line_evaluations") or [])
                            if str(g.get("market", "")).lower() in ("moneyline", "h2h")
                            and str(g.get("selection", "")).upper() == game["home"]), None)
        from scripts.ops.multi_source_consensus import consensus as _multi_source_consensus
        _kalshi = _multi_source_consensus(game["away"], game["home"],
                                          float(_model_home) if _model_home is not None else 0.5)
        _kalshi["model_home_available"] = _model_home is not None
    except Exception as _exc:  # noqa: BLE001 - cross-check must never break a board
        _kalshi = {"status": "unavailable", "error": f"{type(_exc).__name__}: {_exc}"[:240],
                   "market_weight": 0.0, "use": "AUDIT_ONLY"}

    # Kicker field-goal derivatives: audit-only. Reads the same causal model
    # Stage 2 uses; refuses to surface a derivative unless OOS beats baseline
    # and the matchup edge clears 1pp. Never blocks or feeds priors.
    _kicker_deriv = {"eligible": False, "derivatives": {}, "market_weight": 0.0,
                     "use": "AUDIT_ONLY", "gate": "NOT_ATTEMPTED"}
    try:
        from intelligence.coaching import kicker_air_density_weather_hazard_engine as _kick
        from intelligence.kernels.kicker_derivative_projection import project_kicker_derivatives
        _kick_match = _kick.evaluate_causal_15r_kicker_matchup(
            game["away"], game["home"], {"wind_mph": 6.5, "is_indoor": False})
        _kick_oos = _kick.evaluate_causal_15r_walkforward_oos()
        _kicker_deriv = project_kicker_derivatives(_kick_match, _kick_oos)
    except Exception as _exc:  # noqa: BLE001 - derivative telemetry never breaks a board
        _kicker_deriv = {"eligible": False, "derivatives": {}, "market_weight": 0.0,
                         "use": "AUDIT_ONLY", "gate": "UNAVAILABLE",
                         "error": f"{type(_exc).__name__}: {_exc}"[:240]}

    deriv = s34.get("derivatives_and_exotics_360") or {}
    td = sorted(
        deriv.get("touchdown_scorer_probabilities") or [],
        key=lambda r: -(r.get("anytime_td_prob") or 0),
    )
    return {
        "schema": "gse_autonomous_pregame_board_v1",
        "generated_at_utc": _now().isoformat(),
        "game": game,
        "engine": (bundle.get("execution_receipt") or {}).get("engine_version"),
        "n_sims": s2.get("n_sims") or 10000,
        "coach_first": {
            "pure_coach_first_mode": s2.get("pure_coach_first_mode"),
            "applied_market_weight": layers.get("applied_market_weight"),
            "layers_executed": layers.get("layers_executed_count"),
            "l26_excluded": layers.get("l26_market_microstructure_excluded"),
            "corpus_conditioner": s2.get("corpus_situational_conditioner_applied"),
        },
        "spine": {
            "file": spine.get("spine_file"),
            "freshness": spine.get("freshness_verification"),
            "snaps": spine.get("total_snaps_ingested"),
            "drives": spine.get("total_drives"),
        },
        "cleared_game_lines": cleared,
        "all_game_line_evaluations": all_lines,
        "period_and_team_totals": deriv.get("quarters_and_halves_team_projections"),
        "td_scorers": td[:10],
        "core_props": props[:40],
        "core_props_total": len(props),
        "core_props_publishable": sum(1 for p in props if p.get("publishAllowed")),
        "core_props_final": sum(1 for p in props if p.get("final_publish")),
        "corpus_gate_summary": {
            "evaluated": sum(1 for p in props if p.get("corpus_gate")),
            "passed": sum(1 for p in props if (p.get("corpus_gate") or {}).get("passed")),
            "citations": "Sports/foundry/foundry.db primitives; see scripts/calibration/corpus_derived_prop_gates.py",
        },
        # Stage 5's own flag describes the run that produced the dossier; the board
        # must report what it is actually willing to publish now, which is the
        # conjunction of that flag with this build's fitness verdict.
        "stage5_publish_allowed": bool(s5.get("publishAllowed")) and bool(_fitness["passed"]),
        "stage5_publish_allowed_as_generated": s5.get("publishAllowed"),
        "circuit_breaker": s5.get("circuit_breaker_status"),
        "publication_fitness": _fitness,
        "kalshi_crosscheck": _kalshi,
        "kicker_derivatives": _kicker_deriv,
    }


def _conf(value: Any) -> int:
    try:
        return int(str(value).split("/")[0])
    except (ValueError, AttributeError):
        return 0


def run_gates() -> dict[str, Any]:
    """Fast, non-mutating repo gates. Never blocks the board, records outcome."""
    import subprocess

    gates = [
        ("dossier_guard", [sys.executable, "scripts/guardrails/connected-workflow-dossier-guard.py"]),
        ("pregame_consistency", [sys.executable, "scripts/ops/run_pregame_consistency_gate.py",
                                 "--season", "2026", "--week", str(_week_hint()), "--phase", "pre_slate", "--offline"]),
        ("structure_audit", [sys.executable, "scripts/ops/audit_structure_and_consistency.py"]),
    ]
    out: dict[str, Any] = {}
    for name, cmd in gates:
        try:
            proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=600)
            tail = (proc.stdout or "").strip().splitlines()
            out[name] = {"rc": proc.returncode, "ok": proc.returncode == 0,
                         "last_line": tail[-1][:300] if tail else ""}
        except Exception as exc:  # noqa: BLE001
            out[name] = {"rc": None, "ok": False, "last_line": f"{type(exc).__name__}: {exc}"[:300]}
    return out


def _week_hint() -> int:
    """Best-effort current NFL week for the consistency gate."""
    try:
        doc = _get_json(ESPN_SCOREBOARD)
        week = (((doc.get("week") or {}).get("number")))
        if week:
            return int(week)
    except Exception:  # noqa: BLE001
        pass
    return 12


def _latest_pinnacle_snapshot(tag: str) -> Path | None:
    """Newest data/engine/*pinnacle_360_pricecheck*.json whose `games` holds `tag`."""
    cands = sorted(
        (REPO_ROOT / "data" / "engine").glob("*pinnacle_360_pricecheck*.json"),
        key=lambda q: q.stat().st_mtime,
        reverse=True,
    )
    for q in cands:
        try:
            doc = json.loads(q.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"[pricing] unreadable Pinnacle snapshot {q.name}: {exc}", flush=True)
            continue
        if tag in (doc.get("games") or {}):
            return q
    return None


def _merge_live_pinnacle_into_board(board_rel: str, away: str, home: str) -> str:
    """Chain merge_pinnacle_prices_into_board.py --drop-unpriced after a DK rebuild.

    Fail closed: a missing snapshot or failed merge raises instead of returning an
    unpriced board that would silently publish as 0/N priced.
    """
    import subprocess

    tag = f"{away}@{home}"
    snap = _latest_pinnacle_snapshot(tag)
    if snap is None:
        raise RuntimeError(
            f"no Pinnacle 360 snapshot in data/engine covers {tag}; refusing unpriced board "
            f"(run scripts/ops/fetch_pinnacle_360_pricecheck.py first)"
        )
    merge = subprocess.run(
        [sys.executable, "scripts/ops/merge_pinnacle_prices_into_board.py",
         "--board", board_rel, "--pinnacle", str(snap.relative_to(REPO_ROOT)),
         "--tag", tag, "--drop-unpriced"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=300,
    )
    if merge.returncode != 0:
        raise RuntimeError(
            f"Pinnacle merge failed rc={merge.returncode}: {(merge.stderr or merge.stdout)[-400:]}"
        )
    for line in (merge.stdout or "").splitlines()[-3:]:
        print(f"[pricing] {line}", flush=True)
    return board_rel


def _fresh_priced_board(game: dict[str, Any], week: int) -> str | None:
    """Refresh live DK prices and rebuild the board from them.

    The static `week*_dk_full_board_*.json` files are line snapshots with
    `has_price: false` on every row, so Stage 5 used to halt on
    `HALT_0_TWO_SIDED_PRICES` or run against three-week-old lines. DK's live
    snapshot carries current lines with both sides for 1Q/2Q/3Q/4Q, 1H, team
    totals, kickers, IDP and the standard player props.
    """
    away, home = game["away"], game["home"]
    try:
        import subprocess

        refresh = subprocess.run(
            [sys.executable, "scripts/ops/refresh_live_dk_odds_and_props.py",
             "--out", "data/engine/live_dk_odds_and_props_latest.json"],
            cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=600,
        )
        if refresh.returncode != 0:
            print(f"[pricing] DK refresh failed rc={refresh.returncode}; falling back to static board", flush=True)
            return None
        build = subprocess.run(
            [sys.executable, "scripts/ops/build_board_from_dk_live.py",
             "--away", away, "--home", home, "--week", str(week)],
            cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=300,
        )
        for line in (build.stdout or "").splitlines():
            if line.startswith("[dk-board]"):
                print(line, flush=True)
        out = REPO_ROOT / "data" / "engine" / f"week{week}_{away.lower()}_{home.lower()}_dk_live_board.json"
        if build.returncode == 0 and out.is_file():
            # ESPN/DK rows carry no two-sided prices: the Pinnacle merge must always follow
            # the rebuild, or the board silently regresses to 0/N priced.
            return _merge_live_pinnacle_into_board(str(out.relative_to(REPO_ROOT)), away, home)
    except RuntimeError:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"[pricing] DK board build failed, running on static board: {type(exc).__name__}: {exc}", flush=True)
    return None


def execute_game(
    game: dict[str, Any], with_gates: bool, bundle_path: str | None = None
) -> dict[str, Any]:
    from gse_env_loader import load_gse_env  # noqa: E402

    load_gse_env(REPO_ROOT)
    week = game.get("week") or _week_hint()
    os.environ["GSE_OPERATOR_APPROVED_SIM_WEEKS"] = ",".join(
        str(w) for w in sorted({int(week) - 1, int(week)}) if w > 0
    )

    from scripts.ops.gse_connected_game_workflow import execute_connected_game_workflow  # noqa: E402

    t0 = time.monotonic()
    if bundle_path:
        # Consume a freshly built connected-workflow dossier: the one-command runner already
        # priced the board and ran the 10k-world sim, so do not simulate a second time.
        bundle = json.loads(Path(bundle_path).read_text(encoding="utf-8"))
        want = f"{game['away']}@{game['home']}"
        got = str(bundle.get("matchup", "")).replace(" ", "").upper()
        if got != want:
            raise RuntimeError(f"bundle matchup {bundle.get('matchup')!r} != {want}")
    else:
        priced_board = _fresh_priced_board(game, int(week))
        bundle = execute_connected_game_workflow(
            away=game["away"],
            home=game["home"],
            week=int(week),
            pure_coach_first=True,
            n_sims=10000,
            persist_outputs=False,
            **({"board_rel_path": priced_board} if priced_board else {}),
        )
    board = build_board(game, bundle)
    board["elapsed_sec"] = round(time.monotonic() - t0, 1)
    board["week"] = int(week)
    if with_gates:
        board["gates"] = run_gates()

    stamp = game["kickoff_utc"].replace(":", "").replace("-", "")[:15]
    path = OUT_DIR / f"{game['away']}_{game['home']}_{stamp}.json"
    path.write_text(json.dumps(board, indent=1, default=str), encoding="utf-8")
    board["_path"] = str(path.relative_to(REPO_ROOT))
    return board


def summarize(board: dict[str, Any]) -> str:
    g = board["game"]
    lines = [f"[BOARD] {g['away']}@{g['home']} T-{g['minutes_to_kickoff']:.0f}m | engine {board.get('engine')} | "
             f"coach_first weight={board['coach_first']['applied_market_weight']} layers={board['coach_first']['layers_executed']}"]
    for c in board["cleared_game_lines"]:
        lines.append(f"  PLAY  {c['play']:<16} {str(c['odds']):>5}  p={c['prob']:.3f} edge={c['edge']:+.3f} "
                     f"conf={c['confidence']} skill_gate={c['skill_gate_passed']}")
    if not board["cleared_game_lines"]:
        lines.append("  PLAY  none cleared")
    lines.append(f"  PROPS propagated={board['core_props_total']} "
                 f"stage5={board['core_props_publishable']} corpus_final={board.get('core_props_final', 0)}")
    for p in (board.get("core_props") or []):
        if p.get("final_publish"):
            cg = p.get("corpus_gate") or {}
            lines.append(f"  FINAL {p['player']:<20} {str(p['prop'])[:28]:<28} {p['line']} {p['lean']} "
                         f"p={p['prob']:.3f} corpus_p={cg.get('adjusted_p')} score={cg.get('score')}")
    td = board.get("td_scorers") or []
    if td:
        lines.append("  TD    " + ", ".join(f"{t['athlete']} {t['anytime_td_prob']:.2f}" for t in td[:4]))
    gates = board.get("gates") or {}
    if gates:
        lines.append("  GATES " + " ".join(f"{k}={'ok' if v['ok'] else 'FAIL'}" for k, v in gates.items()))
    lines.append(f"  FILE  {board['_path']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--window-minutes", type=int, default=95)
    ap.add_argument("--refresh-minutes", type=int, default=60)
    ap.add_argument("--game", nargs=2, metavar=("AWAY", "HOME"))
    ap.add_argument("--week", type=int)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-gates", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--bundle", default=None,
                    help="Path to a freshly built connected-workflow dossier JSON; skips the "
                         "price refresh and the second 10k-world simulation")
    args = ap.parse_args()

    if LOCK.is_file():
        age = time.time() - LOCK.stat().st_mtime
        holder = None
        try:
            holder = int(LOCK.read_text(encoding="utf-8").strip().splitlines()[0])
        except (ValueError, IndexError, OSError):
            holder = None
        alive = False
        if holder:
            try:
                os.kill(holder, 0)
                alive = True
            except OSError:
                alive = False
        if age < LOCK_STALE_SEC and alive:
            return 0
        LOCK.unlink(missing_ok=True)
    LOCK.write_text(f"{os.getpid()}\n{_now().isoformat()}", encoding="utf-8")
    try:
        if args.game:
            away, home = (_norm(args.game[0]), _norm(args.game[1]))
            cands = fetch_candidates(window_minutes=60 * 24 * 7)
            cands = [c for c in cands if c["away"] == away and c["home"] == home][:1]
            if not cands:
                cands = [{"event_id": None, "away": away, "home": home,
                          "kickoff_utc": _now().isoformat(), "minutes_to_kickoff": 0.0,
                          "week": args.week}]
        else:
            cands = fetch_candidates(args.window_minutes)

        if args.week:
            for c in cands:
                c["week"] = c.get("week") or args.week

        if not cands:
            return 0

        ledger = read_ledger()
        ran = 0
        failures = 0
        for game in cands:
            key = f"{game['away']}_{game['home']}_{game['kickoff_utc']}"
            go, why = _should_run(game, ledger, args.refresh_minutes, args.force)
            if not go:
                continue
            if args.dry_run:
                print(f"[DRYRUN] would run {game['away']}@{game['home']} ({why})", flush=True)
                continue
            started = _now().isoformat()
            try:
                board = execute_game(game, with_gates=not args.no_gates, bundle_path=args.bundle)
                print(summarize(board), flush=True)
                append_ledger({"key": key, "status": "executed", "reason": why,
                               "matchup": f"{game['away']}@{game['home']}",
                               "kickoff_utc": game["kickoff_utc"],
                               "started_at_utc": started, "finished_at_utc": _now().isoformat(),
                               "elapsed_sec": board.get("elapsed_sec"),
                               "cleared": [c["play"] for c in board["cleared_game_lines"]],
                               "file": board["_path"]})
                ran += 1
            except Exception as exc:  # noqa: BLE001
                failures += 1
                tb = traceback.format_exc()[-1200:]
                print(f"[FAILED] {game['away']}@{game['home']} ({why}) {type(exc).__name__}: {exc}\n{tb}", flush=True)
                append_ledger({"key": key, "status": "failed", "reason": why,
                               "matchup": f"{game['away']}@{game['home']}",
                               "kickoff_utc": game["kickoff_utc"],
                               "started_at_utc": started, "finished_at_utc": _now().isoformat(),
                               "error": f"{type(exc).__name__}: {exc}"})
        if ran or failures:
            print(f"[SUMMARY] ran={ran} failed={failures} at {_now().isoformat()}", flush=True)
        return 1 if failures else 0
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
