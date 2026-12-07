---
name: skill-librarian
description: Use when orchestrating multi-skill, multi-step, or multi-wave tasks across Antigravity or Hermes Agent where skipped skill instructions, unverified claims, weakened tests, stale artifacts, or premature completion must be blocked through deterministic contracts and blind adversarial red-teaming.
compatibility: Python 3.11+ standard library only (zero mandatory third-party packages). Runs identically on Windows 11 (PowerShell + Git Bash), Linux, and macOS across Antigravity (.agents/hooks.json) and Hermes Agent (~/.hermes/config.yaml + Kanban).
metadata:
  author: Beexly
  version: "1.0.0"
  repository: Beexly/agent-bus
  lead: motif
  spec: agentskills.io/v1
---

# Skill Librarian — Wave Orchestration & Execution-Integrity System

## Core Principle

**Prose obedience is optional under context pressure; cryptographic hashes, exit codes, and blind refutation are not.**

Skill Librarian turns natural-language skills into locked, dependency-ordered execution waves backed by deterministic Layer A Python gates (`skills/skill-librarian/scripts/`) and cross-runtime lifecycle hooks (`hooks/antigravity/` and `hooks/hermes/`). No wave advances until 100% of its extracted requirements pass fresh evidence checks, command exit-code proofs, and a blind adversarial Refuter subagent.

---

## Fleet & `agent-bus` Alignment Rules

1. **System of Record:** Respect `BEEX-AGENT-TEAM.md` and `AGENTS.md` at all times. Motif is lead; never overwrite `STATUS.md`; check `bus/FREEZE` before launching new waves; never create `agents/*.yaml` without Garrett.
2. **State Paths:**
   - Ephemeral/per-run wave state lives under `.skill-librarian/runs/<run_id>/` with active pointer `.skill-librarian/active-run.json`.
   - Durable fleet telemetry appends LF-only redacted JSONL rows to `bus/priors/skill_librarian_telemetry.jsonl` (matching `bus/priors/handoffs.jsonl` and `bus/priors/spend.jsonl`).
   - Every task result destined for `bus/<project>/claimed/<id>/RESULT.md` must carry `receipt`, `action_dependence`, and `response_validity` (`arXiv:2610.08101`).

---

## Mandatory 5-Stage Workflow

### Stage 1: Discover (`skills-index.json`)

Build a live, deterministic manifest of installed skills across all configured roots (`~/.hermes/skills`, `~/.gemini/config/skills`, `./.agents/skills`, `./skills`, plus `--roots` or `SKILL_LIBRARIAN_ROOTS`):

```bash
python skills/skill-librarian/scripts/index_skills.py --output .skill-librarian/skills-index.json
```

**Hard Rule:** Never reference, plan, or invoke a skill name that is absent from `.skill-librarian/skills-index.json`. If a needed skill is missing or listed under `errors`, stop and surface the exact indexing error before planning.

---

### Stage 2: Plan & Compile Contract (`wave-contract.json` -> `run-lock.json`)

1. Select the minimum required skills from `skills-index.json` for the user's objective.
2. Organize selected skills into a directed acyclic graph (DAG) of **Waves**:
   - **Intra-wave parallelism:** Independent skills with disjoint write surfaces run in parallel inside the same wave.
   - **Inter-wave sequencing:** Any skill that consumes outputs or state from another skill goes into a later wave (`depends_on: ["wave-1"]`).
3. **Read 100% of every selected skill's `SKILL.md`** from disk (never rely on frontmatter descriptions or memory).
4. Extract every discrete step, test gate, file output, Workspace mutation, and prohibition into `.skill-librarian/runs/<run_id>/wave-contract.json` conforming to `references/contract-schema.json`:
   - Assign globally unique `step_id`s (e.g., `w1-s01`, `w1-s02`).
   - Set `verification_type` for each step to one of `command | file | workspace | adversarial`.
5. Lock the immutable contract and `SKILL.md` SHA-256 digests:

```bash
python skills/skill-librarian/scripts/compile_contract.py \
  --contract .skill-librarian/runs/<run_id>/wave-contract.json \
  --skills-index .skill-librarian/skills-index.json
```

`compile_contract.py` writes `.skill-librarian/runs/<run_id>/run-lock.json` (`run_started_at`, `skill_hashes`, and `contract_immutable_sha256` over `wave_id`, `skill_name`, `step_id`, `requirement`, `verification_type`) and activates `.skill-librarian/active-run.json`. Once locked, workers may update `status`, `evidence_path`, `exit_code`, and `command_log_path`, but **cannot** edit or delete any acceptance requirement.

---

### Stage 3: Approval Checkpoint

Pause **once** before executing Wave 1 (unless the user explicitly invoked auto-approve mode) and present a concise summary containing:

1. Ordered Wave table (`wave_id`, `depends_on`, assigned skills, workspace isolation mode).
2. Extracted requirement counts per wave and verification-type breakdown (`command`, `file`, `workspace`, `adversarial`).
3. Locked `contract_immutable_sha256` prefix from `run-lock.json`.

Wait for explicit user approval before spawning Wave 1 workers. For Hermes Kanban execution, emit or launch parent-linked wave cards after approval:

```bash
python hooks/hermes/launch_kanban_waves.py \
  --contract .skill-librarian/runs/<run_id>/wave-contract.json
```

---

### Stage 4: Isolated Wave Execution + Self-Polish + Blind Adversarial Red-Team

For the active wave `W`:

1. **Clean Worker Context:**
   - Spawn each skill worker inside an isolated git worktree (`worktree:<abs_path>`) or explicit absolute directory (`dir:<abs_path>`). Never use bare ephemeral `scratch` workspaces without declared `artifacts`.
   - Hand the worker **ONLY**:
     - The full `SKILL.md` (and bundled `references/`/`scripts/`) for its assigned skill,
     - Its wave/skill slice of `wave-contract.json`,
     - Verified artifact paths produced by prior completed waves.
2. **Worker Execution & Self-Polish:**
   - Worker completes every step in its slice, runs tests and self-polish, writes fresh non-empty evidence files (`mtime >= run_started_at`), captures raw command output logs + integer `exit_code` for `command` steps, captures read-back snapshots via `python skills/skill-librarian/scripts/verify_workspace_evidence.py` for `workspace` steps, and updates mutable status/evidence fields in `wave-contract.json`.
3. **Blind Adversarial Refuter Subagent (Zero Builder Narrative):**
   - Spawn a **separate** blind Refuter subagent following `references/refuter-rubric.md`.
   - Prefer cross-model verification:
     - From Hermes Agent: invoke Antigravity headless (`agy -p "<prompt>"`) or a distinct reviewer profile.
     - From Antigravity: invoke an isolated read-only `research` subagent or distinct verifier model.
   - Feed the Refuter **ONLY**:
     1. Original `SKILL.md` file(s) for Wave `W`,
     2. `.skill-librarian/runs/<run_id>/wave-contract.json`,
     3. Raw files, test logs, Workspace read-back snapshots, and `git diff` on disk.
   - **NEVER** pass the builder's chat summary, rationale, or self-certified claims to the Refuter.
   - Refuter writes `.skill-librarian/runs/<run_id>/refuter-report-wave-<W>.json` containing structured verdicts for **100% of steps** in Wave `W`:
     `step_id | verdict: "survives" | "refuted" | counter_evidence | inspected_paths`.
4. **Bounded Fix Loop (Max 3 Rounds):**
   - Any `"refuted"` verdict (or deterministic gate failure in Stage 5) returns the exact `counter_evidence` to the worker for remediation, followed by a fresh blind Refuter pass.
   - Maximum **3 rounds** per wave. If any step remains refuted or incomplete after Round 3, mark the wave `blocked_for_human` with full counter-evidence and stop cleanly — **never** weaken tests, edit `run-lock.json`, or fake a pass.

---

### Stage 5: Deterministic Gate & Advance

Run the 6-check deterministic gate after the Refuter report lands:

```bash
python skills/skill-librarian/scripts/verify_wave_gate.py \
  --run <run_id> \
  --wave <wave_id>
```

`verify_wave_gate.py` enforces:
1. **Hash Integrity:** Immutable fields in `wave-contract.json` and every referenced `SKILL.md` match `run-lock.json`; prior `depends_on` waves have passed.
2. **Completeness:** 100% of steps in `<wave_id>` have `status == "passed"` (or signed `waived_by_human` in `run-lock.json`).
3. **Fresh Evidence:** Every `evidence_path` resolves inside allowed roots, exists, is non-empty, and has `mtime >= run_started_at`.
4. **Command & Workspace Proof:** Every `command` step has integer `exit_code == 0` + fresh log file; every `workspace` step passes `verify_workspace_evidence.py` snapshot checks.
5. **Blind Refuter Survival:** `refuter-report-wave-<wave_id>.json` is fresh, covers 100% of wave `step_id`s, cites non-empty `inspected_paths`, and has zero `"refuted"` verdicts.
6. **Loop Guard:** Tracks consecutive blocks in `gate-state.json` (max 3).
   - Exit `0`: Wave passed (`active-run.json` advances to Wave `N+1` or `"completed"`). Proceed to the next wave.
   - Exit `2`: Fixable gate failure under retry cap (`retry_count < 3`). Remediate reported `missing_steps` / `refuted_steps`.
   - Exit `3`: Retry cap exhausted (`retry_exhausted == true`). Escalate to human (`blocked_for_human`) and stop.

---

## Rationalization Prevention Table

| Excuse / Temptation | Reality & Enforcement |
| :--- | :--- |
| "I already know what the skill says from its description." | Descriptions only state triggers. Stage 2 requires reading the full `SKILL.md`, and `run-lock.json` records its SHA-256. |
| "Step 4 of `SKILL.md` isn't strictly needed for this prompt." | Every mandatory step in `SKILL.md` goes into `wave-contract.json`. Explicit human waiver in `run-lock.json` is the only legal skip. |
| "I'll adjust the requirement wording in `wave-contract.json` to match what I built." | `pre_tool_guard.py`, `hermes_pre_tool_gate.py`, and Check 1 of `verify_wave_gate.py` detect any diff against `contract_immutable_sha256` and block immediately. |
| "An existing log file from earlier today proves tests pass." | Check 3 rejects any `evidence_path` with `mtime < run_started_at`. Re-run the verification command in the current run. |
| "I'll include a helpful summary for the Refuter so it understands context." | Builder narratives bias reviewers. Blind Refuters receive ONLY `SKILL.md`, `wave-contract.json`, and raw artifacts/diffs. |
| "The Google Doc / Sheet API returned 200 when writing, so Workspace is updated." | Write-side success is not read-back proof. Run `verify_workspace_evidence.py` to verify resource ID, `modifiedTime >= run_started_at`, and content assertions. |

## Red Flags — STOP Immediately If You Catch Yourself:

- Invoking a skill before running `index_skills.py` or without compiling `run-lock.json`.
- Attempting to edit `run-lock.json`, `gate-state.json`, `verify_wave_gate.py`, or local harness hooks outside the approved run.
- Calling `kanban_complete` or `kanban_request_review` before `verify_wave_gate.py` exits `0`.
- Setting `status: "passed"` on a step before its `evidence_path` or command log is written to disk.
- Passing `SKILL_LIBRARIAN_DISABLE_HOOK=1` without explicit user direction.
