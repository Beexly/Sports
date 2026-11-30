# Antigravity + Hermes unified state — 2026-11-30 (final cycle close)

## Antigravity (`agy`) artifacts found

`C:\Users\Garrett\.gemini\antigravity-cli\brain\` holds 585 session directories.
Bounded scan at depth 2 found 11 `walkthrough.md` and 11 `implementation_plan.md`
files with November 2026 mtimes, and zero `task.md` files. All 11 metadata
summaries were read; two were deep-read and five keyword-scanned. The RC1–RC13
defect doctrine and the G1–G5 gap table were extracted from session `1ea36dfd`
into `docs/ops/AGY_ARTIFACT_EXTRACTION_2026-11-30.md`. No content was used as
evidence without a tool result.

## Worktrees and branches reconciled

| Path | Branch | State |
|---|---|---|
| `Sports-worktrees/gameday-w12-live` | `feat/w12-sunday-full-pregame-live-2026-11-29` | 12-cycle commits, head `f994b4bc7`, pushed + ls-remote verified |
| `Sports` (root) | `feat/hermes-research-wiring-2026-11-11` | tracks origin, 8 modified files |
| `cache/scratch/wt-canon` | `feat/corpus-gated-props` | `981a97acd`, tracks origin |
| `cache/scratch/wt-props` | `feat/prop-dispersion-calibration` | `355869430`, **no unique commits, no remote branch** — stale pointer, nothing to push |
| `agent-bus` | `main` | `31c1b615` reconciliation doc + `666375f4` extraction doc, pushed |
| `OpenResearch/gse-gsi` | `main` | `69c3f40`, tracks `github/main` |

15 worktrees total; `wt-wp22` and two scratch worktrees are locked. No destructive
worktree action taken. Minis' 9 commits (`e3099b94..32d25731`) remain trapped in
`/var/minis`, unreachable from this Windows shell or the WSL Ubuntu instance;
keystone contracts were already ported, remaining docs were not fabricated.

## Test receipts (all re-run this cycle)

| Suite | Result |
|---|---|
| `pytest tests/kernels/` | 42 passed |
| `connected-workflow-dossier-guard.py` | PASS, Stage 0 LIVE, 344 excluded |
| `audit_structure_and_consistency.py` | 10/10 checks |
| pre-push secret scan | OK, 81,825 files scanned |
| `vitest constants-parity` | 2 passed (earlier this cycle) |
| `gse_data_tests.py` | 17 warehouse tests (1 fail on main = picks_snapshot promotion) |

## Calibration sample counts, before and after

| Family | Before | After | Note |
|---|---|---|---|
| receptions | 9 walk-forward pairs | 361 pairs / 30 NFL games (76 with >=3 prior games) | Neon join cleared n=358 floor; isotonic map rejected (OOF Brier 0.2505 -> 0.2823, `DO_NOT_APPLY`) |
| carries | 348 | 348 | warehouse has 0 carries prop snapshots; forward DK capture required |
| rushing_yards | 348 | 348 | same |
| Totals | claimed +4.22 under-projection | measured +1.02 on 150 settled games; correction worsens MAE 10.3867 -> 10.4428, `DO_NOT_APPLY` | no totals ships |

## Phase closure

- Phase 1: multi-repo/worktree/agent-bus recon complete; hooks present in agent-bus
  but NOT registered in Hermes config (config edit blocked by tool guard, CLI
  setter cannot express nested YAML; owner merge required).
- Phase 2: runtime contract validator, fail-closed board fitness gate
  (age <= 2h, priced_ratio >= 0.95), and de-exposure blast-radius over the
  43,571-node merged Graphify graph all shipped.
- Phase 3: F7 v5.3.0 ghost writer traced to a deployed build (Neon cron has only
  vacuum/analyze); needs owner redeploy. Receptions floor cleared from warehouse.
- Phase 4: F9 JEV->v61 coupler (7/7), Stage-5 corpus gate, Kalshi audit-only
  cross-check (`market_weight=0.0`), gated kicker FG derivatives, DuckDB vetting
  doc, and honest Totals bias diagnostic all shipped.
- Phase 5: this report. All autonomous items closed.

## Owner-approved commands (record of what ran; do not re-run without word)

```bash
# (a) picks_snapshot DDL to Neon main — CREATE TABLE IF NOT EXISTS only
neon psql main --project-id summer-brook-99380762 --role-name neondb_owner \
  -- -f "C:/Users/Garrett/AppData/Local/hermes/cache/scratch/picks_snapshot_ddl.sql"

# (b) validated card-to-picks upsert to Neon main
python scripts/ops/ingest_card_to_picks.py --apply --branch main \
  --database-url "<neondb_owner connection string for main>"
```

Both were already applied earlier in the cycle (six published card plays, five
snapshot rows). They are recorded, not pending.

## Still blocked on owner / external

Vercel env vars (RESEND, VAPID, REFUND_REVOKES, SENTRY), Hermes hook config merge,
v5.3.0 producer redeploy, JEV credits for LV@CLE/CAR@TB, Neon main promotions,
and the Minis branch trapped in `/var/minis`. No autonomous action remains.
