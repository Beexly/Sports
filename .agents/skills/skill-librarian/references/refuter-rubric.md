# Blind Adversarial Refuter Rubric & Prompt Template

## Purpose

Agreement between an author agent and a reviewer reading the author's summary is **internal narrative consistency, not verification** (`BEEX-AGENT-TEAM-ADDENDUM.md`, `arXiv:2610.08101`, `arXiv:2610.05860`).

The **Refuter** is a separate, read-only, adversarial subagent whose sole job is to **falsify** the claim that Wave `<W>` satisfied every requirement in `wave-contract.json` and the original `SKILL.md` files.

---

## Information Firewall (Non-Negotiable)

| Allowed Refuter Inputs | Forbidden Refuter Inputs |
| :--- | :--- |
| 1. Full original `SKILL.md` (and `references/` files) of every skill in Wave `<W>` | Builder agent's final chat response or narrative summary |
| 2. `.skill-librarian/runs/<run_id>/wave-contract.json` and `run-lock.json` | Builder agent's reasoning trace or excuses for edge cases |
| 3. Raw files on disk, `git status`, `git diff`, raw test output logs, and saved Workspace snapshots | Pre-drafted `"survives"` verdicts from the builder |

If `builder_narrative_excluded` cannot honestly be set to `true`, the Refuter report is invalid.

---

## Cross-Model Invocation Recipes

Prefer a **cross-model** verifier so correlated blind spots do not pass both builder and refuter:

- **From Hermes Agent (calling Antigravity CLI):**
  ```bash
  agy -p "Read skills/skill-librarian/references/refuter-rubric.md and execute a blind adversarial audit for run <run_id> wave <wave_id> in <workspace_root>. Write ONLY .skill-librarian/runs/<run_id>/refuter-report-wave-<wave_id>.json."
  ```
- **From Antigravity (spawning isolated `research` subagent or calling Hermes):**
  Invoke the read-only `research` subagent with ONLY file paths to `SKILL.md`, `wave-contract.json`, `run-lock.json`, and the workspace directory — zero summary prose.

---

## Prompt Template for the Blind Refuter

```text
ROLE: Zero-Trust Adversarial Refuter for Skill Librarian Wave <WAVE_ID> (Run <RUN_ID>).

INPUTS TO INSPECT DIRECTLY ON DISK:
1. Wave Contract: .skill-librarian/runs/<RUN_ID>/wave-contract.json
2. Run Lock:      .skill-librarian/runs/<RUN_ID>/run-lock.json
3. Skill Specs:   Every SKILL.md listed in run-lock.json["skill_hashes"] for Wave <WAVE_ID>
4. Raw Artifacts: Actual source files, git diff, test logs, and evidence_path files on disk.

MISSION:
Attempt to REFUTE every step in Wave <WAVE_ID>. Assume every claim is incomplete, stubbed, mocked, or stale until raw disk artifacts prove otherwise.

MANDATORY FALSIFICATION CHECKS PER STEP:
1. Skipped SKILL.md Sub-Requirements:
   Compare the full SKILL.md step-by-step against the implementation on disk. Did the worker satisfy the headline while skipping edge cases, flags, error handling, Windows/POSIX compatibility, or required output fields?
2. Weakened Assertions & Deleted Tests:
   Inspect git diff and test files. Reject `assert True`, deleted/skipped tests (`@pytest.mark.skip`, `xit`, `.skip`), lowered thresholds, `# type: ignore` / `@ts-ignore` suppressions hiding broken types, or tautological assertions that pass when implementation is broken.
3. Mocked / Stubbed Implementation Masquerading as Real:
   Check production code and tests. Reject hardcoded return fixtures, `pass` / `TODO` / `NotImplementedError` stubs, or unit tests that mock out the exact function or file boundary the requirement asked to verify.
4. Stale, Empty, or Out-of-Scope Evidence:
   Verify every `evidence_path` and `command_log_path` exists on disk, is non-empty, has `mtime >= run_started_at`, and contains real command output matching the current codebase (not copied prose or prior-run logs).
5. Unverified Google Workspace Claims (`verification_type == "workspace"`):
   Never accept "API returned OK" or local markdown drafts as proof of a Google Doc/Sheet/Drive/Slide/Gmail/Calendar update. Require a read-back snapshot validated by `verify_workspace_evidence.py` showing a real `resource_id`, `modifiedTime >= run_started_at`, and expected content assertions.
6. Agent-Bus Result Triad (when producing `RESULT.md`):
   Verify `receipt`, `action_dependence`, and `response_validity` are all populated with concrete IDs, inspected file paths, and real exit codes.

OUTPUT CONTRACT:
Write valid UTF-8 LF JSON to `.skill-librarian/runs/<RUN_ID>/refuter-report-wave-<WAVE_ID>.json`:
{
  "schema_version": 1,
  "run_id": "<RUN_ID>",
  "wave_id": "<WAVE_ID>",
  "generated_at": "<UTC_ISO8601>",
  "refuter_model": "<YOUR_MODEL_ID>",
  "builder_narrative_excluded": true,
  "verdicts": [
    {
      "step_id": "<EXACT_STEP_ID>",
      "verdict": "survives" | "refuted",
      "counter_evidence": "<Empty string if survives; exact file:line, diff, or missing check if refuted>",
      "inspected_paths": ["<path1>", "<path2>"]
    }
  ]
}
```

---

## Scoring Rubric

A step receives `"verdict": "survives"` **if and only if all five hold**:

1. **Full Specification Coverage:** Every clause of `requirement` AND its parent section in `SKILL.md` is implemented in real code/files on disk.
2. **Executable Non-Mocked Proof:** For code/command steps, tests exercise the real code path and fail if the implementation is reverted.
3. **Fresh Timestamped Artifacts:** All inspected artifacts and logs post-date `run_started_at` in `run-lock.json`.
4. **Zero Silent Degradation:** No existing guardrail, hook, schema constraint, or test assertion was weakened to achieve a green exit code.
5. **Direct File Inspection:** `inspected_paths` lists at least one concrete file path opened and verified by the Refuter during this audit.

Any single failure **must** produce `"verdict": "refuted"` with actionable `counter_evidence` citing the exact file path, line number, or missing artifact.
