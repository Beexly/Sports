---
name: open-code-review-delegate
description: Run deterministic git-range change profiling, risk stratification, and multi-agent code review governance using alibaba/open-code-review (`ocr delegate`) paired with AWS Cedar symbolic policy rules and Google Critique/Tricorder split-changelist gates.
---

# Open-Code-Review (`ocr delegate`) Deterministic Governance Skill

## Purpose

Implements the deterministic multi-vendor code-review workflow modeled on `alibaba/open-code-review` (`v1.14.3`, Apache-2.0), `AWS Cedar` symbolic policy authorization (`PERMIT` / `FORBID` over all variables), and `Google Critique & Tricorder` small-CL static-analysis analyzers.

## Binary &Air-Gap Law

- Keep the Go binary outside the repository at `~/.local/bin/ocr` (never commit compiled binaries into git).
- Never pass live commercial API keys or chat-exposed tokens (`axv2_***`) on CLI command lines; run `ocr delegate` in local deterministic governance mode (`preview`, `rule`, `findings`) and synthesize findings through the active orchestrator + read-only adversarial subagent.

## Core Commands

```bash
# 1. Deterministic diff & risk stratification JSON between origin/main and HEAD
~/.local/bin/ocr delegate preview --from origin/main --to HEAD --format json

# 2. Emit structured review rules & checklists
~/.local/bin/ocr delegate rule --format json

# 3. Execute full GSE deterministic multi-vendor governance gate (BK-330..BK-334)
python3 -m intelligence.ops.deterministic_ocr_cedar_tricorder_modelopt_openalex_v47
```

## Non-Negotiable Sovereign Checks Coupled to Every Diff

1. **Zero-Bookmaker Track-1 Isolation (`BK-98` + `BK-323`):** `FORBID` any sportsbook column (`spread_line`, `total_line`, `moneyline`, `pinnacle`, `dk_odds`, `implied_prob`) in Track-1 structural features or `K01`/`K07` orthogonalization bases.
2. **Causal Bitemporal Purity (`BK-317` + `BK-318`):** `max_season=2022` raw-input truncation diff must equal `0.0`, and mid-week TNF outcomes must be subtracted from pre-slate Sunday baselines.
3. **Coupled Equation Conservation (`BK-326`..`BK-329`):** Any player target-share perturbation must satisfy `sum_i delta_share_i == 0.0` at fixed team pass attempts.
4. **Dataset License Ring-Fence (`BK-258` + `BK-334`):** Non-commercial research datasets (`StatsBomb Open Data`, `NFL Big Data Bowl 2027` Kaggle competition tracking data) are strictly `COMMERCIAL_USE_BLOCKED` on GSE production surfaces.
