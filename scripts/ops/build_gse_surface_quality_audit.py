#!/usr/bin/env python3
"""100-Point Public Web Surface Quality & Crawl-Link Audit (`data/audits/gse_quality.csv`).

Closes Hermes's stated `gse_quality.csv` blind spot by grading core public surfaces on:
  - seo_metadata_25 (title / description / canonical metadata export)
  - crawl_links_25 (internal <Link href> / <a href> count including imported hubs)
  - zero_jargon_25 (zero banned math/pipeline internals on customer pages)
  - zero_paywall_leak_25 (zero leaked active pick strings & zero fenced internal links)
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Set

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV_PATH = REPO_ROOT / "data" / "audits" / "gse_quality.csv"

AUDITED_PUBLIC_ROUTES: tuple[str, ...] = (
    "/",
    "/board",
    "/ev",
    "/picks",
    "/props",
    "/packages",
    "/pricing",
    "/record",
    "/proof",
    "/matchups",
    "/standings",
    "/slate",
    "/tools",
    "/fantasy/dfs",
    "/codex",
    "/promotions",
    "/accountability",
)

FENCED_INTERNAL_ROUTES: tuple[str, ...] = (
    "/intelligence/metrics",
    "/nflverse",
    "/players",
    "/intelligence/reconstruction",
)

BANNED_PUBLIC_JARGON: tuple[str, ...] = (
    "22,750,000 snap evaluations",
    "10-Layer Autonomous Engine",
    "Romano CQR",
    "Sinkhorn",
    "tau_hat",
    "31-11 banner is retracted",
)

_HREF_RE = re.compile(r"""href\s*[:=]\s*["'](/[^"'?#]*)""")
_IMPORT_COMP_RE = re.compile(r"""from\s+["']@/components/([^"']+)["']""")


def _collect_live_selection_tokens(repo_root: Path) -> List[str]:
    tokens: List[str] = []
    manifest_p = repo_root / "data" / "published" / "active_member_delivery_manifest.json"
    if not manifest_p.is_file():
        return tokens
    try:
        m = json.loads(manifest_p.read_text(encoding="utf-8"))
        card_rel = str(m.get("calibrated_card_relpath") or "")
        card_p = repo_root / card_rel if card_rel.startswith("data/") else None
        if card_p and card_p.is_file():
            c = json.loads(card_p.read_text(encoding="utf-8"))
            for row in c.get("sniper_card") or []:
                sel = str(row.get("selection") or "").strip()
                if len(sel) >= 5:
                    tokens.append(sel)
    except Exception:
        return tokens
    return tokens


def _resolve_component_texts(page_text: str, web_root: Path) -> str:
    combined = page_text
    seen: Set[str] = set()
    for rel in _IMPORT_COMP_RE.findall(page_text):
        if rel in seen:
            continue
        seen.add(rel)
        for ext in (".tsx", ".ts"):
            cand = web_root / "components" / f"{rel}{ext}"
            if cand.is_file():
                combined += "\n" + cand.read_text(encoding="utf-8", errors="ignore")
                break
    return combined


def build_gse_surface_quality_audit(
    repo_root: Path = REPO_ROOT,
    *,
    out_csv: Optional[Path] = DEFAULT_CSV_PATH,
) -> List[Dict[str, Any]]:
    """Audit core public storefront surfaces and optionally write `gse_quality.csv`."""
    web_root = repo_root / "apps" / "web"
    app_root = web_root / "app"
    live_sels = _collect_live_selection_tokens(repo_root)
    rows: List[Dict[str, Any]] = []

    for route in AUDITED_PUBLIC_ROUTES:
        rel_dir = route.lstrip("/")
        page_path = app_root / "page.tsx" if not rel_dir else app_root / rel_dir / "page.tsx"
        if not page_path.is_file():
            continue
        page_src = page_path.read_text(encoding="utf-8", errors="ignore")
        combined_src = _resolve_component_texts(page_src, web_root)

        hrefs = set(_HREF_RE.findall(combined_src))
        # Static nav links are always present via RootLayout/Nav across inner pages as well.
        nav_p = web_root / "components" / "ui" / "nav.tsx"
        if nav_p.is_file():
            hrefs.update(_HREF_RE.findall(nav_p.read_text(encoding="utf-8", errors="ignore")))

        has_meta = ("export const metadata" in page_src) or ("generateMetadata" in page_src)
        jargon_hits = sum(1 for term in BANNED_PUBLIC_JARGON if term.lower() in combined_src.lower())
        paywall_hits = sum(1 for sel in live_sels if sel in combined_src)
        # MatchupAndToolDirectory filters every item via isPagePublic(), so count hard static links to permanently dark routes only.
        fenced_leaks = sum(1 for fr in FENCED_INTERNAL_ROUTES if f'href="{fr}"' in combined_src)

        seo_meta_25 = 25 if has_meta else 10
        link_cnt = len(hrefs)
        crawl_links_25 = min(25, 10 + (15 if link_cnt >= 40 else link_cnt // 3))
        zero_jargon_25 = max(0, 25 - 10 * jargon_hits)
        zero_paywall_25 = max(0, 25 - 25 * paywall_hits - 10 * fenced_leaks)
        total_100 = seo_meta_25 + crawl_links_25 + zero_jargon_25 + zero_paywall_25

        rows.append({
            "route": route,
            "page_file": page_path.relative_to(repo_root).as_posix(),
            "has_metadata": has_meta,
            "internal_link_count": link_cnt,
            "jargon_violations": jargon_hits,
            "paywall_leak_violations": paywall_hits,
            "fenced_route_leaks": fenced_leaks,
            "seo_metadata_25": seo_meta_25,
            "crawl_links_25": crawl_links_25,
            "zero_jargon_25": zero_jargon_25,
            "zero_paywall_leak_25": zero_paywall_25,
            "quality_score_100": total_100,
        })

    if out_csv is not None:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(rows[0].keys()) if rows else ["route", "quality_score_100"]
        with out_csv.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    return rows


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build 100-point GSE surface quality audit CSV.")
    ap.add_argument("--out", default=str(DEFAULT_CSV_PATH))
    args = ap.parse_args(argv)
    rows = build_gse_surface_quality_audit(REPO_ROOT, out_csv=Path(args.out))
    avg = round(sum(int(r["quality_score_100"]) for r in rows) / max(1, len(rows)), 2)
    home_links = next((int(r["internal_link_count"]) for r in rows if r["route"] == "/"), 0)
    print(f"Audited {len(rows)} public surfaces -> {args.out} (mean_score={avg}, home_links={home_links}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
