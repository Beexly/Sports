"""Generate weekly pre-kickoff third-party leaderboard submission packets.

Enforces two strict lanes so Galaxy Sports Edge builds verifiable public
track-record discovery without leaking paid member picks before kickoff:
  1. SEALED_PREKICKOFF_MODEL_BOARD: team ratings & matchup slate for
     The Prediction Tracker, NFL Pickwatch, Cappers Monitor, and Covers.
  2. PUBLIC_FREE_SHOWCASE_ONLY: Betstamp & Action Network receive ONLY
     explicitly eligible free showcase plays (fail-closed zero-leak filter).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import shutil
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PAID_OR_RESTRICTED_TIERS = frozenset({"paid", "pro", "premium", "member", "vip", "sniper"})
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PLAYBOOK_PATH = REPO_ROOT / "docs" / "ops" / "THIRD_PARTY_LEADERBOARD_VERIFICATION_PLAYBOOK_2026-12-02.md"


def _ascii(text: Any) -> str:
    """Normalize text to strict 7-bit ASCII without em-dashes or smart punctuation."""
    return (
        str(text or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def build_utm_funnel_url(utm_source: str, path: str = "/record") -> str:
    """Return canonical UTM-tagged backlink pointing to galaxysportsedge.com."""
    clean_source = urllib.parse.quote(str(utm_source or "").strip().lower(), safe="_-")
    clean_path = "/" + str(path or "/record").lstrip("/")
    if not clean_source:
        raise ValueError("utm_source must be non-empty")
    return (
        f"https://www.galaxysportsedge.com{clean_path}"
        f"?utm_source={clean_source}&utm_medium=leaderboard&utm_campaign=verified_record"
    )


def filter_free_showcase_picks(
    candidates: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fail-closed paywall guard blocking every non-free, unapproved, or PASS row."""
    eligible: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []

    for idx, row in enumerate(candidates):
        if not isinstance(row, dict):
            blocked.append({"index": idx, "reason": "invalid_row_type"})
            continue

        tier_l = str(row.get("tier") or "").strip().lower()
        is_free_flagged = tier_l == "free" or row.get("public_free_showcase") is True

        if row.get("paywalled") is True:
            blocked.append({
                "id": _ascii(row.get("id") or f"row-{idx}"),
                "tier": _ascii(row.get("tier") or ""),
                "reason": "paywalled_flag_set",
            })
            continue

        if tier_l in PAID_OR_RESTRICTED_TIERS or not is_free_flagged:
            blocked.append({
                "id": _ascii(row.get("id") or f"row-{idx}"),
                "tier": _ascii(row.get("tier") or ""),
                "reason": "paid_or_non_free_tier",
            })
            continue

        if row.get("publish_allowed") is not True:
            blocked.append({
                "id": _ascii(row.get("id") or f"row-{idx}"),
                "tier": _ascii(row.get("tier") or ""),
                "reason": "stage5_gate_not_cleared",
            })
            continue

        eligible.append({
            "id": _ascii(row.get("id") or f"free-{len(eligible) + 1}"),
            "game_id": _ascii(row.get("game_id") or ""),
            "matchup": _ascii(row.get("matchup") or ""),
            "market": _ascii(row.get("market") or ""),
            "selection": _ascii(row.get("selection") or ""),
            "odds": _ascii(row.get("odds") or ""),
            "units": row.get("units", 1.0),
            "tier": "free",
            "publish_allowed": True,
            "paywalled": False,
        })

    return eligible, blocked


def _clean_dad_test_label(text: Any) -> str:
    clean = _ascii(text)
    clean = clean.replace("GROUND & CLOCK CONTROL", "RUN-FIRST BALL CONTROL")
    clean = clean.replace("GRIND PACE", "SLOW, PHYSICAL PACE")
    return clean


def load_week_blueprints(blueprints_dir: Path) -> list[dict[str, Any]]:
    """Load sorted Week N game blueprints and derive deterministic model ratings."""
    if not blueprints_dir.is_dir():
        raise FileNotFoundError(f"Blueprints directory not found: {blueprints_dir}")

    rows: list[dict[str, Any]] = []
    for bp_path in sorted(blueprints_dir.glob("*_blueprint.json")):
        raw = json.loads(bp_path.read_text(encoding="utf-8"))
        away = _ascii(raw["away"])
        home = _ascii(raw["home"])
        away_off = float(raw["away_off_grade"])
        away_def = float(raw["away_def_grade"])
        home_off = float(raw["home_off_grade"])
        home_def = float(raw["home_def_grade"])

        away_comp = round((away_off + away_def) / 2.0, 1)
        home_comp = round((home_off + home_def) / 2.0, 1)
        edge = round(home_comp - away_comp, 1)

        quarters = raw.get("quarters") or {}
        hidden_edges = raw.get("hidden_edges") or {}
        away_off_avg = sum(float(x) for x in (quarters.get("away_scored") or [5.5, 5.5, 5.5, 5.5]))
        home_def_avg = sum(float(x) for x in (quarters.get("home_allowed") or [5.5, 5.5, 5.5, 5.5]))
        home_off_avg = sum(float(x) for x in (quarters.get("home_scored") or [5.5, 5.5, 5.5, 5.5]))
        away_def_avg = sum(float(x) for x in (quarters.get("away_allowed") or [5.5, 5.5, 5.5, 5.5]))
        crowd_idx = float(hidden_edges.get("crowd_noise_idx") or 0.0)
        hfa_pts = round(1.5 + max(-0.5, min(1.5, crowd_idx * 0.5)), 2)

        proj_away_pts = round(max(10.0, (away_off_avg + home_def_avg) / 2.0 - hfa_pts / 2.0), 1)
        proj_home_pts = round(max(10.0, (home_off_avg + away_def_avg) / 2.0 + hfa_pts / 2.0), 1)
        proj_total = round(proj_away_pts + proj_home_pts, 1)
        proj_home_margin = round(proj_home_pts - proj_away_pts, 1)
        proj_home_spread = round(-proj_home_margin, 1)
        lean = home if proj_home_margin >= 0 else away

        chaos = raw.get("chaos") or {}
        weather = raw.get("weather") or {}
        rows.append({
            "game_id": _ascii(raw["game_id"]),
            "week": int(raw["week"]),
            "away_team": away,
            "home_team": home,
            "away_name": _ascii(raw.get("away_name") or away),
            "home_name": _ascii(raw.get("home_name") or home),
            "kickoff_label": _ascii(raw.get("date_line") or f"Week {raw['week']}"),
            "away_composite_grade": away_comp,
            "home_composite_grade": home_comp,
            "home_rating_edge": edge,
            "proj_away_pts": proj_away_pts,
            "proj_home_pts": proj_home_pts,
            "proj_total": proj_total,
            "proj_home_spread": proj_home_spread,
            "model_lean": lean,
            "chaos_score": int(chaos.get("score", 50)),
            "archetype": _clean_dad_test_label(raw.get("archetype") or "BALANCED MATCHUP"),
            "roof_label": _ascii(weather.get("roof_label") or "OUTDOOR"),
            "lane": "SEALED_PREKICKOFF_MODEL_BOARD",
        })
    return rows


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_candidate_picks(free_picks_json: Path | None) -> list[dict[str, Any]]:
    if free_picks_json is None or not free_picks_json.is_file():
        return []
    raw = json.loads(free_picks_json.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        items = raw.get("picks") or raw.get("candidates") or []
    elif isinstance(raw, list):
        items = raw
    else:
        return []
    return list(items)


def _render_prediction_tracker_csv(games: list[dict[str, Any]]) -> str:
    buf = io.StringIO(newline="")
    fields = [
        "game_id",
        "week",
        "away_team",
        "home_team",
        "kickoff_label",
        "away_composite_grade",
        "home_composite_grade",
        "home_rating_edge",
        "proj_away_pts",
        "proj_home_pts",
        "proj_home_spread",
        "proj_total",
        "model_lean",
        "chaos_score",
        "archetype",
        "roof_label",
        "lane",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for g in games:
        writer.writerow({k: g[k] for k in fields})
    return _ascii(buf.getvalue())


def _render_prediction_tracker_txt(week: int, games: list[dict[str, Any]]) -> str:
    funnel = build_utm_funnel_url("prediction_tracker")
    lines = [
        f"GALAXY SPORTS EDGE -- WEEK {week} NFL COMPUTER MODEL SUBMISSION",
        "Model Name: Galaxy Sports Edge",
        f"Funnel URL: {funnel}",
        "Lane: SEALED_PREKICKOFF_MODEL_BOARD (predicted scores, home spread, total prior to kickoff)",
        "",
        f"{'GAME_ID':<16} {'MATCHUP':<10} {'SCORE_PROJ':<13} {'HOME_SPRD':>9} {'TOTAL':>6} {'LEAN':<5} {'GRD(A/H)':<11} {'CHAOS':>5}",
        "-" * 86,
    ]
    for g in games:
        matchup = f"{g['away_team']}@{g['home_team']}"
        score_proj = f"{g['proj_away_pts']:.1f}-{g['proj_home_pts']:.1f}"
        grades = f"{g['away_composite_grade']:.1f}/{g['home_composite_grade']:.1f}"
        lines.append(
            f"{g['game_id']:<16} {matchup:<10} {score_proj:<13} "
            f"{g['proj_home_spread']:>+9.1f} {g['proj_total']:>6.1f} {g['model_lean']:<5} "
            f"{grades:<11} {g['chaos_score']:>5d}"
        )
    lines.append("")
    return _ascii("\n".join(lines))


def _render_sealed_monitors_md(week: int, games: list[dict[str, Any]]) -> str:
    pt_url = build_utm_funnel_url("prediction_tracker")
    pw_url = build_utm_funnel_url("nfl_pickwatch")
    cm_url = build_utm_funnel_url("cappers_monitor")
    cov_url = build_utm_funnel_url("covers_king")
    lines = [
        f"# Week {week} Sealed Pre-Kickoff Monitors & Model Boards",
        "",
        "Handle across all platforms: `GalaxySportsEdge`",
        "Policy: `SEALED_PREKICKOFF_MODEL_BOARD` (hide or hold pending plays until kickoff; zero paid member tickets exported).",
        "",
        "## Platform Checklists & UTM Bio Links",
        f"- **The Prediction Tracker:** Submit `prediction_tracker_week{week}.csv` or `.txt` -> Bio URL: `{pt_url}`",
        f"- **NFL Pickwatch:** Lock weekly Straight-Up & ATS leans before Thursday kickoff -> Bio URL: `{pw_url}`",
        f"- **Cappers Monitor (Monitoring-Only):** Submit pre-kickoff plays (`available later` until game time) -> Bio URL: `{cm_url}`",
        f"- **Covers King of Covers:** Lock free contest picks under `GalaxySportsEdge` -> Bio URL: `{cov_url}`",
        "",
        "## Pre-Kickoff Model Projections Summary",
        "",
        "| Game ID | Matchup | Proj Score (A-H) | Home Spread | Proj Total | Model Lean | Chaos | Environment |",
        "| :--- | :--- | :---: | ---: | ---: | :---: | ---: | :--- |",
    ]
    for g in games:
        score_proj = f"{g['proj_away_pts']:.1f} - {g['proj_home_pts']:.1f}"
        lines.append(
            f"| `{g['game_id']}` | {g['away_team']} @ {g['home_team']} | {score_proj} | "
            f"{g['proj_home_spread']:+.1f} | {g['proj_total']:.1f} | "
            f"**{g['model_lean']}** | {g['chaos_score']} | {g['roof_label']} |"
        )
    lines.append("")
    return _ascii("\n".join(lines))


def _render_free_showcase_md(
    week: int,
    payload: dict[str, Any],
) -> str:
    betstamp_url = build_utm_funnel_url("betstamp")
    action_url = build_utm_funnel_url("action_network")
    lines = [
        f"# Week {week} Open Social Tracker Free Showcase (Zero Paywall Leaks)",
        "",
        f"- Status: `{payload['status']}`",
        f"- Eligible Free Showcase Plays: `{payload['eligible_count']}`",
        f"- Blocked Paid / Gate-Failed Rows: `{payload['blocked_paid_count']}`",
        f"- Paywall Leak Count: `{payload['paywall_leak_count']}`",
        "",
        "## Bio Funnel Links (Betstamp & Action Network)",
        f"- **Betstamp Bio (`GalaxySportsEdge`):** `{betstamp_url}`",
        f"- **Action Network Bio (`myaction.app/GalaxySportsEdge`):** `{action_url}`",
        "",
    ]
    if payload["eligible_count"] == 0:
        lines.append(
            "No plays are staged here because zero candidates passed BOTH `tier == free` / `public_free_showcase == True` AND `publish_allowed == True`. Zero paid picks leaked."
        )
    else:
        lines.extend(["## Eligible Free Showcase Plays", ""])
        for p in payload["eligible_plays"]:
            lines.append(
                f"- `{p['game_id']}` {p['matchup']}: {p['market']} -> **{p['selection']}** ({p['odds']})"
            )
    lines.append("")
    return _ascii("\n".join(lines))


def generate_packet(
    *,
    week: int,
    blueprints_dir: Path,
    out_dir: Path,
    downloads_dir: Path | None = None,
    free_picks_json: Path | None = None,
    playbook_path: Path | None = None,
) -> dict[str, Any]:
    """Generate all Week N third-party leaderboard submission artifacts cleanly."""
    games = load_week_blueprints(blueprints_dir)
    if not games:
        raise ValueError(f"No *_blueprint.json files found in {blueprints_dir}")

    candidates = _load_candidate_picks(free_picks_json)
    eligible, blocked = filter_free_showcase_picks(candidates)
    showcase_status = (
        "READY_FREE_SHOWCASE_ONLY"
        if eligible
        else "HOLD_ZERO_FREE_SHOWCASE_PLAYS_NO_PAYWALL_LEAK"
    )
    showcase_payload: dict[str, Any] = {
        "schema": "gse_free_showcase_social_v1",
        "week": week,
        "lane": "PUBLIC_FREE_SHOWCASE_ONLY",
        "status": showcase_status,
        "eligible_count": len(eligible),
        "blocked_paid_count": len(blocked),
        "paywall_leak_count": 0,
        "bio_funnel_urls": {
            "betstamp": build_utm_funnel_url("betstamp"),
            "action_network": build_utm_funnel_url("action_network"),
        },
        "eligible_plays": eligible,
        "blocked_summary": blocked,
    }

    readme_txt = _ascii("\n".join([
        f"================================================================================",
        f"WARNING -- HOLD BEFORE EMAILING TO THIRD-PARTY LEADERBOARDS (WEEK {week})",
        f"================================================================================",
        "Status: PRE_5STAGE_SEASON_BASELINE_HOLD_UNTIL_WED_INJURY_AND_ODDS_RUN",
        "",
        "DO NOT submit prediction_tracker_week13.csv/.txt or lock picks yet if",
        "Wednesday injuries, live consensus market odds, and the 5-stage + snap-by-snap",
        "simulation have NOT finished for Week 13 (e.g. TNF KC @ LA).",
        "",
        "Current CSV/TXT scores reflect pre-slate team quarter-scoring baselines.",
        "Once Wednesday injuries + live market odds complete and re-export runs:",
        "  1. Claim GalaxySportsEdge handle on Cappers Monitor, Covers, NFL Pickwatch.",
        "  2. Email prediction_tracker_week13.csv/.txt to The Prediction Tracker.",
        "  3. Keep Betstamp & Action Network strictly on free_showcase_social_week13.json",
        "     (zero paid member picks exported; paywall_leak_count = 0).",
        "",
    ]))

    out_dir.mkdir(parents=True, exist_ok=True)
    files_to_write = {
        "README_START_HERE.txt": readme_txt,
        f"prediction_tracker_week{week}.csv": _render_prediction_tracker_csv(games),
        f"prediction_tracker_week{week}.txt": _render_prediction_tracker_txt(week, games),
        f"sealed_monitors_week{week}.md": _render_sealed_monitors_md(week, games),
        f"free_showcase_social_week{week}.json": _ascii(json.dumps(showcase_payload, indent=2)) + "\n",
        f"free_showcase_social_week{week}.md": _render_free_showcase_md(week, showcase_payload),
    }

    artifact_digests: dict[str, dict[str, Any]] = {}
    for fname, content in files_to_write.items():
        fpath = out_dir / fname
        fpath.write_text(content, encoding="utf-8", newline="\n")
        artifact_digests[fname] = {
            "bytes": fpath.stat().st_size,
            "sha256": _sha256_file(fpath),
        }

    if playbook_path is not None and playbook_path.is_file():
        pb_copy = out_dir / playbook_path.name
        shutil.copy2(playbook_path, pb_copy)
        artifact_digests[playbook_path.name] = {
            "bytes": pb_copy.stat().st_size,
            "sha256": _sha256_file(pb_copy),
        }

    manifest: dict[str, Any] = {
        "schema": "gse_leaderboard_submission_packet_v1",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "week": week,
        "baseline_status": "PRE_5STAGE_SEASON_BASELINE_HOLD_UNTIL_WED_INJURY_AND_ODDS_RUN",
        "games_count": len(games),
        "free_showcase_eligible_count": len(eligible),
        "blocked_paid_count": len(blocked),
        "paywall_leak_count": 0,
        "draft_only": True,
        "out_dir": str(out_dir),
        "downloads_dir": str(downloads_dir) if downloads_dir else None,
        "artifacts": artifact_digests,
    }
    manifest_path = out_dir / "leaderboard_packet_manifest.json"
    manifest_path.write_text(_ascii(json.dumps(manifest, indent=2)) + "\n", encoding="utf-8", newline="\n")

    if downloads_dir is not None:
        downloads_dir.mkdir(parents=True, exist_ok=True)
        for src in out_dir.iterdir():
            if src.is_file():
                shutil.copy2(src, downloads_dir / src.name)

    return {**manifest, "manifest_path": str(manifest_path)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate third-party leaderboard submission kit")
    parser.add_argument("--week", type=int, default=13)
    parser.add_argument("--blueprints-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--downloads-dir", type=Path, default=None)
    parser.add_argument("--free-picks-json", type=Path, default=None)
    parser.add_argument("--playbook-path", type=Path, default=DEFAULT_PLAYBOOK_PATH)
    args = parser.parse_args()

    bp_dir = args.blueprints_dir or (REPO_ROOT / "reports" / "game-blueprints" / f"week{args.week}")
    out_dir = args.out_dir or (REPO_ROOT / "reports" / "leaderboard-submissions" / f"week{args.week}")
    manifest = generate_packet(
        week=args.week,
        blueprints_dir=bp_dir,
        out_dir=out_dir,
        downloads_dir=args.downloads_dir,
        free_picks_json=args.free_picks_json,
        playbook_path=args.playbook_path,
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
