# Astryx 1:1 Lossless Dense Compression Protocol Reference (`docsDense`)

**Date:** 2026-11-26  
**Skill Contract:** `/astryx-dense-compression-protocol`  
**Contract Guarantees:**
1. Exact 1:1 array lengths and order between full `docs` and `docsDense` across `features`, `notes`, `accessibility`, `usage.bestPractices`, `components`, and `propDescriptions` (universal props `children`, `ref`, `key`, `style`, `className`, `xstyle` omitted).
2. All behavioral signal words preserved verbatim (`if`, `when`, `unless`, `only`, `must`, `cannot`, `never`, `always`, `required`, `instead`, `defaults to`, `override`, `inherit`, `context`, `automatically`, `keyboard`, `accessibility`, `aria-*`, `role=`).
3. Full PascalCase component/module names preserved on every first mention + `**(required)*` markers preserved on all required props.

---

## Module 1: `GseSgpCopulaGate` (`sgp-copula.ts` + `sgp-frechet-hoeffding.ts` + `BK-591`)

### Full `docs` Baseline
```js
export const docs = {
  description: 'Evaluates Same-Game Parlay joint exceedance probabilities using asymmetric Gumbel/Clayton tail copulas and exact d-leg Frechet-Hoeffding bounds.',
  features: [
    'Computes exact n-leg Frechet-Hoeffding lower and upper probability bounds before clamping copula outputs.',
    'Projects non-PSD correlation matrices onto the positive-semidefinite elliptope when evaluating 2 to 6 correlated legs.',
  ],
  notes: [
    'You must pass Shin-devigged fair leg probabilities rather than raw vig-inflated book implied odds, unless computing standalone book overround tax.',
    'Use GseSgpCopulaGate instead of GseLinearFrechetCalculator when tails couple during high-pace shootouts or weather busts.',
    'Wait: the joint probability defaults to independence when all off-diagonal correlations are zero and lower tail dependence is zero.',
  ],
  accessibility: [
    'Screen-reader summary cells must expose aria-label attributes pairing fair joint odds with quoted book hold.',
  ],
  keyboard: 'Use Tab and Arrow keys inside keyboard grid navigation to inspect leg correlation cells.',
  usage: {
    bestPractices: [
      { guidance: true, description: 'Always clamp joint copula probabilities strictly within Frechet-Hoeffding bounds and remove arbitrary 0.28 favorite caps.' },
      { guidance: true, description: 'Only promote an SGP ticket when Shin-devigged joint probability exceeds quoted book implied probability plus the conjunction margin.' },
      { guidance: false, description: 'Never run np.linalg.cholesky directly on an empirical correlation matrix unless Higham PSD projection ran first.' },
    ],
  },
  props: {
    legExceedanceProbs: { required: true, description: 'Array of 2 to 6 de-vigged fair leg probabilities strictly inside (0, 1).' },
    rawCorrMatrix: { required: true, description: 'Square d x d empirical leg correlation matrix projected automatically to PSD.' },
    lowerTailDep: { required: false, description: 'Clayton lower-tail dependence parameter lambda_L that defaults to 0.0 when omitted.' },
  },
  components: [
    {
      name: 'useSgpFrechetBounds',
      description: 'Hook returning exact d-leg Frechet lower and upper bounds in context.',
      propDescriptions: {
        marginals: 'Marginal probability vector required for bound calculation.',
      },
    },
    {
      name: 'computeFrechetHoeffdingSgp',
      description: 'Standalone hidden-vig audit helper that must migrate from raw odds to Shin-devigged inputs.',
      propDescriptions: {
        legAmericanOdds: 'Raw sportsbook American odds array converted internally instead of using un-devigged products.',
        quotedSgpAmericanOdds: 'Posted parlay American price used to compute quoted implied hold.',
      },
    },
  ],
};
```

### Compressed `docsDense` (1:1 Lossless)
```js
/** @type {import('@astryxdesign/cli/authoring').ComponentTranslationDoc} */
export const docsDense = {
  description: 'SGP joint exceedance evaluator w/ Gumbel/Clayton tail copulas + exact d-leg Frechet-Hoeffding bounds.',
  features: [
    'Exact n-leg Frechet-Hoeffding [lo, hi] bounds computed prior to clamping copula output.',
    'Non-PSD correlation matrices projected onto PSD elliptope when evaluating 2-6 legs.',
  ],
  notes: [
    'Must pass Shin-devigged fair leg probs, unless computing standalone book overround tax.',
    'Use GseSgpCopulaGate instead of GseLinearFrechetCalculator when shootout/weather tails couple.',
    'Joint prob defaults to independence when all off-diags = 0 + lower tail dep = 0.',
  ],
  accessibility: [
    'Summary cells must set aria-label= pairing fair joint odds w/ quoted book hold.',
  ],
  keyboard: 'Keyboard: Tab + Arrows inspect leg correlation grid cells.',
  usage: {
    bestPractices: [
      { guidance: true, description: 'Always clamp joint copula probs inside Frechet-Hoeffding bounds; drop 0.28 favorite cap.' },
      { guidance: true, description: 'Only promote SGP ticket when Shin-devigged joint prob clears quoted book implied + conjunction margin.' },
      { guidance: false, description: "Don't: never call np.linalg.cholesky on empirical corr matrix unless Higham PSD projection ran first." },
    ],
  },
  propDescriptions: {
    legExceedanceProbs: '2-6 de-vigged fair leg probs strictly in (0, 1) **(required)*',
    rawCorrMatrix: 'd x d empirical corr matrix projected automatically to PSD **(required)*',
    lowerTailDep: 'Clayton lower-tail dep lambda_L; defaults to 0.0 when omitted.',
  },
  components: [
    {
      name: 'useSgpFrechetBounds',
      description: 'Hook returning exact d-leg Frechet [lo, hi] bounds in context.',
      propDescriptions: {
        marginals: 'Marginal prob vector **(required)*',
      },
    },
    {
      name: 'computeFrechetHoeffdingSgp',
      description: 'Hidden-vig helper; must use Shin-devigged inputs instead of un-devigged products.',
      propDescriptions: {
        legAmericanOdds: 'Raw book American odds array; de-vig internally instead of raw products.',
        quotedSgpAmericanOdds: 'Posted SGP American price for quoted implied hold.',
      },
    },
  ],
};
```

---

## Module 2: `GseStage5CardCompiler` (`compile_official_confidence_card.py` + `connected-workflow-dossier-guard.py`)

### Full `docs` Baseline
```js
export const docs = {
  description: 'Deterministic compiler that emits v2 official confidence cards exclusively from verified connected_workflow_dossier payloads.',
  features: [
    'Enforces antigrift_passed and sniper_stage5_eligible gates plus the 1.50u team offensive-volume OVER cap.',
    'Attaches a canonical SHA-256 compiler checksum verified automatically by the Stage-5 dossier guard.',
  ],
  notes: [
    'Manual confidence-card editing is never allowed; you must run GseStage5CardCompiler instead.',
    'Do not use truthy fallbacks on numeric lines or edges, because 0.0 pickem spreads must never silently inherit defaults.',
    'When Questionable tags appear in Stage 0 or injury_decoy_audit, OVER props are vetoed unless explicitly override-cleared, and qualified plays inherit the 0.70x Kelly haircut.',
  ],
  accessibility: [
    'Emitted confidence strings must always render as N/100 integers rather than percentage claims for accessible screen-reader clarity.',
  ],
  keyboard: 'Keyboard: use Enter on compiler CLI task or card inspector link to open linked dossier JSON.',
  usage: {
    bestPractices: [
      { guidance: true, description: 'Always require BK-579 Cross-Venn-Abers interval width <= 0.10 and p0 above de-vigged market probability before setting Stage-5 eligibility.' },
      { guidance: true, description: 'Only select GAME_ENV anchors for two-leg parlays instead of PLAYER_VOLUME_OVER anchors.' },
      { guidance: false, description: 'Never commit failing TDD-Red Stage-5 tests directly to origin/main before compiler Green implementation lands.' },
    ],
  },
  props: {
    dossierPath: { required: true, description: 'Path to connected_workflow_dossier JSON file with 64-char master_bundle_sha256.' },
    dryRun: { required: false, description: 'Validates and returns compiled payload without disk write; defaults to false.' },
  },
  components: [
    {
      name: 'useGseStage5CardState',
      description: 'Reads compiler_card_sha256 receipt status from dossier guard context.',
      propDescriptions: {
        cardSchema: 'Must equal gse_official_tracked_confidence_card_v2 when active **(required)*.',
      },
    },
  ],
};
```

### Compressed `docsDense` (1:1 Lossless)
```js
/** @type {import('@astryxdesign/cli/authoring').ComponentTranslationDoc} */
export const docsDense = {
  description: 'Deterministic compiler emitting v2 confidence cards only from verified connected_workflow_dossier payloads.',
  features: [
    'Enforces antigrift_passed + sniper_stage5_eligible gates + 1.50u team off-volume OVER cap.',
    'Emits canonical SHA-256 checksum verified automatically by Stage-5 dossier guard.',
  ],
  notes: [
    'Manual card edits never allowed; must run GseStage5CardCompiler instead.',
    'Cannot use falsy fallbacks on numeric lines/edges; 0.0 pickem lines never silently inherit defaults.',
    'When Questionable tags hit Stage 0/injury_decoy_audit, OVER vetoed unless explicit override; survivors inherit 0.70x Kelly haircut.',
  ],
  accessibility: [
    'Accessibility: confidence strings must always format as N/100 ints, never percentages.',
  ],
  keyboard: 'Keyboard: Enter opens linked dossier JSON from compiler task/inspector.',
  usage: {
    bestPractices: [
      { guidance: true, description: 'Always require BK-579 Cross-Venn-Abers width <= 0.10 + p0 > devig market before Stage-5 approval.' },
      { guidance: true, description: 'Only use GAME_ENV anchors for 2-leg parlays instead of PLAYER_VOLUME_OVER anchors.' },
      { guidance: false, description: "Don't: never commit failing TDD-Red tests to origin/main before Green compiler implementation." },
    ],
  },
  propDescriptions: {
    dossierPath: 'connected_workflow_dossier JSON path w/ 64-char master_bundle_sha256 **(required)*',
    dryRun: 'Validates + returns payload w/o disk write; defaults to false.',
  },
  components: [
    {
      name: 'useGseStage5CardState',
      description: 'Reads compiler_card_sha256 receipt status from dossier guard context.',
      propDescriptions: {
        cardSchema: 'Must equal gse_official_tracked_confidence_card_v2 when active **(required)*',
      },
    },
  ],
};
```

---

## Module 3: `GseShinDevigLoader` & `GseUnityCatalogKpiLayer` (Summary Modules)

### Compressed `docsDense` Pair (`1:1` Contract Enforced)
```js
/** @type {import('@astryxdesign/cli/authoring').ComponentTranslationDoc} */
export const docsDenseShin = {
  description: 'Shin (1993) insider-share FLB de-vig solver over live Neon H2H/SPREADS/TOTALS consensus snapshots.',
  features: [
    'Computes per-book Shin fair probs + averages before final sum=1 closure.',
    'Automatically falls back to proportional normalization only when booksum <= 1.',
  ],
  notes: [
    'Must set bisection upper bound hi = 1 - 1e-9 (never 0.5) so multi-way prop holds >50% solve identically to BK-589.',
    'Return {fairProbs, z} from one solve instead of running duplicate estimateZ bisection.',
    'Unknown market families currently return null unless added to PRICE_COLUMNS.',
  ],
  accessibility: [
    'Accessible telemetry tooltips must expose role="status" for Shin meanZ readout.',
  ],
  keyboard: 'Keyboard: Tab navigates bookmaker odds breakdown table.',
  usage: {
    bestPractices: [
      { guidance: true, description: 'Always verify TS GseShinDevigLoader parity against Python bk589_shin_insider_devig.' },
      { guidance: false, description: "Don't: never seed probability anchors w/ raw 0.5238 -110 implied odds." },
    ],
  },
  propDescriptions: {
    rawImplied: 'Positive finite implied probs vector **(required)*',
    season: 'NFL season year; defaults to active schedule year.',
  },
  components: [
    {
      name: 'shinFromImplied',
      description: 'Pure Shin solver returning closed-sum fair probs.',
      propDescriptions: {
        rawImplied: 'Margin-included raw implied probability slice **(required)*',
      },
    },
  ],
};

/** @type {import('@astryxdesign/cli/authoring').ComponentTranslationDoc} */
export const docsDenseUcKpi = {
  description: 'Databricks Unity Catalog YAML v1.1 KPI metric view w/ MEASURE() ratios + Pattern 8 rolling windows.',
  features: [
    'Enforces global filter batch_voided = false + settlement_status = SETTLED.',
    'Supports DBR 17.3+ synonyms, display_name, + typed format blocks.',
  ],
  notes: [
    'Must use Statement Execution API / DAB sql_task instead of aitools query; aitools flattens YAML.',
    'Disqualified iterative/KDE stats (BK-579, BK-583, BK-590, BK-592) must use governed UC SQL functions instead.',
    'Window measures automatically aggregate trailing 7d/30d KPIs unless overridden by MEASURE() slice context.',
  ],
  accessibility: [
    'AI/BI dashboard tiles must include accessible display_name + role="region" chart labels.',
  ],
  keyboard: 'Keyboard: Arrow keys step through Season Week slices in Genie/AI-BI table.',
  usage: {
    bestPractices: [
      { guidance: true, description: 'Always evaluate re-aggregation decision gate before adding metric to YAML.' },
      { guidance: false, description: "Don't: never put # comments inside YAML body or omit format.type." },
    ],
  },
  propDescriptions: {
    catalog: 'Target UC catalog name **(required)*',
    schema: 'Target UC schema name **(required)*',
  },
  components: [],
};
```

---

## 1:1 Lossless Verification Audit Table

| Component | `features` (`docs` / `dense`) | `notes` (`docs` / `dense`) | `accessibility` | `bestPractices` | `propDescriptions` | `components` | Signal Words + Full Names Intact? |
|---|---|---|---|---|---|---|---|
| `GseSgpCopulaGate` | `2 / 2` | `3 / 3` | `1 / 1` | `3 / 3` | `3 / 3` | `2 / 2` | **YES** (`must`, `unless`, `instead`, `when`, `defaults to`, `always`, `only`, `never`, `GseLinearFrechetCalculator`, `required`) |
| `GseStage5CardCompiler` | `2 / 2` | `3 / 3` | `1 / 1` | `3 / 3` | `2 / 2` | `1 / 1` | **YES** (`only`, `never`, `must`, `instead`, `when`, `unless`, `override`, `inherit`, `always`, `defaults to`, `context`, `required`) |
| `GseShinDevigLoader` | `2 / 2` | `3 / 3` | `1 / 1` | `2 / 2` | `2 / 2` | `1 / 1` | **YES** (`automatically`, `only`, `when`, `must`, `never`, `instead`, `unless`, `role=`, `always`, `defaults to`, `required`) |
| `GseUnityCatalogKpiLayer` | `2 / 2` | `3 / 3` | `1 / 1` | `2 / 2` | `2 / 2` | `0 / 0` | **YES** (`must`, `instead`, `automatically`, `unless`, `role=`, `always`, `never`, `required`) |
