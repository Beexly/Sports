export {
  OddsApiClient,
  OddsApiError,
  type OddsApiHistoricalSnapshot,
  type OddsApiParticipant,
} from "./odds-api-client.js";
export {
  KalshiClient,
  KalshiError,
  toKalshiEventTicker,
  impliedYesProbability,
  impliedYesQuote,
  devigTwoSided,
  toIndependentFairValue,
  eventTickerMatchesGame,
  type KalshiImpliedQuote,
  type KalshiLeague,
  type KalshiGameRef,
  type KalshiSideFairValue,
  type KalshiFairValue,
  type KalshiLeagueCode,
  sportKeyToKalshiLeagueCode,
  gameSeriesForLeague,
} from "./kalshi-client.js";
export {
  KALSHI_LISTING_METHOD_TAG,
  DEFAULT_LISTING_MAX_SPREAD,
  kalshiPriceToUnit,
  yesAskFromNoBid,
  gateKalshiListing,
  gateKalshiLastOrCandle,
} from "./kalshi-listing-quote.js";
export type { ListingRefuse, ListingSource, ListingQuote } from "./kalshi-listing-quote.js";
export {
  KALSHI_SERIES,
  KALSHI_GAME_SERIES,
  leagueToSportCode,
  constructedEventSeriesStem,
  toKalshiDateFragment,
  toKalshiTimeFragment,
  MAX_MARKET_START_SKEW_MS,
  KALSHI_TICKER_TZ,
  parseKalshiEventTail,
  type KalshiSportCode,
} from "./kalshi-series.js";
export {
  ClubEloClient,
  ClubEloError,
  isClubEloSport,
  normalizeClubName,
  clubEloLookupName,
  fixtureRowToTwoWay,
  ratingsToTwoWay,
  getSharedClubEloClient,
  resetClubEloClientForTests,
} from "./clubelo-client.js";
export {
  PolymarketIndependentClient,
  PolymarketIndependentError,
  isPolymarketIndependentEnabled,
  gammaMarketToIndependent,
  teamMatchTokens,
  POLYMARKET_GAMMA_BASE,
} from "./polymarket-independent-client.js";
export {
  sportKeyToPowerIndexLeague,
  fetchEspnPowerIndexPage,
  fetchEspnTeamMetaMap,
  loadEspnPowerIndexMap,
  lookupTeamFpi,
  getCachedEspnPowerIndexMap,
  defaultPowerIndexSeason,
  EspnPowerIndexError,
  type EspnPowerIndexLeague,
} from "./espn-powerindex-client.js";
export { DataNormalizer } from "./normalizer.js";
export {
  enrichGameContext,
  trackOpeningLines,
  computeRestDays,
  computeScheduleDensity,
  getAtsForm,
  getHeadToHeadForm,
  settleGameLogs,
  gradeAtsCover,
} from "./context-enrichment.js";
export type { AtsCover } from "./context-enrichment.js";
export {
  getTeamScoringRecords,
  getLeagueAverageScored,
  type TeamScoringRecord,
} from "./team-rates-source.js";
export {
  NFLVERSE_CATALOG,
  NFLVERSE_BASE,
  nflverseUrl,
  parseCsv,
  decodeDatasetText,
  fetchNflverseText,
  fetchNflverse,
  fetchNflversePlayerStatsWeek,
  mergePlayerStatsWeekCurrency,
  type CsvTable,
  type NflverseDataset,
  type NflverseDatasetKey,
  type NflverseGrain,
} from "./nflverse-source.js";
export {
  parseNgsReceiving,
  parseNgsRushing,
  parseNgsPassing,
  filterNgs,
  ngsReceivingToSeparationTruth,
  ngsPassingToCpoeTruth,
  NGS_FULL_SEASON_WEEK,
  type NgsReceivingRow,
  type NgsRushingRow,
  type NgsPassingRow,
  type SeparationTruth,
  type CpoeTruth,
} from "./nflverse-ngs.js";
export {
  parsePfrDef,
  pfrDefToCovariateRows,
  type PfrDefRow,
  type PfrDefCovariateRow,
} from "./nflverse-pfr-def.js";
export {
  NFLVERSE_TREND_PLANS,
  getNflverseTrendPlan,
  datasetsForTrendPlans,
  type NflverseJoinStep,
  type NflverseTrendPlan,
  type TrendPlanKey,
} from "./nflverse-trend-plan.js";
export {
  buildIdCrosswalk,
  resolveGsisId,
  resolveGsisFromRow,
  type IdVendor,
  type CrosswalkRow,
  type IdCrosswalk,
} from "./nflverse-id-crosswalk.js";
export {
  currentNflSeasonLabel,
  latestCompletedNflSeasonFloor,
  ingestionTargetNflSeason,
  resolveFootballStatsSeason,
  resolveFootballStatsSeasonAsync,
  type StatsSeasonResolution,
  type RegRowsProbe,
} from "./nflverse-season.js";
export {
  probeNflverseSourceCurrency,
  type NflverseCurrencyAssetResult,
  type NflverseCurrencyProbeResult,
  type NflverseCurrencyProbeOptions,
} from "./nflverse-currency-probe.js";
export {
  mergeNormalizedOdds,
  bookmakerCoverage,
  gamesBelowThreshold,
  resolveOddsWithFailover,
  type OddsProvider,
  type OddsProviderResult,
  type FailoverInput,
  type FailoverOutcome,
  type FailoverReason,
} from "./odds-failover.js";
export {
  THIN_FILL_MIN_BOOKMAKERS,
  THIN_FILL_COMMENCE_MATCH_MS,
  eventBookmakerCount,
  eventsBelowBookmakerThreshold,
  eventTeamsMatch,
  matchSecondaryEventToPrimary,
  mergeBookmakersIntoPrimary,
  type ThinFillMergeResult,
} from "./odds-event-merge.js";
export {
  OfflineStatsProvider,
  RegistryStatsProvider,
  createStatsProviders,
  mergeStatsFeatures,
  isCertifiableStatsProvider,
  type DataPlaneRole,
  type StatsProviderId,
  type StatsProviderCapabilities,
  type StatsProviderHealth,
  type StatsFeature,
  type StatsFetchQuery,
  type StatsProviderResult,
  type StatsProvider,
  type CreateStatsProvidersOptions,
} from "./stats-provider.js";
export {
  OfflineOddsProvider,
  TheOddsApiOddsProvider,
  createOddsQuoteProvider,
  isCertifiableOddsProvider,
  type OddsProviderId,
  type OddsProviderCapabilities,
  type OddsProviderHealth,
  type OddsQuoteProvider,
  type TheOddsApiOddsProviderOptions,
  type CreateOddsQuoteProviderOptions,
} from "./odds-provider-adapter.js";
export {
  fetchWithFailover,
  withMirrors,
  nflverseMirror,
  type FetchLike,
  type FailoverResult,
} from "./fetch-failover.js";
export {
  fetchNflverseTableCached,
  resetNflverseTableCacheForTests,
  nflverseTableCacheStats,
  NflverseArtifactTooLargeError,
  NFLVERSE_MAX_RAW_BYTES,
  NFLVERSE_MAX_TEXT_BYTES,
  NFLVERSE_PROJECTIONS,
  NFLVERSE_TABLE_TTLS,
  type NflverseTableRequest,
  type NflverseTableResult,
} from "./nflverse-cache.js";
export {
  SOURCE_REGISTRY,
  getSource,
  isIngestible,
  assertIngestible,
  attributionFor,
  allSources,
  clearedSources,
  forbiddenSources,
  type LegalVerdict,
  type SourceLicense,
  type LegalSource,
} from "./source-registry.js";
export {
  PredExonClient,
  PredExonError,
  isPredExonIngestEnabled,
  PREDEXON_BASE,
  PREDEXON_KEY_HEADER,
  PREDEXON_SOURCE_ID,
  type PredExonKalshiMarket,
  type PredExonKalshiMarketsPage,
} from "./predexon-client.js";
export { SharpApiClient, SharpApiError, isSharpApiIngestEnabled, SHARP_API_BASE, SHARP_API_SOURCE_ID } from "./sharp-api-client.js";
export {
  ProphetXMarketDataClient,
  ProphetXError,
  isProphetXMarketDataEnabled,
  PROPHETX_MARKET_DATA_BASE,
  PROPHETX_SOURCE_ID,
} from "./prophetx-client.js";
export {
  NovigRestClient,
  NovigPublicCsvClient,
  NovigError,
  isNovigRestEnabled,
  isNovigPublicCsvEnabled,
  NOVIG_REST_BASE,
  NOVIG_CSV_BASE,
  NOVIG_REST_SOURCE_ID,
  NOVIG_CSV_SOURCE_ID,
  type NovigPublicCsvIndex,
} from "./novig-client.js";
export {
  DFS_ODDS_BOOKS,
  fetchDfsOddsIfEnabled,
  isDfsOddsEnabled,
} from "./dfs-odds.js";
export * from "./config.js";
export {
  freshnessMode,
  dynamicFreshnessThresholdMs,
  resolveFreshnessThresholdMs,
  type FreshnessMode,
} from "./freshness-schedule.js";

export {
  normalizeComparableText,
  findMatchingTeamInText,
  parseSportsScore,
} from "./team-text-match.js";

export {
  resolveRundownApiKey,
  rundownApiKeyPresence,
  fetchRundownEventsForSport,
  rundownEventToOddsApiEvent,
  RUNDOWN_SPORT_IDS,
  RUNDOWN_AFFILIATE_BOOK_KEYS,
  RUNDOWN_API_KEY_ENV_NAMES,
} from "./rundown-client.js";
export type { RundownFetchResult, RundownApiKeyEnvName } from "./rundown-client.js";

export {
  resolveOddsApiKey,
  oddsApiKeyPresence,
  ODDS_API_KEY_ENV_NAMES,
} from "./odds-api-key.js";
export type { OddsApiKeyEnvName } from "./odds-api-key.js";

export {
  fetchEspnOddsForSport,
  ESPN_ODDS_SPORT_MAP,
  type GalaxySecondBook,
  type GalaxySecondBookGameRef,
} from "./espn-odds-client.js";
export type { EspnOddsFetchResult } from "./espn-odds-client.js";

export {
  NFL_PRESEASON_ODDS_KEY,
  NFL_CANONICAL_SPORT_KEY,
  NFL_PRESEASON_COMMENCE_MATCH_MS,
  isNflPreseasonFetchWindow,
  nflTeamsMatch,
  matchPreseasonRowToExistingGame,
  remapPreseasonRows,
  mergeFeedRowsById,
} from "./nfl-preseason-map.js";
export type {
  OddsIngestKey,
  ExistingGameMatch,
  PreseasonFeedRow,
} from "./nfl-preseason-map.js";

export {
  parseEspnScoreboardForSeed,
  fetchEspnSeedGamesForSport,
  fetchAllEspnSeedGames,
  SHORT_TO_ODDS_SPORT,
  sportMetaForKey,
  ESPN_SCOREBOARD_LIMIT,
} from "./espn-schedule-seed.js";
export type { ShortSportKey, EspnSeedGame } from "./espn-schedule-seed.js";

export {
  fetchMlbStandings,
  buildMlbWinPctLookup,
  lookupMlbWinPct,
  fetchMlbCompletedGamesForDate,
  fetchMlbRecentCompletedGames,
  MlbStatsApiError,
} from "./mlb-statsapi-client.js";
export type { MlbStandingRow, MlbCompletedGame } from "./mlb-statsapi-client.js";

export {
  MONTHLY_CREDITS,
  DAILY_BUDGET,
  HOURLY_BUDGET,
  EVENT_HORIZON_HOURS,
  PAID_CALL_MIN_INTERVAL_MS,
  PAID_CALL_PURPOSES,
  PROJECTION_BASIS,
  hoursToMonthEnd,
  reservePaceOk,
  zeroObservationIsStale,
  evaluatePaidOddsCall,
  decidePaidOddsCall,
  projectCreditExhaustion,
  emptyOddsCreditTruth,
  buildOddsCreditTruth,
  type PaidCallPurpose,
  type PaidCallDecisionInput,
  type PaidCallDecision,
  type HourlySlot,
  type PaidCallEvaluation,
  type OddsCreditObservation,
  type OddsCreditTruth,
} from "./odds-credit-governor.js";

export {
  ODDS_CREDITS_SCOPE,
  ODDS_PAID_CALL_SCOPE,
  CREDIT_OBSERVATION_WINDOW_LIMIT,
  recordCreditObservation,
  loadLatestCreditObservation,
  loadCreditObservationsSince,
  recordPaidCall,
  loadLatestPaidCallAt,
  loadLatestPaidCallAnyPurposeAt,
  paidCallMutexKey,
  resetPaidCallReservationWarning,
  reservePaidCallSlot,
  loadOddsCreditTruthOutcome,
  loadOddsCreditTruth,
  type PaidCallMarker,
  type OddsCreditLedgerRows,
  type OddsCreditLedgerTx,
  type OddsCreditLedgerDb,
  type ReservePaidCallSlotInput,
  type PaidCallSlotReservation,
  type OddsCreditTruthOutcome,
} from "./odds-credit-ledger.js";

export {
  ODDS_KEY_TO_ESPN_SHORT,
  STARTED_GRACE_HOURS,
  ESPN_GOVERNOR_GROUPS,
  espnGovernorGroups,
  espnScoreboardDateRange,
  hasEventWithinHorizon,
  sportHasEventWithin48h,
  buildPaidOddsGovernor,
  type PaidOddsGovernor,
  type PaidOddsGovernorDeps,
} from "./paid-odds-governor.js";

export {
  OddsPaymentCircuitBreaker,
  getOddsPaymentCircuitBreaker,
  setOddsPaymentCircuitBreakerForTests,
  type OddsCircuitState,
  type OddsCircuitBreakerConfig,
  type CircuitRefusalCause,
  type CircuitAcquireResult,
  type CircuitSnapshot,
} from "./odds-api-circuit-breaker.js";

export {
  ActionNetworkSecondBook,
  createActionNetworkSecondBook,
  ACTION_NETWORK_BOOK_TITLES,
  ACTION_NETWORK_PREFERRED_BOOKS,
  ACTION_NETWORK_SYNTHETIC_BOOKS,
  isSyntheticActionNetworkBook,
  type ActionNetworkBookOptions,
} from "./action-network-book.js";

export {
  KALSHI_BOOK_KEY,
  KALSHI_BOOK_TITLE,
  KALSHI_LINE_SERIES,
  probToAmerican,
  kalshiH2hBookmaker,
  predexonTwoWay,
  parseKalshiSpreadLine,
  parseKalshiTotalLine,
  PredExonKalshiCatalog,
  createGalaxySecondBook,
  type PredExonTwoWay,
  type KalshiSpreadLine,
  type PredExonCatalogSeries,
  type PredExonKalshiCatalogOptions,
} from "./galaxy-kalshi-book.js";

export {
  CONFIDENCE_RECALIBRATION,
  WEIGHT_BY_PICK_TYPE,
  WEIGHT_BY_SPORT,
  WEIGHT_BY_GRADE,
  WEIGHT_BY_MODEL_VERSION,
  PUBLISH_ACTIONS,
  SIGNAL_COVERAGE_LIVE,
  calibratedWinProb,
  combinedSignalWeight,
  shouldSuppress,
  type ConfidenceRecalibration,
  type SignalWeight,
  type PublishAction,
} from "./calibration-weights.js";

export {
  fetchEspnInjuries,
  getTeamInjuries,
  computeTeamContinuity,
  buildPlayerAvailabilityEvidence,
  calculateContinuityDelta,
  isOlPosition,
  isDlPosition,
  isDbPosition,
  isSkillPosition,
  isOutStatus,
  isQuestionableStatus,
  clearInjuryCacheForTests,
  type NormalizedInjuryRecord,
  type TeamContinuityMetrics,
} from "./espn-injuries-client.js";

export {
  fetchNwsWeather,
  resolveVenueCoordinates,
  neutralWeatherFallback,
  clearWeatherCacheForTests,
  VENUE_COORDINATES,
  CITY_COORDINATES,
  type WeatherContextReading,
} from "./nws-weather-client.js";

export {
  assertAllowedCrawlUrl,
  crawlUrlWithCloudflareOrFallback,
  type BrowserCrawlOptions,
  type BrowserCrawlResult,
} from "./cloudflare-browser-crawler.js";

export {
  NIM_BASE_URL,
  NIM_SERVERLESS_RPM_LIMIT,
  NIM_VERIFIED_MODELS,
  NIM_MODEL_ALIASES,
  SlidingWindowRpmLimiter,
  resolveNimModelSlug,
  callNimChat,
  callNimEmbed,
  type NimChatOptions,
  type NimChatResult,
  type NimEmbedOptions,
} from "./nvidia-nim-suite.js";

export {
  isMongoAtlasConfigured,
  archiveIntelDocument,
  countSpooledDocuments,
  type IntelArchiveDocument,
  type ArchiveWriteResult,
} from "./mongodb-intel-archive.js";

export {
  analyzeBeatTextWithCloudNl,
  startVideoIntelligenceAnnotation,
  recognizeAudioWithCloudSpeech,
  type GcpNlAnalysisResult,
} from "./gcp-ml-clients.js";
export {
  FISH_AUDIO_FREE_PROMO_CUTOFF_MS,
  FISH_AUDIO_DEFAULT_FREE_MODEL,
  AudioGuardrailError,
  assertGuardrailCleanAudioScript,
  synthesizeGuardrailCleanAudio,
  transcribeCoachPresserAudio,
  type AudioTtsProvider,
  type AudioSttProvider,
  type AudioGuardrailResult,
  type SynthesizeAudioOptions,
  type SynthesizeAudioResult,
  type TranscribePresserOptions,
  type TranscribePresserResult,
} from "./audio-intelligence-router.js";
export {
  DataIngestionAdapter,
  PathTraversalError,
  ExternalFeedIngestionError,
  type ExternalFeedFormat,
  type ExternalFeedReceipt,
  type DataIngestionAdapterOptions,
} from "./external-feed-adapter.js";
export {
  CrmAttemptLedger,
  computeCrmIdempotencyKey,
  evaluateDeliverabilityDnsReadiness,
  type CrmProvider,
  type CrmAttemptOutcome,
  type CrmContactCandidate,
  type CrmAttemptRecord,
  type CrmTelemetrySnapshot,
  type CrmDispatcherRequest,
  type CrmDispatcher,
  type CrmAttemptLedgerOptions,
  type DkimSelectorInput,
  type DeliverabilityDnsInput,
  type DeliverabilityDnsReport,
} from "./crm-attempt-ledger.js";
