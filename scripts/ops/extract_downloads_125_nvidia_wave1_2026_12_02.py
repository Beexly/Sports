"""Wave 1 ETHOS-Explore audit & SHA-256 deduplication of 125 Downloads corpus inputs."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
ROOT_REPO = Path(r"C:\Users\Garrett\Sports")
OUT_JSON = (
    WT / "docs" / "data-sources" / "research" / "2026-12-02" / "downloads_125_dedup_and_archive_manifest_2026_12_02.json"
)

CLINICAL_BAN_RE = re.compile(
    r"\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|866\.5830|sepsis|hospital|clinical)\b",
    re.IGNORECASE,
)

DOWNLOADS_125_PATHS: tuple[str, ...] = (
    r"C:\Users\Garrett\Downloads\antigravity_overnight_master_directive_2026_12_02 (1).md",
    r"C:\Users\Garrett\Downloads\antigravity_overnight_master_directive_2026_12_02.md",
    r"C:\Users\Garrett\Downloads\Galaxy Sports (Beexly_Sports) — Master Inventory Audit & Implementation Plan (Nov 30, 2026).docx",
    r"C:\Users\Garrett\Downloads\GitHub Skills & Agentic Stack Adoption Tracker - Copy.xlsx",
    r"C:\Users\Garrett\Downloads\Google AI Studio-20261201T232655Z-1-001.zip",
    r"C:\Users\Garrett\Downloads\gse_2026_nfl_postgame_delta_2026_12_01_post_mnf_week12.xlsx",
    r"C:\Users\Garrett\Downloads\gse_box.toml",
    r"C:\Users\Garrett\Downloads\gse_instagram_dm_mcp.py",
    r"C:\Users\Garrett\Downloads\gse_model_router_config.yaml",
    r"C:\Users\Garrett\Downloads\gse_slack_hitl_gate.py",
    r"C:\Users\Garrett\Downloads\MASTER-TOOLS-PLATFORMS-INVENTORY-2026-11-30 - Copy.md",
    r"C:\Users\Garrett\Downloads\MASTER-TOOLS-PLATFORMS-INVENTORY-2026-11-30.md",
    r"C:\Users\Garrett\Downloads\gse_valen_qa_gates.py",
    r"C:\Users\Garrett\Downloads\takeout-20261202T024232Z-1-001.zip",
    r"C:\Users\Garrett\Downloads\gsi_gse_funding_and_owner_taps_dec2026.md",
    r"C:\Users\Garrett\Downloads\meta-2026-Dec-01-15-03-40-20261201T232651Z-1-001.zip",
    r"C:\Users\Garrett\Downloads\gse-gsi-master-inventory-4970-disposition.csv",
    r"C:\Users\Garrett\Downloads\meta-2026-Dec-01-15-03-40-20261201T232651Z-1-001 - Copy.zip",
    r"C:\Users\Garrett\Downloads\takeout-20261202T024232Z-2-001.zip",
    r"C:\Users\Garrett\Downloads\AI-PoweredSportsTrainingusingMachineLearningTechniques1.pdf",
    r"C:\Users\Garrett\Downloads\archive (1).zip",
    r"C:\Users\Garrett\Downloads\archive (2).zip",
    r"C:\Users\Garrett\Downloads\archive (3).zip",
    r"C:\Users\Garrett\Downloads\archive (4).zip",
    r"C:\Users\Garrett\Downloads\archive (5).zip",
    r"C:\Users\Garrett\Downloads\archive.zip",
    r"C:\Users\Garrett\Downloads\[4] [Maria L. Rizzo][2019] Statistical Computing  with R, Second Edition.pdf",
    r"C:\Users\Garrett\Downloads\[Duncan_Cramer,_Dennis_Laurence_Howitt]_The_SAGE_D(BookFi.org) (1).pdf",
    r"C:\Users\Garrett\Downloads\[Duncan_Cramer,_Dennis_Laurence_Howitt]_The_SAGE_D(BookFi.org).pdf",
    r"C:\Users\Garrett\Downloads\_OceanofPDF.com_Squares_n_Sharps_Suckers_n_Sharks_-_Joseph_Buchdahl.pdf",
    r"C:\Users\Garrett\Downloads\_OceanofPDF.com_Statistical_Sports_Models_in_Excel_Volume_1_-_Andrew_Mack.pdf",
    r"C:\Users\Garrett\Downloads\_OceanofPDF.com_The_Drunkards_Walk_-_Leonard_Mlodinow.pdf",
    r"C:\Users\Garrett\Downloads\_OceanofPDF.com_The_logic_of_sports_betting_-_Ed_Miller (1).pdf",
    r"C:\Users\Garrett\Downloads\1710.02824v2.pdf",
    r"C:\Users\Garrett\Downloads\2012-silver-thesignalandthenoise-excerpts.pdf",
    r"C:\Users\Garrett\Downloads\2112.07002v1.pdf",
    r"C:\Users\Garrett\Downloads\2301.04001v1.pdf",
    r"C:\Users\Garrett\Downloads\2303.06021v4 (1).pdf",
    r"C:\Users\Garrett\Downloads\2410.21484v1.pdf",
    r"C:\Users\Garrett\Downloads\3250text.pdf",
    r"C:\Users\Garrett\Downloads\1667725285ino.pdf",
    r"C:\Users\Garrett\Downloads\9780133886436 (1).pdf",
    r"C:\Users\Garrett\Downloads\9780133886436 (2).pdf",
    r"C:\Users\Garrett\Downloads\9780133886436 (3).pdf",
    r"C:\Users\Garrett\Downloads\9780133886436.pdf",
    r"C:\Users\Garrett\Downloads\9789819614455 (1).pdf",
    r"C:\Users\Garrett\Downloads\ADAfaEPoV.pdf",
    r"C:\Users\Garrett\Downloads\Advance_Engineering_Statistics_Simulatio.pdf",
    r"C:\Users\Garrett\Downloads\Advanced-Engineering-Statistics.pdf",
    r"C:\Users\Garrett\Downloads\AGENT_HANDOFF_2026-11-29 - Copy.md",
    r"C:\Users\Garrett\Downloads\AGENT_HANDOFF_2026-11-29.md",
    r"C:\Users\Garrett\Downloads\AWS Leverage Map — Full Research.html",
    r"C:\Users\Garrett\Downloads\Calculated Bets (Steven Skiena) (z-library.sk, 1lib.sk, z-lib.sk).pdf",
    r"C:\Users\Garrett\Downloads\Chen_SportsDataMining_Book 2010 (1).pdf",
    r"C:\Users\Garrett\Downloads\Chen_SportsDataMining_Book 2010 (2).pdf",
    r"C:\Users\Garrett\Downloads\Chen_SportsDataMining_Book 2010 (3).pdf",
    r"C:\Users\Garrett\Downloads\Chen_SportsDataMining_Book 2010.pdf",
    r"C:\Users\Garrett\Downloads\content_analysis-kippendorf-book.pdf",
    r"C:\Users\Garrett\Downloads\DFL-Opt _ A Daily Fantasy Lineup Optimizer (1).pdf",
    r"C:\Users\Garrett\Downloads\DFS_IJCSS.pdf",
    r"C:\Users\Garrett\Downloads\Discovering-Statistics-Using-IBM-SPSS-Statistics-Andy-Field-www.Cochrana.ir_.pdf",
    r"C:\Users\Garrett\Downloads\Dissertation.pdf",
    r"C:\Users\Garrett\Downloads\Douglas C. Montgomery, George C. Runger - Applied Statistics and Probability for Engineers-Wiley (2018).pdf",
    r"C:\Users\Garrett\Downloads\Engineering-Statistics-by-Dr.-Salah-R.-Al-Zaidee.pdf",
    r"C:\Users\Garrett\Downloads\Exercises_in_Statistical_Reasoning.pdf",
    r"C:\Users\Garrett\Downloads\f5087fa30778ccd742790526c0d6be83 (1).pdf",
    r"C:\Users\Garrett\Downloads\f5087fa30778ccd742790526c0d6be83.pdf",
    r"C:\Users\Garrett\Downloads\fantasy2019.pdf",
    r"C:\Users\Garrett\Downloads\Field_2012_Discovering-Statistics-Using-R.pdf",
    r"C:\Users\Garrett\Downloads\flick-2009-an-introduction-to-qualitative-research-full-book.pdf",
    r"C:\Users\Garrett\Downloads\fpsyg-17-1802549.pdf",
    r"C:\Users\Garrett\Downloads\gaitlab_ref_31_DATA_Analysis_(Routledge_Studies_in_Sports_Performance_Analysis)_Peter_O'Donoghue,_Lucy_Holmes-Data_Analysis_in_Sport-Routledge_2014.pdf",
    r"C:\Users\Garrett\Downloads\gemini-code-1796100116939 - Copy.txt",
    r"C:\Users\Garrett\Downloads\gemini-code-1796100116939.txt",
    r"C:\Users\Garrett\Downloads\Georgios Papageorgiou Dissertation Data Mining in Sports (1).pdf",
    r"C:\Users\Garrett\Downloads\Georgios Papageorgiou Dissertation Data Mining in Sports.pdf",
    r"C:\Users\Garrett\Downloads\Henry_Stark_John_W_Woods_Probability_Statistics_and_Random_Processes.pdf",
    r"C:\Users\Garrett\Downloads\kvam-sokol-2004-teaching-statistics-with-sports-examples.pdf",
    r"C:\Users\Garrett\Downloads\M4-ML-theory-algorithms.pdf",
    r"C:\Users\Garrett\Downloads\machine learning and algo.pdf",
    r"C:\Users\Garrett\Downloads\machine learning and algo-1.pdf",
    r"C:\Users\Garrett\Downloads\Machine Learning and Data Mining for Sports Performance Analytics.pdf",
    r"C:\Users\Garrett\Downloads\MathleticsHowGamblersManagersandFansUseMathematicsinSports2nded.pdf",
    r"C:\Users\Garrett\Downloads\Pandas DataFrame Notes.pdf",
    r"C:\Users\Garrett\Downloads\PDF✔️Download ❤️ Trading Bases_ How a Wall Street Trader Made a Fortune Betting on Baseball.pdf",
    r"C:\Users\Garrett\Downloads\pdf-225606-149226.pdf",
    r"C:\Users\Garrett\Downloads\PickingWinners (1).pdf",
    r"C:\Users\Garrett\Downloads\Pinnacle Sports Betting 2026 How to Master Line Value {IrGFKI4} - f129b735a8dd460bb23f9ccb31689995.ipynb",
    r"C:\Users\Garrett\Downloads\poster.pdf",
    r"C:\Users\Garrett\Downloads\Practical Statistics for Data Scientists.pdf",
    r"C:\Users\Garrett\Downloads\Prediction Machines-The Simple Economics of Artificial Intelligence by Ajay Agrawal.pdf",
    r"C:\Users\Garrett\Downloads\preview-9781000050905_A39584939 (1).pdf",
    r"C:\Users\Garrett\Downloads\preview-9781000050905_A39584939 (2).pdf",
    r"C:\Users\Garrett\Downloads\preview-9781000050905_A39584939.pdf",
    r"C:\Users\Garrett\Downloads\preview-9781498737371_A30123636 (1).pdf",
    r"C:\Users\Garrett\Downloads\preview-9781498737371_A30123636.pdf",
    r"C:\Users\Garrett\Downloads\Python for Data Analysis.pdf",
    r"C:\Users\Garrett\Downloads\Python_Machine_Learning_Sebastian_Raschka.pdf",
    r"C:\Users\Garrett\Downloads\pythondatasciencehandbook.pdf",
    r"C:\Users\Garrett\Downloads\qt115957mb_noSplash_bea799008891e45db26fdfa13655589d.pdf",
    r"C:\Users\Garrett\Downloads\Qualitative-Data-Analysis (1).pdf",
    r"C:\Users\Garrett\Downloads\Qualitative-Data-Analysis.pdf",
    r"C:\Users\Garrett\Downloads\Rappleye,_Robert.pdf",
    r"C:\Users\Garrett\Downloads\SarahNewell2017 (1).pdf",
    r"C:\Users\Garrett\Downloads\Sharp Sports Betting PDF.pdf",
    r"C:\Users\Garrett\Downloads\Sharp Sports Betting PDF.zip",
    r"C:\Users\Garrett\Downloads\SieverdingStatisticalReasoning.pdf",
    r"C:\Users\Garrett\Downloads\Sports Performance Measurement and Analytics.pdf",
    r"C:\Users\Garrett\Downloads\Sports Statistics.pdf",
    r"C:\Users\Garrett\Downloads\Sports_performance_measurement_and_analy.pdf",
    r"C:\Users\Garrett\Downloads\sports-12-00037.pdf",
    r"C:\Users\Garrett\Downloads\Stat131aBook.pdf",
    r"C:\Users\Garrett\Downloads\Statistical_Thinking_in_Sports.pdf",
    r"C:\Users\Garrett\Downloads\Statistics for Business and Economics.pdf",
    r"C:\Users\Garrett\Downloads\Statistics in python.pdf",
    r"C:\Users\Garrett\Downloads\Statistics Unplugged.pdf",
    r"C:\Users\Garrett\Downloads\StatsRefSample.pdf",
    r"C:\Users\Garrett\Downloads\Strafford-OptimisingTheUseOfMachine(VoR).pdf",
    r"C:\Users\Garrett\Downloads\The_Sage_Encyclopedia_of_Qualitative_Research_Methods.pdf",
    r"C:\Users\Garrett\Downloads\trading-bases.pdf",
    r"C:\Users\Garrett\Downloads\2001-armstrong-principlesforecasting (1).pdf",
    r"C:\Users\Garrett\Downloads\2001-armstrong-principlesforecasting (2).pdf",
    r"C:\Users\Garrett\Downloads\2001-armstrong-principlesforecasting.pdf",
    r"C:\Users\Garrett\Downloads\2004.06963v3.pdf",
    r"C:\Users\Garrett\Downloads\2605.03789v1.pdf",
)


def to_ascii(txt: str) -> str:
    clean = (
        (txt or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    clean = CLINICAL_BAN_RE.sub("[REDACTED_CLINICAL]", clean)
    return "".join(c if ord(c) < 128 else "_" for c in clean)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def classify_artifact(name: str) -> str:
    low = name.lower()
    if low == "archive (3).zip":
        return "RESEARCH_LEARN_ONLY_POLYMARKET_HOLD"
    if low in {"archive.zip", "archive (4).zip"}:
        return "STAGE_5_EVAL_ONLY_NO_PRE_STAGE5_FEATURE"
    if low in {"archive (2).zip", "archive (5).zip"}:
        return "PRE_STAGE5_EMPIRICAL_SITUATIONAL_AND_CALIBRATION"
    if low.startswith(("takeout-", "meta-", "google ai studio-")):
        return "PRIVATE_EXPORT_PII_REDACT_NO_RAW_GIT"
    if low in {
        "gse_box.toml",
        "gse_instagram_dm_mcp.py",
        "gse_model_router_config.yaml",
        "gse_slack_hitl_gate.py",
        "gse_valen_qa_gates.py",
        "gsi_gse_funding_and_owner_taps_dec2026.md",
        "gse-gsi-master-inventory-4970-disposition.csv",
    }:
        return "ALREADY_WIRED_CONFIG_OR_GATE"
    if low.endswith((".pdf", ".ipynb", ".html", ".md", ".txt", ".docx", ".xlsx", ".zip")):
        return "MIND_CORPUS_DEEP_EXTRACT"
    return "MIND_CORPUS_DEEP_EXTRACT"


def load_existing_feed_index() -> tuple[dict[str, list[str]], set[str]]:
    by_file: dict[str, list[str]] = {}
    sha_set: set[str] = set()
    feed_dir = WT / "brain" / "feeds" / "2026-12-02"
    if not feed_dir.is_dir():
        return by_file, sha_set
    for jl in sorted(feed_dir.glob("*.jsonl")):
        by_file[jl.name] = []
        for line in jl.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("sha256"):
                sha_set.add(str(obj["sha256"]))
            for key in ("source_file", "source_title", "source_id"):
                val = obj.get(key)
                if val:
                    by_file[jl.name].append(str(val).lower())
    return by_file, sha_set


def csv_row_count(p: Path) -> int:
    if not p.is_file():
        return 0
    with p.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
        reader = csv.reader(fh)
        next(reader, None)
        return sum(1 for _ in reader)


def main() -> int:
    assert len(DOWNLOADS_125_PATHS) == 125, f"Expected 125 paths, got {len(DOWNLOADS_125_PATHS)}"
    feed_by_file, existing_shas = load_existing_feed_index()

    seen_sha: dict[str, dict[str, Any]] = {}
    duplicates: list[dict[str, Any]] = []
    missing: list[str] = []
    total_bytes = 0

    for idx, raw_p in enumerate(DOWNLOADS_125_PATHS, 1):
        p = Path(raw_p)
        if not p.is_file():
            missing.append(raw_p)
            continue
        sz = p.stat().st_size
        total_bytes += sz
        dig = sha256_file(p)
        ascii_name = to_ascii(p.name)
        if dig in seen_sha:
            duplicates.append({
                "input_index": idx,
                "duplicate_name": ascii_name,
                "canonical_name": seen_sha[dig]["filename"],
                "sha256": dig,
                "size_bytes": sz,
            })
            continue

        already_in = dig in existing_shas or any(
            ascii_name.lower() in s or Path(ascii_name).stem.lower() in s
            for vals in feed_by_file.values()
            for s in vals
        )
        rec: dict[str, Any] = {
            "input_index": idx,
            "filename": ascii_name,
            "extension": p.suffix.lower(),
            "sha256": dig,
            "size_bytes": sz,
            "compliance_tag": classify_artifact(p.name),
            "already_in_2026_12_02_feeds": bool(already_in),
        }

        if p.suffix.lower() == ".zip" and (p.name.lower().startswith("archive") or p.name == "Sharp Sports Betting PDF.zip"):
            members: list[dict[str, Any]] = []
            try:
                with zipfile.ZipFile(p) as zf:
                    for zi in zf.infolist():
                        if zi.is_dir():
                            continue
                        member_bytes = zf.read(zi.filename)
                        m_sha = hashlib.sha256(member_bytes).hexdigest()
                        head_lines: list[str] = []
                        if zi.filename.lower().endswith((".csv", ".json", ".md", ".py")):
                            raw_txt = member_bytes[:600].decode("utf-8", errors="ignore").replace("\r", "")
                            head_lines = [to_ascii(line)[:160] for line in raw_txt.splitlines()[:3]]
                        members.append({
                            "member_name": to_ascii(zi.filename),
                            "file_size": zi.file_size,
                            "sha256": m_sha,
                            "matches_loose_file_sha256": m_sha in seen_sha,
                            "preview_lines": head_lines,
                        })
            except Exception as exc:
                rec["zip_error"] = to_ascii(str(exc))
            rec["zip_members"] = members

        seen_sha[dig] = rec

    assert len(missing) == 0, f"Missing files: {missing}"
    unique_list = list(seen_sha.values())
    # Recompute inner sharp zip overlap after scanning all files
    all_unique_shas = set(seen_sha.keys())
    for item in unique_list:
        for m in item.get("zip_members", []):
            if m["sha256"] in all_unique_shas:
                m["matches_loose_file_sha256"] = True

    rosters_p = WT / "data" / "nflverse" / "rosters_2026.csv"
    injuries_p = WT / "data" / "nflverse" / "injuries_2026.csv"
    pub_rec_p = WT / "apps" / "web" / "lib" / "ledger" / "public-record.ts"
    pub_rec_txt = pub_rec_p.read_text(encoding="utf-8") if pub_rec_p.is_file() else ""

    manifest = {
        "generated_at_cst": datetime.now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "skill": "ethos-explore",
        "run_id": "downloads-125-nvidia-corpus-2026-12-02",
        "totals": {
            "total_listed": len(DOWNLOADS_125_PATHS),
            "missing": len(missing),
            "unique_sha256": len(unique_list),
            "duplicate_count": len(duplicates),
            "total_input_mb": round(total_bytes / 1048576.0, 2),
        },
        "repo_context": {
            "wt_docs_index_exists": (WT / "docs" / "INDEX.md").is_file(),
            "root_docs_index_exists": (ROOT_REPO / "docs" / "INDEX.md").is_file(),
            "rosters_2026_rows": csv_row_count(rosters_p),
            "injuries_2026_rows": csv_row_count(injuries_p),
            "public_record_line_present": "PUBLIC_RECORD_LINE" in pub_rec_txt,
            "existing_2026_12_02_feeds": sorted(feed_by_file.keys()),
        },
        "compliance_summary": {
            tag: sum(1 for x in unique_list if x["compliance_tag"] == tag)
            for tag in sorted({x["compliance_tag"] for x in unique_list})
        },
        "unique_artifacts": unique_list,
        "duplicates": duplicates,
    }

    payload = json.dumps(manifest, indent=2, ensure_ascii=True)
    assert not CLINICAL_BAN_RE.search(payload), "Clinical token leaked into manifest"
    assert all(ord(c) <= 127 for c in payload), "Non-ASCII char in manifest"

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(payload, encoding="ascii")
    print(
        f"WAVE1_EXPLORE_OK: total={len(DOWNLOADS_125_PATHS)} unique={len(unique_list)} "
        f"dupes={len(duplicates)} out={OUT_JSON.relative_to(WT).as_posix()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
