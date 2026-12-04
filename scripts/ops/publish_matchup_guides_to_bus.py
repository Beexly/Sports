"""Publish lightweight zero-binary GSE visual matchup guide manifests to agent-bus for Motif/Muse."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

DEFAULT_BUS_ROOT = Path(r"C:\Users\Garrett\agent-bus")
DEFAULT_WT_ROOT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")


def _clean_ascii(text: str) -> str:
    return (
        str(text or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def build_bus_handoff_packet(
    manifest_data: dict[str, Any],
    *,
    exports_dir: str,
    source_manifest_path: str,
) -> dict[str, Any]:
    """Build zero-binary agent-bus packet referencing Downloads/local artifacts and fail-closed gates."""
    week = int(manifest_data.get("week") or 13)
    games_out: list[dict[str, Any]] = []
    for g in manifest_data.get("games", []):
        games_out.append(
            {
                "game_id": _clean_ascii(g["game_id"]),
                "matchup": _clean_ascii(g["matchup"]),
                "kickoff_label": _clean_ascii(g.get("kickoff_label", "")),
                "chaos_score": int(g.get("chaos_score") or 50),
                "artifacts": {
                    "pdf_path": _clean_ascii(str(Path(exports_dir) / str(g["pdf_file"]))) if g.get("pdf_file") else None,
                    "page1_png_path": _clean_ascii(str(Path(exports_dir) / str(g["page1_png"]))) if g.get("page1_png") else None,
                    "social_x_png_path": _clean_ascii(str(Path(exports_dir) / str(g["social_x_png"]))) if g.get("social_x_png") else None,
                    "pdf_sha256": g.get("pdf_sha256"),
                    "page1_png_sha256": g.get("page1_png_sha256"),
                    "social_x_png_sha256": g.get("social_x_png_sha256"),
                },
                "x_root_caption": _clean_ascii(g.get("x_root_caption", "")),
                "x_reply_cta": _clean_ascii(g.get("x_reply_cta", "")),
                "ig_caption": _clean_ascii(g.get("ig_caption", "")),
                "reel_storyboard": [_clean_ascii(step) for step in g.get("reel_storyboard", [])],
            }
        )

    return {
        "schema": "gse_agent_bus_matchup_guides_handoff_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "week": week,
        "count": len(games_out),
        "exports_dir": _clean_ascii(exports_dir),
        "source_manifest_path": _clean_ascii(source_manifest_path),
        "publish_gate": {
            "mute_bot": True,
            "draft_only": True,
            "muse_x_publish_approved": False,
            "requires_owner_flip": True,
            "root_tweet_links_allowed": False,
            "binary_git_blobs_allowed": False,
        },
        "target_agents": ["motif", "muse"],
        "recommended_cadence_local_ct": [
            "Tue 07:15 CT -- Full-slate Week preview + top Surprise Risk game",
            "Thu 16:45 CT -- Thursday Night Football matchup card + weather lock",
            "Sun 10:45 CT -- Sunday early slate + SNF/MNF visual cards",
        ],
        "games": games_out,
    }


def render_motif_muse_brief_md(packet: dict[str, Any]) -> str:
    week = int(packet["week"])
    lines = [
        f"# Motif / Muse Handoff -- NFL Week {week} Visual Matchup Guides",
        "",
        f"Generated UTC: `{packet['generated_at_utc']}`",
        f"Machine Inbox Payload: `bus/gse/inbox/matchup_guides_latest.json` (`{packet['count']}` games)",
        f"Local High-Res Export Folder: `{packet['exports_dir']}`",
        "",
        "## Rules Before Scheduling / Dispatching",
        "1. **Fail-Closed Gate Preserved:** `publish_gate.mute_bot=true`, `draft_only=true`, `muse_x_publish_approved=false`. Prepare scheduled drafts cleanly, but DO NOT publish live until Garrett flips the approval env/gate.",
        "2. **Zero External Links in Root X Posts:** Attach `{game_id}_social_x_16x9.png` (1200x675) + `x_root_caption` ONLY on the root post. Put `x_reply_cta` (`https://www.galaxysportsedge.com/packages`) in the self-reply.",
        "3. **No Paywall Leaks / No Jargon:** Every card + caption contains public environment & film telemetry only -- official picks, `1Q/1H` tickets, player props, and SGP legs stay behind `/packages`.",
        "4. **Zero Binaries in `agent-bus`:** Read PNG/PDF binaries directly from `exports_dir` or synced cloud/R2 URLs; never commit `.png`/`.pdf` blobs into `Beexly/agent-bus`.",
        "",
        "## Week Schedule Snapshot",
        "",
        "| Game ID | Matchup | Kickoff | Surprise Risk | X Image (`1200x675`) | 1-Page PDF |",
        "| :--- | :--- | :--- | :---: | :--- | :--- |",
    ]
    for g in packet["games"]:
        art = g["artifacts"]
        sx_name = Path(art["social_x_png_path"]).name if art.get("social_x_png_path") else "-"
        pdf_name = Path(art["pdf_path"]).name if art.get("pdf_path") else "-"
        kick_cell = g["kickoff_label"].replace("|", "/")
        lines.append(
            f"| `{g['game_id']}` | {g['matchup']} | {kick_cell} | {g['chaos_score']}/100 | `{sx_name}` | `{pdf_name}` |"
        )
    lines.append("")
    return _clean_ascii("\n".join(lines))


def publish_manifest_to_bus(
    manifest_path: Path,
    *,
    bus_root: Path = DEFAULT_BUS_ROOT,
    exports_dir: str,
) -> dict[str, str]:
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    packet = build_bus_handoff_packet(
        manifest_data,
        exports_dir=exports_dir,
        source_manifest_path=str(manifest_path),
    )

    inbox_json = bus_root / "bus" / "gse" / "inbox" / "matchup_guides_latest.json"
    inbox_json.parent.mkdir(parents=True, exist_ok=True)
    inbox_json.write_text(json.dumps(packet, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

    brief_md = bus_root / "sports" / "motif-muse-matchup-guides-handoff.md"
    brief_md.parent.mkdir(parents=True, exist_ok=True)
    brief_md.write_text(render_motif_muse_brief_md(packet), encoding="ascii")

    return {
        "inbox_json": str(inbox_json),
        "brief_md": str(brief_md),
        "week": str(packet["week"]),
        "count": str(packet["count"]),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Publish zero-binary matchup guide handoff to agent-bus")
    ap.add_argument(
        "--manifest",
        default=str(DEFAULT_WT_ROOT / "reports" / "redline-briefings" / "week13" / "social_manifest.json"),
    )
    ap.add_argument("--exports-dir", default=r"C:\Users\Garrett\Downloads\GSE-Week13-Visual-Matchup-Guides")
    ap.add_argument("--bus-root", default=str(DEFAULT_BUS_ROOT))
    args = ap.parse_args(argv)

    res = publish_manifest_to_bus(
        Path(args.manifest),
        bus_root=Path(args.bus_root),
        exports_dir=args.exports_dir,
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
