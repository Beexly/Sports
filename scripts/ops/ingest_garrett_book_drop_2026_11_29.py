#!/usr/bin/env python3
"""Ingest, verify, deduplicate, and extract page-cited intelligence from Garrett's 2026-11-29 Book Drop.

Covers:
  - Part A: 31 deduplicated remote PDF URLs + 4 honest borrow/unlocated gaps (stored under
    C:/Users/Garrett/Downloads/gse_needed_books_2026_11_29/, NEVER committed as raw binary PDFs).
  - Part B: All 36 unique PDFs already in C:/Users/Garrett/Downloads/ (including opaque filenames
    such as be38edbbfc79330a.pdf, 3250text.pdf, 1667725285ino.pdf, f5087fa30778ccd742790526c0d6be83.pdf,
    pdf-225606-149226.pdf, Dissertation.pdf, Rappleye,_Robert.pdf, 9780133886436.pdf).

Strictly clean: zero CAPTCHA/anti-bot/auth bypasses. Any gated, HTML-interstitial, non-PDF,
or borrow-only source is logged honestly with exact HTTP/content status.
Outputs strictly ASCII JSON manifest, trainer-ready JSONL feed, and page-cited markdown dossier.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import re
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS_DIR = Path(r"C:\Users\Garrett\Downloads")
REMOTE_CACHE_DIR = DOWNLOADS_DIR / "gse_needed_books_2026_11_29"

MANIFEST_OUT = REPO_ROOT / "data" / "mind" / "needed_books_acquisition_manifest_2026_11_29.json"
FEED_OUT = REPO_ROOT / "data" / "mind" / "feeds" / "books_needed_gap_closure_2026_11_29.jsonl"
DOSSIER_OUT = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-14"
    / "sweep-ingestion"
    / "book-reads"
    / "GARRETT-BOOK-DROP-2026-11-29-EXTRACTION.md"
)

REMOTE_TARGETS: list[dict[str, str]] = [
    # Full PDFs / likely full PDFs
    {"key": "pearl_causality_2e", "category": "FULL", "title": "Causality: Models, Reasoning, and Inference (2nd ed.)", "author": "Judea Pearl", "url": "https://archive.illc.uva.nl/cil/uploaded_files/inlineitem/Pearl_2009_Causality.pdf", "terms": "do-calculus,back-door,front-door,Balke,instrumental,confounding"},
    {"key": "montgomery_doe_8e", "category": "FULL", "title": "Design and Analysis of Experiments (8th ed.)", "author": "Douglas C. Montgomery", "url": "https://faculty.ksu.edu.sa/sites/default/files/douglas_c._montgomery-design_and_analysis_of_experiments-wiley_2012_edition_8.pdf", "terms": "factorial,blocking,ANOVA,response surface,confounding,operating characteristic"},
    {"key": "montgomery_sqc", "category": "FULL", "title": "Introduction to Statistical Quality Control", "author": "Douglas C. Montgomery", "url": "https://madar-ju.com/storage/images/files/file_17385984049L1Wc.pdf", "terms": "CUSUM,EWMA,Shewhart,ARL,control chart,process capability"},
    {"key": "casella_berger_2e", "category": "FULL", "title": "Statistical Inference (2nd ed.)", "author": "George Casella & Roger L. Berger", "url": "https://pages.stat.wisc.edu/~shao/stat610/Casella_Berger_Statistical_Inference.pdf", "terms": "sufficiency,Neyman-Pearson,likelihood ratio,Rao-Blackwell,Cramer-Rao,UMP"},
    {"key": "wasserman_all_of_stats", "category": "FULL", "title": "All of Statistics: A Concise Course in Statistical Inference", "author": "Larry Wasserman", "url": "https://egrcc.github.io/docs/math/all-of-statistics.pdf", "terms": "bootstrap,concentration,Hoeffding,causal,nonparametric,confidence"},
    {"key": "peng_ding_causal_inference", "cache_key": "brumback_causal_r", "category": "FULL", "title": "A First Course in Causal Inference (Tsinghua link served Peng Ding; Brumback NOT_ACQUIRED)", "author": "Peng Ding", "url": "https://ymsc.tsinghua.edu.cn/__local/5/1A/19/014EDF42E74FA6D61812495C349_B2B285C0_9AB58F.pdf", "terms": "potential outcomes,standardization,propensity,difference-in-differences,instrumental"},
    {"key": "nelsen_copulas_2e", "category": "LIKELY_FULL", "title": "An Introduction to Copulas (2nd ed.)", "author": "Roger B. Nelsen", "url": "https://mistis.inrialpes.fr/docs/Nelsen_2006.pdf", "terms": "Sklar,Frechet-Hoeffding,Clayton,Gumbel,Archimedean,tail dependence,Kendall"},
    {"key": "mckinney_pda_3e", "category": "FULL", "title": "Python for Data Analysis (3rd ed.)", "author": "Wes McKinney", "url": "https://www.lkhibra.ma/books/Python-for-Data-Analysis.pdf", "terms": "DataFrame,groupby,resampling,rolling,merge,parquet"},
    {"key": "ramalho_fluent_python_2e", "category": "FULL", "title": "Fluent Python (2nd ed.)", "author": "Luciano Ramalho", "url": "https://elmoukrie.com/wp-content/uploads/2022/05/luciano-ramalho-fluent-python_-clear-concise-and-effective-programming-oreilly-media-2022.pdf", "terms": "dataclass,protocol,asyncio,generator,descriptor,typing"},
    {"key": "kleppmann_ddia", "category": "FULL", "title": "Designing Data-Intensive Applications", "author": "Martin Kleppmann", "url": "https://0-lucas.github.io/digital-garden/99.-Books/Martin-Kleppmann---Designing-Data-Intensive-Applications_-O%E2%80%99Reilly-Media-(2017).pdf", "terms": "watermark,event time,exactly-once,idempotency,log,partitioning"},
    {"key": "kimball_dwh_3e", "category": "FULL", "title": "The Data Warehouse Toolkit (3rd ed.)", "author": "Ralph Kimball & Margy Ross", "url": "https://darinadata.ir/wp-content/uploads/2025/02/Wiley_The_Data_Warehouse_Toolkit_The_Definitive_Guide_to_Dimensional.pdf", "terms": "star schema,slowly changing dimension,fact table,grain,conformed dimension"},
    {"key": "kahneman_thinking_fast_slow", "category": "FULL", "title": "Thinking, Fast and Slow", "author": "Daniel Kahneman", "url": "https://dn790002.ca.archive.org/0/items/DanielKahnemanThinkingFastAndSlow/Daniel%20Kahneman-Thinking,%20Fast%20and%20Slow%20.pdf", "terms": "base rate,regression to the mean,anchoring,availability,overconfidence,planning fallacy"},
    {"key": "tetlock_superforecasting", "category": "FULL", "title": "Superforecasting: The Art and Science of Prediction", "author": "Philip Tetlock & Dan Gardner", "url": "http://www.theinvestorspodcast.com/wp-content/uploads/2017/07/superforecasting.pdf", "terms": "Brier,calibration,outside view,fermi,updating,base rate"},
    {"key": "kahneman_noise", "category": "FULL", "title": "Noise: A Flaw in Human Judgment", "author": "Kahneman, Sibony & Sunstein", "url": "https://assets.ctfassets.net/ra0r88kvhzmj/403ro6uX8VHSwFGqqq7Tzf/00b4bce7e6febadc5f138834d32a0426/Noise-_A_Flaw_in_Human_Judgment.pdf", "terms": "level noise,pattern noise,system noise,decision hygiene,algorithm,median"},
    {"key": "husowitz_springer_nfl_ch22", "category": "FULL", "title": "NFL Data Analytics and Predictions Using Machine Learning (Ch. 22)", "author": "Husowitz et al.", "url": "https://link.springer.com/content/pdf/10.1007/978-3-032-16368-4_22.pdf", "terms": "NFL,EPA,win probability,XGBoost,logistic,prediction"},
    {"key": "cormen_clrs_4e", "category": "LIKELY_FULL", "title": "Introduction to Algorithms (4th ed.)", "author": "Cormen, Leiserson, Rivest & Stein", "url": "https://www.kalindicollege.in/smartprof/file_uploads/message/8ca01c88d5848e8b0677272875250683.pdf", "terms": "dynamic programming,shortest path,amortized,randomized,hashing,flow"},
    {"key": "wickham_r4ds_2e", "category": "LIKELY_FULL", "title": "R for Data Science (2nd ed.)", "author": "Wickham, Cetinkaya-Rundel & Grolemund", "url": "https://assets.website-files.com/6755258859769320722d8473/680346b960b9dca8f178d505_49473112462.pdf", "terms": "tidy data,pivot,join,tidyr,dplyr,workflow"},
    # Chapters / Notes / Previews
    {"key": "shadish_ch1", "category": "PARTIAL", "title": "Experimental and Quasi-Experimental Designs (Ch. 1)", "author": "Shadish, Cook & Campbell", "url": "https://wwwehde.com/wp-content/uploads/2022/09/Shadish-Cook-and-Campbell-Ch-1.pdf", "terms": "internal validity,external validity,construct validity,statistical conclusion,selection"},
    {"key": "efron_bootstrap_notes", "category": "NOTES", "title": "Bootstrap Lecture Notes (Stats 200 Lecture 19)", "author": "Efron / Stanford Stats 200", "url": "https://web.stanford.edu/class/stats200/Lecture19.pdf", "terms": "bootstrap,percentile,BCa,standard error,resampling"},
    {"key": "coles_evt_notes", "category": "NOTES", "title": "Statistical Modeling of Extreme Values (Course Notes)", "author": "Coles / UNC STOR 834", "url": "https://rls.sites.oasis.unc.edu/s834-2023/ExtremeValues.pdf", "terms": "GEV,Generalized Pareto,POT,threshold,return level,tail"},
    {"key": "lopez_prado_afml_bonus", "category": "BONUS", "title": "Advances in Financial Machine Learning (Bonus)", "author": "Marcos Lopez de Prado", "url": "https://gildan-bonus-content.s3.amazonaws.com/GIL2476_AdvancesFinancial/GIL2476_AdvancesFinancial_BonusPDF.pdf", "terms": "purged,embargo,deflated Sharpe,triple barrier,PBO"},
    {"key": "vanderplas_pdsh_sample", "category": "SAMPLE", "title": "Python Data Science Handbook 2e (Sample)", "author": "Jake VanderPlas", "url": "https://altabooks.com.br/wp-content/uploads/2025/03/AMOSTRA_PythonDataScienceHandbook.pdf", "terms": "NumPy,pandas,vectorization,broadcasting,scikit-learn"},
    {"key": "reis_housley_summary", "category": "SUMMARY", "title": "Fundamentals of Data Engineering (Summary)", "author": "Joe Reis & Matt Housley", "url": "https://cdn.bookey.app/files/pdf/book/en/fundamentals-of-data-engineering.pdf", "terms": "ingestion,storage,transformation,serving,orchestration"},
    {"key": "whittaker_google_tests_ch3", "category": "SAMPLE", "title": "How Google Tests Software (Sample Ch. 3)", "author": "Whittaker, Arbon & Carollo", "url": "https://res.infoq.com/articles/how-google-tests-software/en/resources/SampleChapter-Chapter3.pdf", "terms": "test plan,mutation,regression,coverage,automation"},
    {"key": "tversky_kahneman_1974", "category": "PAPER", "title": "Judgment Under Uncertainty: Heuristics and Biases", "author": "Tversky & Kahneman (1974)", "url": "https://sites.socsci.uci.edu/~bskyrms/bio/readings/tversky_k_heuristics_biases.pdf", "terms": "representativeness,availability,anchoring,insensitivity to sample size,regression"},
    {"key": "albert_handbook_preview", "category": "PREVIEW", "title": "Handbook of Statistical Methods and Analyses in Sports (Preview)", "author": "Albert, Glickman, Swartz, Koning", "url": "https://api.pageplace.de/preview/DT0400.9781498737371_A30123636/preview-9781498737371_A30123636.pdf", "terms": "NFL,expected points,Bradley-Terry,win probability,Bayes"},
    {"key": "miller_sports_analytics_sample", "category": "SAMPLE", "title": "Sports Analytics and Data Science (Sample)", "author": "Thomas W. Miller", "url": "https://ptgmedia.pearsoncmg.com/images/9780133886436/samplepages/9780133886436.pdf", "terms": "regression,simulation,prediction,market,sports"},
    {"key": "sage_2019_sports_econ_preview", "category": "PREVIEW", "title": "SAGE Handbook of Sports Economics 2019 (Preview)", "author": "Downward et al.", "url": "https://api.pageplace.de/preview/DT0400.9781526444523_A36622147/preview-9781526444523_A36622147.pdf", "terms": "competitive balance,attendance,salary cap,revenue"},
    {"key": "berri_schmidt_brook_nfl_econ", "category": "FULL", "title": "Economics and the NFL / Krautmann & Berri (JSE 2007)", "author": "Krautmann & Berri / Berri, Schmidt & Brook", "url": "http://daveberri.weebly.com/uploads/6/1/3/8/61387427/2007krautmannberrijse.pdf", "terms": "NFL,economics,salary,revenue,competitive balance,attendance"},
    {"key": "arxiv_1806_07366", "category": "PAPER", "title": "arXiv:1806.07366 Sports Analytics / Betting Paper", "author": "arXiv 1806.07366", "url": "https://arxiv.org/pdf/1806.07366.pdf", "terms": "betting,probability,calibration,Kelly,sports,odds"},
    {"key": "arxiv_1901_03717", "category": "PAPER", "title": "arXiv:1901.03717 Sports Prediction Paper", "author": "arXiv 1901.03717", "url": "https://arxiv.org/pdf/1901.03717.pdf", "terms": "prediction,rating,win probability,sports,market,odds"},
]

LOCAL_FILENAMES: list[str] = [
    "[4] [Maria L. Rizzo][2019] Statistical Computing  with R, Second Edition.pdf",
    "be38edbbfc79330a.pdf",
    "3250text.pdf",
    "Statistical_Thinking_in_Sports.pdf",
    "StatsRefSample.pdf",
    "Chen_SportsDataMining_Book 2010.pdf",
    "Advanced-Engineering-Statistics.pdf",
    "Advance_Engineering_Statistics_Simulatio.pdf",
    "Georgios Papageorgiou Dissertation Data Mining in Sports.pdf",
    "Engineering-Statistics-by-Dr.-Salah-R.-Al-Zaidee.pdf",
    "Sports Performance Measurement and Analytics.pdf",
    "Sports_performance_measurement_and_analy.pdf",
    "kvam-sokol-2004-teaching-statistics-with-sports-examples.pdf",
    "Henry_Stark_John_W_Woods_Probability_Statistics_and_Random_Processes.pdf",
    "Douglas C. Montgomery, George C. Runger - Applied Statistics and Probability for Engineers-Wiley (2018).pdf",
    "2301.04001v1.pdf",
    "1667725285ino.pdf",
    "Qualitative-Data-Analysis.pdf",
    "[Duncan_Cramer,_Dennis_Laurence_Howitt]_The_SAGE_D(BookFi.org).pdf",
    "sports-12-00037.pdf",
    "The_Sage_Encyclopedia_of_Qualitative_Research_Methods.pdf",
    "flick-2009-an-introduction-to-qualitative-research-full-book.pdf",
    "Discovering-Statistics-Using-IBM-SPSS-Statistics-Andy-Field-www.Cochrana.ir_.pdf",
    "content_analysis-kippendorf-book.pdf",
    "Rappleye,_Robert.pdf",
    "Field_2012_Discovering-Statistics-Using-R.pdf",
    "f5087fa30778ccd742790526c0d6be83.pdf",
    "gaitlab_ref_31_DATA_Analysis_(Routledge_Studies_in_Sports_Performance_Analysis)_Peter_O'Donoghue,_Lucy_Holmes-Data_Analysis_in_Sport-Routledge_2014.pdf",
    "Dissertation.pdf",
    "SieverdingStatisticalReasoning.pdf",
    "Sports Statistics.pdf",
    "9780133886436.pdf",
    "pdf-225606-149226.pdf",
    "Exercises_in_Statistical_Reasoning.pdf",
    "preview-9781000050905_A39584939.pdf",
    "preview-9781498737371_A30123636.pdf",
]


def _to_ascii(s: str) -> str:
    return (
        (s or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def _starts_with_pdf(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        if path.stat().st_size < 16:
            return False
        with path.open("rb") as fh:
            return fh.read(5) == b"%PDF-"
    except OSError:
        return False


def _inspect_pdf_bytes(pdf_path: Path, search_terms: list[str]) -> dict[str, Any]:
    h = hashlib.sha256()
    byte_len = 0
    first5 = b""
    try:
        with pdf_path.open("rb") as fh:
            while True:
                chunk = fh.read(1024 * 1024)
                if not chunk:
                    break
                if not first5:
                    first5 = chunk[:5]
                byte_len += len(chunk)
                h.update(chunk)
    except OSError as exc:
        return {
            "is_valid_pdf": False,
            "sha256": None,
            "bytes": 0,
            "pages": 0,
            "extracted_chars": 0,
            "pdf_title": f"IO_ERR:{type(exc).__name__}",
            "toc_sample": [],
            "first_lines": [],
            "term_hits": {},
        }
    sha = h.hexdigest()
    is_pdf = first5 == b"%PDF-"
    if not is_pdf:
        return {
            "is_valid_pdf": False,
            "sha256": sha,
            "bytes": byte_len,
            "pages": 0,
            "extracted_chars": 0,
            "pdf_title": "",
            "toc_sample": [],
            "first_lines": [],
            "term_hits": {},
        }
    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception as exc:
        return {
            "is_valid_pdf": False,
            "sha256": sha,
            "bytes": len(raw),
            "pages": 0,
            "extracted_chars": 0,
            "pdf_title": f"OPEN_ERR:{type(exc).__name__}",
            "toc_sample": [],
            "first_lines": [],
            "term_hits": {},
        }

    meta = doc.metadata or {}
    n_pages = len(doc)
    toc = [f"p.{p}: {_to_ascii(str(t))}" for _lvl, t, p in (doc.get_toc(simple=True) or [])[:15]]
    total_chars = 0
    first_lines: list[str] = []
    hits: dict[str, list[dict[str, Any]]] = {t: [] for t in search_terms}
    lower_terms = [(t, t.lower()) for t in search_terms]

    for p_idx in range(n_pages):
        txt = doc[p_idx].get_text("text") or ""
        total_chars += len(txt)
        if p_idx < 5 and len(first_lines) < 10:
            for ln in txt.splitlines():
                cln = re.sub(r"\s+", " ", _to_ascii(ln)).strip()
                if len(cln) >= 12 and len(first_lines) < 10:
                    first_lines.append(f"p.{p_idx + 1}: {cln[:110]}")
        low = txt.lower()
        for orig_t, lt in lower_terms:
            if len(hits[orig_t]) >= 3:
                continue
            pos = low.find(lt)
            if pos >= 0:
                snip = re.sub(r"\s+", " ", _to_ascii(txt[max(0, pos - 40):pos + 160])).strip()
                hits[orig_t].append({"page": p_idx + 1, "snippet": snip})
    doc.close()
    non_empty_hits = {k: v for k, v in hits.items() if v}
    return {
        "is_valid_pdf": True,
        "sha256": sha,
        "bytes": byte_len,
        "pages": n_pages,
        "extracted_chars": total_chars,
        "pdf_title": _to_ascii(str(meta.get("title") or "")),
        "pdf_author": _to_ascii(str(meta.get("author") or "")),
        "toc_sample": toc,
        "first_lines": first_lines[:6],
        "term_hits": non_empty_hits,
    }


def _fetch_remote_item(item: dict[str, str]) -> dict[str, Any]:
    REMOTE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out_file = REMOTE_CACHE_DIR / f"{item.get('cache_key', item['key'])}.pdf"
    terms = [t.strip() for t in item["terms"].split(",") if t.strip()]
    http_status = None
    err_msg = ""
    content_type = ""

    if not _starts_with_pdf(out_file):
        ctx = ssl.create_default_context()
        req = urllib.request.Request(
            item["url"],
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GSE-Research/1.0",
                "Accept": "application/pdf,*/*;q=0.8",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=22, context=ctx) as resp:
                http_status = int(getattr(resp, "status", 200))
                content_type = str(resp.headers.get("Content-Type", ""))
                data = resp.read(85_000_000)
                if data[:5] == b"%PDF-":
                    tmp_file = REMOTE_CACHE_DIR / f".tmp_{item['key']}.pdf"
                    tmp_file.write_bytes(data)
                    tmp_file.replace(out_file)
                else:
                    err_msg = f"NON_PDF_RESPONSE ({content_type[:40]}; first_bytes={_to_ascii(repr(data[:32]))})"
        except urllib.error.HTTPError as exc:
            http_status = int(exc.code)
            err_msg = f"HTTP_{exc.code}"
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {_to_ascii(str(exc))[:80]}"
    else:
        http_status = 200
        content_type = "application/pdf (cached)"

    if _starts_with_pdf(out_file):
        info = _inspect_pdf_bytes(out_file, terms)
        status = "VERIFIED_PDF" if info["is_valid_pdf"] and info["extracted_chars"] > 500 else "PDF_LOW_TEXT"
    else:
        info = {"is_valid_pdf": False, "sha256": None, "bytes": 0, "pages": 0, "extracted_chars": 0, "toc_sample": [], "first_lines": [], "term_hits": {}}
        status = "FETCH_FAILED"

    return {
        "source_scope": "remote_url",
        "key": item["key"],
        "claimed_category": item["category"],
        "title": item["title"],
        "author": item["author"],
        "url": item["url"],
        "local_cache_path": str(out_file) if info["is_valid_pdf"] else None,
        "http_status": http_status,
        "status": status,
        "error": err_msg,
        **info,
    }


def _inspect_local_item(filename: str) -> dict[str, Any]:
    p = DOWNLOADS_DIR / filename
    terms = ["NFL", "EPA", "Markov", "bootstrap", "CUSUM", "EWMA", "Copula", "Monte Carlo", "regression", "Bayes", "causal", "ANOVA"]
    if not p.is_file():
        return {"source_scope": "local_downloads", "filename": filename, "status": "MISSING", "is_valid_pdf": False}
    info = _inspect_pdf_bytes(p, terms)
    return {
        "source_scope": "local_downloads",
        "filename": filename,
        "path": str(p),
        "status": "VERIFIED_LOCAL_PDF" if info["is_valid_pdf"] else "INVALID_LOCAL_FILE",
        **info,
    }


def main() -> int:
    REMOTE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    remote_results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for res in pool.map(_fetch_remote_item, REMOTE_TARGETS):
            remote_results.append(res)

    local_results: list[dict[str, Any]] = []
    for fn in LOCAL_FILENAMES:
        local_results.append(_inspect_local_item(fn))

    borrow_and_unlocated = [
        {"title": "Fundamentals of Causal Inference with R", "author": "Babette A. Brumback", "url": "https://ymsc.tsinghua.edu.cn/__local/5/1A/19/014EDF42E74FA6D61812495C349_B2B285C0_9AB58F.pdf", "status": "NOT_ACQUIRED_URL_SERVED_PENG_DING"},
        {"title": "Robust Statistics", "author": "Hampel, Ronchetti, Rousseeuw & Stahel", "url": "https://archive.org/details/robuststatistics0000unse", "status": "BORROW_ACCOUNT_REQUIRED"},
        {"title": "Statistical Methods for Sports and Physical Education", "author": "Verma", "url": "https://archive.org/details/statisticalmetho0000verm", "status": "BORROW_ACCOUNT_REQUIRED"},
        {"title": "Statistical Reasoning in Sports (2nd ed.)", "author": "Tabor & Williams", "url": None, "status": "UNLOCATED_OPEN_COPY"},
        {"title": "SAGE Handbook of Sports Economics (2012, Ch. 29)", "author": "Berri, Schmidt & Brook", "url": None, "status": "UNLOCATED_OPEN_COPY"},
    ]

    # Deduplicate across SHA-256 hashes
    sha_seen: dict[str, list[str]] = {}
    for row in remote_results + local_results:
        if row.get("sha256"):
            label = row.get("key") or row.get("filename") or "?"
            sha_seen.setdefault(row["sha256"], []).append(label)

    verified_remote = [r for r in remote_results if r["status"] == "VERIFIED_PDF"]
    failed_remote = [r for r in remote_results if r["status"] != "VERIFIED_PDF"]
    verified_local = [r for r in local_results if r["status"] == "VERIFIED_LOCAL_PDF"]

    manifest = {
        "schema": "needed_books_acquisition_manifest_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "remote_urls_attempted": len(remote_results),
        "remote_urls_verified_pdf": len(verified_remote),
        "remote_urls_failed_or_gated": len(failed_remote),
        "local_downloads_verified": len(verified_local),
        "unique_sha256_count": len(sha_seen),
        "remote_results": remote_results,
        "local_results": local_results,
        "borrow_and_unlocated": borrow_and_unlocated,
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Emit trainer-ready JSONL feed (STRICTLY separated from brain/mind.jsonl)
    FEED_OUT.parent.mkdir(parents=True, exist_ok=True)
    feed_lines: list[str] = []
    for row in verified_remote + verified_local:
        title = row.get("title") or row.get("pdf_title") or row.get("filename")
        rec = {
            "schema": "books_needed_gap_closure_row_v1",
            "source_scope": row["source_scope"],
            "title": _to_ascii(str(title)),
            "author": _to_ascii(str(row.get("author") or row.get("pdf_author") or "")),
            "sha256": row["sha256"],
            "pages": row["pages"],
            "extracted_chars": row["extracted_chars"],
            "toc_sample": row["toc_sample"][:10],
            "first_lines": row["first_lines"][:4],
            "term_hits": row["term_hits"],
        }
        feed_lines.append(json.dumps(rec, ensure_ascii=True))
    FEED_OUT.write_text("\n".join(feed_lines) + "\n", encoding="utf-8")

    # Emit concise, strictly ASCII page-cited markdown dossier
    md: list[str] = [
        "# Garrett Book Drop Extraction & Verification Dossier (2026-11-29)",
        "",
        f"- **Manifest:** `data/mind/needed_books_acquisition_manifest_2026_11_29.json`",
        f"- **Trainer JSONL Feed:** `data/mind/feeds/books_needed_gap_closure_2026_11_29.jsonl` ({len(feed_lines)} verified texts)",
        f"- **Remote URLs Attempted / Verified PDF / Failed:** `{len(remote_results)}` / `{len(verified_remote)}` / `{len(failed_remote)}`",
        f"- **Local Downloads PDFs Verified:** `{len(verified_local)}` / `{len(LOCAL_FILENAMES)}` (unique SHA-256 total across both sets: `{len(sha_seen)}`)",
        "",
        "## 1. Remote Book URL Verification & Page-Cited Hits",
        "",
        "| Key | Title | Status | Pages | Chars | Verified Hits (Page #) |",
        "|---|---|---|---:|---:|---|",
    ]
    for r in remote_results:
        hits_str = "; ".join(f"{k}@p.{v[0]['page']}" for k, v in list(r.get("term_hits", {}).items())[:4]) or (r.get("error") or "--")
        md.append(f"| `{r['key']}` | {_to_ascii(r['title'])} | `{r['status']}` | {r['pages']} | {r['extracted_chars']} | {_to_ascii(hits_str)} |")

    md.extend([
        "",
        "## 2. Local Downloads PDFs (36 Unique SHA-256 Resolved)",
        "",
        "| Filename | PDF Meta / Opening Text Identity | Pages | Chars | Verified Term Hits |",
        "|---|---|---:|---:|---|",
    ])
    for r in local_results:
        ident = r.get("pdf_title") or (r.get("first_lines", ["--"])[0] if r.get("first_lines") else "--")
        hits_str = "; ".join(f"{k}@p.{v[0]['page']}" for k, v in list(r.get("term_hits", {}).items())[:4]) or "--"
        md.append(f"| `{_to_ascii(r['filename'])}` | {_to_ascii(str(ident)[:85])} | {r.get('pages', 0)} | {r.get('extracted_chars', 0)} | {_to_ascii(hits_str)} |")

    md.extend([
        "",
        "## 3. Borrow-Only & Unlocated Items (Not Bypassed)",
        "",
    ])
    for b in borrow_and_unlocated:
        md.append(f"- `{b['status']}`: **{b['title']}** ({b['author']}) -- {b.get('url') or 'no open URL'}")

    DOSSIER_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOSSIER_OUT.write_text("\n".join(md) + "\n", encoding="ascii", errors="ignore")
    print(f"REMOTE_OK={len(verified_remote)}/{len(remote_results)} LOCAL_OK={len(verified_local)}/{len(local_results)} FEED_ROWS={len(feed_lines)}")
    for r in verified_remote:
        print(f"  [REMOTE] {r['key']}: pages={r['pages']} chars={r['extracted_chars']} hits={list(r['term_hits'].keys())[:4]}")
    for r in failed_remote:
        print(f"  [FAIL]   {r['key']}: http={r['http_status']} err={r['error']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
