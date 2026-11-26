#!/usr/bin/env python3
"""Tests for GSE Autonomous Multi-Source Frontier Research Harvester."""
from __future__ import annotations

from scripts.ops.gse_autonomous_frontier_harvester import (
    _extract_python_ts_primitives,
    classify_spdx_license,
    is_quarantined_offensive_item,
    run_autonomous_frontier_harvest,
    run_katana_allowlisted_crawl,
    score_candidate_novelty,
)


def test_offensive_security_repos_strictly_quarantined() -> None:
    offensive_samples = [
        ("ustayready/CredSniper", "Phishing framework capturing 2FA tokens"),
        ("kgretzky/evilginx2", "Man-in-the-middle attack framework"),
        ("MatrixTM/MHDDoS", "Best DDoS Attack Script"),
        ("byt3bl33d3r/CrackMapExec", "Swiss army knife for pentesting networks"),
        ("b3tt3rlynx/iCloudCracker", "Cracking icloud accounts"),
        ("LimerBoy/Adamantium-Thief", "Stealer malware payload"),
        ("KatrielMoses/MailAccess", "Email credential checker"),
        ("GhostTroops/scan4all", "Vulnerability scanner exploit tool"),
        ("morluto/rea", "Binary reverse engineering offensive agent"),
        ("OWASP/www-project-torbot", "Darknet OSINT crawler"),
    ]
    for repo, desc in offensive_samples:
        blocked, reason = is_quarantined_offensive_item(repo, desc)
        assert blocked is True, f"Expected {repo} to be quarantined"
        assert reason is not None

    clean_blocked, _ = is_quarantined_offensive_item(
        "szl-holdings/szl-calibration",
        "Expected value of information and calibration verification in Python",
        ["calibration", "evpi", "forecasting"],
    )
    assert clean_blocked is False

    # Batch 1-9 additional offensive samples must fail closed
    for extra_bad in (
        "scito/extract_otp_secrets",
        "Pr0x13/iDict",
        "Hackplayers/evil-winrm",
        "projectdiscovery/nuclei",
        "failsafe-security/artex",
    ):
        b, r = is_quarantined_offensive_item(extra_bad, "")
        assert b is True, f"Expected {extra_bad} to be quarantined"
        assert r is not None

    # Allow-listed benign tools/repos must NOT be falsely quarantined
    for benign in (
        "projectdiscovery/katana",
        "ory/hydra",
        "ThreatDefence/agentic-attack-detections",
        "obra/Youtube2Webpage",
    ):
        b2, _ = is_quarantined_offensive_item(benign, "")
        assert b2 is False, f"Expected benign repo {benign} not to be quarantined"


def test_spdx_license_classifier_and_code_primitive_extractor() -> None:
    assert classify_spdx_license("Apache-2.0")["disposition"] == "PERMISSIVE_ADAPTABLE"
    assert classify_spdx_license("MIT")["commercial_use_blocked"] is False
    assert classify_spdx_license("AGPL-3.0")["disposition"] == "COPYLEFT_ISOLATED_LEARN_ONLY"
    assert classify_spdx_license("AGPL-3.0")["commercial_use_blocked"] is True
    assert classify_spdx_license("NONE")["disposition"] == "CLEAN_ROOM_MATH_ONLY"

    code = """
class TemperatureCalibrator:
    pass
def fit_saerens_em(probs):
    return probs
def _private_helper():
    pass
"""
    prims = _extract_python_ts_primitives(code)
    assert "TemperatureCalibrator" in prims
    assert "fit_saerens_em" in prims
    assert "_private_helper" not in prims


def test_katana_enforces_strict_domain_allowlist() -> None:
    res = run_katana_allowlisted_crawl(["https://evil-phish-example.invalid/login"], max_items=3)
    assert res["executed"] is False
    assert "https://evil-phish-example.invalid/login" in res["rejected_urls"]


def test_novelty_scorer_and_dry_run_mode() -> None:
    nov = score_candidate_novelty(
        "conformal-mondrian-calibration",
        "Mondrian conformal prediction and Crupi-Tentori confirmation",
        ["fit_mondrian", "saerens_em_shift"],
        existing_symbols={"epistemic", "baseline"},
        license_info=classify_spdx_license("Apache-2.0"),
    )
    assert nov > 0.4

    dry = run_autonomous_frontier_harvest(
        sources=("github", "openalex", "arxiv", "hf", "kaggle"),
        max_per_source=3,
        dry_run=True,
        write_outputs=False,
    )
    assert dry["dry_run"] is True
    assert dry["schema"] == "gse.autonomous_frontier_harvest.v1"
