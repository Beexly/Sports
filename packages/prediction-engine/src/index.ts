// allow: SIZE_OK - package-root export barrel kept stable for downstream imports.
export {
  scoreGame,
  scoreGames,
  americanToImpliedProbability,
  removeVig,
  averageAmericanPrices,
  boundAmericanPrice,
  MAX_ABS_AMERICAN_PRICE,
  clamp,
  toEdgeIndex,
  isThreeWayMoneylineSport,
  isPublishableSpreadLine,
  isBaseballSport,
  BASEBALL_RUN_LINES,
  isQuotedBookLine,
  lineIntegrityPublishGuardEnabled,
  NON_BOOK_BOOKMAKER_KEYS,
  isRealBookmakerKey,
} from "./scoring.js";
export {
  computeGameContext,
  computeLineMovementScore,
  computeRestAdvantageScore,
  computeHistoricalFormScore,
  computeDataQuality,
  // v4
  computeHeadToHeadScore,
  computeVenueFormScore,
  computeCrossMarketScore,
  computeUncertaintyPenalty,
  // v5
  computeScheduleStressScore,
  // v5.3 Sovereign Signal Plane (vision.*, ftn.*, qbr.*, snaps.*, cognitive.*, ngs.*)
  SOVEREIGN_SIGNAL_PLANE_WEIGHTS,
  computeSovereignSignalPlaneContribution,
} from "./game-context.js";
export type {
  GameContextInput,
  GameContextScores,
  AtsFormBucket,
  SovereignSignalContribution,
  SovereignSignalPlaneSummary,
} from "./game-context.js";
export { calculatePickResult, selectGradingLine, selectionIsHomeSide } from "./settlement.js";
export type { SettlementResult } from "./settlement.js";
// Mint-time calibration history builder — pure mapper from settled picks to
// CalibrationHistoryRow[] for calibrationHistoryWithholds. Fail-open on absence.
export { buildCalibrationHistory } from "./calibration/build-calibration-history.js";
export type { SettledPickHistorySource } from "./calibration/build-calibration-history.js";
// The published-line rule: the customer-visible / locked / graded handicap is the
// nearest line a book actually posted, never the raw consensus mean (which makes
// PUSH structurally unreachable for spreads and totals). See published-line.ts.
export { snapToPostedLine, formatPublishedLine } from "./published-line.js";
// Historical backfill settlement engine ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â re-run the FROZEN model on past games
// using ONLY pre-game data, then settle vs the known result (no-lookahead by design).
export {
  assemblePreGameFeatures,
  extractSettlementFacts,
  buildHistoricalOddsInput,
  scoreHistoricalGame,
  settleHistoricalPick,
  replayAndSettleGame,
  backfillPickKey,
  LookaheadLeakError,
  POST_KICKOFF_FIELDS,
} from "./historical-replay.js";
export type {
  RawScheduleRow,
  PreGameFeatures,
  SettlementFacts,
  SettledHistoricalPick,
  PostKickoffField,
} from "./historical-replay.js";
// Closing-Line Value ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â sharp-grade credibility metric (pure; not yet surfaced publicly)
export {
  computeSpreadClv,
  computeTotalClv,
  computeMoneylineClv,
  summarizeClv,
} from "./clv.js";
export type {
  ClvVerdict,
  SpreadSide,
  TotalSide,
  PointsClvResult,
  MoneylineClvResult,
  ClvSummary,
} from "./clv.js";
// CLV capture ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â derive the closing line from the timestamped odds history and
// grade a pick's lock-time line/price against it. Pure; the settlement pipeline
// supplies real rows and persists the graded result.
export {
  deriveClosingSnapshotFromOdds,
  gradePickClv,
} from "./clv-capture.js";
export type {
  PickKind,
  ClosingOddsRow,
  ClosingSnapshot,
  ClvKind,
  ClvGrade,
} from "./clv-capture.js";
// Edge engine ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â surfaces a pick only where INDEPENDENT estimators (Poisson model,
// Kalshi exchange, FPI, ClubElo, DixonÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œColes, ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¦) diverge from the sportsbook fair
// value AND are not contradicted by a referee. Wired into moneyline scoring via
// context.independentFairValues + deriveRankingProbability (MODEL_VERSION ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¥ v5.2.0).
// Pure functions; no I/O. Founder-gated only for map activation / floors, not assessEdge.
export {
  assessEdge,
  SPEAK_EDGE,
  LEAN_EDGE,
} from "./edge-engine.js";
// Market-free source agreement for the no-book signal path. The signal slate
// stamped `agreement` from a source COUNT (>= 2 -> CONFIRMS), so two estimators
// reading opposite directions were recorded as corroborated and the pick
// explainer printed that word to customers. See independent-agreement.ts.
export {
  sourceAgreement,
  SOURCE_DIRECTION_EPSILON,
} from "./independent-agreement.js";
export type { SourceAgreement, AgreementInput } from "./independent-agreement.js";
// The fantasy variance model — OUR projection. Deliberately separate from the
// process grade, which is context and never a forecast. See fantasy-variance.ts
// for the measured-CV snapshot and the McCaffrey spot-check falsifiers.
export {
  buildVarianceProjections,
  recencyWeight,
  classifyCvSource,
  RECENCY_HALF_LIFE_WEEKS,
  SHRINKAGE_KAPPA_GAMES,
  SPEC_POSTED_POSITIONAL_CV,
  POSITIONAL_CV_SNAPSHOT,
  PROJECTION_BANDS,
  DEFAULT_BAND_COVERAGE,
  bandFor,
  projectionInterval,
  BAND_SUPPRESSED_POSITIONS,
  POSITIONAL_BASELINE_LABEL,
} from "./fantasy-variance.js";
export type {
  PlayerWeek,
  VarianceModelInput,
  ProjectionRow,
  CvSource,
  ModelPosition,
  ProjectionBand,
  ProjectionInterval,
  BandKind,
  ProcessGradeIsNeverPublishable,
} from "./fantasy-variance.js";
export type {
  IndependentEstimate,
  EdgeInput,
  EdgeDecision,
  AnchorAgreement,
  EdgeAssessment,
} from "./edge-engine.js";
// Conviction tier ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â the honest "70% tier" selector (additive, gated off; see
// docs/path-to-70.md). Classifies a pick on calibrated P + edge + CLV history.
export {
  convictionTier,
  summarizeConviction,
  BREAK_EVEN_PROBABILITY,
  CONVICTION_MIN_PROBABILITY,
  CONVICTION_MIN_CLV_BEAT_RATE,
  CONVICTION_MIN_CLV_SAMPLE,
} from "./conviction-tier.js";
export type {
  ConvictionTier,
  ConvictionInput,
  ConvictionResult,
} from "./conviction-tier.js";
// Calibration application ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â confidence ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ calibrated win probability (self-suppressing
// until a settled sample exists; activation is an audited MODEL_VERSION step). See
// docs/path-to-70.md. Additive: does not touch the live scoring path or the freeze.
export {
  buildCalibrator,
  DEFAULT_MIN_CALIBRATION_SAMPLE,
} from "./calibration-apply.js";
export type { Calibrator, CalibratedProbability } from "./calibration-apply.js";
// Book-path â‰¥80 confidence tail shrink (v5.3.0, inverted band only). Pure,
// additive, DISABLED BY DEFAULT â€” identity unless BOOK_PATH_TAIL_SHRINK_ENABLED
// and CALIBRATION_ADJUSTMENTS_ENABLED are both true. Never touches
// independentEdge / rankingP / selection. See book-path-tail-shrink.ts.
export {
  shrinkBookPathTailConfidence,
  bookPathTailShrinkScore,
  reportBookPathTailShrink,
  BOOK_PATH_TAIL_FLOOR,
  BOOK_PATH_TAIL_CEILING,
  BOOK_PATH_TAIL_STRENGTH,
} from "./book-path-tail-shrink.js";
export type {
  BookPathTailShrinkOptions,
  BookPathTailShrinkResult,
  BookPathTailRow,
  BookPathTailShrinkReport,
} from "./book-path-tail-shrink.js";
// market_clv_features â€” CLV lock/close feature extractor for the Elite
// line-value ledger and the ESTABLISHED â‰¥52.4% gate. Flag default off.
export {
  extractMarketClvFeatures,
  clvBpsFromPrices,
  lineMoveForUs,
  beatCloseRate,
  MARKET_CLV_FEATURES_FLAG,
} from "./market-clv-features.js";
export type {
  MarketClvPrices,
  MarketClvFeatures,
  MarketClvOptions,
  MarketClvSide,
} from "./market-clv-features.js";
// Competitive/research signal gap map â€” precise file:line inventory. Pure data.
export {
  SIGNAL_GAP_MAP,
  signalGapSummary,
} from "./signal-gap-map.js";
export type { SignalGapEntry, SignalGapStatus } from "./signal-gap-map.js";
export * from "./constants.js";
// expected_turnover_diff is exported below beside the other signal modules.
export * from "./trend-discovery.js";
export { getPlatformConfig } from "./platform-config.js";
export type { PlatformConfig, ConfidenceDisplayMode } from "./platform-config.js";
export { getReadinessGates, bootstrapGateResponse } from "./readiness.js";

// =====================================================================
// Literature index — pgvector retrieval over the structured premises
// and the MIND corpus. See packages/prediction-engine/src/literature/.
// =====================================================================
export {
  LITERATURE_EMBEDDING_MODEL,
  LITERATURE_EMBEDDING_DIM,
  premiseEmbeddingText,
  eventEmbeddingText,
  normalizeVector,
  openRouterEmbedder,
  hashedEmbedder,
} from "./literature/literature-embeddings.js";
export type { Embedder, EmbeddingResult } from "./literature/literature-embeddings.js";

export {
  LITERATURE_PILLARS,
  derivePillars,
  pillarsForSignal,
} from "./literature/literature-pillars.js";
export type { LiteraturePillar } from "./literature/literature-pillars.js";
export {
  MEASURE_REGISTRY,
  MEASURE_RESOLUTION_ORDER,
  CONCEPT_MIN_SUPPORT,
  resolveMeasure,
  directionSign,
  agreementFor,
  conceptActivationScore,
  measurableTags,
} from "./literature/literature-measures.js";
export type {
  MeasureSpec,
  MeasureLevel,
  MeasureResolution,
  MeasureRefusal,
  PremiseDirection,
} from "./literature/literature-measures.js";
export {
  isGameKey,
  resolveOwnGameOutcome,
  groundingFor,
} from "./literature/literature-residual-grounding.js";
export type {
  GroundingDb,
  OwnGameOutcome,
} from "./literature/literature-residual-grounding.js";

export {
  mindRecordToPremise,
  bridgeRecordToPremise,
  premiseContentHash,
  vectorLiteral,
  indexPremises,
  indexCorpusItems,
} from "./literature/literature-index-builder.js";
export type {
  SqlClient,
  PremiseInput,
  CorpusItemInput,
  IndexedPremise,
  BuildReport,
} from "./literature/literature-index-builder.js";

export {
  retrieveForEvent,
  applyResidualFeedback,
  promotePremisesToCausalEdges,
  runInterventionTest,
  makeEventKey,
  // ALIASED, NOT BARE. (Fixed 2026-10-20.)
  //
  // This module and ./performance-ci.js each export a function called
  // `normalCdf`, and the barrel bound BOTH under the bare name. That is
  // a duplicate export, and it is not a cosmetic one: it made
  // `src/index.ts` fail to transform, which broke THREE test files
  // that import the barrel --
  //
  //   src/__tests__/log-loss-isotonic-debug.test.ts
  //   src/metrics/__tests__/metric-birth-certificate.test.ts
  //   src/__tests__/honesty/honesty-surface.test.ts
  //
  // all with "Multiple exports with the same name \"normalCdf\"".
  //
  // The barrel's canonical `normalCdf` is the one from
  // ./performance-ci.js -- it was bound first, and the other module's
  // own comment says so ("This module's normalCdf is its own
  // ~5e-10 Abramowitz-Stegun approximation; the barrel already binds
  // `normalCdf` from ./performance-ci.js"). So the literature one is
  // exported under a distinct name and nothing loses the binding.
  normalCdf as literatureNormalCdf,
  DEFAULT_TOP_K,
  DEFAULT_MIN_SIMILARITY,
} from "./literature/literature-retrieval.js";
export type {
  LiteratureEvent,
  RetrievedPremise,
  RetrievalOutcome,
} from "./literature/literature-retrieval.js";

// Literature discovery — the broader raw corpus, surfaced only on repeated
// retrieval, structured only then.
export {
  findDiscoveryCandidates,
  recordDiscoveryHit,
  promoteDiscoveryToPremise,
  runDiscoverySweep,
  DEFAULT_DISCOVERY_THRESHOLD,
} from "./literature/literature-discovery.js";
export type { DiscoveryCandidate } from "./literature/literature-discovery.js";

// Causal promotion — premises to edges, then do-calculus on promoted edges only.
export {
  runCausalPromotionSweep,
  listPromotedEdges,
  retireFailedEdges,
  PROMOTION_CRITERIA,
} from "./literature/literature-causal.js";
export type {
  CausalEdgeRecord,
  CausalPromotionReport,
  InterventionOutcome,
} from "./literature/literature-causal.js";
export type { ReadinessGates } from "./readiness.js";
// Proof-of-record ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â tamper-evident Merkle commitment over published picks.
export {
  hashLeaf,
  merkleRoot,
  merkleRootFromLeafHashes,
  inclusionProof,
  verifyInclusion,
  canonicalPickPayload,
  parseCanonicalPayload,
} from "./proof-of-record.js";
export type { HashFn, PickRecord, MerkleSibling, MerkleProof } from "./proof-of-record.js";
// Pre-result proof receipt ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â freeze + verify a tamper-evident per-pick claim.
export {
  buildPickProofReceipt,
  verifyPickProofReceipt,
  isPlausibleEntryOdds,
  ENTRY_ODDS_MIN_ABS,
  MARKET_FAIR_METHOD_TAG,
  modelProbForReceipt,
  featureHashForDisplay,
} from "./pick-proof-receipt.js";
export type {
  PickProofInput,
  PickProofReceipt,
  ReceiptModelProbSource,
} from "./pick-proof-receipt.js";
// Slate commitment (commit-reveal) ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â pre-register the whole population; kills cherry-picking.
export {
  buildSlateCommitment,
  provePickInSlate,
  verifyPickInSlate,
  planSlateCommitment,
  dailySlateKey,
} from "./slate-commitment.js";
export type { SlateCommitment, SlateVerification, SlatePlan, SlatePlanInput, SlateLeaf } from "./slate-commitment.js";
export { buildPickSignalSnapshot } from "./signal-snapshot.js";
export type { PickSignalSnapshotData } from "./signal-snapshot.js";
export {
  EVIDENCE_FACTOR_DEFINITIONS,
  buildEvidenceReadinessMatrix,
  getEvidenceFactorDefinition,
} from "./evidence-readiness-matrix.js";
export type {
  BuildEvidenceReadinessMatrixInput,
  EdgeLabVerdictInput,
  EvidenceFactorDefinition,
  EvidenceFactorKey,
  EvidenceMatrixRow,
  EvidenceMatrixStatus,
  EvidenceReadinessMatrix,
  FailureHorizon,
} from "./evidence-readiness-matrix.js";
// v6 ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â bankroll math helpers. Exported for future model work; not wired to
// the public API until price provenance and policy review are complete.
export {
  recommendStake,
  fullKellyFraction,
  unitsFromKelly,
  americanToDecimalOdds,
  KELLY_FRACTION,
  MAX_UNITS_PER_PICK,
  MIN_CONFIDENCE_FOR_STAKE,
  MIN_EDGE_FOR_STAKE,
} from "./kelly.js";
export type { KellyStake, StakeInput } from "./kelly.js";
// v6 ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â Poisson model (helper module, not yet wired into scoring)
export {
  factorial,
  poissonPmf,
  poissonCdf,
  jointScoreMatrix,
  moneylineProbabilities,
  overUnderProbabilities,
  poissonConsistencyScore,
  assertTeamRatesAvailable,
} from "./poisson.js";
// Skellam margin / cover ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â hockey/baseball/soccer (same sport gate as Poisson).
// Live: source "skellam_cover" on SPREAD rankingP only. NFL key-numbers are separate.
export {
  skellamPmf,
  skellamCdf,
  skellamPmfGrid,
  skellamCoverProbabilities,
  skellamCoverFairValue,
  isSkellamValidSport,
  DEFAULT_SKELLAM_MAX_GOALS,
  SKELLAM_SPORT_PREFIXES,
  SKELLAM_COVER_SOURCE,
} from "./skellam.js";
export type {
  SkellamCoverInput,
  SkellamCoverProbabilities,
  SkellamCoverFairValue,
  SkellamPmfPoint,
} from "./skellam.js";
// #11 ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â team scoring rates computed from REAL stored final scores (no new
// provider, no fabricated ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â») ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ an INDEPENDENT Poisson fair value that slots into
// the edge engine as a 2nd estimator. Pure; the ingestion-cron wiring +
// TEAM_RATES_AVAILABLE=true + MODEL_VERSION bump are founder-gated.
export {
  computeTeamScoringRates,
  estimateMatchupLambdas,
  poissonIndependentFairValue,
  isPoissonValidSport,
  MIN_GAMES_FOR_RATES,
  DEFAULT_HOME_ADVANTAGE,
} from "./team-rates.js";
export type {
  TeamGameRecord,
  TeamScoringRates,
  MatchupLambdas,
  PoissonFairValueInput,
  PoissonFairValue,
} from "./team-rates.js";
// DixonÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œColes ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¾(ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â) soccer independent (market-free; TeamGameLog ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â» + low-score corr).
export {
  dixonColesTau,
  jointScoreMatrixDixonColes,
  dixonColesMoneylineProbabilities,
  dixonColesIndependentFairValue,
  isDixonColesValidSport,
  clampDixonColesRho,
  DEFAULT_DIXON_COLES_RHO,
} from "./dixon-coles.js";
export type {
  DixonColesFairValueInput,
  DixonColesFairValue,
} from "./dixon-coles.js";
export {
  deriveRankingProbability,
} from "./ranking-prob.js";
export type {
  RankingProbSource,
  RankingProbResult,
} from "./ranking-prob.js";
export {
  fitEloRatingsFromResults,
  eloFairValueFromRatings,
  eloHomeWinFromRatings,
} from "./elo-from-results.js";
export type { EloResultGame } from "./elo-from-results.js";
// ESPN PowerIndex ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ independent win probability (logistic). Model-fair only.
export {
  powerIndexToWinProbs,
  powerIndexToIndependentFairValue,
  sigmoidMargin,
  resolvePowerIndexSport,
  POWERINDEX_MARGIN_SCALE,
  POWERINDEX_HFA,
} from "./espn-powerindex.js";
export type {
  PowerIndexSport,
  PowerIndexLogisticInput,
  PowerIndexLogisticResult,
} from "./espn-powerindex.js";
// MLB / general standings win% ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ independent ML fair value.
export {
  standingsWinPctToWinProbs,
  standingsWinPctToIndependentFairValue,
} from "./standings-strength.js";
export type { StandingsStrengthInput } from "./standings-strength.js";
// NFL opponent-adjusted EPA ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ independent ML fair value.
export {
  nflEpaToWinProbs,
  nflEpaToIndependentFairValue,
  NFL_EPA_MARGIN_SCALE,
  NFL_EPA_HFA,
  NFL_EPA_MIN_GAMES,
} from "./nfl-epa-fair-value.js";
export type { NflEpaFairValueInput } from "./nfl-epa-fair-value.js";
// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â probability calibration toolkit (isotonic/PAVA, Brier decomposition, ECE).
// NOT wired into live scoring; built for the future human-gated MODEL_VERSION
// calibration that turns the confidence score into a calibrated win probability.
export {
  isotonicCalibration,
  centeredIsotonicCalibration,
  countDistinctPredictions,
  brierDecomposition,
  expectedCalibrationError,
  reliabilityCurve,
  timeHoldoutSplit,
  selectedSliceEce,
} from "./probability-calibration.js";
export type {
  CalibrationSample,
  IsotonicModel,
  BrierDecomposition,
  ReliabilityBin,
  TimestampedCalibrationSample,
  TimeHoldoutSplit,
  SelectedSliceEceArgs,
  SelectedSliceEceResult,
} from "./probability-calibration.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â parametric calibration maps (Platt, Beta) + cross-validated selection
// across calibrator families (the honest fix for "isotonic by fiat"). Composes
// the isotonic/ECE toolkit above; equal-mass ECE for robust small-fold scoring.
export {
  plattScaling,
  betaCalibration,
  equalMassEce,
  selectCalibrator,
  applyCorpusRegularizedBookPathCalibration,
} from "./calibration-map.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â temperature scaling (one-parameter overconfidence softener). Not live.
export { fitTemperature, applyTemperature } from "./temperature-scaling.js";
export type { TemperatureModel } from "./temperature-scaling.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â log-loss optimization + isotonic diagnostics (offline; apply OFF).
export {
  meanLogLossAtTemperature,
  temperatureLogLossGradient,
  fitTemperatureNewton,
  diagnoseLogLoss,
  holdoutLogLoss,
  logLoss,
  meanLogLoss,
} from "./log-loss-optimize.js";
export type { LogLossSliceReport } from "./log-loss-optimize.js";
export { debugIsotonicCalibration } from "./isotonic-debug.js";
export type { IsotonicDebugReport } from "./isotonic-debug.js";
export type {
  CalibrationMethod,
  CalibratorFit,
  PlattModel,
  BetaModel,
  CalibratorScore,
  CalibratorSelection,
  CorpusRegularizedBookCalibrationInput,
  CorpusRegularizedBookCalibrationReceipt,
} from "./calibration-map.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â linear Thompson sampling contextual bandit (2026-07-02 ZK/ML dump,
// extraction ledger Cluster B). Dark, NOT wired: the future explore/exploit
// primitive for allocation decisions (content variants, estimator trials).
// Must NEVER gate a real-money action without its own founder-approved policy.
export {
  createLinTsState,
  selectAction,
  updateLinTs,
  thetaEstimate,
  MAX_LIN_TS_DIM,
} from "./linear-thompson.js";
export type {
  LinTsOptions,
  LinTsState,
  LinTsDecision,
} from "./linear-thompson.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â tamper-evident pre-registration of the calibration MAP itself (composes
// proof-of-record). NOT zero-knowledge; CommitmentEnvelope is a documented
// future seam only, proof always null. See ZK-ML-DUMP-EXTRACTION-LEDGER.md.
export {
  buildCalibrationCommitment,
  verifyCalibrationCommitment,
  toCommitmentEnvelope,
} from "./calibration-commitment.js";
export type {
  CalibrationCommitmentInput,
  CalibrationCommitment,
  CommitmentEnvelope,
} from "./calibration-commitment.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â anytime-valid CALIBRATION monitoring (the profit ledger's sibling):
// a Ville e-process testing "the stated probabilities are honest" continuously,
// two-sided (over/under-confidence) with a per-region bin layer. Dark, unwired;
// order-sensitive (settlement order required). Proven by adversarial-peeking MC.
export { anytimeCalibrationMonitor } from "./calibration-sequence.js";
export type {
  CalibrationSequenceSample,
  CalibrationSequencePoint,
  CalibrationSequenceResult,
  CalibrationSequenceOptions,
  CalibrationBinDiagnostic,
} from "./calibration-sequence.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â Pedersen homomorphic commitments (the ADDITIVE layer Merkle lacks:
// verify a published aggregate against per-pick commitments without opening the
// picks). Dark, unwired; ADDITIVE to the SHA-256 Merkle layer, never a
// replacement (classical DLOG only, NOT post-quantum). Group verified by
// execution. See ZK-ML-DUMP-EXTRACTION-LEDGER.md wave 7.
export {
  commit,
  openCommitment,
  addCommitments,
  aggregateCommitments,
  commitLedger,
  verifyLedgerAggregate,
  verifyGroup,
  encodeFixedPoint,
  DEFAULT_PEDERSEN_GROUP,
  PEDERSEN_P,
  PEDERSEN_Q,
  PEDERSEN_G,
  PEDERSEN_H,
} from "./pedersen-ledger.js";
export type { PedersenGroup, PedersenCommitment, LedgerCommitmentResult } from "./pedersen-ledger.js";

// Performance CIs for CONTINUOUS returns (ROI/units) ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â the BCa bootstrap
// counterpart to the Wilson interval (which only covers binomial win rate).
// Deterministic/seeded so a public performance band is reproducible from the
// sealed ledger by anyone. Honest uncertainty for the public loss ledger.
export { bcaCi, percentileCi, bcaMeanCi, percentileMeanCi, studentizedCi, studentizedMeanCi, empiricalBernsteinMeanCi, jackknifeStandardError, meanStandardError, meanStatistic, normalCdf, normalQuantile } from "./performance-ci.js";
export type { PerformanceCi, CiMethod, Statistic } from "./performance-ci.js";
export { bcaCoverageSelfAudit, studentizedCoverageSelfAudit } from "./coverage-self-audit.js";
export type { CoverageSelfAuditResult, CoverageSelfAuditOptions, CoverageVerdict } from "./coverage-self-audit.js";
export { anytimeValidLedger, initAnytimeFold, foldAnytimePick } from "./anytime-ledger.js";
export type {
  AnytimeLedgerResult,
  AnytimeLedgerPoint,
  AnytimeLedgerOptions,
  AnytimeFoldState,
  AnytimeFoldOptions,
} from "./anytime-ledger.js";
export { decomposeClv, informationScore } from "./clv-decomposition.js";
export type { ClvDecompositionItem, ClvDecompositionResult } from "./clv-decomposition.js";

// Player season projection (recency+games-weighted, regressed) and its
// honest backtest vs a carry-forward baseline. Forecasts; surfaced with their
// measured error, not auto-published.
export { projectPlayerSeason, backtestProjections } from "./player-projection.js";
export type { PlayerSeasonLine, PlayerProjection, ProjectionBacktest } from "./player-projection.js";

export {
  DEFAULT_PLAYER_RATE_SHRINKAGE_K,
  playerRateShrinkageWeight,
  buildEmpiricalBayesRatePrior,
  estimateBetaBinomialRatePosterior,
  estimateNormalNormalRatePosterior,
} from "./player-rate-posteriors.js";
export type {
  PlayerRatePosteriorFamily,
  PlayerRatePrior,
  EmpiricalBayesRateObservation,
  EmpiricalBayesPriorOptions,
  BetaBinomialPosteriorInput,
  NormalNormalPosteriorInput,
  PlayerRatePosterior,
} from "./player-rate-posteriors.js";
export {
  DEFAULT_MARKET_ANCHOR_ASSUMPTIONS,
  decomposeMarketAnchor,
  reconcileMarketAnchoredPlayers,
} from "./market-anchored-reconciliation.js";
export type {
  MarketAnchorTeamSide,
  MarketAnchorAssumptions,
  MarketAnchorInput,
  TeamVolumeAnchor,
  MarketAnchoredPlayerInput,
  MarketAnchoredPlayerProjection,
  MarketAnchorConservationCheck,
  MarketAnchoredReconciliation,
} from "./market-anchored-reconciliation.js";
export {
  DEFAULT_GAME_SCRIPT_ASSUMPTIONS,
  buildVegasWinProbabilityPath,
  projectGameScript,
} from "./game-script.js";
export type {
  GameScriptSide,
  GameScriptCheckpoint,
  PaceLabel,
  ScriptLabel,
  GameScriptAssumptions,
  TeamScriptInput,
  GameScriptInput,
  WinProbabilityPathPoint,
  TeamGameScriptProjection,
  GameScriptProjection,
} from "./game-script.js";
export {
  DEFAULT_AVAILABILITY_COX_COEFFICIENTS,
  buildKaplanMeierReturnCurve,
  coxAvailabilityMultiplier,
  projectAvailabilityRole,
} from "./availability-role-tenure.js";
export type {
  AvailabilityStatus,
  PracticeStatus,
  ReturnSpellObservation,
  KaplanMeierReturnPoint,
  RoleTenureObservation,
  AvailabilityCoxCoefficients,
  AvailabilityRoleInput,
  RoleTenureProjection,
  AvailabilityRoleProjection,
} from "./availability-role-tenure.js";
export {
  tweedieDeviance,
  fitTweedieBaseline,
  predictTweedieFantasyPoints,
  buildTemporalProjectionSplits,
  clarkWestTest,
  runTweedieBaselineBacktest,
  adaptiveConformalIntervals,
} from "./tweedie-baseline.js";
export type {
  TweedieProjectionSample,
  TweedieBaselineOptions,
  TweedieStump,
  TweedieBaselineModel,
  TemporalProjectionSplit,
  ProjectionSplitOptions,
  ClarkWestSample,
  ClarkWestReport,
  TweedieBacktestReport,
  AciObservation,
  AciInterval,
} from "./tweedie-baseline.js";
export {
  boundedAbsoluteLoss,
  updateHedgeWeights,
  runEarnedWeightEnsembleBacktest,
} from "./earned-weight-ensemble.js";
export type {
  EnsemblePredictionSample,
  EarnedWeightEnsembleOptions,
  EarnedWeightPrediction,
  EarnedWeightPromotionGate,
  EarnedWeightEnsembleReport,
} from "./earned-weight-ensemble.js";
export {
  buildRollingConformalWindows,
  runRollingMondrianConformal,
} from "./conformal-intervals.js";
export type {
  ConformalProjectionSample,
  RollingConformalOptions,
  RollingConformalWindow,
  MondrianConformalInterval,
  PositionCoverage,
  RollingConformalReport,
} from "./conformal-intervals.js";

// Elo independent-model backtest: results-only win probabilities, calibrated and
// comparable to the market baseline. Measurement only; not wired into scoring.
export { eloBacktest } from "./elo-backtest.js";
export type { EloBacktestGame, EloBacktestReport, EloBacktestOptions } from "./elo-backtest.js";

// Opponent-adjusted efficiency (DVOA/SRS-family) over public play-by-play.
export { opponentAdjustedRatings } from "./opponent-adjusted.js";
export type { TeamGameEfficiency, TeamRating, OpponentAdjustOptions } from "./opponent-adjusted.js";

// Weighted composite score ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â the "weight everything" matrix that blends hard
// metrics + soft signals (with confidence + freshness valves) into one number
// plus attributed contributions for interpretation/narration.
export { compositeScore } from "./composite-score.js";
export type { WeightedSignal, SignalContribution, CompositeScore, CompositeScoreOptions } from "./composite-score.js";
export { assessCalibrationContract } from "./gse-score/calibration-contract.js";
export type {
  CalibrationContractInput,
  CalibrationContractResult,
  CalibrationContractStatus,
} from "./gse-score/calibration-contract.js";
export { evaluateFeatureContract } from "./gse-score/feature-contract.js";
export type {
  FeatureContractDriver,
  FeatureContractInput,
  FeatureContractResult,
  FeatureContractStatus,
  FeatureSourcePolicy,
  FeatureSourceStatus,
  GseFeatureValue,
} from "./gse-score/feature-contract.js";
export { computeGseActionScore } from "./gse-score/gse-action-score.js";
export type {
  GseActionDecision,
  GseActionDriver,
  GseActionScoreInput,
  GseActionScoreResult,
} from "./gse-score/gse-action-score.js";
export { aggregateModelParliament } from "./gse-score/model-parliament.js";
export type {
  ModelParliamentDriver,
  ModelParliamentInput,
  ModelParliamentResult,
  ModelParliamentStatus,
  ModelVote,
} from "./gse-score/model-parliament.js";
export { computeNoBetStrength } from "./gse-score/no-bet-strength.js";
export type {
  NoBetDecision,
  NoBetDriver,
  NoBetRiskFactor,
  NoBetRiskInput,
  NoBetStrengthInput,
  NoBetStrengthResult,
} from "./gse-score/no-bet-strength.js";
export {
  GSE_METRIC_BIRTH_CERTIFICATES as GSE_PROPRIETARY_METRIC_BIRTH_CERTIFICATES,
  metricBirthCertificate as proprietaryMetricBirthCertificate,
  requireMetricBirthCertificate as requireProprietaryMetricBirthCertificate,
} from "./metrics/core/metric-birth-certificate.js";
export type {
  GseFormulaClass as ProprietaryFormulaClass,
  GseMetricBirthCertificate as ProprietaryMetricBirthCertificate,
  GseMetricFamily as ProprietaryMetricFamily,
  MetricPublicExposure as ProprietaryMetricPublicExposure,
  MetricValidationMethod as ProprietaryMetricValidationMethod,
} from "./metrics/core/metric-birth-certificate.js";
export {
  GSE_METRIC_ASSETS as GSE_PROPRIETARY_METRIC_ASSETS,
  GSE_METRIC_SOURCE_RIGHTS_POLICIES as GSE_PROPRIETARY_METRIC_SOURCE_RIGHTS_POLICIES,
  GSE_METRIC_SOURCE_RIGHTS_REGISTRY_FIXTURES as GSE_PROPRIETARY_METRIC_SOURCE_RIGHTS_REGISTRY_FIXTURES,
  evaluateMetricGraduation,
  evaluateMetricPayloadRights as evaluateProprietaryMetricPayloadRights,
  evaluateMetricSourceRights as evaluateProprietaryMetricSourceRights,
  filterMetricPayloadEnvelope as filterProprietaryMetricPayloadEnvelope,
  buildMetricResidualRollup as buildProprietaryMetricResidualRollup,
  buildMetricResidualRollups as buildProprietaryMetricResidualRollups,
  metricAsset as proprietaryMetricAsset,
  metricResidualRollupKey as proprietaryMetricResidualRollupKey,
  metricSourceRightsPolicy as proprietaryMetricSourceRightsPolicy,
  generateMetricDriftCard as generateProprietaryMetricDriftCard,
  generateMetricModelCard as generateProprietaryMetricModelCard,
  generateAllShadowMetricEvidenceFixtureCards as generateAllProprietaryShadowMetricEvidenceFixtureCards,
  generateShadowMetricEvidenceFixtureCards as generateProprietaryShadowMetricEvidenceFixtureCards,
  renderAllShadowMetricEvidenceReportsMarkdown as renderAllProprietaryShadowMetricEvidenceReportsMarkdown,
  renderShadowMetricEvidenceReportIndexMarkdown as renderProprietaryShadowMetricEvidenceReportIndexMarkdown,
  renderShadowMetricEvidenceReportMarkdown as renderProprietaryShadowMetricEvidenceReportMarkdown,
  adaptHistoricalValidationRecord as adaptProprietaryHistoricalValidationRecord,
  adaptHistoricalDistributionRecord as adaptProprietaryHistoricalDistributionRecord,
  conformalUncertaintyWidth as proprietaryConformalUncertaintyWidth,
  conformalUncertaintyWidthFromReport as proprietaryConformalUncertaintyWidthFromReport,
  reviewHistoricalValidationSources as reviewProprietaryHistoricalValidationSources,
  reviewHistoricalDistributionPayload as reviewProprietaryHistoricalDistributionPayload,
  runHistoricalDistributionAdapterFixtures as runProprietaryHistoricalDistributionAdapterFixtures,
  runHistoricalDistributionAdapterRecords as runProprietaryHistoricalDistributionAdapterRecords,
  runHistoricalValidationAdapterFixtures as runProprietaryHistoricalValidationAdapterFixtures,
  runHistoricalValidationAdapterRecords as runProprietaryHistoricalValidationAdapterRecords,
  summarizeHistoricalDistributionAdapterResults as summarizeProprietaryHistoricalDistributionAdapterResults,
  summarizeHistoricalValidationAdapterResults as summarizeProprietaryHistoricalValidationAdapterResults,
  runComposedDecisionMetricPayloadFixtures as runProprietaryComposedDecisionMetricPayloadFixtures,
  runDecisionWindowValidationSplits as runProprietaryDecisionWindowValidationSplits,
  runMetricValidationSplitFixtures as runProprietaryMetricValidationSplitFixtures,
  runRoleStabilityValidationSplits as runProprietaryRoleStabilityValidationSplits,
  summarizeComposedDecisionMetricPayloadFixtures as summarizeProprietaryComposedDecisionMetricPayloadFixtures,
  summarizeMetricValidationSplitResults as summarizeProprietaryMetricValidationSplitResults,
  COMPOSED_DECISION_METRIC_PAYLOAD_FIXTURES as PROPRIETARY_COMPOSED_DECISION_METRIC_PAYLOAD_FIXTURES,
  DECISION_WINDOW_VALIDATION_SPLITS as PROPRIETARY_DECISION_WINDOW_VALIDATION_SPLITS,
  HISTORICAL_DISTRIBUTION_ADAPTER_FIXTURES as PROPRIETARY_HISTORICAL_DISTRIBUTION_ADAPTER_FIXTURES,
  HISTORICAL_VALIDATION_ADAPTER_FIXTURES as PROPRIETARY_HISTORICAL_VALIDATION_ADAPTER_FIXTURES,
  metricSourceRightsPoliciesFromRegistry as proprietaryMetricSourceRightsPoliciesFromRegistry,
  metricSourceRightsPolicyFromRegistryEntry as proprietaryMetricSourceRightsPolicyFromRegistryEntry,
  ROLE_STABILITY_VALIDATION_SPLITS as PROPRIETARY_ROLE_STABILITY_VALIDATION_SPLITS,
  requireMetricAsset as requireProprietaryMetricAsset,
  SHADOW_METRIC_EVIDENCE_FIXTURES as PROPRIETARY_SHADOW_METRIC_EVIDENCE_FIXTURES,
  sourceRightsEnvelopeFromPolicy as proprietarySourceRightsEnvelopeFromPolicy,
} from "./metrics/core/index.js";
export type {
  GseMetricAsset as ProprietaryMetricAsset,
  GseModelCard as ProprietaryModelCard,
  MetricApiExposure as ProprietaryMetricApiExposure,
  MetricDriftCard as ProprietaryMetricDriftCard,
  MetricGraduationDecision as ProprietaryMetricGraduationDecision,
  MetricGraduationInput as ProprietaryMetricGraduationInput,
  MetricGraduationStatus as ProprietaryMetricGraduationStatus,
  MetricLicensingStatus as ProprietaryMetricLicensingStatus,
  MetricDriftCardInput as ProprietaryMetricDriftCardInput,
  MetricDriftCheck as ProprietaryMetricDriftCheck,
  MetricDriftDirection as ProprietaryMetricDriftDirection,
  MetricModelCardInput as ProprietaryMetricModelCardInput,
  ComposedDecisionMetricPayloadFixture as ProprietaryComposedDecisionMetricPayloadFixture,
  ComposedDecisionMetricPayloadFixtureId as ProprietaryComposedDecisionMetricPayloadFixtureId,
  ComposedDecisionMetricPayloadFixtureResult as ProprietaryComposedDecisionMetricPayloadFixtureResult,
  ComposedDecisionMetricPayloadFixtureSummary as ProprietaryComposedDecisionMetricPayloadFixtureSummary,
  DecisionWindowValidationSplit as ProprietaryDecisionWindowValidationSplit,
  MetricValidationSplitResult as ProprietaryMetricValidationSplitResult,
  MetricValidationSplitSummary as ProprietaryMetricValidationSplitSummary,
  RoleStabilityValidationSplit as ProprietaryRoleStabilityValidationSplit,
  ShadowEvidenceMetricId as ProprietaryShadowEvidenceMetricId,
  ShadowMetricEvidenceMarkdownReport as ProprietaryShadowMetricEvidenceMarkdownReport,
  HistoricalDecisionWindowRecord as ProprietaryHistoricalDecisionWindowRecord,
  HistoricalCalibrationDistributionRecord as ProprietaryHistoricalCalibrationDistributionRecord,
  HistoricalConformalUncertaintyDistributionRecord as ProprietaryHistoricalConformalUncertaintyDistributionRecord,
  HistoricalDriftPressureDistributionRecord as ProprietaryHistoricalDriftPressureDistributionRecord,
  HistoricalDistributionAdapterResult as ProprietaryHistoricalDistributionAdapterResult,
  HistoricalDistributionAdapterStatus as ProprietaryHistoricalDistributionAdapterStatus,
  HistoricalDistributionAdapterSummary as ProprietaryHistoricalDistributionAdapterSummary,
  HistoricalDistributionMetricId as ProprietaryHistoricalDistributionMetricId,
  HistoricalDistributionPayloadProfile as ProprietaryHistoricalDistributionPayloadProfile,
  HistoricalDistributionRecord as ProprietaryHistoricalDistributionRecord,
  ConformalUncertaintyIntervalInput as ProprietaryConformalUncertaintyIntervalInput,
  ConformalUncertaintyWidthBand as ProprietaryConformalUncertaintyWidthBand,
  ConformalUncertaintyWidthInput as ProprietaryConformalUncertaintyWidthInput,
  ConformalUncertaintyWidthMetric as ProprietaryConformalUncertaintyWidthMetric,
  ConformalUncertaintyWidthSourcePosture as ProprietaryConformalUncertaintyWidthSourcePosture,
  HistoricalMarketMirageRecord as ProprietaryHistoricalMarketMirageRecord,
  HistoricalPortfolioDistributionRecord as ProprietaryHistoricalPortfolioDistributionRecord,
  HistoricalRoleStabilityRecord as ProprietaryHistoricalRoleStabilityRecord,
  HistoricalValidationAdapterResult as ProprietaryHistoricalValidationAdapterResult,
  HistoricalValidationAdapterStatus as ProprietaryHistoricalValidationAdapterStatus,
  HistoricalValidationAdapterSummary as ProprietaryHistoricalValidationAdapterSummary,
  HistoricalValidationMetricId as ProprietaryHistoricalValidationMetricId,
  HistoricalValidationRecord as ProprietaryHistoricalValidationRecord,
  HistoricalValidationSourceReview as ProprietaryHistoricalValidationSourceReview,
  ShadowMetricEvidenceFixture as ProprietaryShadowMetricEvidenceFixture,
  ShadowMetricEvidenceFixtureCards as ProprietaryShadowMetricEvidenceFixtureCards,
  ValidationSplitMetricId as ProprietaryValidationSplitMetricId,
  ValidationSplitStatus as ProprietaryValidationSplitStatus,
  MetricResidualConfidenceMeaning as ProprietaryMetricResidualConfidenceMeaning,
  MetricResidualMetricId as ProprietaryMetricResidualMetricId,
  MetricResidualPlayInput as ProprietaryMetricResidualPlayInput,
  MetricResidualRollup as ProprietaryMetricResidualRollup,
  MetricResidualRollupExposure as ProprietaryMetricResidualRollupExposure,
  MetricResidualRollupKind as ProprietaryMetricResidualRollupKind,
  MetricPayloadEnvelope as ProprietaryMetricPayloadEnvelope,
  MetricPayloadEnvelopeField as ProprietaryMetricPayloadEnvelopeField,
  MetricPayloadEnvelopeInput as ProprietaryMetricPayloadEnvelopeInput,
  MetricPayloadEnvelopeMeta as ProprietaryMetricPayloadEnvelopeMeta,
  MetricPayloadExposure as ProprietaryMetricPayloadExposure,
  MetricPayloadField as ProprietaryMetricPayloadField,
  MetricPayloadFieldKind as ProprietaryMetricPayloadFieldKind,
  MetricPayloadRightsDecision as ProprietaryMetricPayloadRightsDecision,
  MetricPayloadRightsInput as ProprietaryMetricPayloadRightsInput,
  MetricSourceRightsDecision as ProprietaryMetricSourceRightsDecision,
  MetricSourceRightsInput as ProprietaryMetricSourceRightsInput,
  MetricSourceRightsPolicy as ProprietaryMetricSourceRightsPolicy,
  MetricSourceRightsRegistryEntry as ProprietaryMetricSourceRightsRegistryEntry,
  MetricSourceRightsStatus as ProprietaryMetricSourceRightsStatus,
  MetricSourceRightsUse as ProprietaryMetricSourceRightsUse,
  MetricValidationReport as ProprietaryMetricValidationReport,
  SourceRightsEnvelope as ProprietarySourceRightsEnvelope,
} from "./metrics/core/index.js";
export { dataReliabilityIndex } from "./metrics/source/data-reliability-index.js";
export type {
  DataReliabilityGrade,
  DataReliabilityIndex,
  DataReliabilityInput,
} from "./metrics/source/data-reliability-index.js";
export { marketGravityIndex as gseMarketGravityIndex } from "./metrics/market/market-gravity-index.js";
export type {
  MarketGravityIndex as GseMarketGravityIndex,
  MarketGravityInput as GseMarketGravityInput,
  MarketGravitySignal as GseMarketGravitySignal,
} from "./metrics/market/market-gravity-index.js";
export { staleLineRiskScore as gseStaleLineRiskScore } from "./metrics/market/stale-line-risk-score.js";
export type {
  StaleLineRiskBand as GseStaleLineRiskBand,
  StaleLineRiskInput as GseStaleLineRiskInput,
  StaleLineRiskScore as GseStaleLineRiskScore,
} from "./metrics/market/stale-line-risk-score.js";
export { marketMirageScore as gseMarketMirageScore } from "./metrics/market/market-mirage-score.js";
export type {
  MarketMirageBand as GseMarketMirageBand,
  MarketMirageScore as GseMarketMirageScore,
  MarketMirageScoreInput as GseMarketMirageScoreInput,
  MarketMirageSourcePosture as GseMarketMirageSourcePosture,
} from "./metrics/market/market-mirage-score.js";
export { expectedCompletionGse } from "./metrics/passing/expected-completion.js";
export type {
  ExpectedCompletionInput,
  ExpectedCompletionMetric,
} from "./metrics/passing/expected-completion.js";
export { qbBurdenIndex } from "./metrics/passing/qb-burden-index.js";
export type {
  QbBurdenBand,
  QbBurdenIndexInput,
  QbBurdenIndexMetric,
  QbBurdenSourcePosture,
} from "./metrics/passing/qb-burden-index.js";
export { receiverDifficultyIndex } from "./metrics/receiving/receiver-difficulty.js";
export type {
  ReceiverDifficultyInput,
  ReceiverDifficultyMetric,
} from "./metrics/receiving/receiver-difficulty.js";
export { expectedYacGse } from "./metrics/receiving/expected-yac.js";
export type {
  ExpectedYacInput,
  ExpectedYacMetric,
} from "./metrics/receiving/expected-yac.js";
export { yacCreationGse } from "./metrics/receiving/yac-creation.js";
export type {
  YacCreationInput,
  YacCreationMetric,
} from "./metrics/receiving/yac-creation.js";
export { rushEnvironmentIndex } from "./metrics/rushing/rush-environment-index.js";
export type {
  RushEnvironmentIndex,
  RushEnvironmentInput,
} from "./metrics/rushing/rush-environment-index.js";
export { expectedRushYardsGse } from "./metrics/rushing/expected-rush-yards.js";
export type {
  ExpectedRushYardsInput,
  ExpectedRushYardsMetric,
} from "./metrics/rushing/expected-rush-yards.js";
export { rushOverExpectedGse } from "./metrics/rushing/rush-over-expected.js";
export type {
  RushOverExpectedInput,
  RushOverExpectedMetric,
} from "./metrics/rushing/rush-over-expected.js";
export { roleVolatilityIndex } from "./metrics/role/role-volatility-index.js";
export type {
  RoleVolatilityBand,
  RoleVolatilityIndexInput,
  RoleVolatilityIndexMetric,
  RoleVolatilitySourcePosture,
} from "./metrics/role/role-volatility-index.js";
export { calibrationIntegrityGrade } from "./metrics/calibration/calibration-integrity-grade.js";
export type {
  CalibrationIntegrityGradeInput,
  CalibrationIntegrityGradeMetric,
  CalibrationIntegrityLetter,
  CalibrationIntegritySourcePosture,
} from "./metrics/calibration/calibration-integrity-grade.js";
export { driftPressureIndex } from "./metrics/calibration/drift-pressure-index.js";
export type {
  DriftPressureBand,
  DriftPressureIndexInput,
  DriftPressureIndexMetric,
  DriftPressureSourcePosture,
} from "./metrics/calibration/drift-pressure-index.js";
export {
  conformalUncertaintyWidth,
  conformalUncertaintyWidthFromReport,
} from "./metrics/calibration/conformal-uncertainty-width.js";
export type {
  ConformalUncertaintyIntervalInput,
  ConformalUncertaintyWidthBand,
  ConformalUncertaintyWidthInput,
  ConformalUncertaintyWidthMetric,
  ConformalUncertaintyWidthSourcePosture,
} from "./metrics/calibration/conformal-uncertainty-width.js";
export { noBetPressureMetric } from "./metrics/decision/no-bet-pressure.js";
export type {
  NoBetPressureBand,
  NoBetPressureInput,
  NoBetPressureMetric,
  NoBetPressureSourcePosture,
} from "./metrics/decision/no-bet-pressure.js";
export { playableWindowScore } from "./metrics/decision/playable-window-score.js";
export type {
  PlayableWindowBand,
  PlayableWindowScoreInput,
  PlayableWindowScoreMetric,
  PlayableWindowSourcePosture,
} from "./metrics/decision/playable-window-score.js";
export { portfolioFitScore } from "./metrics/decision/portfolio-fit-score.js";
export type {
  PortfolioFitBand,
  PortfolioFitScoreInput,
  PortfolioFitScoreMetric,
  PortfolioFitSourcePosture,
} from "./metrics/decision/portfolio-fit-score.js";
export { gseSignalScore } from "./metrics/decision/gse-signal-score.js";
export type {
  GseSignalGrade,
  GseSignalScore,
  GseSignalScoreInput,
} from "./metrics/decision/gse-signal-score.js";
export {
  GSE_NFL_METRIC_BIRTH_CERTIFICATES,
  metricBirthCertificate,
} from "./nfl/metric-birth-certificate.js";
export type {
  GseMetricBirthCertificate,
  GseMetricFamily,
  MetricPublicExposure,
} from "./nfl/metric-birth-certificate.js";
export {
  clamp as metricClamp,
  clamp01 as metricClamp01,
  normalizeClamped as metricNormalizeClamped,
  sigmoid as metricSigmoid,
  sortedDrivers as metricSortedDrivers,
  sourcePoliciesAllowed,
  uncertaintyFromEvidence,
  weightedMean as metricWeightedMean,
} from "./nfl/metric-core.js";
export type {
  MetricDirection,
  MetricDriver,
  MetricLifecycleStatus,
  MetricSourcePolicy,
  MetricSourceStatus,
  MetricUncertaintyBand,
} from "./nfl/metric-core.js";
export { gseExpectedCompletion } from "./nfl/expected-completion.js";
export type { GseExpectedCompletion, GseExpectedCompletionInput } from "./nfl/expected-completion.js";
export { gseReceiverDifficulty } from "./nfl/receiver-difficulty.js";
export type { GseReceiverDifficulty, GseReceiverDifficultyInput } from "./nfl/receiver-difficulty.js";
export { gseExpectedYac } from "./nfl/expected-yac.js";
export type { GseExpectedYac, GseExpectedYacInput } from "./nfl/expected-yac.js";
export { gseRushEnvironment } from "./nfl/rush-environment.js";
export type { GseRushEnvironment, GseRushEnvironmentInput } from "./nfl/rush-environment.js";
export { gseQbBurden } from "./nfl/qb-burden.js";
export type { GseQbBurden, GseQbBurdenInput } from "./nfl/qb-burden.js";
export { gseRoleVolatility } from "./nfl/role-volatility.js";
export type { GseRoleVolatility, GseRoleVolatilityInput } from "./nfl/role-volatility.js";
export {
  populationStabilityIndex,
  evaluateMetricDrift,
} from "./nfl/metric-drift.js";
export type { MetricDriftInput, MetricDriftResult, MetricDriftStatus } from "./nfl/metric-drift.js";
export { validateGseMetric } from "./nfl/metric-validation.js";
export type {
  GseMetricValidationInput,
  GseMetricValidationResult,
  GseMetricValidationStatus,
} from "./nfl/metric-validation.js";
export {
  NFL_KEY_NUMBERS,
  NFL_SIGNED_KEY_NUMBERS,
  MIN_SAMPLES_FOR_MARGIN_MIXTURE,
  continuousDensity,
  coverProbability,
  fitNflMarginMixture,
  homeCoverProbability,
  keyMassAt,
  marginsFromTeamGameRecords,
  mixtureCdf,
} from "./nfl/margin-mixture-model.js";
export type {
  CoverProbability,
  KeyNumberMass,
  MarginMixtureVerdict,
  NflMarginMixtureFit,
} from "./nfl/margin-mixture-model.js";
// Universal signal ledger ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â the persistent "weight everything" accumulation layer
// that bridges stored ledger rows to the composer (NOT wired into the live score).
export { composeLedger, ledgerAgeDays } from "./signal-ledger.js";
export type { LedgerSignalRow, ComposeLedgerOptions } from "./signal-ledger.js";

// The PRODUCER side of the ledger, and the weight tuner that scores it against
// settled outcomes. #924 shipped both modules but exported neither, so they were
// unreachable from outside this package; `signal-ledger-sources` is the adapter
// that reads the four populated entity tables into candidates. All three stay
// read-only and none is wired into the published score.
export {
  buildCandidate,
  categoryPrior,
  composeByEntity,
  normalizeReading,
  resolveWeight,
  CATEGORY_PRIORS,
} from "./signal-ledger-populator.js";
export type {
  LedgerCandidate,
  CandidateSourceRow,
  EntityType,
  WeightSource,
  ResolvedWeight,
} from "./signal-ledger-populator.js";
export {
  projectPlayerGameStats,
  projectSnapCounts,
  projectNextGenStats,
  projectInjuries,
  projectAllSources,
  explainProjection,
} from "./signal-ledger-sources.js";
export type {
  AnchorTable,
  MeasuredWeightTable,
  SignalAnchor,
  PlayerGameStatRow,
  SnapCountRow,
  NextGenStatRow,
  InjuryRow,
} from "./signal-ledger-sources.js";
export { pointBiserial, correlationToMultiplier, tuneSignalWeights, MIN_SAMPLES } from "./tune-signal-weights.js";
export type { KeyOutcome, TunedWeight } from "./tune-signal-weights.js";

// The CALL SITE for `tuneSignalWeights` above. Until this module existed the
// tuner had zero non-test callers, so every signal reaching the composer carried
// the flat CATEGORY_PRIORS weight (HEALTH 1.0, PRODUCTION 1.0) — a uniform 1
// asserted across ten keys whose raw readings span 103x in standard deviation.
// This module calls the tuner and pays the evidence floor in DISTINCT FIXTURES,
// because #924's row-counted floor was measured to be inflated by fixture
// triplication (see tune-signal-weights-grouped.ts).
export {
  measureSignalWeights,
  measuredWeightFor,
  formatWeightReport,
  MIN_FIXTURES,
} from "./tune-signal-weights-table.js";
export type {
  FixtureKeyOutcome,
  MeasuredKeyWeight,
  MeasuredVerdict,
  ReadingShape,
  SignalWeightTable,
  MeasureSignalWeightsOptions,
} from "./tune-signal-weights-table.js";

// The FAMILY-weight evidence census. Every signal in the registry carries a
// hand-assigned `trustWeight`, and the hierarchical pool carries
// `DEFAULT_FAMILY_PRIOR_WEIGHTS` (SITUATIONAL 0.12, NARRATIVE 0.05, …). Those
// numbers move a published probability and had never been measured against a
// settled outcome. This module measures them, stratified by pickType, and
// refuses to report "no effect" when the honest answer is "we do not know".
export {
  censusFamilyWeights,
  formatFamilyWeightReport,
  familiesRestingOnPriors,
  findCollinearFamilies,
  pickTypeMixDistance,
  stratifiedZ,
  twoProportionZ,
  twoTailedP,
  EVIDENCE_SATURATION_MULTIPLE,
  EVIDENCE_SATURATION_ROWS,
  MAX_PICKTYPE_SHARE,
  MIN_ABS_Z,
  MIN_STRATUM_OBSERVATIONS,
} from "./calibration/family-weight-evidence.js";
export type {
  FamilyStratum,
  FamilyWeightMeasurement,
} from "./calibration/family-weight-evidence.js";

// The GROUP-aware tuner. #924's floors and scales its evidence by the ROW count,
// but picks cluster by fixture (AGENTS.md: every NFL fixture is THREE `games`
// rows; the same model-signal selection is published per-series with byte-
// identical trueProb), so the row count is not the independent sample size.
// This counts DISTINCT groups and reports the row-count figure alongside so the
// inflation is visible rather than hidden. Same correlation, honest denominator.
export { tuneGroupedWeights, multiplierFrom } from "./tune-signal-weights-grouped.js";
export type { GroupedObservation, GroupedTunedWeight, GroupKey, TunedKey, TuneGroupsOptions } from "./tune-signal-weights-grouped.js";

// The anchor CENSUS that feeds the anchors above. V3-350 requires an AnchorTable
// and refuses to invent one, so without a measured population the whole chain
// projects nothing. This measures it from the caller's own rows: no hardcoded
// baseline, no wall clock, deterministic.
export { censusAnchors, formatCensusReport, RunningStats, MIN_CENSUS_ROWS } from "./signal-anchor-census.js";
export type {
  AnchorCensusStatus,
  CensusEntry,
  CensusReport,
  CensusObservation,
} from "./signal-anchor-census.js";

// Per-key SCALE + WEIGHT fit, and the committed table of the numbers it
// produced on prod. This is what replaces the uniform `weight = 1` that shipped
// on all 118,462 persisted rows: the raw values span a 103x range of standard
// deviations, so a uniform weight over them was an arithmetic average of ten
// different units. The fit is within-player (fixed effect removed) against a
// settled outcome, because the between-player number is mostly player identity.
export {
  fitSignalScales,
  formatScaleReport,
  normalizeWithScale,
  MIN_SCALE_FIXTURES,
} from "./signal-scale-fit.js";
export type {
  SignalScale,
  SignalScaleTable,
  ScaleVerdict,
  SignalScaleObservation,
  SignalOutcomeObservation,
  FitSignalScalesOptions,
} from "./signal-scale-fit.js";
export {
  SIGNAL_SCALES,
  SIGNAL_SCALE_KEYS,
  signalScaleFor,
  SIGNAL_SCALE_TABLE_VERSION,
  SIGNAL_SCALE_TABLE_SOURCE,
} from "./signal-scale-table.js";

// Player usage archetype (receiving lean / workload) from rushing/receiving usage.
export { classifyUsageProfile } from "./player-archetype.js";
export type { UsageProfileInput, UsageProfile, WorkloadTier } from "./player-archetype.js";

// Run-scheme lean (gap/power vs outside/zone) from PBP run direction.
export { classifyRushScheme } from "./player-rush-scheme.js";
export type { RushDirectionCounts, RushSchemeProfile } from "./player-rush-scheme.js";

export {
  assessUncertainty,
  wilsonInterval,
  type UncertaintyInput,
  type UncertaintyDisclosure,
  type ReliabilityTier,
  type LimitationFlag,
} from "./model-limitations.js";

// Exact binomial interval â€” conservative counterpart to Wilson. Used by the
// public performance / calibration CI layer so a headline rate is never a
// bare point estimate. NOTE: model-limitations already owns the name
// `wilsonInterval`; the stats.ts variant is exported as `statsWilsonInterval`.
export {
  wilsonLowerBound,
  wilsonInterval as statsWilsonInterval,
  binomialCoverage,
  clopperPearsonLowerBound,
  clopperPearsonInterval,
} from "./edge-lab/stats.js";
export type { ClopperPearsonInterval, WilsonInterval, BinomialCoverage } from "./edge-lab/stats.js";

// Schedule features (as-of rolling win% / point-diff). Fail-closed on thin history.
export {
  SCHEDULE_FEATURE_KEYS,
  buildScheduleFeatureRows,
} from "./edge-lab/schedule-features.js";
export type { ScheduleFeatureResult } from "./edge-lab/schedule-features.js";

// Edge-lab logistic trainer (ridge logistic on feature maps).
export { logisticTrainer } from "./edge-lab/logistic.js";
export type {
  LabeledExample,
  Predictor,
  Trainer,
  LogisticOptions,
} from "./edge-lab/logistic.js";

// Standings math (points / maxPoints / standingsFacts).
export {
  PLAYOFF_SPOTS_PER_CONFERENCE,
  points as standingsPoints,
  maxPoints as standingsMaxPoints,
  standingsFacts,
} from "./edge-lab/standings-math.js";
export type { TeamStandingRow, StandingsFacts } from "./edge-lab/standings-math.js";

// Game row + as-of feature store (schedule features input contract + leak wall).
export type { GameRow as EdgeLabGameRow } from "./edge-lab/game-row.js";
export {
  AsOfFeatureStore,
  AsOfViolationError,
} from "./edge-lab/asof-store.js";
export type {
  FeatureObservation,
  ServedRecord,
  IngestOptions,
} from "./edge-lab/asof-store.js";

// Edge-lab placebo / walk-forward eval (distinct from honesty/placebo-leak).
// shuffledTimePlacebo is renamed — honesty/placebo-leak already owns that name.
export {
  evVsClose,
  walkForwardEval,
  shuffledTimePlacebo as edgeLabShuffledTimePlacebo,
  conditionalMiProbe,
} from "./edge-lab/placebo.js";
export type {
  EvalRow as PlaceboEvalRow,
  FiredPlay,
  OofScore,
  EvalReport as PlaceboEvalReport,
  PlaceboOptions,
  PlaceboReport as EdgeLabPlaceboReport,
  MiProbeReport,
} from "./edge-lab/placebo.js";
export type {
  TimedRow as EdgeLabTimedRow,
  WalkForwardOptions,
} from "./edge-lab/walk-forward.js";

export {
  noVigFromAmericanPrices,
  consensusNoVig,
  marketDisagreementPct,
  marketGravityIndex,
  type MarketRead,
  type ConsensusMarketRead,
  type MarketGravity,
  type GravityBand,
} from "./market-read.js";
export {
  shinDevig,
  gotoConversion,
  powerDevig,
  impliedFromDecimalOdds,
  type ShinResult,
  type PowerDevigResult,
} from "./shin-devig.js";
export {
  conformalMarginSet,
  marginSetCovers,
  splitConformalQuantile,
  MIN_SAMPLES_MARGIN_SET,
  DEFAULT_MARGIN_SET_ALPHA,
} from "./conformal-margin-set.js";
export type { MarginCalibrationRow, MarginPredictionSet } from "./conformal-margin-set.js";
// Build-queue #4 ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ML independent estimator scaffold (kyleskom concept).
// Gradient-boosted stumps inference + honesty gate. Fed into independentFairValues
// ONLY after calibration proves it (same law as Poisson / Elo estimators).
// Reference: repo-firehose-review.md build-queue item #4; edge-engine.ts.
export {
  predictWinProb,
  toMlFairValue,
  fitReferenceModel,
  computeFeatureSchemaHash,
  FEATURE_SCHEMA_HASH,
  MIN_SAMPLE_SIZE,
  MODEL_MAX_AGE_DAYS,
} from "./ml-estimator.js";
export type {
  MlFeatureVector,
  MlModelObject,
  MlModelProvenance,
  DecisionStump,
  TrainingSample,
} from "./ml-estimator.js";

export { reduceLadder, RUNG_REQUIREMENTS } from "./ladder/reduce.js";
export { fanoutGameSettledHeartbeat } from "./ladder/heartbeat.js";
export type { GameSettledFanoutInput, GameSettledFanoutResult } from "./ladder/heartbeat.js";
export {
  nflverseSchedulesToReplayGames,
  replayHistoricalWeek,
  buildPurgedEmbargoedSplits,
  runMarketTotalReplayBacktest,
} from "./replay-harness.js";
export type {
  NflverseScheduleRow,
  ReplayGame,
  HistoricalWeekTarget,
  HistoricalWeekReplay,
  ReplaySplitOptions,
  WalkForwardSplit,
  ReplayBacktestReport,
} from "./replay-harness.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â SimHash (random-hyperplane LSH, Charikar) angular-similarity signatures
// with inverse-magnitude multi-probe querying. Dark, NOT wired into live scoring:
// the approximate-nearest-neighbor primitive for future "closest historical comp /
// games like this one" surfaces. See ZK-ML-DUMP-EXTRACTION-LEDGER.md, Cluster B.
export {
  buildSimhashModel,
  signature,
  hammingDistance,
  estimatedCosine,
  multiProbeSignatures,
  buildSimhashIndex,
  querySimhashIndex,
} from "./simhash.js";
export type {
  SimhashModel,
  SimhashSignature,
  SimhashIndex,
  SimhashQueryOptions,
} from "./simhash.js";

// Expected-metrics engine ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â our OWN expected-value metrics (CPOE / RYOE / xYAC)
// computed from public play-by-play, proven against Next Gen Stats. Pure,
// deterministic, fit-on-load; additive and dark. See docs/math/GSE_EXPECTED_METRICS.md.
export {
  fitRidge,
  predictRidge,
  fitLogistic,
  predictLogistic,
  computeExpectedMetricSchemaHash,
  rollupByPlayer,
  fitExpectedCompletionModel,
  predictCompletionProbability,
  computeCpoe,
  EXPECTED_COMPLETION_FEATURE_KEYS,
  EXPECTED_COMPLETION_MODEL_VERSION,
  MIN_DROPBACKS_TO_FIT,
  DEFAULT_MIN_PASSER_ATTEMPTS,
  fitExpectedRushModel,
  predictExpectedRushYards,
  computeRyoe,
  EXPECTED_RUSH_FEATURE_KEYS,
  EXPECTED_RUSH_MODEL_VERSION,
  MIN_RUSHES_TO_FIT,
  DEFAULT_MIN_RUSHER_ATTEMPTS,
  fitExpectedYacModel,
  predictExpectedYac,
  computeYacOverExpected,
  EXPECTED_YAC_FEATURE_KEYS,
  EXPECTED_YAC_MODEL_VERSION,
  MIN_CATCHES_TO_FIT,
  DEFAULT_MIN_RECEIVER_CATCHES,
  buildCalibrationReport,
  graduationVerdict,
  DEFAULT_GRADUATION_THRESHOLDS,
  fitExpectedPointsModel,
  predictScoreDistribution,
  predictExpectedPoints,
  expectedPointsAdded,
  deriveNextScore,
  EXPECTED_POINTS_FEATURE_KEYS,
  EXPECTED_POINTS_MODEL_VERSION,
  EP_OUTCOMES,
  EP_OUTCOME_VALUES,
  EP_REQUIRED_OUTCOMES,
  MIN_EP_PLAYS_TO_FIT,
  EP_DEFAULT_HALF_SECONDS,
  fitWinProbabilityModel,
  predictWinProbability,
  winProbabilityAdded,
  WIN_PROBABILITY_FEATURE_KEYS,
  WIN_PROBABILITY_MODEL_VERSION,
  MIN_WP_PLAYS_TO_FIT,
  isSuccessfulPlay,
  successRateByTeam,
  successRateByPlayer,
  successRateByDown,
  successRateBySituation,
  SUCCESS_RATE_MODEL_VERSION,
  SUCCESS_YARDAGE_FRACTION,
  buildDrives,
  DRIVES_MODEL_VERSION,
  buildEpCalibration,
  buildWpCalibration,
} from "./expected-metrics/index.js";
export type {
  LinearModel,
  LogisticModel,
  LogisticFitOptions,
  FeatureScaler,
  ExpectedMetricProvenance,
  PlayerExpectedMetric,
  PlayerPlayOutcome,
  RollupOptions,
  DropbackPlay,
  ExpectedCompletionModel,
  RushPlay,
  ExpectedRushModel,
  CatchPlay,
  ExpectedYacModel,
  GroundTruthPoint,
  CalibrationReport,
  GraduationVerdict,
  GraduationThresholds,
  GraduationResult,
  EpPlay,
  NextScoreOutcome,
  ExpectedPointsModel,
  RawScoringContext,
  WpPlay,
  WinProbabilityModel,
  SuccessPlay,
  SuccessRateSplit,
  DrivePlay,
  Drive,
  DriveResult,
} from "./expected-metrics/index.js";

// Model Promotion Gate - pure eligibility evaluator (paired-Brier EB-LCB +
// CLV non-inferiority + walk-forward integrity). Pure leaf functions
// (evaluatePromotion, recomputePromotionDecision, pairedBrierLcb,
// welchOneSidedNonInferiority, validateWalkForwardIntegrity) are exported
// from leaf modules at lines 3562-3575; window-hash.ts (computeWindowHash)
// uses node:crypto and stays excluded from this barrel because client
// components import @sports/prediction-engine (verified on Vercel deploy
// dpl_CgarwjnVmeV7). Import ./promotion/window-hash.js directly server-side.
// See docs/frontier/MODEL_PROMOTION_GATE_CONTRACT.md.

// Honesty surface - product No-Bet codes, Phase 0 placebo, Glass Ledger receipts
// (namespaced Product* to avoid colliding with gse-score NoBetDecision)
export {
  evaluateProductNoBet,
  PRODUCT_NO_BET_COPY,
  type ProductNoBetCode,
  type ProductNoBetEvidence,
  type ProductNoBetResult,
} from "./honesty/no-bet-gate.js";
export {
  runShuffledTimePlacebo,
  shuffleInPlace,
  mulberry32,
  type PlaceboReport,
  type PlaceboTrial,
  type PlaceboPair,
} from "./honesty/placebo-leak.js";

export {
  fingerprintPayload,
  buildReceipt,
  chainReceipts,
  recomputeChain,
  ledgerHead,
  type PickReceipt,
  type LedgerHead,
} from "./honesty/glass-receipts.js";
export { compareDevigMethods } from "./honesty/devig-method-compare.js";
export type {
  DevigMethodCompare,
  DevigMethodName,
  MethodFair,
  TwoWayBook,
} from "./honesty/devig-method-compare.js";
export {
  commitPick,
  revealPick,
  publicCommitPick,
  isPublicPicksEnabled,
} from "./honesty/commit-reveal.js";
export type { PickCommitment, PickCommitmentBody } from "./honesty/commit-reveal.js";

// Fire authority ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â dual-asOf + cal + LIVE_BOARD + selective composition (pure)
// Glass Ledger hash-chain math (pure; persistence is ingestion-pipeline)
export {
  GENESIS_HASH,
  LedgerIntegrityError,
  appendPick,
  appendSettlement,
  mintPickEntry,
  mintSettlementEntry,
  pickCommittedPayload,
  settlementCommittedPayload,
  nextLinkage,
  verifyChain,
  chainDigest,
  computeClvBps,
  isSettlement,
} from "./edge-lab/ledger-chain.js";
export type {
  LedgerPickEntry,
  LedgerSettlement,
  LedgerEntry,
  LedgerChain,
  PickEntryInput,
  SettlementEntryInput,
  ChainLinkage,
  ChainVerification,
  ChainDigest,
} from "./edge-lab/ledger-chain.js";

// Fire authority — dual-asOf + cal + LIVE_BOARD + selective composition (pure)
export {
  evaluateFireAuthority,
  topologyScore,
  FIRE_DEMO_SCENARIOS,
  type FireAuthorityInput,
  type FireAuthorityDecision,
  type FireRefuseReason,
} from "./edge-lab/fire-authority.js";

// Multiple-testing honesty ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â BH-FDR + append-only trials registry (Phase-3 gate)
export {
  TRIALS_GENESIS_HASH,
  createTrialsRegistry,
  verifyTrialEntries,
  benjaminiHochberg,
  TrialsRegistryError,
} from "./edge-lab/trials-registry.js";
export type {
  TrialKind,
  TrialOutcome,
  TrialInput,
  TrialEntry,
  TrialsRegistry,
  BhResult,
} from "./edge-lab/trials-registry.js";

// Unified prefire ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â run BEFORE selective FIRE (cheap topology refuse)
export {
  evaluateUnifiedPrefire,
  composePrefireWithSelective,
  type UnifiedPrefireInput,
  type UnifiedPrefireDecision,
  type PrefireRefuseReason,
} from "./edge-lab/unified-prefire.js";

// Fair Skill Brier (Wang et al.): BrS ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¹ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ (BÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¹ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢1)/B so binary ATD and K-way
// yards ladders are comparable. Not Murphy BSS vs grouped climatology.
export {
  FAIR_SKILL_BRIER_METHOD_TAG,
  indifferenceBrier,
  originalBrier,
  originalBrierFromBinaryUnit,
  fairSkillBrier,
  meanFairSkillBrier,
} from "./edge-lab/fair-skill-brier.js";

// Grouped climatology ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â score the props specialist against positionÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Âweek
// naive rates, not the pooled dummy. Positive BSS vs grouped is skill;
// beating pooled while losing to grouped is grouping-loss, not edge.
export {
  GROUPED_CLIMATOLOGY_METHOD_TAG,
  DEFAULT_MIN_CELL_N,
  brierMean,
  brierSkillScore,
  fitGroupedClimatology,
  predictGrouped,
  scoreAgainstClimatology,
} from "./edge-lab/grouped-climatology.js";
export type {
  BinaryOutcome,
  ClimatologySource,
  ClimTrainRow,
  CellRate,
  GroupedClimatology,
  GroupedPrediction,
  ScoredCase,
  ClimatologyScorecard,
} from "./edge-lab/grouped-climatology.js";

// Market consensus q (Bradley-Terry futures + logit blend). q only ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â never
// re-anchor independent p toward the market (Mania 3rd-place ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±=0.90 is a
// Brier win, not an edge).
export {
  bradleyTerryPair,
  consensusMarketQ,
  marketReanchorResidual,
} from "./edge-lab/market-consensus-q.js";
export type { LabeledQ, ConsensusQ, ReanchorResidual } from "./edge-lab/market-consensus-q.js";

// Hierarchical-Bayes props specialist (one-level Gamma-Poisson) plus nested
// player ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ position ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ league EB with empirical 1/n observation-noise
// calibration, market-priced e = p ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¹ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ q (never ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Âº = |2pÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¹ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢1|), and the
// observation-process layer: mean-dependent ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â (ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼), shrunken QL, idcap,
// recency discount, regime-shift band, expected surplus.
export {
  fitGroupPrior,
  posteriorRate,
  probOver as propsHbProbOver,
  probOverContinuous,
  shrinkageReport,
} from "./edge-lab/props-hb.js";
export type {
  RateSample,
  GammaPrior,
  GammaPosterior,
  ShrinkageRow,
} from "./edge-lab/props-hb.js";
export {
  gammaFromMoments,
  fitVarianceDecomposition,
  fitGroupPriorCalibrated,
  scaleObservation,
  posteriorRateCalibrated,
  fitNestedPriors,
  fitNestedPriorsLeaveOneOut,
  priorForGroup,
  scoreNestedPlayer,
  shrinkageReportNested,
  fitNestedByStat,
} from "./edge-lab/props-hb-nested.js";
export type {
  GroupedRateSample,
  VarianceMethod,
  VarianceDecomposition,
  NestedGroupPrior,
  NestedFit,
  NestedShrinkageRow,
} from "./edge-lab/props-hb-nested.js";
export {
  PROPS_HB_SOURCE,
  pricePropAgainstMarket,
  confidenceFromPOver,
} from "./edge-lab/props-priced-edge.js";
export type {
  PropBookQuote,
  PricedPropEdge,
  UnpricedPropEdge,
  PropEdgeResult,
} from "./edge-lab/props-priced-edge.js";
export {
  fitMeanVariance,
  fitMeanVarianceFromGameLogs,
  phiForMean,
  shrinkQuasiLikelihood,
  // scaleObservation is NOT re-exported here ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â props-hb-nested.js already
  // exports a function of that name with identical semantics (divide
  // total/games by clamped ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ). Both modules keep their own local copy for
  // internal use; the barrel surfaces exactly one to avoid a duplicate-export
  // compile error.
  posteriorRateObs,
  posteriorRateMeanVar,
  capGameLog,
  discountGameLog,
  aggregateGameLog,
  regimeShift,
  expectedExcess,
} from "./edge-lab/props-hb-obs.js";
export type {
  CountFamily,
  MeanVarianceFit,
  GameCount,
  PlayerGameLog,
  GameLogOptions,
  RegimeDirection,
  RegimeShift,
} from "./edge-lab/props-hb-obs.js";
export {
  CATCH_HB_METHOD_TAG,
  fitCatchPrior,
  posteriorCatch,
  betaBinomialProbOver,
  probOverReceptions,
  scoreReceptionsOver,
} from "./edge-lab/props-hb-catch.js";
export type { CatchSample, BetaPrior, BetaPosterior } from "./edge-lab/props-hb-catch.js";

// Kaunitz X1 math ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â named-book Shin q ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¥ ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¾ below the cross-book median.
// Log-only; priced:false. Not wired into process-sport (ox-alpha owns q ingest).
export {
  KAUNITZ_METHOD_TAG,
  DEFAULT_KAUNITZ_TAU,
  MIN_KAUNITZ_BOOKS,
  scanKaunitzOutliers,
} from "./edge-lab/kaunitz-outlier.js";
export type {
  KaunitzBookQuote,
  KaunitzBookRead,
  KaunitzFlag,
  KaunitzScan,
} from "./edge-lab/kaunitz-outlier.js";

// Rushing yards given attempts, not calendar games. Independent p.
export {
  RUSH_HB_METHOD_TAG,
  fitYardsPerAttemptPrior,
  posteriorYardsPerAttempt,
  probOverRushYardsGivenAttempts,
  probOverRushYards,
} from "./edge-lab/props-hb-rush.js";
export type { RushSample } from "./edge-lab/props-hb-rush.js";

// Rush attempts volume (count), not yards and not calendar games. Independent p.
export {
  RUSH_ATTEMPTS_HB_METHOD_TAG,
  fitRushAttemptsPrior,
  posteriorRushAttempts,
  probOverRushAttempts,
} from "./edge-lab/props-hb-rush-attempts.js";
export type { RushAttemptsSample } from "./edge-lab/props-hb-rush-attempts.js";

// Anytime TD given touches (rush att + rec), not calendar games. Independent p.
export {
  ATD_HB_METHOD_TAG,
  fitTdPerTouchPrior,
  pooledTdPerTouch,
  posteriorTdPerTouch,
  tdProbZero,
  tdProbZeroPoisson,
  probAnytimeTdGivenTouches,
  probAnytimeTd,
} from "./edge-lab/props-hb-atd.js";
export type { TouchTdSample } from "./edge-lab/props-hb-atd.js";

// X4 math ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â Kalshi two-way vs Shin book. Log-only; priced:false.
export {
  KALSHI_BOOK_METHOD_TAG,
  DEFAULT_KALSHI_BOOK_TAU,
  scanKalshiVsBooks,
} from "./edge-lab/kalshi-book-divergence.js";
export type {
  KalshiTwoWay,
  NamedBookTwoWay,
  KalshiBookFlag,
  KalshiBookResult,
  KalshiBookDenied,
} from "./edge-lab/kalshi-book-divergence.js";

// Catch rate by aDOT bucket. Independent p. Not a new Odds market.
export {
  ADOT_CATCH_METHOD_TAG,
  SHORT_ADOT_MAX,
  INTERMEDIATE_ADOT_MAX,
  adotOf,
  bucketAdot,
  fitAdotCatchPriors,
  posteriorAdotCatch,
  probOverReceptionsByAdot,
} from "./edge-lab/props-hb-adot-catch.js";
export type { AdotBucket, AdotCatchSample, BucketedCatchFit } from "./edge-lab/props-hb-adot-catch.js";

// Receiving yards as air-caught + YAC convolution. Independent p only.
// Does not ingest a new Odds market and does not touch ox-alpha ingest files.
export {
  AIR_YAC_METHOD_TAG,
  fitAirYacPriors,
  posteriorAirYac,
  nbPredictiveCdf,
  nbPredictivePmf,
  convolveSurvival,
  probOverYardsGivenReceptions,
  probOverReceivingYards,
} from "./edge-lab/props-hb-air-yac.js";
export type {
  AirYacSample,
  AirYacPriors,
  AirYacPosteriors,
} from "./edge-lab/props-hb-air-yac.js";

// Posted-price juice floor. e = p ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¹ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ q is not +EV at ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¹ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢110.
export {
  JUICE_FLOOR_METHOD_TAG,
  BREAK_EVEN_MINUS_110,
  postedBreakEven,
  edgeClearsPosted,
} from "./edge-lab/props-juice-floor.js";
export type { JuiceFloorResult, JuiceFloorDenied } from "./edge-lab/props-juice-floor.js";

// Receiving TDs given targets, not ATD-given-touches. Independent p.
export {
  REC_TD_HB_METHOD_TAG,
  fitRecTdPerTargetPrior,
  pooledRecTdPerTarget,
  posteriorRecTdPerTarget,
  recTdProbZero,
  recTdProbZeroPoisson,
  probRecTdGivenTargets,
  probRecTd,
} from "./edge-lab/props-hb-rec-td.js";
export type { RecTdSample } from "./edge-lab/props-hb-rec-td.js";

// Passing yards given attempts, not calendar games. Independent p only.
// Exposure = attempts (Poisson trials of yardage), not games.
export {
  PASS_YARDS_HB_METHOD_TAG,
  fitPassYardsPerAttemptPrior,
  posteriorPassYardsPerAttempt,
  probOverPassYards,
  probOverPassYardsGivenAttempts,
} from "./edge-lab/props-hb-pass-yards.js";
export type { PassYardsSample } from "./edge-lab/props-hb-pass-yards.js";

// Pass-yards air-yards-diff bind: couples the covariate bus
// (avgAirYardsDifferential) into the passing-yards | attempts model.
// Fail-closed on null/non-finite — never imputes. priced:false.
export {
  PASS_AIR_YARDS_DIFF_BIND_METHOD_TAG,
  bindPassAirYardsDiffSamples,
  boundPassAirYardsDiffSamples,
} from "./edge-lab/props-hb-pass-ayd-bind.js";
export type {
  PassAirYardsDiffBindRequest,
  PassAirYardsDiffBindResult,
  BoundPassYardsSample,
} from "./edge-lab/props-hb-pass-ayd-bind.js";

// Completed-air-yards (depth-of-target realized in completions) covariate
// bind: couples the covariate bus (avgCompletedAirYards) into the
// passing-yards model. Fail-closed on null/non-finite — never imputes.
// priced:false.
export {
  PASS_CAY_BIND_METHOD_TAG,
  bindPassCaySamples,
  boundPassCaySamples,
} from "./edge-lab/props-hb-cay-bind.js";
export type {
  PassCayBindRequest,
  PassCayBindResult,
  BoundPassYardsCaySample,
} from "./edge-lab/props-hb-cay-bind.js";

// Rushing TDs given rush attempts, not ATD-given-touches. Independent p.
export {
  RUSH_TD_HB_METHOD_TAG,
  fitRushTdPerAttemptPrior,
  pooledRushTdPerAttempt,
  posteriorRushTdPerAttempt,
  rushTdProbZero,
  rushTdProbZeroPoisson,
  probRushTdGivenAttempts,
  probRushTd,
} from "./edge-lab/props-hb-rush-td.js";
export type { RushTdSample } from "./edge-lab/props-hb-rush-td.js";

// Line shop: one p, N posted Americans, take the largest juice-floor surplus.
export {
  LINE_SHOP_METHOD_TAG,
  shopPostedPrices,
} from "./edge-lab/props-line-shop.js";
export type { ShopBook, ShopPick, ShopDenied } from "./edge-lab/props-line-shop.js";

// NGS as measurement (SEP / CPOE / RYOE / xYAC). Not live p. priced:false.
export {
  NGS_MEASURE_METHOD_TAG,
  measureSeparationAgainstNgs,
  measureExpectedAgainstNgs,
} from "./edge-lab/ngs-measurement-loop.js";
export type {
  SepPrediction,
  SepTruth,
  SepMeasurement,
  ExpectedFamily,
  ExpectedMeasurement,
} from "./edge-lab/ngs-measurement-loop.js";

// Catch rate by aDOT ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â NGS separation. Independent p. Not a new Odds market.
export {
  ADOT_SEP_METHOD_TAG,
  TIGHT_SEP_MAX,
  bucketSep,
  adotSepCell,
  fitAdotSepCatchPriors,
  posteriorAdotSepCatch,
} from "./edge-lab/props-hb-adot-sep.js";
export type { SepBucket, AdotSepCell, AdotSepCatchSample, AdotSepFit } from "./edge-lab/props-hb-adot-sep.js";

// Covariate bus: leak-safe NGS weekly-mean ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ next-game input features (p path).
// Pure, no I/O. Does NOT surface vendor expected/yoe y-axis metrics.
export {
  COVARIATE_BUS_TAG,
  covariateKey,
  latestPriorRow,
  nextGameCovariate,
  sepForKickoff,
} from "./edge-lab/covariate-bus.js";
export type {
  CovariateRow,
  CovariateField,
  CovariateCell,
  CovariateGrain,
  CovariateProvenance,
  StatType,
} from "./edge-lab/covariate-bus.js";

// SEP bind: couples the covariate bus (sepForKickoff) to the aDOTÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚ÂSEP catch
// sample. Fail-closed on null ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â never invents 3.0 yards. Honest weekly-mean
// grain forwarded verbatim. priced:false.
export { SEP_BIND_METHOD_TAG, bindSepSamples, boundSepSamples } from "./edge-lab/props-hb-adot-sep-bind.js";
export type { SepBindRequest, SepBindResult } from "./edge-lab/props-hb-adot-sep-bind.js";

// Catch-separation bind: couples the covariate bus (avgSeparation on
// CovariateRow) into the catches/receptions model (props-hb-catch). H2 Edge:
// books price catches on target volume but miss separation. Fail-closed on
// null/non-finite — never imputes. Honest weekly-mean grain forwarded verbatim.
// priced:false.
export {
  CATCH_SEPARATION_BIND_METHOD_TAG,
  bindCatchSeparationSamples,
  boundCatchSeparationSamples,
} from "./edge-lab/props-hb-separation-bind.js";
export type {
  CatchSeparationBindRequest,
  CatchSeparationBindResult,
  BoundSeparationCatchSample,
} from "./edge-lab/props-hb-separation-bind.js";

// YAC bind: couples the covariate bus (avgYac) to the air+YAC model.
// Fail-closed on null ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â never invents YAC. Honest weekly-mean grain forwarded
// verbatim. priced:false.
export { YAC_BIND_METHOD_TAG, bindYacSamples, boundYacSamples } from "./edge-lab/props-hb-air-yac-bind.js";
export type { YacBindRequest, YacBindResult, BoundAirYacSample } from "./edge-lab/props-hb-air-yac-bind.js";

// CPOE completion bind: couples the covariate bus (avgTimeToThrow + avgIntendedAirYards)
// + GSE-CPOE to the completions | attempts model. Fail-closed ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â drops samples
// when any covariate is missing. Never exposes vendor expected/y-axis metrics.
// priced:false.
export {
  CPOE_COMP_BIND_METHOD_TAG,
  GSE_CPOE_PROVENANCE,
  bindCpoeCompSamples,
  boundCpoeCompSamples,
} from "./edge-lab/props-hb-cpoe-comp-bind.js";
export type {
  CpoeCompBindRequest,
  CpoeCompBindResult,
  BoundCompSample,
} from "./edge-lab/props-hb-cpoe-comp-bind.js";

// Passer-rating bind: couples the covariate bus (PR 1 weekly NGS passerRating)
// to the pass-TDs | attempts model (props-hb-pass-td). Fail-closed on null /
// non-finite. Honest weekly-mean grain forwarded verbatim. priced:false. H2 Edge.
export {
  PASSER_RATING_BIND_METHOD_TAG,
  bindPasserRatingSamples,
  boundPasserRatingSamples,
} from "./edge-lab/props-hb-passer-rating-bind.js";
export type {
  PasserRatingBindRequest,
  PasserRatingBindResult,
  BoundPassTdSample,
} from "./edge-lab/props-hb-passer-rating-bind.js";

// Aggressiveness bind: couples the covariate bus weekly NGS `aggressiveness`
// (% throws into tight coverage, <1 yd) into the pass-TDs | attempts model
// (props-hb-pass-td). A QB forcing throws into tight windows has higher TD
// variance AND higher INT risk — the market doesn't separate the two.
// Fail-closed on null/non-finite. Honest weekly-mean grain forwarded verbatim.
// priced:false. H2 Edge.
export {
  AGGRESSIVENESS_BIND_METHOD_TAG,
  bindAggressivenessSamples,
  boundAggressivenessSamples,
} from "./edge-lab/props-hb-aggressiveness-bind.js";
export type {
  AggressivenessBindRequest,
  AggressivenessBindResult,
  BoundAggressivenessPassTdSample,
} from "./edge-lab/props-hb-aggressiveness-bind.js";

// Rush-yards bind: couples the covariate bus (pctAttemptsGte8Defenders + avgTimeToLos)
// to the rushing-yards | attempts model. Fail-closed on null ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â never invents stacking.
// Honest weekly-mean grain forwarded verbatim. priced:false.
export {
  RUSH_YARDS_BIND_METHOD_TAG,
  bindRushYardsSamples,
  boundRushYardsSamples,
} from "./edge-lab/props-hb-rush-yards-bind.js";
export type {
  RushYardsBindRequest,
  RushYardsBindResult,
  BoundRushSample,
} from "./edge-lab/props-hb-rush-yards-bind.js";

// RYOE bind: couples the covariate bus (ryoePerAtt) to the rush-TD model.
// Efficiency signal the books miss: positive RYOE/att implies more TDs on
// the same volume, including red-zone carries. Fail-closed on null/non-finite.
// priced:false.
export {
  RYOE_BIND_METHOD_TAG,
  bindRyoeSamples,
  boundRyoeSamples,
} from "./edge-lab/props-hb-ryoe-bind.js";
export type {
  RyoeBindRequest,
  RyoeBindResult,
  BoundRushTdSample,
} from "./edge-lab/props-hb-ryoe-bind.js";

// RPOE bind: couples the covariate bus (rushPctOverExpected) to the rush-TD
// model. Efficiency-over-expectation signal the books miss: a RB exceeding
// expected yards on a high % of carries hits holes better, including in the
// red zone. Fail-closed on null/non-finite. priced:false.
export {
  RPOE_BIND_METHOD_TAG,
  bindRpoeSamples,
  boundRpoeSamples,
} from "./edge-lab/props-hb-rpoe-bind.js";
export type {
  RpoeBindRequest,
  RpoeBindResult,
  BoundRpoRushTdSample,
} from "./edge-lab/props-hb-rpoe-bind.js";

// Kickoff return yards | returns (Gamma-Poisson). Books price return TDs only —
// return YARDS are the uncovered edge. See H1 Edge #5 — Tier 1 Special Teams.
export {
  KICKOFF_RETURN_YARDS_METHOD_TAG,
  fitKickoffReturnYardsPrior,
  fitKickoffReturnAttemptsPrior,
  posteriorKickoffReturnYards,
  posteriorKickoffReturnAttempts,
  probOverKickoffReturnYardsGivenReturns,
  probOverKickoffReturnYards,
  probOverKickoffReturnAttempts,
} from "./edge-lab/kickoff-return-yards.js";
export type {
  KickoffReturnSample,
  KickoffReturnAttemptsSample,
} from "./edge-lab/kickoff-return-yards.js";

// Kickoff return-yards game-script covariate bind (pre-game win probability).
// Game-script WP asymmetry: high-WP teams return more conservatively, low-WP
// teams more aggressively. Same-week pre-game spread is leak-safe (known at
// kickoff). Fail-closed — never imputes 0.5. priced:false.
export {
  KICKOFF_RETURN_YARDS_BIND_METHOD_TAG,
  DEFAULT_KICKOFF_SCRIPT_ELASTICITY,
  bindKickoffReturnYardsSamples,
  boundKickoffReturnYardsSamples,
  winProbForKickoff,
  scriptAdjustedPosterior,
  scriptProbOverKickoffReturnYards,
} from "./edge-lab/kickoff-return-yards-bind.js";
export type {
  GameScriptRow,
  GameScriptCell,
  GameScriptGrain,
  GameScriptProvenance,
  KickoffReturnYardsBindRequest,
  KickoffReturnYardsBindResult,
  BoundKickoffReturnSample,
} from "./edge-lab/kickoff-return-yards-bind.js";

// INT bind: couples the covariate bus (avgTimeToThrow + aggressiveness) to the
// interceptions | attempts model. Fail-closed on null ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â never invents risk.
// Honest weekly-mean grain forwarded verbatim. priced:false.
export {
  INT_BIND_METHOD_TAG,
  bindIntSamples,
  boundIntSamples,
} from "./edge-lab/props-hb-int-bind.js";
export type {
  IntBindRequest,
  IntBindResult,
  BoundIntSample,
} from "./edge-lab/props-hb-int-bind.js";
// Catch-cushion bind: couples the covariate bus (avgCushion) to the
// receptions | targets model. Fail-closed on null. priced:false.
export {
  CATCH_CUSHION_BIND_METHOD_TAG,
  bindCatchCushionSamples,
  boundCatchCushionSamples,
} from "./edge-lab/props-hb-catch-cushion-bind.js";
export type {
  CatchCushionBindRequest,
  CatchCushionBindResult,
} from "./edge-lab/props-hb-catch-cushion-bind.js";

// Comp-air-yards-diff bind: couples the covariate bus (avgAirYardsDifferential)
// to the completions | attempts model. Fail-closed on null. priced:false.
export {
  COMP_AIR_YARDS_DIFF_BIND_METHOD_TAG,
  bindCompAirYardsDiffSamples,
  boundCompAirYardsDiffSamples,
} from "./edge-lab/props-hb-comp-air-yards-diff-bind.js";
export type {
  CompAirYardsDiffBindRequest,
  CompAirYardsDiffBindResult,
} from "./edge-lab/props-hb-comp-air-yards-diff-bind.js";

// Rec-TD-cushion bind: couples the covariate bus (avgCushion) to the
// receiving-TD | targets model. Fail-closed on null. priced:false.
export {
  REC_TD_CUSHION_BIND_METHOD_TAG,
  bindRecTdCushionSamples,
  boundRecTdCushionSamples,
} from "./edge-lab/props-hb-rec-td-cushion-bind.js";
export type {
  RecTdCushionBindRequest,
  RecTdCushionBindResult,
} from "./edge-lab/props-hb-rec-td-cushion-bind.js";

// Sack-TTT bind: couples the covariate bus (avgTimeToThrow) to the
// sacks | dropbacks model. Fail-closed on null. priced:false.
export {
  SACK_TTT_BIND_METHOD_TAG,
  bindSackTttSamples,
  boundSackTttSamples,
} from "./edge-lab/props-hb-sack-ttt-bind.js";
export type {
  SackTttBindRequest,
  SackTttBindResult,
} from "./edge-lab/props-hb-sack-ttt-bind.js";

// Fire gate: Shin e AND posted juice must both clear. priced:false.
export { FIRE_GATE_METHOD_TAG, firePostedProp } from "./edge-lab/props-fire-gate.js";
export type { FireOpen, FireClosed, FireDenied } from "./edge-lab/props-fire-gate.js";

// Snap / injury exposure, not calendar games. Independent p path. priced:false.
export {
  SNAP_EXPOSURE_METHOD_TAG,
  snapShare,
  pooledSnapShare,
  expectedSnapsNext,
} from "./edge-lab/props-hb-snap-exposure.js";
export type { SnapSample, SnapShare, SnapDenied } from "./edge-lab/props-hb-snap-exposure.js";

// Intelligence cockpit ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ log-only player features. priced:false until hold-out.
// Est-routes / TPRR proxy from CC-BY snaps + PBP dropbacks. L1 exposure. priced:false.
export { EST_ROUTES_METHOD_TAG, estRoutesTprr } from "./edge-lab/est-routes-tprr.js";
export type { EstRoutesInput, EstRoutesResult } from "./edge-lab/est-routes-tprr.js";

// Intelligence cockpit → log-only player features. priced:false until hold-out.
export { RESEARCH_LOG_METHOD_TAG, playerResearchLog } from "./edge-lab/player-research-log.js";
export type { ResearchFeatureInput, ResearchLog, ResearchDenied } from "./edge-lab/player-research-log.js";

// NFL EPA independent path: interpret TeamGameEfficiency COUNT. priced:false.
export { NFL_EPA_PATH_TAG, nflEpaPathStatus } from "./edge-lab/nfl-epa-path.js";
export type { EpaPathStatus } from "./edge-lab/nfl-epa-path.js";

// NFL weekly change-point / regime detector. Leak-safe, week t for t+1. priced:false.
export {
  NFL_CHANGEPOINT_METHOD_TAG,
  detectRegimeShift,
  weeklyPerformancesFromGames,
} from "./edge-lab/nfl-change-point.js";
export type { ChangePointFlag, ChangePointOptions, WeeklyPerformance } from "./edge-lab/nfl-change-point.js";

// Honest ceiling: refuse performance claims that exceed the measured ceiling.
export {
  collectCeilingDefects,
  assertClaimWithinCeiling,
} from "./edge-lab/honest-ceiling.js";
export type { PerformanceClaimInput } from "./edge-lab/honest-ceiling.js";

// Recompute verifier: re-score a ledger of claims against stored outcomes.
export { recomputeLedger } from "./edge-lab/recompute-verifier.js";
export type { RecomputeReport } from "./edge-lab/recompute-verifier.js";

// Ladder + boost scanners: softness map across a market's price ladder.
// Detects where model p diverges from market q. Does NOT fire live p. priced:false.
export {
  LADDER_BOOST_METHOD_TAG,
  scanLadderBoost,
  scanBoostOpportunities,
} from "./edge-lab/ladder-boost-scanners.js";
export type {
  LadderLevel,
  LadderLevelScan,
  SoftnessMapResult,
  SoftnessMapOptions,
  BoostOpportunity,
} from "./edge-lab/ladder-boost-scanners.js";

// Completions | attempts. Bounded Beta-Binomial. Distinct from pass yards | attempts.
export {
  COMP_HB_METHOD_TAG,
  fitCompletionPrior,
  posteriorCompletion,
  betaBinomialProbOverCompletions,
  probOverCompletions,
  scoreCompletionsOver,
} from "./edge-lab/props-hb-comp.js";
export type { CompSample } from "./edge-lab/props-hb-comp.js";

// INTs | attempts. Rare counts on the same exposure. Poisson fallback when no ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â .
// H2 Edge — Interceptions | attempts. Beta-Binomial over attempts.
export {
  INT_HB_METHOD_TAG,
  fitIntPrior,
  intPosterior,
  probOverInt,
} from "./edge-lab/props-hb-int.js";
export type { IntSample, IntPosterior, IntPrior } from "./edge-lab/props-hb-int.js";

// H2 Edge — Fumbles | touches. Beta-Binomial over touches (bounded).
export {
  FUMBLE_HB_METHOD_TAG,
  fitFumblePrior,
  fumblePosterior,
  probOverFumble,
} from "./edge-lab/props-hb-fumble.js";
export type { FumbleSample } from "./edge-lab/props-hb-fumble.js";

// Fumble-rate covariate bind: PFR weekly mean fumble rate.
export {
  FUMBLE_BIND_METHOD_TAG,
  bindFumbleSamples,
  boundFumbleSamples,
} from "./edge-lab/props-hb-fumble-bind.js";
export type {
  FumbleBindRequest,
  FumbleBindResult,
  BoundFumbleSample,
} from "./edge-lab/props-hb-fumble-bind.js";

// Pass TDs | attempts. Distinct from ATD/rec-TD/rush-TD and from pass yards.
export {
  PASS_TD_HB_METHOD_TAG,
  fitPassTdPerAttemptPrior,
  pooledPassTdPerAttempt,
  passTdProbZeroPoisson,
  posteriorPassTdPerAttempt,
  passTdProbZero,
  probPassTdGivenAttempts,
  probPassTd,
} from "./edge-lab/props-hb-pass-td.js";
export type { PassTdSample } from "./edge-lab/props-hb-pass-td.js";

// Sacks | dropbacks. Bounded Beta-Binomial (sacks cannot exceed dropbacks).
export {
  SACK_HB_METHOD_TAG,
  fitSackPrior,
  posteriorSack,
  betaBinomialProbOverSacks,
  probOverSacks,
  scoreSacksOver,
} from "./edge-lab/props-hb-sacks.js";
export type { SackSample } from "./edge-lab/props-hb-sacks.js";

// Portfolio Kelly layer (Session 2) ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â size for survival. R&D / operator sizing
// Kneel-out / hurry-up garbage-time remaining-attempt adjustment (C2.1 / H0.2).
// Script/end-state volume only — not a new HB family. HYPOTHESIS. priced:false.
export {
  KNEEL_GARBAGE_METHOD_TAG,
  evaluateKneelGarbage,
} from "./edge-lab/nfl-kneel-garbage.js";
export type {
  KneelGarbageInput,
  KneelGarbageResult,
} from "./edge-lab/nfl-kneel-garbage.js";
// H1 Edge #2 — TFL (tackles for loss). Mispriced as a sack prop.
// Beta-Binomial over defensive snaps.
export {
  TFL_HB_METHOD_TAG,
  fitTflPrior,
  posteriorTfl,
  betaBinomialProbOverTfl,
  probOverTfl,
  scoreTflOver,
} from "./edge-lab/props-hb-tfl.js";
export type { TflSample } from "./edge-lab/props-hb-tfl.js";

// TFL covariate bind: PFR weekly TFL rate → TflSample.
export {
  TFL_RATE_BIND_METHOD_TAG,
  bindTflSamples,
  boundTflSamples,
} from "./edge-lab/props-hb-tfl-bind.js";
export type {
  TflBindRequest,
  TflBindResult,
  BoundTflSample,
} from "./edge-lab/props-hb-tfl-bind.js";

// H1 Edge #3 — Pass Deflections (PD). Books rarely price PD directly;
// when they do, they miss the target-adjusted rate. Gamma-Poisson over games.
export {
  PD_HB_METHOD_TAG,
  fitPdPrior,
  posteriorPd,
  probOverPd,
  scorePdOver,
} from "./edge-lab/props-hb-pd.js";
export type { PdSample } from "./edge-lab/props-hb-pd.js";

// PD covariate bind: PFR weekly PD rate → PdSample.
export {
  PD_RATE_BIND_METHOD_TAG,
  bindPdSamples,
  boundPdSamples,
} from "./edge-lab/props-hb-pd-bind.js";
export type {
  PdBindRequest,
  PdBindResult,
  BoundPdSample,
} from "./edge-lab/props-hb-pd-bind.js";

// H1 Edge #4 — Defensive snap share %. PFR defensive snap count → share,
// role signal priced implicitly via volume props. Gamma-Poisson posterior.
export {
  DEF_SNAP_SHARE_HB_METHOD_TAG,
  fitDefSnapSharePrior,
  posteriorDefSnapShare,
  probOverDefSnapShare,
} from "./edge-lab/props-hb-def-snap-share.js";
export type { DefSnapShareSample } from "./edge-lab/props-hb-def-snap-share.js";

// Defensive snap-share covariate bind: PFR weekly snap share → DefSnapShareSample.
export {
  DEF_SNAP_SHARE_BIND_METHOD_TAG,
  bindSnapShareSamples,
  boundSnapShareSamples,
} from "./edge-lab/props-hb-def-snap-share-bind.js";
export type {
  SnapShareBindRequest,
  SnapShareBindResult,
  BoundDefSnapShareSample,
} from "./edge-lab/props-hb-def-snap-share-bind.js";

// H1 Edge #1 — QB Pressures (hurries + hits + sacks). Books price sacks only;
// pressures capture QB disruption (~5% edge). PFR advstats def side.
export {
  PRESSURES_HB_METHOD_TAG,
  fitPressurePrior,
  posteriorPressure,
  betaBinomialProbOverPressures,
  probOverPressures,
  scorePressuresOver,
} from "./edge-lab/props-hb-pressures.js";
export type { PressureSample } from "./edge-lab/props-hb-pressures.js";

// Pressure-rate covariate bind: PFR weekly mean pressure-rate → PressureSample.
export {
  PRESSURE_RATE_BIND_METHOD_TAG,
  bindPressureSamples,
  boundPressureSamples,
} from "./edge-lab/props-hb-pressure-rate-bind.js";
export type {
  PressureBindRequest,
  PressureBindResult,
  BoundPressureSample,
} from "./edge-lab/props-hb-pressure-rate-bind.js";


// Portfolio Kelly layer (Session 2) — size for survival. R&D / operator sizing
// surfaces only; never report stakes as CLV. CLV deflator self-disarms until
// ~50 settled samples. Do not invert ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â£ (no Markowitz).
export {
  fractionalKellyStake,
  jamesSteinShrink,
  ledoitWolfShrinkCovariance,
  clvDeflator,
  portfolioKellyStakes,
} from "./edge-lab/kelly.js";
export type {
  LedoitWolfResult,
  PortfolioKellyArgs,
  PortfolioKellyDiagnostics,
  PortfolioKellyResult,
} from "./edge-lab/kelly.js";

// CIR ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¾Ãƒâ€šÃ‚Â¢ Kelly bridge: fit calibrator on hold-out train, size on calibrated p.
export {
  applyCalibrator,
  sizeAfterCalibration,
  type TimedCalibrationSample,
  type SizeAfterCalibrationArgs,
  type SizeAfterCalibrationResult,
} from "./calibration-kelly-bridge.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â online Brier OGD convex ensemble (binary probs). Shadow only; no live gate flips.
export {
  runBrierOgdEnsemble,
  equalWeightBlend,
  projectProbabilitySimplex,
  equalSimplexWeights,
} from "./brier-ogd-ensemble.js";
export type {
  BrierOgdMemberProbs,
  BrierOgdSample,
  BrierOgdOptions,
  BrierOgdStep,
  BrierOgdReport,
} from "./brier-ogd-ensemble.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â RES-aware Beta + OCO (online Beta log-loss, Hedge adaptive-ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â´, full pipeline). Shadow only.
export {
  applyOnlineBeta,
  runOnlineBetaRecalibration,
  fitResAwareBeta,
} from "./online-beta-recalibration.js";
export type {
  OnlineBetaParams,
  OnlineBetaOptions,
  OnlineBetaStep,
  OnlineBetaReport,
  ResCalibratorOptions,
  ResCalibratorReport,
} from "./online-beta-recalibration.js";
export {
  expertLossAtDelta,
  runAdaptiveDeltaHedge,
} from "./adaptive-delta-hedge.js";
export type {
  DeltaExpertSample,
  AdaptiveDeltaOptions,
  AdaptiveDeltaStep,
  AdaptiveDeltaReport,
} from "./adaptive-delta-hedge.js";
export {
  runOcoPipeline,
  runOcoPipelineFromSingleP,
} from "./oco-pipeline.js";
export type {
  OcoMemberSample,
  OcoPipelineOptions,
  OcoPipelineStep,
  OcoPipelineReport,
} from "./oco-pipeline.js";

// R&D ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â sliding-window Online Beta OGD + Hedge adaptive-ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â½ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â´ analysis (shadow).
export {
  runOnlineBetaSlidingWindow,
  analyzeSlidingWindowOgd,
} from "./online-beta-sliding-window.js";
export type {
  SlidingWindowBetaOptions,
  SlidingWindowOgdMetrics,
} from "./online-beta-sliding-window.js";
export { analyzeAdaptiveDeltaHedge } from "./adaptive-delta-analysis.js";
export type { HedgeAdaptiveDeltaAnalysis } from "./adaptive-delta-analysis.js";

// ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ R&D shadow modules (2026-08-10 research spec) ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬
// Pure, deterministic, seeded. None reads a gate, env var, DB or network, and
// none is wired into live scoring ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â they exist to be measured in shadow first.

// Sequential Monte Carlo latent team strength ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â a direct Murphy-RES
// (resolution/discrimination) lever: time-evolving independent probabilities
// with genuine posterior uncertainty instead of point estimates.
export {
  TeamStrengthFilter,
  stableSigmoid,
  softplus,
  // Serialization: lets the filter survive a serverless cold start instead of being
  // reconstructed empty (and stuck at ~0.5, unable to learn) on every invocation.
  FILTER_SNAPSHOT_VERSION,
} from "./team-strength-filter.js";
export type {
  ResamplingScheme,
  TeamStrengthFilterOptions,
  TeamIntervention,
  TeamPosterior,
  StrengthUpdateReport,
  FilterDiagnostics,
  FilterStateSnapshot,
} from "./team-strength-filter.js";

// Information-theoretic selective-publication gate, in bits. The closed-form
// counterpart of the spec's VIB bit-threshold gate ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â no neural network needed.
// NOTE the realised-vs-prior distinction: the prior-only measure rewards
// confidence regardless of accuracy, so only the realised form is anti-gaming.
export {
  binaryEntropyBits,
  binaryCrossEntropyBits,
  priorOnlyEdgeBits,
  realisedEdgeBits,
  priorOnlyInformationGainBits,
  realisedInformationGainBits,
  empiricalBaseRate,
  gateInformationEdge,
  permutationNullBandBits,
  DEFAULT_INFORMATION_EDGE_THRESHOLD_BITS,
} from "./information-edge-bits.js";
export type {
  EdgeCandidate,
  InformationEdgeBasis,
  InformationEdgeOptions,
  InformationEdgeVerdict,
  InformationEdgeNullBand,
  PermutationNullBandOptions,
} from "./information-edge-bits.js";

// Kelly staking robust to Knightian uncertainty in p: worst-case log-growth
// over a Beta confidence set. Includes a self-contained exact regularised
// incomplete beta + quantile (no scipy).
export {
  betaCdf,
  betaPdf,
  betaQuantile,
  betaConfidenceSet,
  robustKellyFraction,
  sweepEffectiveSampleSize,
  DEFAULT_ROBUST_ALPHA,
} from "./robust-kelly.js";
export type {
  BetaConfidenceSet,
  RobustKellyInput,
  RobustKellyResult,
} from "./robust-kelly.js";

// Anytime-valid forecast-SKILL test vs the market (likelihood-ratio E-process).
// Complements anytime-ledger.ts, which tests betting PROFITABILITY: this one
// needs no odds/stake model and speaks directly to calibration + resolution.
// High evidence here is skill vs the market's probabilities only ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â NOT proof of
// profitability and NOT a licence to claim PROVEN.
export {
  forecastSkillEProcess,
  initForecastSkillFold,
  foldForecastSkillPick,
  summarizeForecastSkillFold,
  DEFAULT_FORECAST_SKILL_ALPHA,
  DEFAULT_FORECAST_SKILL_EPSILON,
  DEFAULT_FORECAST_SKILL_MIN_PICKS,
  CONSERVATIVE_EVIDENCE_THRESHOLD,
} from "./forecast-skill-eprocess.js";
export type {
  ForecastSkillPoint,
  ForecastSkillOptions,
  ForecastSkillVerdict,
  ForecastSkillResult,
  ForecastSkillFoldState,
} from "./forecast-skill-eprocess.js";

// Shadow ensemble orchestrator ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â see the module header for the full "why". Not
// wired into any live/publishing path; SHADOW ONLY.
export {
  LiveOrchestrator,
} from "./pipeline/live-orchestrator.js";
export type {
  OrchestratorOptions,
  OrchestratorGameContext,
  ShadowSignalObservation,
  OrchestratorSettlementResult,
} from "./pipeline/live-orchestrator.js";

// BAEE ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â shadow-mode-only ensemble weight learner. Not wired for blending.
export { BAEEEnsemble } from "./ensemble/baee-ensemble.js";

// Stable team-name -> filter-index mapping. Append-only ON PURPOSE: reusing an
// index silently transfers one team's learned posterior to another, and nothing
// downstream can detect it. See the module header.
export {
  createTeamIndexRegistry,
  assignTeamIndex,
  lookupTeamIndex,
  normalizeTeamKey,
  teamCount,
  isValidTeamIndexRegistry,
  DEFAULT_TEAM_CAPACITY,
} from "./team-index-registry.js";
export type { TeamIndexRegistry, AssignTeamIndexResult } from "./team-index-registry.js";

// Consecutive-day Brier health check. Pure/DB-agnostic ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â see
// apps/web/lib/ops/calibration-regression-snapshot.ts for the DB-backed series builder.
export { checkCalibrationHealth } from "./calibration-monitor.js";
export type { CalibrationHealthResult } from "./calibration-monitor.js";

// Calibration-snapshot regression comparison. Pure/DB-agnostic ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â reuses
// brierDecomposition rather than a second Brier/RES calculator.
export {
  buildCalibrationSnapshot,
  checkForRegression,
} from "./regression-detector.js";
export type {
  CalibrationSnapshot,
  RegressionCheckOptions,
  RegressionVerdict,
} from "./regression-detector.js";

// De-vig oracle ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â seven-method reference (penaltyblog MIT). Fair probabilities
// feed the pick pipeline as calibration *inputs* only; they never bypass scoring.
export { devig, bisectRoot } from "./devig/oracle.js";
export type { DevigMethod, DevigResult } from "./devig/oracle.js";

// Parlay MRI v1 ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â same-match bivariate Poisson correlation. priced:false until
// correlated survivability beats naive on a walk-forward against book SGP quotes.
export {
  PARLAY_MRI_PRICED,
  PARLAY_MRI_SCOPE,
  poissonPmf as bivariatePoissonComponentPmf,
  bivariatePoissonPmf,
  buildScoreGrid,
  evaluateParlay,
  lambdasFromAttackDefense,
} from "./parlay/correlationAdjuster.js";
export type { SameMatchLeg, ParlayEvaluation } from "./parlay/correlationAdjuster.js";

// Per-sport NB2 dispersion estimation ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â OFFLINE/research evidence only.
// Deliberately not wired into live scoring: changing a constant a priced path
// uses is MODEL_VERSION-affecting and is the founder's call. Consume from a
// runner or report. Returns a VERDICT first ("poisson" for NHL-like data) so a
// caller cannot mistake a noise-fit for a real dispersion.
export {
  estimatePhi,
  impliedVmr,
  MIN_SAMPLES_FOR_DISPERSION,
} from "./dispersion/estimate-phi.js";
export type { PhiEstimate, DispersionVerdict } from "./dispersion/estimate-phi.js";

// Domain Signals: Research-grounded extractors (wind, coaching, injury, red zone)
export { calculateWindElasticity } from "./signals/environment/wind-elasticity.js";
export type { WindElasticityInput, WindElasticityResult, WindDirection } from "./signals/environment/wind-elasticity.js";

export { evaluateCoachingTendencies } from "./signals/situational/coaching-tendencies.js";
export type { PlayCallingContext, CoachingTendencyEdge, PlayType } from "./signals/situational/coaching-tendencies.js";

export { analyzeInjuryTrajectory } from "./signals/bio/injury-trajectory.js";
export type { InjuryPracticeReport, InjuryTrajectoryAnalysis, OfficialGameStatus, PlayerPositionTier } from "./signals/bio/injury-trajectory.js";

export { evaluateRedZoneTeLeverage } from "./signals/efficiency/redzone-te-leverage.js";
export type { RedZoneEfficiencyContext, RedZoneTeLeverageResult } from "./signals/efficiency/redzone-te-leverage.js";

export { evaluateDefensivePassRush } from "./signals/trench/defensive-pass-rush-win-rate.js";
export type { DefensivePassRushInput, DefensivePassRushResult } from "./signals/trench/defensive-pass-rush-win-rate.js";

export { evaluateOffensiveLineTrench, computeOlContinuityDelta } from "./signals/trench/offensive-line-continuity.js";
export type { OffensiveLineTrenchInput, OffensiveLineTrenchResult } from "./signals/trench/offensive-line-continuity.js";

export { evaluateDefensiveLineContinuity, computeDlContinuityDelta } from "./signals/trench/defensive-line-continuity.js";
export type { DefensiveLineContinuityInput } from "./signals/trench/defensive-line-continuity.js";

export { evaluateDefensiveBackContinuity, computeDbContinuityDelta } from "./signals/trench/defensive-back-continuity.js";
export type { DefensiveBackContinuityInput } from "./signals/trench/defensive-back-continuity.js";

export { evaluateRefereeCrewTendencies } from "./signals/situational/referee-crew-tendencies.js";
export type { RefereeCrewContext, RefereeCrewTendencyResult } from "./signals/situational/referee-crew-tendencies.js";

export { evaluateCircadianTravelFatigue } from "./signals/situational/circadian-travel-fatigue.js";
export type { CircadianTravelInput, CircadianTravelResult } from "./signals/situational/circadian-travel-fatigue.js";

export { evaluateContractMilestones } from "./signals/narrative/contract-incentives-milestones.js";
export type { ContractMilestoneContext, ContractMilestoneResult } from "./signals/narrative/contract-incentives-milestones.js";

export { evaluateWr1OutRedistribution } from "./signals/efficiency/wr1-out-target-redistribution.js";
export type { Wr1OutContext, Wr1OutRedistributionResult } from "./signals/efficiency/wr1-out-target-redistribution.js";

export { evaluateLinearWindPassImpact } from "./signals/environmental/linear-wind-pass-impact.js";
export type { WindPassImpactContext, WindPassImpactResult } from "./signals/environmental/linear-wind-pass-impact.js";

export { evaluateLopezSecondAndTenTendency } from "./signals/situational/lopez-second-and-ten-tendency.js";
export type { LopezSecondAndTenContext, LopezSecondAndTenResult } from "./signals/situational/lopez-second-and-ten-tendency.js";

export { evaluateNegativeBinomialRedzoneTd } from "./signals/props/negative-binomial-redzone-td.js";
export type { NegativeBinomialTdContext, NegativeBinomialTdResult } from "./signals/props/negative-binomial-redzone-td.js";

export { evaluateQbReceiverContinuity } from "./signals/chemistry/qb-receiver-continuity.js";
export type { QbReceiverContinuityContext, QbReceiverContinuityResult } from "./signals/chemistry/qb-receiver-continuity.js";

export { evaluateManZoneReceiverArchetype } from "./signals/efficiency/man-zone-receiver-archetype.js";
export type { ManZoneCoverageContext, ManZoneCoverageResult } from "./signals/efficiency/man-zone-receiver-archetype.js";

export { evaluateAgeConditionedRest } from "./signals/situational/age-conditioned-rest.js";
export type { AgeConditionedRestContext, AgeConditionedRestResult } from "./signals/situational/age-conditioned-rest.js";

export { evaluatePrimetimeTargetConcentration } from "./signals/situational/primetime-target-concentration.js";
export type { PrimetimeContext, PrimetimeResult } from "./signals/situational/primetime-target-concentration.js";

export { evaluateBackupQbTargetDistribution } from "./signals/efficiency/backup-qb-target-distribution.js";
export type { BackupQbContext, BackupQbResult } from "./signals/efficiency/backup-qb-target-distribution.js";

export { evaluateRedZoneOpportunityConversion } from "./signals/props/redzone-opportunity-conversion.js";
export type { RedZoneOpportunityContext, RedZoneOpportunityResult } from "./signals/props/redzone-opportunity-conversion.js";

export { evaluateTemperaturePrecipitationDecay } from "./signals/environmental/temperature-precipitation-decay.js";
export type { WeatherConditionContext, WeatherConditionResult } from "./signals/environmental/temperature-precipitation-decay.js";

export { evaluateRookieBreakoutCohort } from "./signals/narrative/rookie-breakout-cohort.js";
export type { RookieBreakoutContext, RookieBreakoutResult } from "./signals/narrative/rookie-breakout-cohort.js";

export { evaluateFourthDownCoachingAggressiveness } from "./signals/situational/fourth-down-coaching-aggressiveness.js";
export type { FourthDownCoachingContext, FourthDownCoachingResult } from "./signals/situational/fourth-down-coaching-aggressiveness.js";

export { evaluatePenaltyDifferentialMomentum } from "./signals/discipline/penalty-differential-momentum.js";
export type { PenaltyDifferentialContext, PenaltyDifferentialResult } from "./signals/discipline/penalty-differential-momentum.js";

export { evaluateByeWeekDefensiveInstallation } from "./signals/schematic/bye-week-defensive-installation.js";
export type { ByeWeekDefensiveContext, ByeWeekDefensiveResult } from "./signals/schematic/bye-week-defensive-installation.js";

export { evaluateRedZonePersonnelGrouping } from "./signals/tactical/redzone-personnel-grouping.js";
export type { RedZonePersonnelContext, RedZonePersonnelResult } from "./signals/tactical/redzone-personnel-grouping.js";

export { evaluateTurfSurfaceFatigue } from "./signals/biomechanical/turf-surface-fatigue.js";
export type { SurfaceFatigueContext, SurfaceFatigueResult } from "./signals/biomechanical/turf-surface-fatigue.js";

export { evaluateShortWeekRoadDeficit } from "./signals/situational/short-week-road-deficit.js";
export type { ShortWeekRoadContext, ShortWeekRoadResult } from "./signals/situational/short-week-road-deficit.js";

export { evaluateHighAltitudeFatigueDecay } from "./signals/environmental/high-altitude-fatigue-decay.js";
export type { HighAltitudeContext, HighAltitudeResult } from "./signals/environmental/high-altitude-fatigue-decay.js";

export { evaluateQbTwpRegression } from "./signals/efficiency/qb-turnover-worthy-play-regression.js";
export type { QbTwpContext, QbTwpResult } from "./signals/efficiency/qb-turnover-worthy-play-regression.js";

export { evaluateEarlyDownProeMomentum } from "./signals/tactical/early-down-pass-rate-momentum.js";
export type { EarlyDownProeContext, EarlyDownProeResult } from "./signals/tactical/early-down-pass-rate-momentum.js";

export { evaluateTwoMinuteHurryUpEfficiency } from "./signals/tactical/two-minute-hurry-up-efficiency.js";
export type { TwoMinuteHurryUpContext, TwoMinuteHurryUpResult } from "./signals/tactical/two-minute-hurry-up-efficiency.js";

// expected_turnover_diff â€” signed home-minus-away turnover-regression
// differential over the already-tested computeTurnoverLuck decomposition.
// Flag EXPECTED_TURNOVER_DIFF_ENABLED, default false. Additive.
export {
  computeExpectedTurnoverDiff,
  EXPECTED_TURNOVER_DIFF_FLAG,
} from "./signals/expected-turnover-diff.js";
export type {
  ExpectedTurnoverDiffTeam,
  ExpectedTurnoverDiffResult,
  ExpectedTurnoverDiffOptions,
} from "./signals/expected-turnover-diff.js";
export {
  computeTurnoverLuck,
  shrinkToLeagueMean,
  DEFAULT_LEAGUE_BASELINE,
  DEFAULT_LEAGUE_RECOVERY_SHARE,
  DEFAULT_POINTS_PER_TURNOVER,
} from "./signals/turnover-luck.js";
export type {
  TurnoverLuckInput,
  TurnoverLuckOptions,
  TurnoverLuckResult,
  TurnoverOccurrence,
  TurnoverRecovery,
  LeagueTurnoverBaseline,
} from "./signals/turnover-luck.js";

// Hierarchical Bayesian Pooling across 8 Signal Families
export { poolSignalsHierarchically } from "./hierarchical-pool.js";
export type { IndividualSignalInput, FamilyAggregation, HierarchicalPoolResult } from "./hierarchical-pool.js";
// Salvaged research modules (branch harvest 2026-09-21) â€” not yet in the live scoring path
// Multi-market true-probability ensemble â€” precision-weighted fusion of independent estimators
export {
  precisionWeightedEnsemble,
  ensembleForSide,
  independentEstimatesForSide,
  estimatorSigma,
  SIGMA_BASE,
  DEFAULT_SOURCE_RELIABILITY,
} from "./multi-market-ensemble.js";
export type {
  EstimatorReliability,
  MarketEstimate,
  EnsembleResult,
  SideEstimateOptions,
} from "./multi-market-ensemble.js";

// Synthetic public-lean / fade â€” glass-box crowd model (not betting data)
export {
  syntheticPublicLean,
  MAX_FADE_NUDGE,
  MAX_CONFIDENCE,
  SYNTHETIC_FADE_LABEL,
} from "./synthetic-fade.js";
export type {
  PublicLeanInput,
  FadeContribution,
  SyntheticPublicLean,
} from "./synthetic-fade.js";

// Calibration ladder (path-to-70 Step 1) â€” binned-empirical + Wilson-bounded bins.
// NOTE (rescue 2026-09-25): plattScaling, PlattModel and CalibrationMethod are NOT
// re-exported here â€” this barrel already exports those names from
// ./calibration-map.js (a different implementation); re-exporting them would
// create duplicate barrel exports and break the Next.js build. The ladder's own
// Platt implementation remains importable via the submodule path
// "@sports/prediction-engine/src/calibration-ladder.js".
export {
  binnedEmpiricalCalibration,
  buildCalibrationLadder,
  DEFAULT_LADDER_MIN_SAMPLE,
} from "./calibration-ladder.js";
export type {
  EmpiricalBin,
  BinnedEmpiricalModel,
  BinnedEmpiricalOptions,
  CalibratedLadderProbability,
  CalibrationLadder,
} from "./calibration-ladder.js";

// Source reliability stub (provenance fusion pillar)
export {
  computeSourceReliability,
} from "./source-reliability.js";
export type {
  SourceReliabilityVerdict,
  SourceReliabilityReport,
} from "./source-reliability.js";

// Salvaged: pick-level CLV (gse-moat) and time-ordered OOS skill split (galaxy-sports-edge)
export { computePickClv } from "./pick-clv.js";
export type { PickClvResult } from "./pick-clv.js";
export {
  computeOosSplit,
  segmentOosSplit,
} from "./oos-split.js";
export type {
  SettledPickRecord,
  OosSplitConfig,
  OosSplitResult,
  OosSegment,
  SegmentedOosSplit,
} from "./oos-split.js";

export {
  getMlbIndependentModelProb,
  MLB_INDEPENDENT_MODEL_ENABLED,
  MLB_INDEPENDENT_MODEL_MODE,
  MLB_INDEPENDENT_MODEL_VERSION,
} from "./mlb-independent-model.js";
export type {
  MlbIndependentModelInput,
  MlbIndependentModelResult,
  MlbLineupInput,
  MlbLineupStatus,
  MlbModelTarget,
  MlbParkInput,
  MlbPitcherInput,
  MlbPrecipitationType,
  MlbRoofStatus,
  MlbTeamRatingInput,
  MlbWeatherInput,
} from "./mlb-independent-model.js";

// Canonical model version (frozen at v5.2.7 per founder invariant)
export { MODEL_VERSION } from "./constants.js";


// ---------------------------------------------------------------------------
// Live-path promotion ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â reasoning surface + real computation adapters
// (waves 4ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã¢â‚¬Å“5). Fail-closed. No imputation. Engine must reason, not average.
// ---------------------------------------------------------------------------
export {
  REASONING_SURFACE,
  reasonSubmission,
  reasonSubmissionCsv,
  reasonFeatureSpace,
  reasonFitReport,
  reasonChronologicalSplit,
  reasonTrailingRating,
  reasonSimulateMatchup,
  reasonAblation,
  reasonTierKill,
  reasonAnytimeTd,
  reasonNeutralizePlay,
  reasonDeserveToWin,
  reasonReplayGame,
  reasonWpStressTest,
  reasonDbCoverage,
  reasonKickerMoE,
  reasonScrambleEpa,
  reasonCoverProbability,
  reasonFgMake,
  reasonPasserRating,
  reasonGeneralizedPoisson,
  reasonKellyLogGrowth,
  reasonRobustKelly,
  reasonCadence,
  reasonDrawdownRisk,
  type ReasoningResult,
  type ReasoningSurfaceName,
} from "./engine/reasoning-surface.js";

export {
  STRATEGIC_ADAPTERS,
  coverProbabilityAdapter,
  pinballLossAdapter,
  lsSpreadAdapter,
  anchorWeightAdapter,
  fgMakeProbabilityAdapter,
  passerRatingAllowedAdapter,
  generalizedPoissonAdapter,
  type StrategicAdapterName,
} from "./engine/strategic-signal-adapters.js";

export {
  DECISION_ADAPTERS,
  kellyLogGrowthAdapter,
  robustKellyAdapter,
  nominalKellyAdapter,
  uncertaintyBoxAdapter,
  cadenceAdapter,
  drawdownRiskAdapter,
  kellyCapsAdapter,
  dominanceScreenAdapter,
  fractionalCeilingAdapter,
  type DecisionAdapterName,
} from "./engine/decision-adapters.js";

export {
  MARKET_INPLAY_SIZING_ADAPTERS,
  spreadToWinProbAdapter,
  overWinTotalAdapter,
  largeLineMoveAdapter,
  devigAdapter,
  multiplicativeNormalizeAdapter,
  safeLeadAdapter,
  kellyFractionAdapter,
  volatilityStakeAdapter,
  shrinkEdgesAdapter,
  flbSlopeAdapter,
  type MarketInplaySizingAdapterName,
} from "./engine/market-inplay-sizing-adapters.js";

export {
  EXPECTED_METRICS_ADAPTERS,
  winProbabilityAdapter,
  successfulPlayAdapter,
  completionProbabilityAdapter,
  cpoeAdapter,
  expectedYacAdapter,
  yacOverExpectedAdapter,
  calibrationReportAdapter,
  graduationVerdictAdapter,
  type ExpectedMetricsAdapterName,
} from "./engine/expected-metrics-adapters.js";

export {
  DISPERSION_BAYESIAN_ADAPTERS,
  estimatePhiAdapter,
  impliedVmrAdapter,
  shrinkEstimateAdapter,
  varianceComponentsAdapter,
  hierarchicalGateAdapter,
  gaussCopulaJointAdapter,
  normalCdfAdapter,
  type DispersionBayesianAdapterName,
} from "./engine/dispersion-bayesian-adapters.js";

// universal-adapter / composition use node:crypto ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â not re-exported from the
// package root so client bundles stay free of node builtins. Deep-import via
// "@sports/prediction-engine/src/engine/universal-adapter.js" in server code.

// NGS-11 coverage/DB metrics
export {
  computeDbCoverageMetrics,
  manZoneSplit,
  nflPasserRating,
  type TargetPlay,
  type DbCoverageMetrics,
  type DbMetricsResult,
} from "./nfl/coverage-db-metrics.js";

// NGS-12 adjacent metric families
export {
  fgMakeProbability,
  computeKickerMoE,
  computeScrambleEpa,
  computeMotionRate,
  computeRunStops,
  computeAirYards,
  computeOnOffEpa,
} from "./nfl/ngs-adjacent-metrics.js";

// V5ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã¢â‚¬Å“V8 + W3ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã¢â‚¬Å“W6 modules
export {
  validateSubmission,
  writeSubmissionCsv,
  parseSubmissionCsv,
  REQUIRED_SUBMISSION_COLUMNS,
} from "./eval/model-submission-schema.js";
export type {
  RequiredSubmissionColumn,
  ThesisBlock,
  SubmissionRow,
  SubmissionPackage,
  SubmissionValidationFailureCode,
  SubmissionValidationFailure,
  SubmissionValidationResult,
} from "./eval/model-submission-schema.js";

export {
  defineFeatureSpace,
  chronologicalSplit,
  fitAndReport,
  assertChronologicalIntegrity,
} from "./eval/feature-construction-recipe.js";
export type {
  FeatureSpec,
  FeatureSpace,
  FeatureSpaceError,
  FeatureSpaceResult,
  Sample,
  ChronologicalSplit,
  FitReport,
  PredictorFn,
} from "./eval/feature-construction-recipe.js";

export {
  trailingRatings,
  fitHomeFieldMultiplier,
  generalizedPoisson,
  simulateMatchup,
  buildMatchup,
  sampleRareEvents,
} from "./nfl/generalized-poisson.js";

export {
  ablate,
  tierKill,
  atsAblationPipeline,
} from "./nfl/ats-ablation-harness.js";

export {
  anytimeTdProbability,
  integrateEv,
  conditionalAnytimeTd,
  rollingRoleFeatures,
} from "./props/anytime-td-mit.js";
export type {
  PlayerRoleContext,
  RollingRoleFeatures,
  AnytimeTdResult,
  MarketPrice,
} from "./props/anytime-td-mit.js";

export {
  neutralize,
  neutralizeAll,
  deserveToWin,
} from "./nfl/luck-neutralized-epa.js";

export {
  replayGame,
  replayGameSeeded,
  stressTest,
  baselineWpModel,
} from "./backtest/wp-event-replay.js";



// GSE 4-Beat Props Pipeline + leakage probes (live-path promotion)
// shinDevig is already exported from ./shin-devig.js; GSE's variant is
// exposed under a distinct name so the barrel stays unambiguous.
export {
  shinDevig as gseShinDevig,
  gateProp,
  buildPassList,
  kellyStake,
  monteCarloProp,
  buildBoard,
  autopsySettled,
  kalmanUpdate,
  GATE_THRESHOLDS,
} from "./props/gse-four-beat.js";
export type {
  BookOdds,
  PlayerProp,
  ShinDevigResult as GseShinDevigResult,
  GateResult,
  PassListEntry,
  BoardEntry,
  AutopsyRecord,
  KalmanState,
} from "./props/gse-four-beat.js";

export {
  runAllProbes,
  assertNoLeakage,
  futureEloProbe,
  currentWeekSnapShareProbe,
  signConventionProbe,
} from "./eval/leakage-antipatterns.js";
export type {
  LeakageProbeResult,
  ProbeSuiteResult,
  FixtureGame,
  FeatureBuilder,
} from "./eval/leakage-antipatterns.js";

// edge-lab/devig proportional + implied (kelly already exported above)
export {
  proportionalDevig,
  impliedFromDecimal,
} from "./edge-lab/devig.js";

// W2 walk-forward vs closing line (live-path promotion)
export {
  walkForwardSeasons,
  type SeasonGame,
  type ClosingLines,
  type WalkForwardResult,
  type WalkForwardSeasonResult,
  type PredictFn,
} from "./eval/closing-line-benchmark.js";

// Residual GBM + logit pool (ensemble learning, live-path promotion)
export {
  trainResidualGbm,
  type ResidualGbmRow,
  type ResidualGbmOptions,
  type ResidualGbmModel,
  type ResidualGbmDiagnostics,
  type ResidualGbmLossPoint,
} from "./edge-lab/residual-gbm.js";
export {
  logitPoolTest,
  type LogitPoolResult,
} from "./edge-lab/logit-pool.js";

// Walk-forward taxonomy (Mondrian category coverage, live-path promotion)
export {
  runWalkForwardTaxonomy,
  contextFromLevel1Category,
  type WalkForwardTaxonomyRow,
  type WalkForwardTaxonomyOptions,
  type WalkForwardTaxonomyReport,
  type CategoryAlert,
} from "./edge-lab/walk-forward-taxonomy.js";

// Continual learning (online metrics + EWC anchoring + AdaER replay)
export {
  onlineMetricSuite,
  brierScore,
  type OnlineMetrics,
} from "./continual/online-metric-suite.js";
export {
  ewcPenalty,
  ewcGradient,
  anchoredStep,
  importanceOverlap,
  overlapRegime,
  type OverlapRegime,
} from "./continual/1612-00796v2-ewc-feature-anchoring.js";
export {
  adaErBufferSelect,
  interferenceScores,
  type AdaErSelection,
  type AdaErSelectionOptions,
} from "./continual/adaer-replay.js";

// Drift / ECDD monitoring + Hawkes threat generation (live-path promotion)
export {
  PageHinkley,
  Pudd,
  majorityVote,
  evaluateDrift,
  type Alarm,
  type DriftEval,
} from "./monitoring/drift-monitor-ensemble.js";
export {
  createEcdd,
  ecddUpdate,
  ecddWorstCaseDelay,
  type EcddState,
  type EcddConfig,
} from "./drift/ecdd-monitor.js";
export {
  generationOfThreat,
  bootstrapGoT,
  simulateHawkes,
  intensity as hawkesIntensity,
  logLikelihood as hawkesLogLikelihood,
  type HawkesParams,
  type GoTResult,
} from "./threat/generation-of-threat.js";

// In-play live reasoning (antipersistent scoring + Markov WP + mixed-tier)
export {
  nextScoreProb,
  eventWinProb,
  updateDynamicsCoeffs,
  type ScoringDynamicsParams,
} from "./inplay/antipersistent-scoring.js";
export {
  inPlayWinProb,
  teamConditionedBalance,
  buildTransitionMatrix,
  type InPlayChainParams,
} from "./inplay/inplay-wp-markov.js";
export {
  augmentationWeights,
  weightedLogistic,
  tierBrier,
  slidingStateFeatures,
  type TieredGame,
} from "./inplay/mixed-tier-training.js";

// Props player modules (conditional-td, catch-prowess, player-similarity, xflag)
export {
  marginalizeConditionalTD,
  marginalizeConditionalFirstDown,
  isProperTargetDist,
  type ConditionalTdInputs,
} from "./props/conditional-td.js";
export {
  fitCatchProwess,
  catchProb,
  spatialBaseline,
  type Target,
} from "./props/catch-prowess.js";
export {
  closestComps,
  robustScale,
  redundancyWeights,
  weightedL1,
  type PlayerSeason,
  type Comp,
} from "./props/player-similarity.js";
export {
  expectedFlags,
  xFlagsByTeam,
  xFlagsByCrew,
  expectedFreeYardage,
  type XFlagFeatures,
} from "./props/xflag.js";

// Continual: certainty-weighted + teacher-student (live-path promotion)
export {
  naturalGradLogistic,
  logLossLogistic,
  steinCoresetGreedy,
  mmdCoreset,
} from "./continual/1904-10644v1-certainty-weighted-continual-updates.js";
export {
  teacherEmaUpdate,
  consistencyLoss,
  multiCropAgreement,
  rwalkPenalty,
  forgettingAudit,
} from "./continual/2304-01239v1-teacher-student-continual.js";

// Residual edge-lab honesty surface (close-distillation, trials, taxonomy source)
export {
  trainCloseDistiller,
  scoreDistillation,
  predictedMoveEdge,
  type CloseRow,
  type CloseDistiller,
  type DistillationFoldScore,
} from "./edge-lab/close-distillation.js";
export {
  recordFeatureAdmissionTrial,
  recordThresholdGrid,
  decideFamilyAdmissions,
  type FamilyAdmissionDecision,
  type FamilyAdmissionsResult,
} from "./edge-lab/trials-registry.js";
export {
  realGameContextFromPreGame,
  settledHistoricalPickToTaxonomyRow,
} from "./edge-lab/walk-forward-taxonomy-source.js";

// Guards + decision-certificate (display substantiation, No-Bet/Fire certificates)
export {
  isDisplaySubstantiated,
  assertDisplaySubstantiated,
  displayIfSubstantiated,
  type SubstantiationEvidence,
  type DisplayClaim,
} from "./guards/display-substantiated.js";
export {
  canonicalizeForHash,
  parseDecisionCertificate,
  noBetCertificate,
  fireCertificate,
  mapExclusionToReasons,
  humanSummaryForReasons,
  omitUndefined,
  type MultiprobInterval,
  type DecisionCertificate,
} from "./certificate/decision-certificate.js";
export {
  kellyFromLowerEndpoint,
  type KellyInput,
  type KellyResult,
} from "./certificate/kelly-lower-endpoint.js";

// Bayesian: hierarchical shrinkage, dirichlet floor, match priors, EP-probit
export {
  partialPool,
  poolAll,
  ebTau2,
  type PooledEstimate,
} from "./bayesian/hierarchical-shrinkage.js";
export {
  dirichletPredictive,
  updateCounts,
  opinionPool,
  fitPoolingWeight,
} from "./bayesian/dirichlet-floor.js";
export {
  cumulativeProbitPredict,
  fitPriorRegression,
  blendAnalystView,
  rollForwardPriors,
} from "./bayesian/match-prior-discipline.js";
export {
  epProbitFit,
  epProbitPredict,
  type EpProbitOptions,
  type EpProbitResult,
} from "./bayesian/ep-probit.js";

// RL: distributional slate, IQN critic, expectile, CQL stake policy
export {
  distMean,
  distStd,
  cvar,
  greedyStakeIndex,
  categoricalCrossEntropy,
} from "./rl/1707-06887v1-distributional-slate-rl.js";
export {
  iqnCvar,
  cvarGreedy,
  quantileECE,
  iqnGate,
  quantileHuberLoss,
} from "./rl/1806-06923v2-iqn-critic.js";
export {
  expectileOf,
  expectileLoss,
  meanConsistencyGap,
  consistencyGate,
  expectileGate,
} from "./rl/1902-08102v2-expectile-critic.js";
export {
  cqlPenalty,
  bellmanMse,
  opeSelfNormalized,
  ess,
  doublyRobust,
  lowerBoundDiagnostic,
} from "./rl/2006-04779v2-cql-stake-policy.js";

// SymReg: LM prior, SINDy dynamics, sample-size crossover
export {
  trainPrior,
  logPrior,
  logEvidence,
  rankByPrior,
  rankByRmse,
  degeneracyGuard,
  type LMPrior,
  type Candidate,
  type RankedCandidate,
} from "./symreg/lm-prior.js";
export {
  stlsqFit,
  openLoopBfr,
  gameStateLibraryRow,
} from "./symreg/sindy-dynamics.js";

// Metalearning: MAML rookie adapter, ALPACA online regression, metric librarian
export {
  innerAdapt,
  queryLoss,
  mamlMetaLoss,
  foMetaGradient,
  metaTrain,
  type FewShotTask,
} from "./metalearning/1703-03400v3-maml-rookie-adapter.js";
export {
  blrInit,
  blrUpdate,
  blrPredictive,
  blrNLL,
  alpacaGate,
  type BLRPosterior,
} from "./metalearning/1807-08912v2-alpaca-online-regression.js";
export {
  retrieveTopS,
  learnMetricScales,
  prototypePredict,
  librarianGate,
  scaledDistance,
} from "./metalearning/1901-09890v1-meta-metric-librarian.js";

// Conformal: Levene-Welch variance/t tests, Mondrian taxonomy
export {
  levene,
  brownForsythe,
  welchT,
  splitQuality,
  type VarianceTestResult,
  type WelchTResult,
} from "./conformal/levene-welch.js";

// Certificate residue: proper scoring, selective abstention, stratum coverage
export {
  meanBrier,
  reliabilityDiagram,
} from "./certificate/proper-scoring.js";
export {
  chowStyleShouldAbstain,
  npStyleLowerEndpointFire,
  sampleFloorAbstain,
  evaluateAbstentionHelpers,
  type Interval,
  type AbstentionConfig,
} from "./certificate/selective-abstention.js";
export {
  stratumKey,
  parseStratumKey,
  coverageFor,
  refuseIfEmptyStratum,
  floorStrata,
  type StratumCoverage,
} from "./certificate/stratum-coverage.js";

// Promotion: CLV non-inferiority, empirical Bernstein, walk-forward integrity.
// Leaf imports only — promotion/index.js re-exports window-hash.ts (node:crypto)
// and must not be reached from the package root (client-bundle landmine).
export { welchOneSidedNonInferiority } from "./promotion/clv-non-inferiority.js";
export { pairedBrierLcb } from "./promotion/empirical-bernstein.js";
export type { PairedBrierLcbResult } from "./promotion/empirical-bernstein.js";
export {
  evaluatePromotion,
  recomputePromotionDecision,
} from "./promotion/evaluate.js";
export { validateWalkForwardIntegrity } from "./promotion/integrity.js";
export type {
  PromotionInput,
  PromotionDecision,
} from "./promotion/types.js";
// computeWindowHash is intentionally NOT re-exported here: it lives in
// promotion/window-hash.ts and imports node:crypto. Deep-import it server-side.

// Bayesian pairing: Bradley-Terry, ordinal structure select, bivariate Poisson
export {
  fitBradleyTerry,
  naiveSEs,
  sandwichSEs,
  type Comparison,
} from "./bayesian/1210-1016-dependent-bradley-terry.js";
export {
  fitCumulativeLogit,
  fitNonPO,
  predictProbs,
  heldOutLogLoss,
  selectStructure,
  checkStochasticOrdering,
  type OrdinalFit,
  type StructureChoice,
} from "./bayesian/1503-07642-ordinal-structure-select.js";
export {
  bivPoissonPmf,
  bivPoissonSample,
} from "./bayesian/2012-14949-bivariate-poisson-home-advantage.js";

// Bayesian regimes: DSHDP-HMM, WP blender beta prior, three-module score
export {
  hmmForwardLogLik,
  viterbi,
  hmmStationary,
  hamiltonFilter,
} from "./bayesian/2004-03019-dshdp-hmm-regimes.js";
export {
  betaUpdate,
  betaMean,
  betaVar,
  wpBlendCell,
  wpBlendLogistic,
  gammaPosteriorShrink,
} from "./bayesian/2207-05114-wp-blender-beta-prior.js";
export {
  poissonMle,
  poissonSample,
  ingarchFilter,
  ingarchLogLik,
  cmpPmf,
  negBinPmf,
  negBinMoments,
  nestedScoreSim,
} from "./bayesian/1911-08791-three-module-score-factorization.js";

// SymReg residue: subtree mining, NED selection, sample-size crossover
export {
  enumerateSubtrees,
  mineMotifs,
  compressionCheck,
  allocateIslands,
  subtreeHash,
  proposeName,
  type Motif,
  type Island,
} from "./symreg/subtree-mining.js";
export {
  treeSize,
  treeEditDistance,
  ned,
  selectByNed,
  dummyAudit,
  type Candidate as NedCandidate,
} from "./symreg/ned-selection.js";
export {
  winRates,
  crossoverN,
  weightedScore,
  doctrineVerdict,
  type SizeResult,
  type DoctrineVerdict,
} from "./symreg/sample-size-crossover.js";

// RL residue: C51 optimal stopping, Sinkhorn DRL, CFCQL, thin-regime retrieval
export {
  stoppingBackwardInduction,
  c51Project,
  clvRegret,
  type StoppingState,
} from "./rl/2105-08877v2-c51-optimal-stopping.js";
export {
  wasserstein1d,
  entropicTransportCost,
  scalarizeReturn,
  riskPriceUpdate,
} from "./rl/2202-00769v1-sinkhorn-drl-staking.js";
export {
  counterfactualPenalty,
  cfcqlAgentLoss,
  lambdaPerAgent,
  lowerBoundHolds,
} from "./rl/cfcql-penalty.js";
export {
  regimeKey,
  regimeHistogram,
  fitPowerLaw,
  thinRegimes,
  perturbTransitions,
  retrieveNeighbors,
  buildRbCqlBatch,
  type SlateState,
  type PowerLawFit,
  type Transition,
  type WeightedBatch,
} from "./rl/thin-regime-retrieval.js";

// Metalearning residue: GP posterior, uncertainty-weighted meta-loss, EWA/BOA, fixed-support pools
export {
  rbfKernelGp,
  gpPosterior1d,
  rffFeatures,
  krrFit,
  uncertaintyMetaLoss,
  ewaUpdate,
  boaUpdate,
  simplexProject,
  smoothWeights,
} from "./metalearning/2208-08135v1-uncertainty-weighted-metalearning.js";
export {
  canonicalPool,
  archetypeCoverage,
  designedPool,
  sampleEpisode,
  type Game,
  type Episode,
} from "./metalearning/fixed-support-pools.js";

// Copula-HMM momentum: Gaussian copula sampling + joint
export {
  gaussCopulaSample,
  gaussCopulaJoint,
} from "./bayesian/2002-01193-copula-hmm-momentum.js";

// Doubly-self-exciting scores: Hawkes grid fit (intensity/logLik already
// aliased from generation-of-threat — do not duplicate)
export {
  hawkesGridFit,
} from "./bayesian/2304-01538-doubly-self-exciting-scores.js";

// ABC-SSM: approximate Bayesian computation on a state-space season model
export {
  makeRng,
  simulateSeason,
  auxiliaryScore,
  scoreDistance,
  type SsmParams,
  type GameObs,
} from "./bayesian/abc-ssm.js";

// NMF target archetypes
export {
  nmfFrobenius,
  nmfArchetypeAssign,
  adjustedRandIndex,
} from "./bayesian/1908-05745-nmf-target-archetypes.js";

// Sparse-form HMM: LASSO + BIC selection (HMM fns already exported from dshdp)
export {
  softThreshold,
  lassoCoordDescent,
  bicScore,
  lassoBicSelect,
} from "./bayesian/1911-08138-sparse-form-hmm.js";

// Workload availability: ridge/ARX/IRLS fits
export {
  solveLinear,
  ridgeFit,
  ridgePredict,
  arxFit,
  adjustedPlusMinus,
  irlsFit,
  logisticLogLoss,
  stadiumFactorFit,
} from "./bayesian/2005-09024v1-workload-availability-model.js";

// Dynamic probit VB: AR(1) + OU forecasting
export {
  ar1Update,
  ar1Forecast,
  ouForecast,
  ouWinProb,
  type AR1State,
} from "./bayesian/2104-07537-dynamic-probit-vb.js";

// SymReg residue: AI Feynman Pareto pruning + vertical SR filters (shared
// pure primitives; vertical-SR file duplicates the same functions).
export {
  paretoFrontier,
  skeletonJaccard,
  pairedPvalue,
  hypothesisReject,
  verticalFilter,
  type ParetoPoint,
} from "./symreg/2006-10782v2-aifeynman-pareto-pruning.js";

// SymReg residue: DGSR-lite staged refinement
export {
  nmse,
  hillClimbRefine,
  stagedRefine,
} from "./symreg/2401-00282v1-dgsr-lite-refinement.js";

// SymReg residue: SINDy-SI side-information verification + sparse regression
export {
  leastSquaresActive,
  stlsq,
  verifySideInfo,
  dropIntercept,
  type SideInfoSpec,
  type SideInfoReport,
} from "./symreg/sindy-si.js";

// Conformal residue: sports taxonomy for Mondrian partitions
export {
  restBucket,
  tier1Categories,
  tier2Intersections,
  assignMondrianCategory,
  parentCategory,
  summarizeCategoryDiagnostics,
  type TaxonomyCategory,
  type SportsGameContext,
  type RestBucket,
  type CategoryDiagnostics,
} from "./conformal/sports-taxonomy.js";

// Conformal residue: LWT/MCPS greedy partition sketch + Mondrian manager
export {
  bestSplit,
  assignLeafId,
  greedyPartition,
  leafQuantile,
  ROOT_LEAF_ID,
  UNMATCHED_LEAF_ID,
  type SplitCandidate,
  type LeafPathStep,
  type LeafDefinition,
  type PartitionSample,
  type GreedyPartitionOptions,
} from "./conformal/lwt-mcps-sketch.js";
export {
  MondrianResidualManager,
  type MondrianResidualStoreOptions,
  type QuantileLookupResult,
} from "./conformal/mondrian.js";

// Promotion residue: Acklam normal quantile + alpha-aware z critical value
export {
  standardNormalQuantile,
  zCritOneSided,
} from "./promotion/normal-quantile.js";

// Certificate residue: gate-candidate to DecisionCertificate bridge
export {
  certificateFromGateCandidate,
  certificatesFromGateCandidates,
  type GateCandidateView,
  type BridgeOptions as GateCertificateBridgeOptions,
} from "./certificate/gate-certificate-bridge.js";

// Weather physics: air density, ball behavior under temperature
export {
  fahrenheitToKelvin,
  airDensityKgM3,
  kickDistanceScale,
  effectiveKickDistance,
  venueEffectEstimate,
  SEA_LEVEL_RHO,
} from "./weather/air-density-fg.js";
export {
  pressureAtTemp,
  pressureDrop,
  restitutionAtTemp,
  ballEffects,
  fitLambda,
  type BallEffects,
} from "./weather/ball-physics.js";

// Decision-calibrated weather: value of a forecast source, not its RMSE
export {
  thresholdDecision,
  decisionValue,
  rmse as weatherRmse,
  selectWeatherSource,
  type WeatherSource,
} from "./weather/decision-calibrated-weather.js";

// Honesty: Shin fair probability for a chosen side of a two-way book
export { shinFairForSide } from "./honesty/devig-method-compare.js";

// Calibration blend: parametric tail + isotonic middle, monotone envelope
export {
  applyBeta,
  monotoneEnvelope,
  tailBlendMap,
  fitOofCalibration,
  type CalibrationMap,
  type BlendOptions,
  type OofCalibrationFit,
} from "./edge-lab/calibration-blend.js";

// In-play: safe-lead survival under Brownian drift/diffusion
export {
  safeLeadProb,
  diffusionWinProb,
  leadSafetyFeature,
  expectedLeadChangesRemaining,
  type SafeLeadParams,
} from "./inplay/safe-lead.js";

// ── DFS batch: portfolio construction, dominance pruning, payout calibration ──
// cluster-salary-screen.ts
export {
  kMeansClusters,
  flagUndervalued,
  teammateDifferential,
  type SlatePlayer,
  type ValueFlag,
} from "./dfs/cluster-salary-screen.js";
// dominance-pruning.ts — DfsPlayer aliased; ip-portfolio.ts owns the other one.
export {
  paretoFilter,
  dominancePrune,
  prunePool,
  bruteForceOptimal,
  verifyPruning,
  type DfsPlayer as DominationDfsPlayer,
  type Lineup,
  type PruneVerification,
} from "./dfs/dominance-pruning.js";
// ip-portfolio.ts
export {
  stackBonus,
  buildLineup,
  shrinkVariance,
  buildPortfolio,
  type DfsPlayer as PortfolioDfsPlayer,
  type PortfolioConfig,
} from "./dfs/ip-portfolio.js";
// payout-framework.ts
export {
  fitPowerLawAlpha,
  powerLawShares,
  bucketPayouts,
  niceNumber,
} from "./dfs/payout-framework.js";
// tournament-variance.ts
export {
  calibrateLambdaFromLadder,
  varianceBudgetPass,
  bystanderEquityDonation,
  requiredDeltaEV,
} from "./dfs/tournament-variance.js";
// value-tier.ts
export {
  quantizeToTiers,
  tierErrorCost,
  top3TierAccuracy,
  flagMispriced,
  type MispriceFlag,
} from "./dfs/value-tier.js";

// ── NFL batch: score-distribution blocks, season regression, progress metrics ──
// block-poisson.ts — chance-rate MLE with Dawid-Sebastiani dispersion
export {
  logLambda,
  poissonLogLik,
  dawidSebastiani,
  fitChanceRates,
  type BlockObs,
  type ChanceRateParams,
} from "./nfl/block-poisson.js";
// parsimonious-season.ts — schedule-adjusted wins regression against a null table
export {
  maeNullTable,
  scheduleAdjustedDiff,
  fitWinsRegression,
  predictWins,
  tableMae,
  type EarlyGame,
} from "./nfl/parsimonious-season.js";
// progress-target.ts — play/drive progress + incremental R-squared
export {
  playProgress,
  driveProgress,
  incrementalRSquared,
} from "./nfl/progress-target.js";
// skellam-margin.ts — independent-Poisson margin distribution (lamdba \u2212 l2)
export {
  besselI,
  skellamPMF,
  skellamCDF,
  marginProbs,
  coverProb,
  fitSkellamRegression,
  predictMarginProbs,
  type SkellamParams,
  type SkellamObs,
  type MarginProbs,
  type SkellamRegression,
} from "./nfl/skellam-margin.js";
// ── Research surface: capital / DML / NB-RBPF / opponent-adjusted EPA ────────
export {
  stepCapital,
  runCapital,
  runNullSuite,
  runPlantedComparison,
  type CapitalPath,
  type RunOptions,
  type NullReport,
  type PlantedReport,
} from "./research/capital.js";
export {
  timeIndex,
  chronologicalPanelIndex,
  generateDmlPanel,
  DEFAULT_PANEL,
  type QbStatus,
  type DmlGameRow,
  type PanelDesign,
} from "./research/dml-panel.js";
export {
  TRIM_LOW,
  TRIM_HIGH,
  N_FOLDS,
  FILTER_INTERVENTION_GAIN,
  estimateQbOutAtt,
  placeboAtt,
  sensitivityInterval,
  diagnoseQbOut,
  type DmlEstimate,
  type DmlDiagnostics,
} from "./research/dml-qb-out.js";
export {
  R9_SNAPSHOT_VERSION,
  FIXED_LAMBDA,
  MAX_PARTICLES,
  MAX_UNITS,
  logNbPmf,
  NbRbpf,
  type NbRbpfOptions,
  type NbRbpfSnapshot,
  type NbRbpfDiagnostics,
} from "./research/nb-rbpf.js";
export {
  DEFAULT_DESIGN,
  drawNb,
  generateSyntheticGames,
  type SyntheticGame,
  type SyntheticDesign,
} from "./research/synthetic-nb.js";
export {
  computeOpponentAdjustedEpa,
  type TeamGameEpaSplit,
  type TeamEpaPrior,
  type OpponentAdjustedEpaOptions,
  type LeagueEpaAverages,
  type OpponentAdjustedEpaRating,
  type OpponentAdjustedEpaTeamResult,
  type OpponentAdjustedEpaSolve,
} from "./signals/opponent-adjusted-epa.js";

// ── GSE-score calibration action policy ──────────────────────────────────────
export {
  calibrationActionCap,
  calibrationRequiresHardPass,
  calibrationRiskSeverity,
} from "./gse-score/calibration-action-policy.js";

// Edge-lab honesty: claim ceiling constants, council, selective gate, context
// bind, Kaunitz types. collectCeilingDefects / assertClaimWithinCeiling /
// PerformanceClaimInput are already exported above and are NOT repeated here.
export {
  BREAK_EVEN,
  BLIND_ATS_CEILING,
  SELECTIVE_CLAIM_FLOOR,
  HonestCeilingError,
  type SelectiveClaimFloor,
  type PerformanceClaimScope,
  type SelectiveClaimProof,
} from "./edge-lab/honest-ceiling.js";
export {
  staticOpinion,
  type EdgeLabAgentRole,
  type EdgeLabContext,
  type AgentOpinion,
  type DebateRound,
  type DebateSummary,
  type EdgeLabAgent,
  type EdgeLabCouncil,
} from "./edge-lab/agent-roles.js";
export {
  DEFAULT_MAX_GUARDIAN_WIDTH,
  marketMicrostructureAnalyst,
  featureAnalyst,
  placeboAnalyst,
  calibrationAnalyst,
  riskHonestyGuardian,
  decisionAgent,
  glassLedgerRecorder,
  defaultAgents,
  SequentialEdgeLabCouncil,
} from "./edge-lab/edge-lab-council.js";
export {
  MIN_STRATUM_CALIBRATION,
  vennAbersInterval,
  applySelectiveGate,
  coverageEdgeCurve,
  tuneTau,
  GateSetOverlapError,
  type VennAbersInterval,
  type MultiprobSource,
  type MultiprobGateOptions,
  type NoBetReason,
  type GateDecisionRow,
  type FiredDecision,
  type SelectiveGateReport,
  type CoverageEdgePoint,
  type CoverageEdgeCurveOptions,
  type TauSelection,
  type TuneTauOptions,
} from "./edge-lab/selective-gate.js";
export {
  CONTEXT_BIND_METHOD_TAG,
  bindTeamContext,
  bindTeamContextBatch,
  type ContextField,
  type ContextCell,
  type ContextBindRequest,
  type ContextRefuse,
  type ContextBindResult,
} from "./edge-lab/props-context-bind.js";
export type {
  KaunitzSide,
  KaunitzResult,
  KaunitzRefuse,
  KaunitzDenied,
} from "./edge-lab/kaunitz-outlier.js";

// Experimental research surface (BARREL_ONLY / ACCEPTANCE_GATE). Four of these modules ship
// `export const ENABLED = false` behind an unevaluated acceptance gate, so the
// ENABLED constants are deliberately NOT re-exported (a barrel can bind only
// one `ENABLED`); the bridges read them through the deep path and publish gate
// status on every result instead.
export {
  effectiveBreadth,
  entropyBreadth,
  isTopHeavy,
} from "./experimental/effective-breadth.js";
export {
  aggregateShap,
  ashapStability,
  topKFeatures,
  type GroupContribution,
} from "./experimental/ashap-aggregate.js";
export {
  fitITSPoisson,
  scanBreaks,
  itsGate,
  type BreakScan,
  type ITSFit,
} from "./experimental/1805-01271v1-its-break-harness.js";
// This module's normalCdf is its own ~5e-10 Abramowitz-Stegun approximation;
// the barrel already binds `normalCdf` from ./performance-ci.js.
export {
  normalCdf as itsHarnessNormalCdf,
} from "./experimental/1805-01271v1-its-break-harness.js";
// experimental/1905-03628v1-nested-poisson-totals.ts is intentionally NOT
// exported: byte-identical subset of the already-barrelled
// ./bayesian/1911-08791-three-module-score-factorization.js.
export {
  cfovFeatures,
  timeOrderedEval,
  type CFOV,
  type PlayerGame,
} from "./experimental/1804-04226v1-cfov-decomposition.js";
export {
  volumeBuckets,
  resiliencyRegression,
  steamSignal,
  scarceLiquidityFlag,
  type FlowBucket,
  type ResiliencyFit,
  type Trade,
} from "./experimental/1708-02715v1-order-flow-resiliency.js";

// Props/DFS + metrics. The JOI block is taken from 2003-01712v1 only:
// 1912-10417v1-regime-switching-synergy-network.ts carries a byte-identical
// copy of PairSequence/joiPerDropback/synergyEdge/rankStackPairs plus its own
// ENABLED, so exporting both would collide on five names.
export {
  completeMatrix,
  specializationEmbedding,
  imputationRmse,
} from "./props-dfs/1505-01147v2-local-matrix-completion.js";
export {
  sesForecast,
  trailingMean,
  rollingOriginMae,
  availabilityProb,
  lineupForecastGain,
} from "./props-dfs/1909-12938v1-ts-forecast-dfs-optimizer.js";
export {
  joiPerDropback,
  synergyEdge,
  rankStackPairs,
  type PairSequence,
} from "./props-dfs/2003-01712v1-joi-stack-metric.js";
// softThreshold already binds from ./bayesian/1911-08138-sparse-form-hmm.js.
export {
  softThreshold as softThresholdLasso,
  istaLasso,
  tvDenoise1d,
} from "./props-dfs/2004-08428v1-era-adjusted-features.js";
// The first three already bind from ./bayesian/1908-05745-nmf-target-archetypes.js.
export {
  nmfFrobenius as propsNmfFrobenius,
  nmfArchetypeAssign as propsNmfArchetypeAssign,
  adjustedRandIndex as propsAdjustedRandIndex,
  emGaussianMixture1d,
  emMonotone,
} from "./props-dfs/2006-07513-bayesian-shot-archetypes.js";
export {
  expectedMax2,
  emaxPortfolioGreedy,
} from "./props-dfs/2112-07002-emax-duel-optimizer.js";
export {
  buildMetricResidualRollups,
  metricResidualRollupKey,
  type MetricResidualMetricId,
  type MetricResidualPlayInput,
  type MetricResidualRollup,
} from "./metrics/core/residual-rollup.js";
export {
  empiricalBayesShrink,
  shrinkProbability,
  shrinkWeightedMean,
} from "./metrics/core/shrinkage.js";

// Invention + tracking: equation separability, dual-margin bandit experiments,
// SELA MCTS, case bank, meta-analytics, expected drive value, EPV bootstrap.
// `Sample` already binds elsewhere in this barrel, hence the alias.
export {
  deltaSepAdditive,
  deltaSepMultiplicative,
  probeSeparability,
  normalizeByPace,
  recombine,
  passesImprovementGate,
  type Sample as FeynmanSample,
  type FeatureGroup,
  type SeparabilityResult,
  type RecombinedEquation,
} from "./invention/1905-11481v2-ai-feynman-separability.js";
export {
  NUM_ARMS,
  initialArmState,
  assignArm,
  recordOutcome,
  computeDualMargin,
  passesDualMarginGate,
  cateReplicatesLive,
  defaultExperimentSpec,
  type ExperimentSpec,
  type BanditArmState,
  type Assignment,
  type DualMarginResult,
} from "./invention/2409-00629v2-dualmargin-bandit-experiment.js";
export {
  makeRootNode,
  meanValue,
  ucbScore,
  wideningLimit,
  rollout,
  runMCTSSearch,
  runRoundRobin,
  wastedRolloutRate,
  spearman,
  valueEstimateVsTruth,
  passesSelaGate,
  type HypothesisNode,
  type MCTSNode,
  type MCTSConfig,
} from "./invention/2410-17238v1-sela-mcts.js";
export {
  cosineSimilarity,
  retrieveTopK,
  reviseRank,
  retrieveCounterCase,
  retainGate,
  selectBestProductionCase,
  type DiscoveryCase,
} from "./invention/case-bank.js";
export {
  discriminationIndex,
  stabilityIndex,
  independenceIndices,
  ebShrink,
  reliabilityReport,
  type MetricAudit,
} from "./invention/meta-analytics.js";
export {
  edv,
  attributeEdv,
  riskAdjustedEdv,
  type ScoringPlay,
  type PlayActor,
} from "./tracking/expected-drive-value.js";
export {
  bootstrapSe,
  errorScaledThreshold,
  actOnEpv,
} from "./tracking/bootstrap-epv-scaling.js";

// Sizing: stake solvers, drawdown governance, slate allocation.
// Four names already bind elsewhere in this barrel and are aliased here:
//   solveLinear          -> sizingSolveLinear        (bayesian/2005-09024)
//   makeRng              -> sizingMakeRng            (already bound)
//   quantileHuberLoss    -> sizingQuantileHuberLoss  (rl/1806-06923v2-iqn-critic)
//   kellyStake           -> bayesianKellyStake       (already bound at index.ts:2542)
// Three sizing modules each define their own `SlatePick` with different shapes
// and three define `kellyFraction` with different failure modes, so those are
// aliased per module. `maxDrawdown` exists in both drawdown-kelly (equity
// fraction) and ced-drawdown (P&L path), hence the two aliases.
export {
  laplaceSmoothed,
  kellyGrowthRate,
  lMinGatePasses,
  solveLinear as sizingSolveLinear,
  solveGeneralizedKelly,
  independentKellyFractions,
  unsaturatedLogGrowth,
  correlationHaircut,
  sizeSlate,
  type KellyPick,
  type SizedSlate,
} from "./sizing/0803-1364v2-generalized-kelly-solver.js";
export {
  projectKellySimplex,
  kellyLogGrowth,
  constrainedKellyWeights,
  type ConstrainedKellyOptions,
} from "./sizing/constrained-kelly.js";
export {
  riskAversionLambda,
  solveRiskConstrainedKelly,
  plainKelly,
} from "./sizing/risk-constrained-kelly.js";
export {
  makeRng as sizingMakeRng,
  sampleTrueProbs,
  emcKellyStake,
  pluginKelly,
} from "./sizing/emc-kelly.js";
export {
  shrinkEdges,
  edgeToProb,
  shrinkageKellyStake,
  shrinkageKellyStakes,
} from "./sizing/shrinkage-kelly.js";
export {
  conformalKellyStake,
  capBindingFrequency,
  type ConformalKellyParams,
  type ConformalKellyQuote,
  type ConformalKellyResult,
} from "./sizing/conformal-kelly.js";
export {
  newCategory,
  updatePosterior,
  posteriorMean,
  posteriorVar,
  kellyStake as bayesianKellyStake,
  maxDrawdown as equityMaxDrawdown,
  type CategoryPosterior,
  type StakeQuote,
} from "./sizing/drawdown-kelly.js";
export {
  maxDrawdown as pnlMaxDrawdown,
  cumulative,
  conditionalExpectedDrawdown,
  eulerDrawdownAttribution,
  rollingDrawdowns,
  drawdownTriggerStakeScale,
  type CategoryPnl,
} from "./sizing/ced-drawdown.js";
export {
  independentKelly,
  decoupledObjective,
  decoupledSlateKelly,
  type SlatePick as DecoupledSlatePick,
} from "./sizing/decoupled-kelly.js";
export {
  kellyFraction as univariateKellyFraction,
  simultaneousKelly,
  adaptiveKellyScale,
  simulateWealth,
  type Edge as KellyEdge,
} from "./sizing/multivariate-kelly.js";
export {
  simulateSlateLogReturns,
  tailStats,
  esGovernor,
  meanEsFrontier,
  type SlatePick as EsSlatePick,
  type TailStats,
  type GovernorResult,
} from "./sizing/es-governor.js";
export {
  kellyFraction as tournamentKellyFraction,
  simulateKellyFraction,
  kellyTournament,
  type BetResolution,
  type TournamentResult,
} from "./sizing/kelly-tournament.js";
export {
  projectCappedSimplex,
  constrainedMaxDrawdownWeights,
  drawdownAdaptiveBounds,
  type MaxDdOptions,
} from "./sizing/max-drawdown-portfolio.js";
export {
  isCoinFlip,
  modulateStake,
  type CoinFlipOptions,
} from "./sizing/coin-flip-modulator.js";
export {
  selectiveFeasibilityCeiling,
  breakevenKeepRate,
  ceilingVolume,
} from "./sizing/selective-feasibility-ceiling.js";
export {
  kellyFraction as mpcKellyFraction,
  solveSlateMpc,
  type SlatePick as MpcSlatePick,
  type MpcConfig,
} from "./sizing/slate-mpc-staker.js";
export {
  rollingVolatility,
  classifyRegime,
  stakeMultiplier,
  scaleStake,
  type VolRegime,
  type ScalerConfig,
} from "./sizing/volatility-regime-scaler.js";
export {
  decomposePath,
  pathQualityScore,
  bankrollRegimeAllowsRamp,
  type PathDecomposition,
} from "./sizing/path-form-features.js";
export {
  STAKE_ACTIONS,
  quantileHuberLoss as sizingQuantileHuberLoss,
  qrLoss,
  greedyStake,
  cvarStake,
  interQuantileRange,
} from "./sizing/qr-dqn.js";

// Markets + odds: display, honesty gating, effective price, noise wedge,
// informed flow, marginal-price oracle, excess movement, arb/promo scan,
// de-vig methods, favourite-longshot audit, odds-history fusion, market
// pooling, volume momentum, spread skill tables, Kelly policy, count models,
// bandit policies.
// Deliberately NOT re-exported (already bound elsewhere in this barrel, or
// deliberate duplicates): benjaminiHochberg, BookOdds, devig, logLoss,
// brierScore, kellyGrowthRate, poissonMle, poissonLogLik, poissonPmf,
// negBinMoments, and every module-level `ENABLED` — a barrel can bind only
// one `ENABLED`, so bridges read those through the deep path instead.
// `spearman` already binds, hence the alias.
export {
  validateDisplay,
  renderLabeledPick,
  type DisplayPick,
  type LabeledDisplay,
} from "./markets/probability-display.js";
export {
  binomialP,
  honestyGate,
  fitRestDecay,
  type SpotRecord,
  type HonestyVerdict,
} from "./markets/situational-honesty-filter.js";
export {
  postedEv,
  effectiveEv,
  isSignFlip,
  signFlipRate,
  bookFeeGap,
  type PricedPick,
} from "./markets/effective-price.js";
export {
  estimateEpsilon,
  noiseWedge,
  fairOddsNoisy,
  longshotFilter,
  type NoiseWedgeOpts,
} from "./markets/noise-wedge-odds.js";
export {
  detectInformedFlow,
  deltaAuc,
  crossSectionalBar,
  type FlowBet,
  type SegmentFlow,
  type InformedVerdict,
  type DeltaAuc,
} from "./markets/informed-flow.js";
export {
  fitLiquidity,
  marginalPrice,
  oracleMid,
  flagMispricings,
  impliedFeeGamma,
  tightnessIndex,
  type BookQuote,
  type MispricingFlag,
} from "./markets/marginal-price-oracle.js";
export {
  movement,
  uncertaintyReduction,
  excessMovement,
  inGameSignal,
  excessTTest,
  calibrateCrossover,
  type GameBlock,
  type InGameSignal,
} from "./markets/excess-movement-monitor.js";
export {
  americanToDecimal,
  impliedProb,
  scanArb,
  evaluatePromo,
  hedgedPromoValue,
  type ArbResult,
  type PromoTerms,
} from "./markets/arb-lp-scanner.js";
export {
  multiplicativeNormalize,
  ooEpc,
  flGlm,
} from "./odds/oo-epc.js";
export {
  bucketRoi,
  flbSlope,
  type OddsBucket,
  type BucketRoi,
} from "./odds/favorite-longshot-audit.js";
export {
  convexFuse,
  fitFusionWeight,
  fusionGate,
  type FusionFit,
} from "./markets/1802-08848v1-odds-history-fusion.js";
export {
  mixturePool,
  productPool,
  interpolatedPool,
  updateWealth,
  fitAlpha,
  type ProbVector,
  type AlphaFit,
} from "./markets/1106-4509-ml-market-pooling.js";
export {
  ewma,
  volumeMomentumFeature,
  beatWriterSentiment,
  totalsModelFeatures,
  type TotalsFeatures,
} from "./markets/1310-6998v1-twitter-volume-momentum.js";
export {
  rankedProbScore,
  eceProbs,
  pairedT,
  spearman as spreadSpearman,
  fbeta,
  classWeightedBCE,
  normalCdfLocal,
} from "./markets/1910-08858v2-spread-win-probability-table.js";
export {
  kellyBinary,
  kellySized,
  drawdownGate,
} from "./markets/2003-09384v2-static-theta-threshold-policy.js";
export { zinbPmf } from "./markets/2112-13001v3-dcp-prop-framework.js";
export {
  epsilonGreedyStep,
  ucb1Step,
  decayEps,
} from "./markets/2401-06086v1-imitation-inplay-betting.js";

// Opponent-adjusted EPA tuning constants. computeOpponentAdjustedEpa and its
// types are already exported above.
//
// A balanced schedule makes the opponent-weight matrix doubly stochastic.
// The solver pins each split's play-weighted mean to the raw league average
// so that constant mode cannot stall the iteration. A solve that still
// reports converged:false is not a rating; the bridge refuses it.
export {
  OPPONENT_ADJUSTED_EPA_DEFAULT_TOLERANCE,
  OPPONENT_ADJUSTED_EPA_DEFAULT_MAX_ITERATIONS,
  OPPONENT_ADJUSTED_EPA_DEFAULT_DAMPING_FACTOR,
  OPPONENT_ADJUSTED_EPA_DEFAULT_MIN_GAMES,
  OPPONENT_ADJUSTED_EPA_WEEK1_OFFENSE_PRIOR_WEIGHT,
  OPPONENT_ADJUSTED_EPA_WEEK1_DEFENSE_PRIOR_WEIGHT,
  OPPONENT_ADJUSTED_EPA_SHRINKAGE_FADE_GAMES,
} from "./signals/opponent-adjusted-epa.js";

export {
  aggregateSignals,
  CONCLUSION_AGREEMENT_GAP,
  STALENESS_WEIGHT_MULTIPLIER,
  type AggregationTrace,
  type AggregationEval,
  type DisagreementState,
  type SignalObservation,
} from "./reasoning/aggregation-trace.js";
export {
  interpretSituation,
  type SituationalReading,
  type SituationalEval,
  type GameContext,
} from "./reasoning/situational-engine.js";
export {
  evaluateFullCorpus,
  getLoadedCorpusCensus,
  findCorpusDirectories,
  loadCorpusArtifacts,
  CORPUS_EVALUATOR_DEFAULT_WEIGHT,
  type CorpusEvaluation,
  type CorpusItemLog,
  type CorpusRawItem,
  type CorpusEvaluationOptions,
  type LiteratureDomain,
  type DomainBreakdown,
} from "./reasoning/corpus-evaluator.js";
export {
  evaluateMindReasoning,
  evaluateMindPrinciples,
  loadMindCorpus,
  loadVerifiedMindCorpus,
  loadCitableMindCorpus,
  toVerifiedSituationalPrinciple,
  findMindCorpusPaths,
  matchApplicablePrinciples,
  generateSituationalPick,
  generateSameGameParlay,
  generateFantasyDfsAdvice,
  synthesizeMindReasoningTrace,
  mapGameContextToVector,
  verifyCandidateExtraction,
  verifyCandidateWithMechanismGate,
  CONTEXT_PRIMITIVE_DEFAULTS,
  type MindRecord,
  type MindPrincipleMatch,
  type MindSituationalPick,
  type ParlayLeg,
  type MindSameGameParlay,
  type FantasyDfsPlayerComp,
  type MindFantasyDfsAdvice,
  type MindEvaluationResult,
  type ContextFieldEnum,
  type ClaimType,
  type InfluenceDirection,
  type CharacterSpan,
  type VerifiedSituationalPrinciple,
  type GameContextVector,
  type PrincipleApplicationAuditRecord,
  type MindPrinciplesEvaluation,
} from "./reasoning/mind-reasoning.js";
export {
  registerDeclarations,
  SIGNAL_FAMILIES,
  type SignalDeclaration,
} from "./reasoning/signal-registry.js";
export {
  fitBridge,
  predictBridge,
  BRIDGE_FEATURES,
  MIN_FIT_ROWS,
  type BridgeModel,
  type BridgePrediction,
  type BridgeFeature,
} from "./bridge/bridge-model.js";

// CV watch-loop game-window scheduler (motif/watch-loop-2026-10-01).
export {
  ARM_LEAD_MS,
  STAND_DOWN_MS,
  FALLBACK_WINDOW_MS,
  windowStartFor,
  windowEndFor,
  eventToWindow,
  fetchWindowsForDate,
  chicagoYmd,
  getActiveWindows,
  nextWindow,
  fetchUpcomingWindows,
  type GameWindow,
} from "./watch/watch-scheduler.js";

// Public baseline (PR 1202): 538 Elo, public feeds, fence, seal, lineup caps.
export {
  HFA,
  K,
  REVERT,
  REVERSIONS,
  winProb,
  movMultiplier,
  absDeltaMultiplier,
  replay,
  publicPrior,
  assertCoachInputs,
  CoachFenceError,
  KILLED_EDGES,
  mayReopen,
  SOURCE_REGISTRY,
  SHOWDOWN_CAP,
  SHOWDOWN_SLOTS,
  CAPTAIN_MULT,
  captainSalary,
  captainPoints,
  underCap,
  withinTeamLimit,
  SCORES365_ORIGIN,
  SPORT_AMERICAN_FOOTBALL,
  NFL_COMPETITION_ID,
  currentGamesUrl,
  fixturesUrl,
  parseScores365,
  fixturesWindow,
  homeVsAway,
  homeAwayScore,
  ESPN_NFL_SCOREBOARD,
  parseEspnScoreboard,
  shouldWithhold,
  situationalShift,
  SHIFT_FLOOR,
  positivePartJamesStein,
  type LiveGame,
  type LiveSide,
  type ScoresBoard,
  type EspnBoard,
  type ReplayRow,
  type EloGame,
  feedDest,
  gradeRealizedPlays,
  settleAndWrite,
  FeedWriter,
  sealLock,
  dueVersion,
  tMinus90,
  xorMasks,
  assertNoBookInCoachSource,
  NE_CHI_GAME_ID,
  NE_CHI_FINAL,
  rejectNarrative,
  marchenkoPasturEdges,
  flagOutsideBulk,
  parseXPull,
  readCoachBrief,
  loadCoachCorpus,
  requireCorpus,
  personnelOnField,
  advanceWithCorpus,
  expectedEpaPerDropback,
  publishFromCorpus,
  correctShowdownOwnership,
  scanNumbers,
  callSheet,
} from "./public-baseline/index.js";

export * from './public-baseline/index.js';
export * from './reasoning/gse-coach-brain-llm.js';

// ── Situational work, measured 2026-10-22/23 (nfl-farm cycles 1-36) ───────────
// Registry first: it carries the verdict and the weight for every situational
// term, including the killed ones, so call sites do not re-derive coefficients.
export {
  SITUATIONAL_CONSTANTS,
  MATERIAL_WEIGHT,
  constantWeight,
  isMaterial,
  verdictCensus,
} from "./nfl/situational-constants.js";
export type { ConstantVerdict, SituationalConstant } from "./nfl/situational-constants.js";

export {
  KNEEL_MASS,
  KNEEL_MEAN_YD,
  KNEEL_RATE_PER_WINNING_GAME,
  kneelProbability,
  kneeldownExpectedHaircutYd,
  halfHookLossProbability,
} from "./nfl/kneeldown-mass.js";
export type { VictoryFormationState } from "./nfl/kneeldown-mass.js";

export {
  pressureBucket,
  pressureWeight,
  expectedSacks,
  finishingMultiplier,
  CONVERSION_BY_BUCKET,
} from "./nfl/pressure-timing.js";
export type { PressureBucket } from "./nfl/pressure-timing.js";

export {
  WP_DELTA,
  LEAGUE_GO_RATE,
  isFourthDownSpot,
  classifyDecision,
  decisionCostVsGoing,
  expectedBranch,
} from "./nfl/fourth-down-aggression.js";
export type { FourthDownDecision } from "./nfl/fourth-down-aggression.js";

export {
  BASE_EXPLOSIVE_RATE,
  explosiveRateWithSafetyOuts,
  explosiveMultiplierForSafetyOuts,
} from "./nfl/safety-explosive.js";

export {
  THETA_BY_PAIRING,
  jointExceedance,
  jointForPairing,
  independenceErrorPp,
} from "./nfl/sgp-copula.js";
export type { SgpPairing } from "./nfl/sgp-copula.js";

export {
  MIN_ROUTES_FOR_SURPLUS,
  leverageSurplus,
  leverageBand,
  leverageNote,
} from "./nfl/leverage-surplus.js";
export type { LeverageBand } from "./nfl/leverage-surplus.js";

export { applySituationalAdjustments, situationalExplosiveRate } from "./nfl/situational-adjustments.js";
export type { SituationalInputs, SituationalResult } from "./nfl/situational-adjustments.js";

// ---------------------------------------------------------------------------
// The causal stack: discovery -> identification -> the gate.
//
// The three stages and the do-calculus engine were each complete and
// none of them was exported, so a caller outside this package could
// not use them at all. They are exported here, together, because the
// point of the stack is that they run TOGETHER: a game matrix goes
// in, a causal verdict comes out, and the verdict is computed against
// the graph the pipeline discovered rather than against a graph an
// edge asserts about itself.
// ---------------------------------------------------------------------------
export {
  fci,
  pagToAdmg,
  pagToCausalADMG,
  admgToCausalADMG,
  dynotearsFit,
  acyclicityExact,
  matExpScaleSquaring,
  orientPag,
  possibleDSep,
  literatureTerm,
  pipelineGraphToCausalADMG,
  graphForEdgeFromDiscovery,
  type EdgeMark,
  type FciEdge,
  type FciResult,
  type FciOptions,
  type PagAdmg,
  type DynotearsOptions,
  type DynotearsResult,
  type ClassALiteratureConstraint,
  type EdgePenalty,
  type NamedCausalGraph,
} from "./causal/fci-pag.js";

export {
  discoverCausalStructure,
  discoverCausalStructurePessimistic,
  RESIDUAL_COVARIANCE_Z,
  type DiscoverOptions,
  type DiscoveredStructure,
  type ProjectionDecision,
} from "./causal/causal-discovery-pipeline.js";

export {
  solveProximalBridge,
  proximalBridgeBasis,
  proximalInstrumentBasis,
  validateProximalDataset,
  MIN_FREDHOLM_CONDITION_NUMBER,
  MIN_J_TEST_P_VALUE,
  MIN_BRIDGE_E_VALUE,
  MIN_PROXIMAL_SAMPLE_SIZE,
  DEFAULT_RIDGE_LAMBDA,
  DEFAULT_HOLDOUT_FRACTION,
  type ProximalDataset,
  type ProximalBridgeOptions,
  type ProximalRefusalCode,
  type ProximalBridgeDiagnostics,
  type ProximalBridgeAdmitted,
  type ProximalBridgeRefused,
  type ProximalBridgeResult,
} from "./causal/proximal-bridge-id.js";

export {
  solveSemiparametricRatioFunctional,
  extractRatioFunctional,
  ratioEstimandSensitivity,
  PROPENSITY_CLIP_LOW,
  PROPENSITY_CLIP_HIGH,
  MIN_EFFICIENCY_VARIANCE,
  MIN_SEMIPARAMETRIC_SAMPLE_SIZE,
  EFFICIENCY_PROJECTION_TOLERANCE,
  MAX_CLIPPED_FRACTION,
  VERMA_SPREAD_TOLERANCE,
  type SemiparametricFailureReason,
  type SemiparametricRatioResult,
  type SemiparametricRatioSample,
  type ExtractedRatioFunctional,
  type RatioEstimandSensitivity,
} from "./causal/semiparametric-estimand-solver.js";

export {
  computeTraceNonconformity,
  shaferVovkRank,
  computeConformalThreshold,
  evaluateItcrTrace,
  observeOrcaOutcome,
  updateAciAlpha,
  MAX_TRACE_NONCONFORMITY,
  MIN_CALIBRATION_SET_SIZE,
  DEFAULT_TRACE_MISCOVERAGE,
  ACI_LEARNING_RATE,
  MIN_NODE_VALIDITY,
  MAX_NODE_VALIDITY,
  ITCR_REFUSAL,
  ACI_REFUSAL,
  type ItcrRefusalCode,
  type AciRefusalCode,
  type ReasoningLayer,
  type ItcrTraceNode,
  type ItcrTrace,
  type ItcrGateInput,
  type ItcrGateResult,
  type OrcaNodeState,
  type OrcaObservation,
  type AciUpdateResult,
} from "./calibration/itcr-orca-gate.js";

export {
  runShpitserPearlID,
  runShpitserPearlIDC,
  isIdentifiable,
  getAncestors,
  getMaximalCComponents,
  isDSeparated,
  induceSubgraph,
  mutilateADMG,
  cFactorForComponent,
  findIDEnablingEdgesForHedge,
  formatSymbolicFactor,
  FormulaClass,
  type NodeId,
  type CausalADMG,
  type HedgeWitness,
  type SymbolicFactor,
  type IDResult,
} from "./causal/do-calculus-id.js";

export {
  evaluateCausalClaim,
  finalizeExpansion,
  graphFromCausalEdge,
  G3_REFUSAL,
  type CausalClaimQuery,
  type CausalClaimVerdict,
  type G3RefusalCode,
} from "./causal/causal-claim-gate.js";

// The spec's section 4.4: the Hedge Collector and the ID-EnablingEdges
// algorithm. Exported because a refusal that names the measurement
// which would change the answer is only useful if the caller can see
// the plan.
export {
  collectIDHedges,
  intersectCandidateEdges,
  tryMediatorExpansion,
  expandWithMediator,
  planHedgeBreakage,
  setMediatorValidityPool,
  MIN_MEDIATOR_SAMPLES,
  MIN_EXPANSION_E_VALUE,
  type MediatorCandidate,
  type MediatorRejection,
  type MediatorAttempt,
  type CollectedHedge,
  type HedgeBreakageReport,
} from "./causal/hcid-mediator-expansion.js";

// G7 -- the calibration-drift circuit breaker. Exported so the LIVE publish path
// can consult it: a module nothing can import is not a gate.
export {
  g7CircuitBreaker,
  g7VerdictForFamily,
  g7HaltedGroupKeys,
  g7HaltNote,
  g7DriftVerdict,
  marketFamilyKey,
  G7_DEFAULT_OPTIONS,
  G7_MIN_FAMILY_SAMPLES,
  G7_NOISE_SIGMA,
} from "./learning/g7-circuit-breaker.js";
export type {
  SettledObservation,
  G7FamilyVerdict,
  G7CircuitBreakerReport,
  G7DriftVerdict,
} from "./learning/g7-circuit-breaker.js";

// T16 -- Same-cycle settlement loop (Murphy, Kalman, premise promotion, MP spectral).
export {
  murphyBrierDecomposition,
  murphyCalibrationBins,
  murphyCalibrationPartition,
  G7_FAST_WINDOW_GAMES,
  G7_SLOW_WINDOW_GAMES,
  G7_ECE_HALT_THRESHOLD,
  eceWindows,
  eceDifference,
  gateG7HaltsOnMarketFamily,
  LAMBDA_CLV,
  hybridClvTarget,
  laplaceKalmanEdgeUpdate,
  laplaceKalmanGain,
  CLIP_MIN,
  CLIP_MAX,
  ETA_PROM,
  KAPPA_CLV,
  BETA_ATTR,
  PROMOTION_MIN_EVALUATIONS,
  PROMOTION_MIN_ATTRIBUTION,
  PROMOTION_MIN_WEIGHT,
  DEMOTION_MIN_EVALUATIONS,
  DEMOTION_MAX_WEIGHT,
  DEMOTION_MAX_ATTRIBUTION,
  clipPromotionWeight,
  counterfactualBrierDelta,
  counterfactualClvDelta,
  promotePremise,
  premisePromotionStatus,
  TRACY_WIDOM_BETA,
  TRACY_WIDOM_LOCATION,
  TRACY_WIDOM_SCALE,
  GUMBEL_QUANTILES,
  gumbelQuantileShift,
  tracyWidomQuantileShift,
  marchenkoPasturUpperEdge,
  tracyWidomScale,
  symmetricEigen,
  participationRatio,
  spectralParticipationRatio,
  MIN_PARTICIPATION_RATIO,
  standardizeColumns,
  injectRankOneFactor,
  detectSpectralSpike,
  SHADOW_MIN_SETTLEMENTS,
  S1_MAX_HYPERPARAMETER_NORM,
  S1_MAX_NEW_HEDGES,
  S2_MIN_EVALUE,
  S2_MIN_EVALUE_LOG_LOSS,
  S3_MAX_DIEBOLD_MARIANO_P,
  S3_MIN_BRIER_LIFT,
  evaluateShadowPromotionGates,
} from "./learning/settlement-loop.js";
export type {
  MurphyBrierDecomposition,
  MurphyBin,
  MurphyOptions,
  MurphyCalibrationPartition,
  EceDriftOptions,
  EceDrift,
  LaplaceKalmanState,
  PremisePromotionInput,
  PremisePromotionResult,
  PremiseStatus,
  SymmetricEigen,
  SpectralSpikeDetection,
  ShadowGate,
  ShadowGateInputs,
  ShadowPromotionVerdict,
} from "./learning/settlement-loop.js";

// Cognitive Architecture, 50k MCP Router & Causal Pick Pipeline
export {
  authorizeCausalPublish,
  emitPicks,
  validateCertificate,
  tryValidateCertificate,
  runPickGates,
  mintBoardOrParlayEntry,
  PickGate,
  PICK_GATE_ORDER,
  PICK_GATE_REFUSAL,
  CERTIFICATE_REFUSAL,
  MIN_BRIDGE_PREMISE_SAMPLES,
  MIN_SIGNAL_COVERAGE,
  MIN_CONSENSUS_RATIO,
  MIN_POSITIVITY,
  MIN_EVIDENCE_FAITHFULNESS,
  MIN_DECISION_COHERENCE,
  MAX_CALIBRATION_DRIFT,
  MAX_COVERAGE_INSTABILITY,
  MIN_TRAILING_CLV,
  MIN_CONFORMAL_EDGE,
} from "./picks/pick-pipeline.js";
export type {
  PickGateId,
  PickGateRefusalCode,
  ValidatedCausalTrace,
  CausalCertificate,
  PublishableCertificate,
  CertificateState,
  PickGateInput,
  PickPipelineInput,
  PickEmission,
  PublishRefusal,
  GateOutcome,
  PublishedBoardEntry,
  BridgePremise,
  BridgeGateInput,
  LiteratureGateInput,
  IdentifiabilityGateInput,
  RationaleFaithfulness,
  ConformalGateInput,
  CalibrationWindow,
  ClvGateInput,
  PriceArchiveCommit,
} from "./picks/pick-pipeline.js";
export type { VerificationVerdict } from "./literature/literature-verification.js";
export type { AdversaryRedTeamVerdict } from "./causal/adversary-red-team.js";


export {
  UniversalCausalSolver,
  solveBenchmarkTask,
  HLE_EPIDEMIOLOGY_TASK,
  ARC_TASK_ROTATION,
  FRONTIER_MATH_SYMPLECTIC_TASK,
  CAUSAL_PHYS_INCLINE_TASK,
} from "./benchmarks/universal-causal-solver.js";
export type {
  BenchmarkType,
  BenchmarkTask,
  CausalNode,
  UniversalCausalSolution,
} from "./benchmarks/universal-causal-solver.js";

export {
  runCognitiveRouter,
  stageAContextBitmask,
  stageBHnswZoomIn,
  stageCbridgeSpectralRouting,
  stageDCrossEquationComposition,
  HnswIndex,
  certifyRecallAt20,
  CORPUS_SIZE_TARGET,
  ACTIVE_MECHANISM_TARGET,
  RECALL_FLOOR_AT_20,
} from "./mcp/mcp-cognitive-router.js";
export type {
  CognitiveRouterInput,
  CognitiveRouterResult,
  CorpusPremise,
  StageAResult,
  StageBResult,
  StageCResult,
  StageDResult,
  StageDMechanism,
} from "./mcp/mcp-cognitive-router.js";

export {
  compileNonStatSituational,
  compileNonStatSituationalBatch,
  operatorFingerprint,
  SPEC_C_COMPILER_ID,
  SPEC_C_COMPILER_VERSION,
  OPERATOR_KINDS,
} from "./bridge/non-stat-situational-compiler.js";
export type {
  OperatorKind,
  DarkSourceProxy,
  TypedOperator,
  CompileResult,
  CompileBatch,
} from "./bridge/non-stat-situational-compiler.js";

// Component 7: Adaptive Agentic Skill-Tree & VoI Connector Router
export {
  REASONING_LAYERS,
  REGISTERED_MCP_CONNECTORS,
  DEFAULT_EVCI_CONFIG,
  validateLayer0Fundamentals,
  computeEvciForConnector,
  executeAdaptiveEscalationLadder,
} from "./mcp/adaptive-skill-tree-router.js";
export type {
  ReasoningLayerId,
  Layer0FundamentalInput,
  Layer0ValidationResult,
  Layer1MarketInput,
  Layer2SituationalInput,
  Layer3TrackingInput,
  Layer4CausalSynthesisInput,
  Layer5ConformalInput,
  ConnectorDefinition,
  EvciEvaluation,
  EvciRouterConfig,
  EscalationLadderResult,
  FullEscalationQuery,
} from "./mcp/adaptive-skill-tree-router.js";

// Component 8: Proactive Early-Week "Horizon-Zero" Slate & Surveillance Engine
export {
  HORIZON_STAGES,
  computeMarginalizedScenarioIntegration,
  evaluateEarlyWeekLockRule,
  evaluateSurveillanceDelta,
  lockEarlyWeekBoardPrice,
} from "./slate/rolling-horizon-lifecycle.js";
export type {
  HorizonStage,
  MarketType,
  SurveillanceStatus,
  ConditionalCommitmentRule,
  EarlyWeekBoardEntry,
  BoundaryScenario,
  MarginalizedScenarioIntegrationResult,
  EarlyWeekDecisionRuleInput,
  EarlyWeekDecisionRuleOutput,
  SurveillanceTriggerEvent,
  LockWednesdayPriceOptions,
} from "./slate/rolling-horizon-lifecycle.js";

// Component 9: Three-Tier Epistemic Accuracy Stratification
export {
  APEX_THRESHOLDS,
  classifyEpistemicTier,
} from "./picks/selective-abstention-tiers.js";
export type {
  EpistemicTier,
  CandidateLayerDirections,
  EpistemicCandidate,
  ApexChecklistBreakdown,
  EpistemicClassificationResult,
} from "./picks/selective-abstention-tiers.js";

// Component 10: Enterprise B2B World-Model Cartridge SDK
export {
  GSEWeatherCartridge,
  GSEGridCartridge,
  GSELogisticsCartridge,
  GSEVerifyCartridge,
  WorldModelCartridgeRegistry,
} from "./enterprise/universal-world-model-sdk.js";

// Conformal Copula Kelly & TA-CQR Sizing (Component 7 / Invariant Matrix)
export {
  conformalRank,
  taCqrScore,
  taCqrLevels,
  optimalLowerTailLevel,
  frechetHoeffdingBounds,
  isWithinFrechetHoeffding,
  checkJointProbability,
  assertJointProbability,
  conformalHalfWidth,
  slowConformalHalfWidth,
  downsideThrottle,
  conformalKellyStake as invariantConformalKellyStake,
  slowConformalKellyStake,
  bakerMcHaleShrunkKelly,
  SLOW_CONFORMAL_WINDOW_GAMES,
  SLOW_CONFORMAL_COVERAGE,
} from "./calibration/conformal-copula-kelly.js";
export type {
  FrechetHoeffdingBounds,
  JointProbabilityCheck,
  ConformalKellySizing,
  ConformalKellySizingResult,
  SlowConformalKellySizing,
  BakerMcHaleShrunkKellyInput,
  BakerMcHaleShrunkKellyResult,
} from "./calibration/conformal-copula-kelly.js";

// Automated Parlay Market Maker (APMM arXiv:2607.18299)
export {
  sgpFairPrice,
  correlationDiscount,
  hubThrottle,
} from "./2607-18299-apmm-automated-parlay-market-maker.js";
export type {
  SgpLeg,
} from "./2607-18299-apmm-automated-parlay-market-maker.js";

// Decision-Time Price Archive
export {
  recordDecisionTimePrice,
  validateDecisionTimePriceRow,
  DECISION_TIME_PRICE_DIRNAME,
  DEFAULT_DECISION_TIME_PRICE_DIR,
} from "./edge-lab/decision-time-price-archive.js";
export type {
  DecisionTimePriceRow,
  DecisionTimePriceRecordResult,
  DecisionTimePriceRecordOptions,
  PricedPropArchiveContext,
} from "./edge-lab/decision-time-price-archive.js";

export type {
  EnterpriseVerticalId,
  BitemporalWatermark,
  IngestedSignals,
  InterventionalQuery,
  InterventionalDistribution,
  MarketAnchor,
  CalibratedDecision,
  CartridgeSettledObservation,
  SettlementFeedbackDelta,
  CausalWorldModelCartridge,
  WeatherSignal,
  WeatherContext,
  WeatherForecastOutcome,
  GridSignal,
  GridContext,
  GridForecastOutcome,
  LogisticsSignal,
  LogisticsContext,
  LogisticsOutcome,
  BenchmarkSignal,
  BenchmarkContext,
  BenchmarkOutcome,
} from "./enterprise/universal-world-model-sdk.js";


// Components 11-13: Dyadic Trust, Role Isomorphism & Synaptic Plasticity
export {
  verifyRosterContinuityGate,
  computeDyadicTrustState,
  CANONICAL_2026_ROSTER_BINDINGS,
  ARCHETYPE_AARON_RODGERS,
} from "./behavioral/dyadic-trust-engine.js";
export type {
  PlayerRosterBinding,
  QbBehavioralArchetype,
  DyadicPlayImpulse,
  MultimodalDiscourseImpulse,
  DyadicTrustState,
} from "./behavioral/dyadic-trust-engine.js";

export {
  computeCosineIsomorphism,
  computeRoleIsomorphismTargetReallocation,
} from "./causal/role-isomorphism-realloc.js";
export type {
  RouteTreeVector,
  ReceiverCandidate,
  ReallocationTransferResult,
} from "./causal/role-isomorphism-realloc.js";

export {
  WordSynapsePlasticityEngine,
} from "./learning/word-synapse-plasticity.js";
export type {
  WordTripleExtraction,
  SynapticAssimilationResult,
} from "./learning/word-synapse-plasticity.js";

// Phase V Moonshot Architecture (v6.0 Omni-Cognitive World Model)
export {
  evaluateSymbolicAST,
  evaluateJacobianAnalytical,
  evaluateJacobianFiniteDiff,
  compileLatexToSymbolicAST,
  OmniVaultHarvester,
} from "./ingest/omni-vault-harvester.js";
export type {
  VaultSourceType,
  SymbolicExprNode,
  CompiledFormulaDescriptor,
} from "./ingest/omni-vault-harvester.js";

export {
  MultivariateMarkedHawkesEngine,
} from "./behavioral/network-hawkes-dyads.js";
export type {
  MarkedEvent,
  DyadicHawkesParams,
  DyadicHawkesState,
  CoverageShellContext,
} from "./behavioral/network-hawkes-dyads.js";

export {
  AvHubertSidelineAffectEngine,
} from "./perception/av-hubert-sideline-affect.js";
export type {
  BroadcastVideoCutaway,
  HeuEmotionClass,
  FacialActionUnits,
  VisemePhonemeSequence,
  AffectiveEmbedding,
  CrossModalAgreementResult,
} from "./perception/av-hubert-sideline-affect.js";

export {
  applyOrthogonalInPlaceTTTUpdate,
  verifySubspaceOrthogonality,
  TttReHarnessMemorySubstrate,
} from "./learning/ttt-reharness-memory.js";
export type {
  BehavioralSynapseTriple,
  ReHarnessSkillRevision,
  SlotMemoryEntry,
} from "./learning/ttt-reharness-memory.js";

export {
  ContinuousTimeCausalPfn,
  CausalPomdpSimulator,
} from "./causal/continuous-time-cpfn.js";
export type {
  ContinuousIntervention,
  ObservationSchedule,
  CausalTrajectoryEvaluation,
  CausalPomdpState,
  AlphaVectorBound,
} from "./causal/continuous-time-cpfn.js";

export {
  CausalBeamTransferEngine,
} from "./causal/causal-beam-transfer.js";
export type {
  PortableCausalBeam,
  TargetDomainId,
  BeamTransferResult,
} from "./causal/causal-beam-transfer.js";

// Open-Source Intelligence & Deep Infer / Harness2 Integration
export {
  evaluateFourthDownDecision,
  computeConversionProbability,
  computeFieldGoalProbability,
  computeExpectedNetPuntYards,
  getBaselineExpectedPoints,
  estimateWinProbability,
} from "./tactical/nfl-fourth-down-engine.js";
export type {
  FourthDownGameState,
  FourthDownChoice,
  FourthDownDecisionEvaluation,
} from "./tactical/nfl-fourth-down-engine.js";

export {
  evaluateSgpCombination,
  getPairwiseCorrelation,
  normalCdf as copulaNormalCdf,
  normalInv,
} from "./parlay/correlated-sgp-combinator.js";
export type {
  PropType,
  SgpLeg as CorrelatedSgpLeg,
  SgpEvaluationResult,
} from "./parlay/correlated-sgp-combinator.js";

export {
  cleanLatexString,
  extractLatexSymbols,
  classifyMathDomain,
  parseLatexToAst,
  calculateComplexityScore,
  bridgeLatexToMind,
} from "./ingest/latex-ocr-bridge.js";
export type {
  MathExpressionDomain,
  MathASTNode,
  ParsedMathExpression,
} from "./ingest/latex-ocr-bridge.js";

export {
  evaluateKineticChainSequencing,
  calculateAcwrAndFatigue,
  evaluateQuarterbackBiomechanics,
} from "./biomechanics/kinetic-chain-evaluator.js";
export type {
  KineticChainKeypoints,
  QuarterbackWorkloadHistory,
  BiomechanicalEvaluation,
} from "./biomechanics/kinetic-chain-evaluator.js";

export {
  computeFlashMlaCompression,
  evaluateEplbRouting,
  calculateDynamicDraftLength,
  scheduleMarketEmissionCount,
  evaluateDSparkSpeculation,
} from "./inference/deepinfer-dspark-speculator.js";

export {
  ceilingCloseness,
  combineSpeedCeiling,
  exceedanceRate,
} from "./tracking/combine-ceiling.js";

export { kineticTranslationDeficit } from "./tracking/kinetic-translation-deficit.js";

export {
  knownAnswerSeries,
  recoverPlantedSlope,
} from "./evaluation/known-answer-series.js";

export {
  expectedSeasonGoals,
  gammaPoissonPosterior,
  jeffreysGoalPrior,
} from "./models/gamma-poisson-goals.js";
export { hillSaturation } from "./models/hill-saturation.js";
export { seriesWinProbability } from "./models/series-win.js";
export { smoothLabel } from "./models/label-smoothing.js";
export { attentionWeights } from "./models/scaled-dot-product.js";
export { gradCamMap, guidedBackpropGate, guidedGradCam } from "./models/grad-cam.js";
export { builderHmacSignature } from "./markets/builder-hmac.js";
export { gaussianNeighborWeights, perplexity } from "./evaluation/neighbor-conditional.js";
export {
  COVERAGE_SCHEMES,
  coverageFamily,
  coverageSchemeUniqueness,
  defenderOffenseDelta,
  meanClassProbabilities,
  neighborLabelMismatch,
  speedFromDisplacement,
  correctedAcceleration,
} from "./nfl/coverage-scheme.js";
export { keyNumberMass, NFL_KEY_NUMBERS as NFL_KEY_NUMBER_MASS_MAP } from "./nfl/key-number-mass.js";
export {
  GROUP_TACKLE_MIN,
  MISSED_TACKLE_RATE_BAND,
  TACKLE_DERIVATIVES,
  TACKLE_FEATURES_PER_DEFENDER,
  blockersBetween,
  closingSpeed,
  encircleQuadrants,
  isChaseDown,
  isGroupTackle,
  isOpenField,
  missedTackleRateBand,
  tackleApproach,
  tackleEfficiency,
  tacklePlayPoints,
  tackleYardsSaved,
  yardsBetweenTackleAttempts,
  isPastSideline,
  initiatingDefenderIndex,
  NFL_FIELD_WIDTH_YARDS,
} from "./nfl/tackle-probability.js";
export {
  MARCEL_SEASON_WEIGHTS,
  betaBinomialPosteriorMean,
  marcelWeightedRate,
} from "./mlb/strikeout-shrinkage.js";
export {
  alphaFromHalfLife,
  geometricAdstock,
  hillWithSlope,
  logisticSaturation,
  michaelisMenten,
} from "./models/media-transforms.js";
export { differenceInDifferences } from "./causal/two-by-two-did.js";
export {
  automaticAdequacyVerdict,
  classifyUpper,
} from "./evaluation/evidence-band.js";
export { reliabilityCorrectedSlope } from "./evaluation/reliability-ratio.js";

export {
  POLYMARKET_PUBLISH_HOLD,
  VENDORED_POLYMARKET_SDKS,
  polymarketPublishAllowed,
} from "./markets/polymarket-sdks.js";

export {
  NFLSCRAPR_JSON_PROBE,
  approvedPbpSource,
  nflscraprGameJsonUrl,
  nflscraprRegularWeeks,
} from "./ingestion/nflscrapr-contract.js";
export type {
  FlashMlaConfig,
  FlashMlaCompressionSummary,
  EplbRoutingSummary,
  SpeculativeDraftEvaluation,
} from "./inference/deepinfer-dspark-speculator.js";

export {
  proposeHarnessMutations,
  applyMutationsToHarness,
  probeHarnessBehavior,
  executeContrastivePpcLoop,
  composeFromMeasuredContrast,
} from "./continual/harness2-propose-probe-compose.js";
export type {
  AgentHarness,
  MutationType,
  HarnessMutation,
  BehavioralProbeScenario,
  ProbeEvaluationScore,
  ContrastivePpcResult,
} from "./continual/harness2-propose-probe-compose.js";
export * from "./forecasting/2505-15918-llm-bayesian-network-priors.js";
export * from "./continual/2602-18266-model-smc-discovery.js";
export * from "./decision/aa-decision-index-gate.js";
export * from "./decision/2608-23885-phantom-optima-rto-audit.js";
export * from "./forecasting/2610-16680-free-prob-particle-resampling.js";
export * from "./continual/2608-11690-continual-drift-plasticity.js";
export * from "./nfl/ngs-contextual-reconstructed.js";
export {
  evaluateDecisionTimeRepricing,
  evaluatePreventDefenseRegime,
  evaluateCompoundScheduleFatigueSpot,
  evaluateDomeColdWindTransition,
  parseBetSlipMetadata,
} from "./game-context.js";
export {
  evaluateTimeoutPreserveVsIceValue,
  evaluateCoachChallengeEV,
  evaluateEndOfHalfClockBoundary,
} from "./tactical/nfl-fourth-down-engine.js";
export {
  TOOMRE_TL,
  teagContraction,
  falsifiabilityFloorHolds,
  gaussianCollapseWeight,
  toomreTorsion,
  multiScaleRefinementHolds,
  evaluateTeagEpistemicContraction,
  evaluateMultiScaleRefinementResidual,
  evaluateDriftAdvectionPhaseTransition,
  computePhysicsInformedSobolSensitivity,
  runCounterfactualSelfInterrogation,
} from "./reasoning/introspective-meta-reasoner.js";
export {
  evaluateAbnormalSituationManagement,
  evaluateVolveDualHeadAnomalyGate,
  evaluateLifecycleDataQualityGate,
} from "./enterprise/universal-world-model-sdk.js";

/* Streams 12–14 (2026-10-22). Explicit named exports so a duplicate barrel
 * name cannot silently shadow an existing symbol. */

export {
  computeQbEpaGiniAndVolOe,
  classifyGunslingerVsGameManager,
  decomposeQbAgingAndSchemeSupport,
  evaluateNflDraftPickSurplusValue,
  evaluateProspectScoutingLinguisticProfile,
} from "./nfl/osf-qb-volatility-and-prospects.js";
export {
  estimateMultilevelTeamEpaAbility,
  computeRollingAndEwmaEpa,
  predictGameWinLogisticEwma,
  evaluateDynamicHomeFieldAdvantage,
  blendEspnFpiAnd538EloPredictions,
} from "./nfl/osf-team-ability-hfa-and-ewma.js";
export {
  evaluateDefenseAgainstWr1,
  evaluateDefensiveDriveRestImpact,
  evaluatePenaltyStabilityAndPredictiveWeight,
  computeExpectedPassAndProe,
} from "./nfl/osf-defense-penalties-and-proe.js";
export {
  computeReceiverExpectedFantasyPoints,
  evaluateReceivingByPositionCurve,
  evaluateBivariateTargetHeatmapKde,
  evaluateSpatialCompletionSurfaceGam,
} from "./nfl/osf-receiving-xfp-and-spatial-surfaces.js";
export {
  SEVEN_OUTCOMES,
  computeNflfastrSevenOutcomeEp,
  computeMonotonicGbdtWinProb,
  computeExpectedFieldGoalMetric,
  computeRerunPunterMetric,
} from "./nfl/osf-special-teams-ep-wp-and-cv.js";
export {
  PAIR_CHANNELS,
  engineerTrackingFramePairTensor,
  computeFrameEmbeddingsPermInvariant,
  computeCnnAttentionPlayEmbedding,
  classifyCoverageEnsemble,
  discoverCoverageGlobalStructure,
  attributeCoverageHighlights,
  runNgsAwsCnnAttentionCoveragePipeline,
} from "./nfl/coverage-scheme.js";
export {
  computeLeverageAdjustedEpa,
  computeNeutralScriptBaselineAndProe,
  evaluateRedZoneAndTwoMinuteSplits,
  evaluateDecisionBranchWp,
  evaluatePersonnelBoxPassInteraction,
  evaluateBackupQbReceiverDecoupling,
  evaluatePlayerSpecificWeatherInteraction,
  evaluateOffensiveLineAttritionCluster,
  evaluateMarketMoveInformationCompleteness,
  validateFeatureAgainstMisleadingStats,
  X_SITUATIONAL_80_RECORD_CATALOG,
  evaluateXSituationalRecordById,
  type XSituationalRecord,
  type XSituationalRecordResult,
} from "./nfl/x-situational-80-rules.js";
export {
  TACKLE_FEATURE_NAMES,
  computeTackleProbabilityFeatures,
  computeTackleProbability,
  computeMissedTackleHazard,
  calibrateMissedTackleBand,
} from "./nfl/tackle-probability.js";
export {
  computeClobMicroPrice,
  fitLeadLagTransferEntropy,
  simulateExecutionShortfall,
} from "./markets/polymarket-sdks.js";
export { attachNflscraprPbpBaselines } from "./ingestion/nflscrapr-contract.js";
export {
  filterKnownAt,
  evaluateRewardBalancePassHeavy,
  evaluateMisleadingMinimum,
  evaluateProspectLinguisticBias,
  evaluateRollingScheduleVolatility,
  evaluateAgingCurvesByPosition,
} from "./nfl/universal-handoff-warehouse-priors.js";
export {
  SECOND_WAVE_ARXIV_IDS,
  bayesianReverseTokenLogitUpdate,
  llmEmbeddingTabularForecaster,
  evaluateSecondWaveArxivSituationalModels,
} from "./forecasting/llm-probability-and-hybrid-forecasters.js";
export {
  FAMILY_NAMES,
  PROBABILITY_MOVEMENT_CAP,
  DEFAULT_FAMILY_VARIANCE,
  DEFAULT_SIX_FAMILY_CORRELATION_MATRIX,
  choleskyDecompose,
  forwardSubstitute,
  canonicalizeJson,
  projectOntoMarket,
  orthogonalizeAndShrink,
  scrubSensitive,
  emitMindFeedRecord,
  runMasterSituationalReasoningOverlay,
} from "./nfl/master-situational-reasoning-aggregator.js";

// ── Clean-room ranking kernels (RATING_ATLAS port) ──────────────────────────
// Public textbook methods; market-touching kernels are named explicitly.
export {
  gaussSolve,
  bradleyTerryProb,
  bradleyTerryMle,
  colleyRatings,
  masseyRatings,
  srsRatings,
  spPlusEfficiencyRatings,
  fpiDecomposition,
  pffStyleUnitGrades,
  kalmanRatings,
  hmm2RegimeFit,
  invertCompetitorRatingDeltas,
  marketStrengthsLeastSquares,
  stackWithMarket,
  publicHypeValuationCheck,
  deflatedSharpe,
  shinDevigClosedForm,
  normCdf,
  invNorm,
  erf,
} from "./public-baseline/rankings.js";
export type {
  TeamGame,
  RatingMap,
  KalmanRating,
  EpaSplit,
  PffSplits,
  CompetitorRatingDelta,
  MarketSlateRow,
} from "./public-baseline/rankings.js";

// ── The 10 Belichick game-level metrics ─────────────────────────────────────
export {
  shrinkSituational,
  defensiveEfficiencyByFormation,
  qbPressureRateByRushPackage,
  runGameEfficiencyByGap,
  thirdDownConversionByCoverage,
  redZoneScoringByPlayType,
  specialTeamsFieldPositionIndex,
  injuryImpactAdjustment,
  coachFourthDownTendency,
  gameScriptingPace,
  situationSpecificEvOptimization,
  evaluateBelichickTenMetrics,
  INJURY_DROPS,
  QUICK_PRESSURE_SACK_RATE,
  SLOW_PRESSURE_SACK_RATE,
  COACH_AGGRESSION_RANGE,
  FOURTH_DOWN_HELD_OUT_EDGE_PP,
  KNEELDOWN_YARDS,
} from "./nfl/belichick-ten-metrics.js";
export type {
  FormationSnap,
  FormationEfficiency,
  PressureSnap,
  PressurePackage,
  RunSnap,
  RunGapEfficiency,
  ThirdDownSnap,
  ThirdDownConversion,
  RedZoneSnap,
  RedZoneEfficiency,
  SpecialTeamsPlay,
  FieldPositionIndex,
  InjuryInput,
  InjuryImpact,
  CoachTendencyInput,
  CoachTendency,
  PaceInput,
  PaceAdjustment,
  SituationInput,
  EvDecision,
  BelichickMetricInputs,
  BelichickMetricBundle,
} from "./nfl/belichick-ten-metrics.js";

// ── All-In-One 2026 Human-Charted Analytics, Funnels, Equilibrium & LineOfEvidence ──
export * from "./nfl/all-in-one-research-signals.js";

// ── X Consolidated Sweep Signals (@BeatTheRecords, @RyanPaganetti, @ihartitz, @mockingboardapp, @RyNoonan, @thelocktalk) ──
export * from "./nfl/x-consolidated-sweep-signals.js";

// ── IG Consolidated Conformal Selective Abstention, Borghesi/Rosen Priors, Kats CUSUM & Laya Gate ──
export * from "./nfl/ig-consolidated-conformal-and-kats-signals.js";

// ── Workstream 1–3 Restored Archeology, 10 Textbook Algorithms & Wave 13 Sheaf/Navier–Stokes Bridges ──
export {
  computeAfmlFractionalDiffAndMetaLabel,
  solveBoydConvexKktAllocation,
  computeNocedalWrightTrustRegionStep,
  computeCoverThomasInformationMetrics,
  computeTsitsiklisTdLambdaValueIteration,
  applyPutermanBellmanContraction,
  applyGlassermanControlVariateReduction,
  computeVillaniWassersteinSinkhornShift,
  computeMezardMontanariCavityBetheFreeEnergy,
  computeBarberWeightedConformalQuantile,
  evaluateTenTextbookAlgorithmsBridge,
  type TenTextbookAlgorithmsInput,
  type TenTextbookAlgorithmsReceipt,
} from "./expected-metrics/textbook-algorithms-bridge.js";

export {
  computeCellularSheafIntegrityCRC,
  computeNavierStokesPhaseResultantAndBkm,
  computeTheorem9SpinGlassCavitySusceptibility,
  computeTheorem12MahlerDualConformalScore,
  computePade33Approximant,
  computePade44Approximant,
  computeShinClosedFormDevig,
  evaluateWave13SheafNavierStokesPhaseTransition,
  type Wave13EvaluationInput,
  type Wave13EvaluationReceipt,
} from "./nfl/wave13-sheaf-navier-stokes-phase-transition.js";

export {
  REGISTERED_NFL_AND_EXPECTED_METRIC_MODULES,
  evaluateZeroOrphanExpectedMetricsOverlay,
  type ZeroOrphanOverlayInput,
  type ZeroOrphanOverlayResult,
} from "./nfl/zero-orphan-expected-metrics-bridge.js";

export {
  evaluateLbVoidTeRbVsSlotAbsorption,
  type SinkhornRoleInput,
  type SinkhornRoleResult,
} from "./nfl/role-isomorphism-realloc.js";

export {
  KilledClaimError,
  SCHEME_FINGERPRINT,
  RED_ZONE_TD_RATE,
  FOUR_MINUTE_RUN_RATE,
  schemeFingerprintDefenceScore,
  redZoneTotalMultiplier,
  fourMinuteRunPrior,
  questionableBurstMultiplier,
} from "./nfl/killed-claims.js";

export { choleskyGls, choleskyLower } from "./calibration/cholesky-gls.js";
export {
  frechetHoeffding,
  claytonCdf,
  frankCdf,
  gumbelCdf,
  pairingDependence,
} from "./copula/archimedean-sgp.js";
export { shrinkPremiseWeight, amplifySuccessRate } from "./learning/grpo-rlvr-updater.js";
export { synthesizeRegressionTest } from "./learning/postgame-regression-synthesizer.js";
export { buildContextualBitmask288 } from "./mcp/bitmask-schema.js";
export { evaluateCausalPrmTrajectory } from "./reasoning/causal-prm.js";
export { verifyAndBrandCausalReceipt } from "./verification/neuro-symbolic-z3-verifier.js";
export { evaluateEmissionGate, isEmission } from "./edge-lab/emission-gate.js";
export * from "./engine/mega-sweep-2026-11-06-reasoning-engine.js";
export * from "./engine/universal-nfl-metric-and-situational-engine.js";
export {
  evaluateLivePlaybookAndSplitFieldMatchup,
  shrinkPlayerMetricByStability,
  priceOverdispersedNegativeBinomialProp,
  americanToImpliedProb,
  computeBoundedLogitTdAndAeroDrag,
  debiasExpertProjectionAndScoreStacks,
  evaluateLiveCorpusPlaybookAnd4BookBundle,
  EAGER_ERICKSON_STABILITY_R,
} from "./nfl/live-corpus-playbook-and-4book-intelligence.js";
export type {
  OffensePlaybookFamily,
  DefenseFrontFamily,
  OffensiveSurface,
  SplitFieldCoverageCheck,
  PassProtectionAdjustment,
  SplitFieldMatchupInput,
  SplitFieldMatchupResult,
  DynamicKickoff35Input,
  DynamicKickoff35Result,
  StabilityMetricKey,
  StabilityShrinkInput,
  StabilityShrinkResult,
  NegBinPropPricingInput,
  NegBinPropPricingResult,
  BoundedTdAndAeroInput,
  BoundedTdAndAeroResult,
  ExpertDebiasAndStackInput,
  ExpertDebiasAndStackResult,
  LiveCorpusPlaybookAnd4BookInput,
  LiveCorpusPlaybookAnd4BookResult,
} from "./nfl/live-corpus-playbook-and-4book-intelligence.js";
export { computeDynamicKickoff35HiddenYardageEp } from "./nfl/osf-special-teams-ep-wp-and-cv.js";
export {
  computeTrenchIsolationPbwrRbwr,
  computeTrueRoutesRunAndAssBreakout,
  computeRbCreationVsLineAndBellcowTrend,
  computeQbProgressionAndSuccessSplit,
  computeNonSneakSuccessRateGuard,
  classifyPassRushCoverageRegime,
  computeStrictForcedMissedTackleIndex,
  evaluateBellcowTrajectorySlope,
  evaluateSchemeConceptMatchupMatrix,
  validateCrossChartingConsistency,
  computeGarbageTimeAdjustedQbrProxy,
  evaluateWhitefieldTrenchIsolationBundle,
} from "./nfl/whitefield-and-trench-isolation-metrics.js";
export type {
  TrenchIsolationInput,
  TrenchIsolationResult,
  TrueRoutesAndAssInput,
  TrueRoutesAndAssResult,
  RbCreationAndBellcowInput,
  RbCreationAndBellcowResult,
  QbProgressionAndSuccessInput,
  QbProgressionAndSuccessResult,
  NonSneakSuccessGuardInput,
  NonSneakSuccessGuardResult,
  PassRushCoverageRegimeLabel,
  PassRushCoverageRegimeInput,
  PassRushCoverageRegimeResult,
  StrictFmtInput,
  StrictFmtResult,
  BellcowWeeklyPoint,
  BellcowTrajectorySlopeResult,
  SchemeConceptMatchupInput,
  SchemeConceptMatchupResult,
  CrossChartingQcInput,
  CrossChartingQcResult,
  GarbageTimeQbrProxyInput,
  GarbageTimeQbrProxyResult,
  WhitefieldTrenchIsolationInput,
  WhitefieldTrenchIsolationResult,
} from "./nfl/whitefield-and-trench-isolation-metrics.js";
export * from "./retrieval/pinecone-corpus-retriever.js";






// Research-derived projection parameters (quote-verified evidence).
export { SHIPPED_PROJECTION_PARAMETERS, SHIPPED_PARAMETERS_RESEARCH_DERIVED } from "./research/shipped-params.js";
export type { ProjectionParameters } from "./player-projection.js";

// Stage-2 corpus grounding over the prose corpus (lit.situation / corpus_statement / corpus_chunk).
export {
  groundFacet,
  groundGame,
  applyCorpusGroundingToFamilyDeltas,
  UNSUPPORTED_FAMILY_FLOOR,
} from "./literature/corpus-grounding.js";

// Stage-2 Sovereign Foundry + Shard B + Drive Master situational priors (bounded Positive-Part James-Stein).
export {
  evaluateFoundryCorpusSituationalPriors,
  computePositivePartJamesSteinShrinkage,
  evaluateRulebookAndPsychologyOverlay,
  evaluateSplitFieldCoverageOverlay,
  FOUNDRY_CORPUS_BASELINE_SNAPSHOT,
  CORPUS_SITUATIONAL_FAMILIES,
  CORPUS_SNAPSHOT_METADATA,
  CORPUS_REGULARIZED_SIX_FAMILY_CORRELATION_MATRIX,
  MAX_ABS_CORPUS_LOG_ODDS,
  MAX_CORPUS_FAMILY_PROB_MODULATION,
  NFL_2026_PLAYING_RULES_OPERATORS,
  SPORTS_PSYCHOLOGY_PRESSURE_OPERATORS,
  SPLIT_FIELD_QUARTERS_COVERAGE_OPERATORS,
  type CorpusSituationalFamily,
  type CorpusFamilyBaselineEvidence,
  type FoundryCorpusSituationalInput,
  type FoundryCorpusSituationalReceipt,
  type NflRuleOperatorSpec,
  type RulebookAndPsychologyOverlayInput,
  type RulebookAndPsychologyOverlayReceipt,
  type SplitFieldCoverageCheckCode,
  type SplitFieldCoverageCheckSpec,
  type SplitFieldCoverageOverlayInput,
  type SplitFieldCoverageOverlayReceipt,
} from "./nfl/foundry-corpus-situational-priors.js";
export type {
  GroundingFacet,
  GroundingEvidence,
  FacetGrounding,
  GameGrounding,
  FamilyGroundingAdjustment,
  SituationalFamily,
} from "./literature/corpus-grounding.js";

export {
  SHRINK_PSEUDOCOUNT,
  shrinkTowardBaseline,
  parseCsv,
  parseNum,
  parsePercent,
  parseQbEpaByDefTier,
  parseGridironMatchup,
  parseBarrettManZone,
  parseDynatyzeCard,
  parseJmThriveInjury,
  parseFantasyPtsTprr,
  parseBarrettDank2,
  classifySweepFile,
  loadMorningSweepSignals,
} from "./nfl/morning-sweep-2026-11-14-signals.js";

export type {
  ShrunkEstimate,
  CsvRow,
  DefTier,
  QbTierEpa,
  QbEpaRow,
  QbEpaByDefTierTable,
  GridironMatchupRow,
  ManZoneRow,
  InjuryRow as MorningSweepInjuryRow,
  TprrRow,
  Dank2Row,
  SweepFamily,
  MorningSweepBundle,
} from "./nfl/morning-sweep-2026-11-14-signals.js";

export {
  buildGseMlEndpoints,
  buildTdaFeatureEndpoint,
  fetchEtkfWinProbability,
  fetchGseMlEnsembleOutcomes,
  fetchTdaPersistenceFeatures,
  type EtkfDmaBusReadoutOptional,
  type EtkfObservationWire,
  type EtkfPredictionSuccess,
  type EtkfRequestWire,
  type FetchGseMlEnsembleParams,
  type GseMlCallFailure,
  type GseMlServiceEndpointsConfig,
  type TdaFeatureSuccess,
  type TdaPoint,
  type TdaRequestWire,
} from "./ensemble/gse-ml-endpoints.js";

export {
  evaluateFiveRegimeRVineSgp,
  frechetHoeffdingNBounds,
  highamNearestCorrelation,
  jointThreeLegExceedance,
} from "./nfl/sgp-copula.js";

export {
  burleyOwenScrambleU32,
  INV_2_POW_32,
  PHILOX_M0,
  PHILOX_M1,
  PHILOX_W0,
  PHILOX_W1,
  campaignKeyFromSeed,
  drawNormalPairBoxMuller,
  drawRawQuad,
  drawUniformQuad,
  encodeUtf8Bytes,
  fnv1a32Utf8,
  generatePhilox4x32WgslShader,
  owenScrambledSobolMatrix,
  owenScrambledSobolRawU32,
  philox4x32_10,
  reverseBits32,
  sampleCategoricalMarkovStep,
  umul32Hi,
  umul32Lo,
  uniform01FromU32,
  verifyFrechetHoeffdingBounds,
  verifyMarkovRowStochastic,
  verifyProperScoringAndConformal,
  verifySinkhornMarginals,
  MultiplicityAgrapaOnsGate,
  SequentialEProcessGate,
  boundedScoreTransform,
  HotSwapInferenceEngine,
  buildChampionBundle,
  computeBundleSha256,
  defaultChampionBundle,
  sha256HexUtf8,
  verifyChampionBundle,
  computeAdaptiveSliceQuantum,
  executeTsMicrotaskKernel,
  throttlePolicyFromLoad,
  type ChampionBundle,
  type EProcessObservation,
  type EdgeMicrotaskInput,
  type EdgeMicrotaskOutput,
  type FloatQuad,
  type HotSwapQueryResult,
  type InvariantVerdict,
  type PhiloxCounter,
  type PhiloxKey,
  type PhiloxWords,
} from "./fabric/index.js";

// OpenTimestamps (.ots) detached commitment proofs (trustless time serialization)
export {
  HEADER_MAGIC as OTS_HEADER_MAGIC,
  MAJOR_VERSION as OTS_MAJOR_VERSION,
  TAG_SHA256 as OTS_TAG_SHA256,
  TAG_APPEND as OTS_TAG_APPEND,
  TAG_PREPEND as OTS_TAG_PREPEND,
  TAG_ATTESTATION as OTS_TAG_ATTESTATION,
  TAG_CONTINUE as OTS_TAG_CONTINUE,
  PENDING_ATTESTATION_TAG as OTS_PENDING_ATTESTATION_TAG,
  BITCOIN_ATTESTATION_TAG as OTS_BITCOIN_ATTESTATION_TAG,
  DEFAULT_CALENDARS as OTS_DEFAULT_CALENDARS,
  ByteReader as OtsByteReader,
  bytesEqual as otsBytesEqual,
  hexToBytes as otsHexToBytes,
  bytesToHex as otsBytesToHex,
  emptyNode as otsEmptyNode,
  serializeTimestampNode,
  deserializeTimestampNode,
  buildDetachedOts,
  serializeDetached,
  deserializeDetached,
  submitToCalendars,
  isBitcoinAttested,
  otsStatus,
  type Attestation as OtsAttestation,
  type Op as OtsOp,
  type TimestampNode as OtsTimestampNode,
  type DetachedOts,
} from "./ots-anchor.js";

// Also expose standard short names for ots-proof helpers and tests
export {
  HEADER_MAGIC,
  MAJOR_VERSION,
  TAG_SHA256,
  TAG_APPEND,
  TAG_PREPEND,
  TAG_ATTESTATION,
  TAG_CONTINUE,
  PENDING_ATTESTATION_TAG,
  BITCOIN_ATTESTATION_TAG,
  DEFAULT_CALENDARS,
  ByteReader,
  bytesEqual,
  hexToBytes,
  bytesToHex,
  emptyNode,
} from "./ots-anchor.js";

// 32-team roof-posture stadium registry composing STADIUM_COORDINATES + Weather Edge
export {
  NFL_STADIUM_VENUE_REGISTRY,
  normalizeNflTeamAbbr,
  resolveAsOfStadiumSite,
  type RoofPosture,
  type NflStadiumVenueSpec,
} from "./edge-lab/stadium-registry.js";

export {
  getAsOfGameWeather,
  buildForecastUrl,
  buildHistoricalForecastUrl,
  __internals as weatherEdgeInternals,
  type StadiumSite,
  type GameWeatherQuery,
  type WeatherSource as NflWeatherEdgeSource,
  type CandidateSignals as WeatherCandidateSignals,
  type WeatherFeatures,
  type WeatherDeps,
} from "./nfl/weather-edge.js";

// Wave AH Empirical Bridge (BK-417..BK-419, BK-427) -- pure line-free TS primitives
export {
  computeDynamicKickoffNetEp,
  stripTurnoverAndOpponentFgLuck,
  computeStateMatchedCopulaCptsQuantile,
  verifyReceiptChainAndOtsDigest,
  type KickoffEra,
  type DynamicKickoffEpInput,
  type DynamicKickoffEpResult,
  type LuckRegressionInput,
  type LuckRegressionResult,
  type StateMatchedCopulaInput,
  type StateMatchedCopulaResult,
  type ReceiptChainEntry,
  type ReceiptAndOtsVerificationResult,
} from "./wave-ah-empirical-bridge.js";
