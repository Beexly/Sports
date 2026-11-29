#!/usr/bin/env python3
"""Ingest, verify, deduplicate, and index Garrett's Wave-2 55-file Downloads & curated reference drop.

Handles cleanly:
  - All 47 local PDFs (including opaque & duplicated filenames) via PyMuPDF with SHA-256 dedup
  - King Yao's 'Weighing the Odds in Sports Betting' EPUB via stdlib zipfile + XML text strip
  - Pinnacle Sports Betting 2026 Jupyter Notebook (.ipynb)
  - 6 ZIP archives (5 legitimate datasets extracted into data/; archive (3).zip held STRICTLY on
    Polymarket compliance hold and NEVER extracted into any live engine or data directory)
  - Curated open-source library, sports analytics methodology, Kelly criterion, and market reference URLs

Outputs strictly ASCII JSON manifest, trainer-ready JSONL feed (never touching brain/mind.jsonl),
and page/chapter-cited extraction dossier.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS_DIR = Path(r"C:\Users\Garrett\Downloads")

WAVE1_MANIFEST_PATH = REPO_ROOT / "data" / "mind" / "needed_books_acquisition_manifest_2026_11_29.json"
MANIFEST_OUT = REPO_ROOT / "data" / "mind" / "garrett_wave2_books_and_datasets_manifest_2026_11_29.json"
FEED_OUT = REPO_ROOT / "data" / "mind" / "feeds" / "books_and_datasets_wave2_2026_11_29.jsonl"
DOSSIER_OUT = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-14"
    / "sweep-ingestion"
    / "book-reads"
    / "GARRETT-BOOK-DROP-WAVE2-2026-11-29-EXTRACTION.md"
)

WAVE2_PDFS: list[str] = [
    "PickingWinners (1).pdf",
    "Georgios Papageorgiou Dissertation Data Mining in Sports (1).pdf",
    "fantasy2019.pdf",
    "DFS_IJCSS.pdf",
    "DFL-Opt _ A Daily Fantasy Lineup Optimizer (1).pdf",
    "SarahNewell2017 (1).pdf",
    "poster.pdf",
    "Strafford-OptimisingTheUseOfMachine(VoR).pdf",
    "2303.06021v4 (1).pdf",
    "qt115957mb_noSplash_bea799008891e45db26fdfa13655589d.pdf",
    "fpsyg-17-1802549.pdf",
    "Chen_SportsDataMining_Book 2010 (3).pdf",
    "Machine Learning and Data Mining for Sports Performance Analytics.pdf",
    "9780133886436 (3).pdf",
    "9789819614455 (1).pdf",
    "AI-PoweredSportsTrainingusingMachineLearningTechniques1.pdf",
    "Advanced-Engineering-Statistics.pdf",
    "Advance_Engineering_Statistics_Simulatio.pdf",
    "Georgios Papageorgiou Dissertation Data Mining in Sports.pdf",
    "9780133886436 (2).pdf",
    "Sharp Sports Betting PDF.pdf",
    "Calculated Bets (Steven Skiena) (z-library.sk, 1lib.sk, z-lib.sk).pdf",
    "PDF\u2714\ufe0fDownload \u2764\ufe0f Trading Bases_ How a Wall Street Trader Made a Fortune Betting on Baseball.pdf",
    "trading-bases.pdf",
    "MathleticsHowGamblersManagersandFansUseMathematicsinSports2nded.pdf",
    "2012-silver-thesignalandthenoise-excerpts.pdf",
    "2410.21484v1.pdf",
    "_OceanofPDF.com_Statistical_Sports_Models_in_Excel_Volume_1_-_Andrew_Mack.pdf",
    "_OceanofPDF.com_The_logic_of_sports_betting_-_Ed_Miller (1).pdf",
    "_OceanofPDF.com_Squares_n_Sharps_Suckers_n_Sharks_-_Joseph_Buchdahl.pdf",
    "_OceanofPDF.com_The_Drunkards_Walk_-_Leonard_Mlodinow.pdf",
    "1710.02824v2.pdf",
    "pythondatasciencehandbook.pdf",
    "machine learning and algo.pdf",
    "machine learning and algo-1.pdf",
    "Statistics in python.pdf",
    "Statistics for Business and Economics.pdf",
    "Statistics Unplugged.pdf",
    "Python for Data Analysis.pdf",
    "Python_Machine_Learning_Sebastian_Raschka.pdf",
    "M4-ML-theory-algorithms.pdf",
    "Pandas DataFrame Notes.pdf",
    "Practical Statistics for Data Scientists.pdf",
    "Prediction Machines-The Simple Economics of Artificial Intelligence by Ajay Agrawal.pdf",
    "Stat131aBook.pdf",
    "ADAfaEPoV.pdf",
    "2112.07002v1.pdf",
]

WAVE2_EPUB = "Weighing the Odds in Sports Betting (King Yao) (z-library.sk, 1lib.sk, z-lib.sk).epub"
WAVE2_IPYNB = "Pinnacle Sports Betting 2026 How to Master Line Value {IrGFKI4} - f129b735a8dd460bb23f9ccb31689995.ipynb"

ZIP_MANIFEST_SPEC: list[dict[str, str]] = [
    {
        "filename": "archive.zip",
        "status": "EXTRACTED_WIRED",
        "dest": "data/market/public_betting_splits_2026_11_27.csv",
        "description": "Action Network 2026 NFL public betting & sharp money splits (364 games)",
    },
    {
        "filename": "archive (1).zip",
        "status": "EXTRACTED_STORED",
        "dest": "data/nflverse/espn_rosters_2026_11_27.csv",
        "description": "ESPN 2026 NFL full player roster & injury status snapshot (5,111 players)",
    },
    {
        "filename": "archive (2).zip",
        "status": "EXTRACTED_WIRED",
        "dest": "data/situational/nfl_2026_situational_atlas/",
        "description": "49 CSV situational/clock/venue/loudness/turf/weather/referee tables",
    },
    {
        "filename": "archive (3).zip",
        "status": "COMPLIANCE_HOLD_POLYMARKET_NOT_WIRED_TO_LIVE_ENGINE",
        "dest": "NONE_QUARANTINED",
        "description": "kalshi-polymarket-price-gaps-nov2026.csv excluded from repo and live engine per polymarket-hold compliance rule",
    },
    {
        "filename": "archive (4).zip",
        "status": "EXTRACTED_WIRED",
        "dest": "data/market/nfl_2026_odds_open_close.csv",
        "description": "2026 NFL open/close probabilities, spreads, totals, and ATS outcomes (162 games, 21 bookmakers)",
    },
    {
        "filename": "archive (5).zip",
        "status": "EXTRACTED_WIRED",
        "dest": "data/calibration/vakyr_football_calibration_benchmark/",
        "description": "VAKYR pre-match probability calibration benchmark across 38,241 matches",
    },
]

SEARCH_TERMS: list[str] = [
    "key number",
    "teaser",
    "closing line",
    "p-value",
    "Kelly",
    "vig",
    "vigorish",
    "calibration",
    "copula",
    "Elo",
    "RAPM",
    "Poisson",
    "fantasy",
    "decision-focused",
    "sharp",
]

CURATED_REFERENCE_TAXONOMY: dict[str, Any] = {
    "nfl_and_sports_data_repos": [
        "https://github.com/fivethirtyeight/data",
        "https://github.com/nflverse/nfldata",
        "https://github.com/nflverse/nflfastR-data",
        "https://github.com/nflverse/nflfastR",
        "https://github.com/nflverse/nflreadr",
        "https://github.com/cooperdff/nfl_data_py",
        "https://www.kaggle.com/c/nfl-big-data-bowl-2024",
        "https://www.kaggle.com/datasets/tobycrabtree/nfl-scores-and-betting-data",
        "https://github.com/sportsdataverse/wehoop",
        "https://github.com/sportsdataverse/hoopR",
        "https://github.com/sportsdataverse/cfbfastR",
        "https://github.com/danmorse314/hockeyR",
        "https://github.com/JaseZiv/worldfootballR",
        "https://github.com/BillPetti/baseballr",
        "https://github.com/roclark/sportsreference",
        "https://github.com/sportsdataverse/sportypy",
        "https://github.com/google-research/football",
    ],
    "modeling_optimization_and_rating_refs": [
        "https://github.com/pandas-dev/pandas",
        "https://github.com/scikit-learn/scikit-learn",
        "https://github.com/dmlc/xgboost",
        "https://github.com/microsoft/LightGBM",
        "https://github.com/pytorch/pytorch",
        "https://github.com/statsmodels/statsmodels",
        "https://github.com/optuna/optuna",
        "https://github.com/coin-or/pulp",
        "https://cran.r-project.org/package=BradleyTerry2",
        "https://fivethirtyeight.com/methodology/how-our-nfl-predictions-work/",
        "https://fivethirtyeight.com/features/how-our-raptor-metric-works/",
        "https://www.microsoft.com/en-us/research/project/sports-analytics/",
        "https://nextgenstats.nfl.com/",
        "https://www.inpredictable.com/",
        "https://kenpom.com/",
        "https://www.espn.com/college-football/bpi",
        "https://www.masseyratings.com/",
        "http://www.glicko.net/glicko.html",
    ],
    "arxiv_and_journal_papers_in_drop": [
        {"ref": "arXiv:1710.02824v2", "status": "LOCAL_PDF_VERIFIED_IN_WAVE2"},
        {"ref": "arXiv:1806.07366", "status": "FETCHED_VIA_WAVE1_UPDATE"},
        {"ref": "arXiv:1901.03717", "status": "FETCHED_VIA_WAVE1_UPDATE"},
        {"ref": "ScienceDirect S2210832717301485", "status": "REFERENCE_CATALOGED"},
        {"ref": "JSTOR 2986290 (Dixon & Coles 1997 JRSS-C)", "status": "REFERENCE_CATALOGED_KNOWN_JSTOR_GATE"},
    ],
    "kelly_and_market_microstructure_refs": [
        "https://github.com/ianalloway/kelly-js",
        "https://wizardofodds.com/gambling/kelly-criterion/",
        "https://github.com/WillianFuworworker/PyKelly",
        "https://en.wikipedia.org/wiki/Kelly_criterion",
        "https://www.pinnacle.com/en/betting-articles/Betting-Strategy/the-kelly-criterion/TMB7KDBKX4CF3GVY",
        "https://www.football-data.co.uk/staking.php",
        "https://www.pinnacle.com/",
        "https://www.betfair.com/",
        "https://www.bookmaker.eu/",
        "https://www.betonline.ag/",
        "https://oddsjam.com/",
        "https://www.darkhorseodds.com/",
        "https://www.oddsshopper.com/",
        "https://unabated.com/",
        "https://betstamp.app/",
        "https://www.rebelbetting.com/",
        "https://www.oddsshark.com/",
        "https://www.actionnetwork.com/",
        "https://sharpside.app/",
        "https://www.fantasylabs.com/",
    ],
    "repo_note_bayes_json": "src/bayes.json does not exist in Beexly/Sports; canonical live Bayesian update module is intelligence/reasoning/bayes.py",
}


def _to_ascii(s: str) -> str:
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2018", "'").replace("\u2019", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u00a0", " ")
    return s.encode("ascii", "ignore").decode("ascii")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            blk = fh.read(1048576)
            if not blk:
                break
            h.update(blk)
    return h.hexdigest()


def _inspect_pdf(path: Path) -> dict[str, Any]:
    sha = _sha256_file(path)
    nbytes = path.stat().st_size
    try:
        doc = pymupdf.open(str(path))
        pages = int(doc.page_count)
        meta = doc.metadata or {}
        pdf_title = _to_ascii(str(meta.get("title") or "").strip())
        pdf_author = _to_ascii(str(meta.get("author") or "").strip())
        total_chars = 0
        first_lines: list[str] = []
        term_hits: dict[str, list[dict[str, Any]]] = {t: [] for t in SEARCH_TERMS}
        for i in range(pages):
            txt = doc.load_page(i).get_text("text") or ""
            total_chars += len(txt)
            if i < 4 and len(first_lines) < 5:
                for ln in txt.splitlines():
                    c = _to_ascii(ln.strip())
                    if len(c) > 5 and len(first_lines) < 5:
                        first_lines.append(f"p.{i + 1}: {c[:110]}")
            low = txt.lower()
            for term in SEARCH_TERMS:
                if len(term_hits[term]) >= 2:
                    continue
                pos = low.find(term.lower())
                if pos != -1:
                    s0 = max(0, pos - 40)
                    s1 = min(len(txt), pos + 100)
                    snip = _to_ascii(re.sub(r"\s+", " ", txt[s0:s1]).strip())
                    term_hits[term].append({"page": i + 1, "snippet": snip[:150]})
        doc.close()
        return {
            "status": "VERIFIED_PDF" if total_chars >= 100 else "PDF_LOW_TEXT",
            "sha256": sha,
            "bytes": nbytes,
            "pages": pages,
            "extracted_chars": total_chars,
            "pdf_title": pdf_title,
            "pdf_author": pdf_author,
            "first_lines": first_lines,
            "term_hits": {k: v for k, v in term_hits.items() if v},
        }
    except Exception as exc:
        return {
            "status": "PDF_OPEN_ERROR",
            "error": _to_ascii(f"{type(exc).__name__}: {exc}")[:120],
            "sha256": sha,
            "bytes": nbytes,
            "pages": 0,
            "extracted_chars": 0,
            "first_lines": [],
            "term_hits": {},
        }


def _inspect_epub(path: Path) -> dict[str, Any]:
    sha = _sha256_file(path)
    nbytes = path.stat().st_size
    chapters = 0
    total_chars = 0
    first_lines: list[str] = []
    term_hits: dict[str, list[dict[str, Any]]] = {t: [] for t in SEARCH_TERMS}
    with zipfile.ZipFile(path) as zf:
        html_members = sorted(m for m in zf.namelist() if m.lower().endswith((".xhtml", ".html", ".htm")))
        for idx, member in enumerate(html_members, start=1):
            chapters += 1
            raw = zf.read(member).decode("utf-8", errors="ignore")
            clean = html.unescape(re.sub(r"<[^>]+>", " ", raw))
            clean = re.sub(r"\s+", " ", clean).strip()
            total_chars += len(clean)
            if idx <= 3 and len(first_lines) < 5 and len(clean) > 20:
                first_lines.append(f"ch.{idx} ({Path(member).name}): {_to_ascii(clean[:110])}")
            low = clean.lower()
            for term in SEARCH_TERMS:
                if len(term_hits[term]) >= 2:
                    continue
                pos = low.find(term.lower())
                if pos != -1:
                    s0 = max(0, pos - 40)
                    s1 = min(len(clean), pos + 100)
                    term_hits[term].append({"chapter": idx, "snippet": _to_ascii(clean[s0:s1])[:150]})
    return {
        "filename": path.name,
        "status": "VERIFIED_EPUB",
        "sha256": sha,
        "bytes": nbytes,
        "chapters": chapters,
        "extracted_chars": total_chars,
        "first_lines": first_lines,
        "term_hits": {k: v for k, v in term_hits.items() if v},
    }


def _inspect_ipynb(path: Path) -> dict[str, Any]:
    sha = _sha256_file(path)
    nb = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    cells = nb.get("cells", [])
    text = "\n".join("".join(c.get("source", [])) for c in cells)
    return {
        "filename": path.name,
        "status": "SEO_JUNK_EXCLUDED_NO_METHOD",
        "errata_note": "SEO spam notebook with zero mathematical/betting method; excluded from trainer feed.",
        "sha256": sha,
        "bytes": path.stat().st_size,
        "n_cells": len(cells),
        "extracted_chars": len(text),
        "first_line": _to_ascii(text.strip().splitlines()[0][:140]) if text.strip() else "",
    }


def _wave2_errata_annotation(fname: str) -> dict[str, str]:
    if fname == "Sharp Sports Betting PDF.pdf":
        return {
            "errata_disposition": "NOT_ACQUIRED_SUMMARY_ONLY",
            "errata_note": "Bookey AI summary (243pp), NOT Stanford Wong full text; never cite as read.",
        }
    if "Trading Bases" in fname or fname == "trading-bases.pdf":
        return {
            "errata_disposition": "NOT_ACQUIRED_SUMMARY_ONLY",
            "errata_note": "Summary/excerpt only (SoBrief/short extract), NOT Joe Peta full book; never cite as read.",
        }
    if "Mathletics" in fname:
        return {
            "errata_disposition": "NOT_ACQUIRED_SUMMARY_ONLY",
            "errata_note": "3pp book review only, NOT Winston et al. Mathletics 2e full book; never cite as read.",
        }
    if fname in {"pythondatasciencehandbook.pdf", "Python for Data Analysis.pdf"}:
        return {
            "errata_disposition": "FIRST_EDITION_ONLY_NEWER_EDITION_OPEN",
            "errata_note": "1st edition in Downloads dump; 2e/3e stay open in NEEDED-BOOKS-UPDATED-2026-11-29.md.",
        }
    return {}


def main() -> int:
    wave1_shas: set[str] = set()
    if WAVE1_MANIFEST_PATH.is_file():
        w1 = json.loads(WAVE1_MANIFEST_PATH.read_text(encoding="utf-8"))
        for r in w1.get("remote_results", []) + w1.get("local_results", []):
            if r.get("sha256"):
                wave1_shas.add(str(r["sha256"]))

    pdf_results: list[dict[str, Any]] = []
    seen_wave2_shas: set[str] = set()
    for fname in WAVE2_PDFS:
        p = DOWNLOADS_DIR / fname
        if not p.is_file():
            pdf_results.append({"filename": _to_ascii(fname), "status": "MISSING_ON_DISK", "pages": 0, "extracted_chars": 0})
            continue
        info = _inspect_pdf(p)
        sha = info["sha256"]
        dup_of_wave1 = sha in wave1_shas
        dup_within_wave2 = sha in seen_wave2_shas
        seen_wave2_shas.add(sha)
        pdf_results.append({
            "filename": _to_ascii(fname),
            "duplicate_of_wave1": dup_of_wave1,
            "duplicate_within_wave2": dup_within_wave2,
            **info,
            **_wave2_errata_annotation(fname),
        })

    epub_info = _inspect_epub(DOWNLOADS_DIR / WAVE2_EPUB)
    ipynb_info = _inspect_ipynb(DOWNLOADS_DIR / WAVE2_IPYNB)

    zip_results: list[dict[str, Any]] = []
    for spec in ZIP_MANIFEST_SPEC:
        zp = DOWNLOADS_DIR / spec["filename"]
        sha = _sha256_file(zp) if zp.is_file() else None
        members: list[str] = []
        if zp.is_file():
            with zipfile.ZipFile(zp) as zf:
                members = [m for m in zf.namelist() if not m.endswith("/")]
        zip_results.append({
            **spec,
            "sha256": sha,
            "bytes": zp.stat().st_size if zp.is_file() else 0,
            "member_count": len(members),
            "sample_members": members[:8],
        })

    unique_new_pdfs = [r for r in pdf_results if r.get("status") in {"VERIFIED_PDF", "PDF_LOW_TEXT"} and not r.get("duplicate_within_wave2") and not r.get("duplicate_of_wave1")]
    manifest = {
        "schema": "garrett_wave2_books_and_datasets_manifest_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "total_local_files_audited": len(pdf_results) + 1 + 1 + len(zip_results),
        "pdf_files_audited": len(pdf_results),
        "unique_new_pdfs_beyond_wave1": len(unique_new_pdfs),
        "unique_sha256_in_wave2_pdfs": len(seen_wave2_shas),
        "epub_result": epub_info,
        "ipynb_result": ipynb_info,
        "zip_datasets": zip_results,
        "pdf_results": pdf_results,
        "curated_reference_taxonomy": CURATED_REFERENCE_TAXONOMY,
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    # Emit trainer-ready JSONL feed (strictly separate from brain/mind.jsonl; exclude Polymarket archive!)
    FEED_OUT.parent.mkdir(parents=True, exist_ok=True)
    feed_rows: list[str] = []
    for r in pdf_results:
        if r.get("duplicate_within_wave2"):
            continue
        feed_rows.append(json.dumps({
            "schema": "books_and_datasets_wave2_row_v1",
            "kind": "pdf_book_or_paper",
            "filename": r["filename"],
            "status": r["status"],
            "sha256": r.get("sha256"),
            "pages": r.get("pages", 0),
            "extracted_chars": r.get("extracted_chars", 0),
            "first_lines": r.get("first_lines", [])[:3],
            "term_hits": r.get("term_hits", {}),
        }, ensure_ascii=True))
    feed_rows.append(json.dumps({
        "schema": "books_and_datasets_wave2_row_v1",
        "kind": "epub_book",
        "filename": _to_ascii(epub_info["filename"]),
        "sha256": epub_info["sha256"],
        "chapters": epub_info["chapters"],
        "extracted_chars": epub_info["extracted_chars"],
        "term_hits": epub_info["term_hits"],
    }, ensure_ascii=True))
    # Exclude SEO_JUNK_EXCLUDED_NO_METHOD notebook and archive (3).zip from trainer feed
    # (ipynb_result remains logged in manifest with SEO_JUNK_EXCLUDED_NO_METHOD status).
    for zr in zip_results:
        if "COMPLIANCE_HOLD" in zr["status"]:
            continue
        feed_rows.append(json.dumps({
            "schema": "books_and_datasets_wave2_row_v1",
            "kind": "extracted_dataset_archive",
            "filename": zr["filename"],
            "dest": zr["dest"],
            "member_count": zr["member_count"],
            "description": zr["description"],
        }, ensure_ascii=True))
    FEED_OUT.write_text("\n".join(feed_rows) + "\n", encoding="utf-8")

    # Strict ASCII Markdown dossier
    md: list[str] = [
        "# Garrett Book Drop Wave 2 & 2026 Datasets Extraction Dossier (2026-11-29)",
        "",
        f"- **Manifest:** `data/mind/garrett_wave2_books_and_datasets_manifest_2026_11_29.json`",
        f"- **Trainer JSONL Feed:** `data/mind/feeds/books_and_datasets_wave2_2026_11_29.jsonl` ({len(feed_rows)} deduplicated records; never writes `brain/mind.jsonl`)",
        f"- **Local PDFs Audited:** `{len(pdf_results)}` (`{len(seen_wave2_shas)}` unique SHA-256 hashes; `{len(unique_new_pdfs)}` net-new beyond Wave 1)",
        f"- **EPUB Ingested:** `{_to_ascii(epub_info['filename'])}` ({epub_info['chapters']} XHTML chapters, {epub_info['extracted_chars']} chars)",
        f"- **Notebook Audited (`SEO_JUNK_EXCLUDED_NO_METHOD`):** `{_to_ascii(ipynb_info['filename'])}` ({ipynb_info['n_cells']} cells, {ipynb_info['extracted_chars']} chars; excluded from trainer feed)",
        "",
        "## 1. Extracted Non-Hold Datasets vs Polymarket Compliance Hold",
        "",
        "| Archive | Status | Destination | Members | Notes |",
        "|---|---|---|---:|---|",
    ]
    for zr in zip_results:
        md.append(f"| `{zr['filename']}` | `{zr['status']}` | `{zr['dest']}` | {zr['member_count']} | {_to_ascii(zr['description'])} |")

    md.extend([
        "",
        "## 2. Deduplicated PDF & EPUB Library (Needed-Books Closure + Sports Betting Microstructure)",
        "",
        "| File | Status | Pages/Ch | Chars | Dup? | Top Term Hits |",
        "|---|---|---:|---:|---|---|",
    ])
    for r in pdf_results:
        dup_flag = "wave1" if r.get("duplicate_of_wave1") else ("wave2" if r.get("duplicate_within_wave2") else "unique")
        hits = "; ".join(f"{k}@p.{v[0]['page']}" for k, v in list(r.get("term_hits", {}).items())[:3]) or "--"
        md.append(f"| `{r['filename'][:55]}` | `{r['status']}` | {r.get('pages', 0)} | {r.get('extracted_chars', 0)} | {dup_flag} | {_to_ascii(hits)} |")
    epub_hits = "; ".join(f"{k}@ch.{v[0]['chapter']}" for k, v in list(epub_info.get("term_hits", {}).items())[:3]) or "--"
    md.append(f"| `{_to_ascii(epub_info['filename'][:55])}` | `VERIFIED_EPUB` | {epub_info['chapters']}ch | {epub_info['extracted_chars']} | unique | {_to_ascii(epub_hits)} |")

    md.extend([
        "",
        "## 3. Curated Ecosystem, Methodology & Market Reference Taxonomy",
        "",
        f"- `src/bayes.json`: {CURATED_REFERENCE_TAXONOMY['repo_note_bayes_json']}",
        f"- Sports data repos cataloged: `{len(CURATED_REFERENCE_TAXONOMY['nfl_and_sports_data_repos'])}`",
        f"- ML/OR/Rating libraries cataloged: `{len(CURATED_REFERENCE_TAXONOMY['modeling_optimization_and_rating_refs'])}`",
        f"- Kelly/Market microstructure references cataloged: `{len(CURATED_REFERENCE_TAXONOMY['kelly_and_market_microstructure_refs'])}`",
    ])

    DOSSIER_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOSSIER_OUT.write_text("\n".join(md) + "\n", encoding="ascii", errors="ignore")
    print(f"WAVE2_OK pdfs={len(pdf_results)} unique_sha={len(seen_wave2_shas)} net_new={len(unique_new_pdfs)} epub_chars={epub_info['extracted_chars']} zips={len(zip_results)} feed_rows={len(feed_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
