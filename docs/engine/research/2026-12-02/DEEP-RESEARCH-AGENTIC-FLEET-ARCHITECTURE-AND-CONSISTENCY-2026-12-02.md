# Deep Research: Autonomous Multi-Agent Fleet Architecture, Verification & Cross-Repo Consistency
*Generated: 2026-12-02 07:04 CST | Sources: MAST Taxonomy, Multimodal Verifiable RAG, Live 5-Repo Telemetry | Confidence: High*

## Executive Summary
Empirical multi-agent benchmarks show complex autonomous stacks fail between 41% and 86% of runs primarily from orchestration, handoff drift, and weak verification rather than base model reasoning deficits. Synthesizing the MAST 14-mode taxonomy alongside live telemetry across `Beexly/Sports`, `gse-ml-service`, `gsi-research`, `agent-bus`, and `galaxy-math-core` identifies three structural root causes in our fleet: (1) cross-platform clock granularity drift on Windows NTFS causing spurious staleness failures in `agent-bus/skills/skill-librarian`; (2) `474` substantive unreferenced modules (`B_HIGH_SIGNAL_ORPHAN`) out of `1,519` audited files inside `packages/prediction-engine/src/`; and (3) sparse-checkout exclusion traps where newly added operational files sit outside the index unless explicitly added or governed by an automated cross-repo doctor.

## 1. Empirical Multi-Agent Failure Modes (`MAST`) Mapped to Beexly Fleet
- **Specification & Design Issues (~41.8% of failures in MAST):** Ambiguous termination criteria and unguarded environment boundaries ([Cemri et al. 2025](https://doi.org/10.52202/085713-4082), cited 447 times). Addressed via deterministic sandbox config (`box.toml`), hard spend caps and blocked provider lists (`config/gse_model_router_config.yaml` banning `aws-bedrock` and Alibaba providers), and pre-commit cryptographic dossier guards.
- **Inter-Agent Misalignment (~36.9% of failures):** Optimistic summary handoffs ("game of telephone") drop exact file paths, OS caveats, and invariant failures ([Cemri et al. 2025](https://doi.org/10.52202/085713-4082)). Observed locally when sparse checkouts silently skipped staging `db/` or `data/engine/` until caught via explicit exit checks, and when NTFS 15.6 ms mtime granularity caused `evaluate_wave_gate` (`test_skill_librarian.py:1779`) to reject files created within the same interrupt tick.
- **Task Verification Breakdowns (~21.3% of failures):** Self-verification inside the same agent context misses subtle regressions ([Chen & Huang 2026](https://doi.org/10.48550/arxiv.2605.15019), cited 5 times). Multi-granularity verifiable retrieval requires independent deterministic checkers tied to artifact hashes rather than self-reported completion summaries.

## 2. Structural Architecture for Deterministic Cross-Repo Consistency
- **Deterministic Fleet Consistency Doctor:** Replacing manual per-repo spot checks with a unified Python inspector across all 5 repositories verifying disk headroom (`>= 5.0 GB`), router/sandbox fail-closed blocks (`aws-bedrock`, Alibaba), monorepo orphan ceilings (`<= 474`), pure-ASCII `docs/**` hygiene, single-writer `brain/mind.jsonl` protection, and clean-room firewall compliance before notifying Slack/Telegram HITL gates.
- **Cross-OS Timestamp Determinism (`_common.py`):** Fixing Windows NTFS quantum jitter cleanly at the lock-timestamp boundary eliminates flaky `evaluate_wave_gate` false negatives without weakening genuine staleness rejection (`mtime < run_started_at`).
- **Pre-Stage-5 Contamination & Secret Hygiene:** Pairing automated `secret-scan.mjs --all` (`80,748` files), `trust-gate.mjs` (`4,180` files), and `lint-rules.js` (`36` files) guarantees machine-enforced consistency regardless of which agent writes changes.

## Key Takeaways
- Patch `skills/skill-librarian/scripts/_common.py` in `Beexly/agent-bus` to handle Windows NTFS ~15.6 ms interrupt-clock granularity cleanly, confirming consecutive `18/18` pytest passes.
- Deploy `C:\Users\Garrett\agent-bus\scripts\fleet_consistency_doctor.py` with unit tests and dry-run HITL output to audit all 5 repos in a single command.
- Enforce citation-backed multi-granularity evidence receipts (SHA-256 + row count + exit code) on every autonomous wave.

## Sources
1. [Why Do Multi-Agent LLM Systems Fail?](https://doi.org/10.52202/085713-4082) -- Cemri, Pan, Yang, Agrawal (2025, cited 447).
2. [From Scenes to Elements: Multi-Granularity Evidence Retrieval for Verifiable Multimodal RAG](https://doi.org/10.48550/arxiv.2605.15019) -- Chen, Huang, Yao, Liu (2026, cited 5).
3. Local Verification Evidence: [MONOREPO_WIRING_CLOSURE_REPORT.md](file:///C:/Users/Garrett/Sports-worktrees/antigravity-full-rollout-2026-12-01/docs/engine/research/2026-12-02/MONOREPO_WIRING_CLOSURE_REPORT.md) (`1,519` modules audited) and `C:\Users\Garrett\agent-bus\tests\test_skill_librarian.py:1779` live reproducer.

## Methodology & Gaps
- Synthesized live OpenAlex-verified papers alongside empirical failure telemetry captured directly from local test runs.
- Aggregate failure percentages (41.8% / 36.9% / 21.3%) reflect the MAST benchmark taxonomy reported across analyzed traces and remain external comparison baselines rather than Beexly-internal historical failure distributions.
