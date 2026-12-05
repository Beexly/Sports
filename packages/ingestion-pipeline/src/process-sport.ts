/**
 * processSport — Single source of truth for per-sport pick generation.
 *
 * This function is the canonical implementation of the pick ingestion pipeline.
 * Both the scheduled data-refresh worker and the admin trigger-refresh API route
 * call this function, ensuring identical behavior across all ingestion paths:
 *
 *   1. Fetch live odds from The Odds API
 *   2. Normalize and upsert game/odds records
 *   3. Enrich game context (opening lines, rest days, schedule density)
 *      — isBootstrap propagated correctly for GameSignal provenance
 *   4. Build GameContextInput with all signals (including schedule density)
 *   5. Fetch ATS/H2H form (gated by canUseDerivedHistory)
 *   6. Score picks via the prediction engine
 *   7. Upsert picks with correct isBootstrap + isFeatured flags
 *   8. Capture immutable PickSignalSnapshot for each pick
 *
 * Rules:
 *   - isBootstrap is derived from gates inside this function — never defaults
 *   - PickSignalSnapshot uses update:{} — immutable, never overwritten
 *   - Snapshot failures are non-fatal (warn and continue)
 *   - All errors are caught; status:"failed" is returned, not thrown
 */

import { db } from "@sports/db";
import {
  supersedeUnpublishedPendingPick,
} from "./supersede-unpublished-pick.js";
import {
  evaluateFuturePickPublication,
  evaluatePublication,
  futurePickPublishable,
  publicationAllowed,
} from "./publication-gate.js";
import {
  OddsApiClient,
  DataNormalizer,
  MARKETS,
  enrichGameContext,
  getAtsForm,
  getHeadToHeadForm,
  resolveRundownApiKey,
  fetchRundownEventsForSport,
  fetchEspnOddsForSport,
  createGalaxySecondBook,
  getOddsPaymentCircuitBreaker,
  NFL_PRESEASON_ODDS_KEY,
  NFL_CANONICAL_SPORT_KEY,
  isNflPreseasonFetchWindow,
  remapPreseasonRows,
  mergeFeedRowsById,
  eventsBelowBookmakerThreshold,
  mergeBookmakersIntoPrimary,
  THIN_FILL_MIN_BOOKMAKERS,
  fetchEspnInjuries,
} from "@sports/data-ingestion";
import type { SupportedSportKey, Market } from "@sports/data-ingestion";
import { createHash } from "node:crypto";
import {
  scoreGames,
  buildPickSignalSnapshot,
  buildPickProofReceipt,
  MARKET_FAIR_METHOD_TAG,
  isPlausibleEntryOdds,
  modelProbForReceipt,
  selectionIsHomeSide,
  publicCommitPick,
} from "@sports/prediction-engine";
import {
  buildIndependentFairValues,
  type EloRatingsCache,
} from "./build-independent-fair-values.js";
import {
  buildDynamicGameContext,
  type DynamicContextResult,
  type VenueInfo,
} from "./dynamic-context-builder.js";
import type { ReadinessGates } from "@sports/prediction-engine";

/** Production SHA-256 HashFn for the proof spine — a weak hash would void the guarantee. */
function sha256Hex(input: string): string {
  return createHash("sha256").update(input, "utf8").digest("hex");
}
import type {
  OddsInput,
  GameContextInput,
  EvidenceRecord,
  SignalCategory,
  OddsApiEvent,
} from "@sports/types";
import { CANONICAL_MODEL_VERSION } from "@sports/types";
import { isFeaturedPromotionEligible } from "@sports/types";
import { recordSourceSnapshot } from "./source-snapshot.js";
import {
  resolveCanonicalGame,
  preferLongerTeamName,
  gameIdentityMergeDisabled,
  type GameIdentityDb,
} from "./game-identity.js";
import { notifyOwner } from "./owner-alert.js";
import { isQuietBoard, quietBoardHorizonHours } from "./quiet-board.js";
import { captureLineSnapshotsIfEnabled, toLineSnapshotRows } from "./line-archive.js";
import { ingestEventOddsIfEnabled, type EventOddsClient } from "./event-odds-ingest.js";
import { eventOddsId, toPropLineSnapshotRows, type PropEventLike } from "./prop-line-rows.js";
import { capturePinnacleLineSnapshotsIfEnabled } from "./pinnacle-line-archive.js";
import { bookLineDispersion } from "./book-dispersion.js";
import { hasKickedOff, inPlaySkipLine } from "./in-play-guard.js";
import { loadCalibrationHistoryForSport } from "./load-calibration-history.js";
import {
  RUNDOWN_RATE_LIMIT_COOLDOWN_MS,
  isRundownCoolingDown,
  isRundownThinFillSport,
  openRundownCooldown,
  rundownCooldownRemainingMs,
  thinFillCandidates,
} from "./rundown-thin-fill.js";
import {
  FixtureConfirmer,
  fixtureRefusalCopy,
  formatFixtureLine,
  type FixtureConfirmation,
  type FixtureProbe,
} from "./fixture-confirmation.js";
import { persistGateDecisions, type GateDecisionInput } from "./gate-decision-sink.js";
import {
  americanToDecimalOrNull,
  appendPickToChain,
  isLedgerChainEnabled,
} from "./ledger-chain-store.js";
import {
  evaluateChangeHashGate,
  PrismaChangeHashStore,
  type ChangeHashStore,
} from "./change-hash-gate.js";

/**
 * Spend guard (GSE-SEC-039).
 *
 * Mirrors `requiresPaidEscalation()` / `paidCallJustified()` from
 * `apps/web/lib/data-sources/source-router.ts` + `free-first-ingest.ts`:
 * returns true ONLY when the ONLY cleared source for (need, sport) is paid
 * (i.e. no cleared FREE source covers the need).
 *
 * Today:
 *  - "scores" → ESPN public + nflverse are cleared+free for all 7 sports → false
 *  - "odds"   → only the-odds-api is cleared, and it is licensed_flat (not free) → true
 *
 * When this returns false the caller MUST fall back to the free path and refuse
 * the paid fetch. Do NOT call this for needs we serve free-only (weather etc.);
 * the two literal call sites below are the only valid uses.
 */
function paidCallJustified(
  need: "odds" | "scores",
  _sportKey: SupportedSportKey,
  _env: Record<string, string | undefined> = process.env,
): boolean {
  // scores: free cleared sources exist (espn-public-api, nflverse, etc.) → not justified.
  if (need === "scores") return false;
  // odds: only the-odds-api is cleared as licensed fallback when free keyless feeds come up empty → justified.
  return true;
}

export interface SportConfig {
  key: SupportedSportKey;
  name: string;
  displayName: string;
}

export interface ProcessSportResult {
  sport: string;
  status: "success" | "failed";
  games: number;
  picks: number;
  error?: string;
  /** Set when the cycle did no work for a benign, classified reason (e.g. "quiet_board"). */
  note?: string;
  /** Odds rows written this cycle (drives oddsInserting kill-switch clock). */
  oddsInserted?: number;
  /** Upstream quote provider tag for this cycle. */
  provider?: string;
  /** Raw events accepted before freshness filter. */
  eventsCount?: number;
  /**
   * Games refused this cycle because their kickoff had already arrived (C-299).
   * A pick is a pre-game claim; these produced no new pick and no rewrite of an
   * existing PENDING one.
   */
  skippedInPlay?: number;
  /**
   * The Odds API quota headers (x-requests-remaining / x-requests-used) from
   * this run's paid responses, exactly as the client parsed them: the latest
   * response that carried the header wins; `null` when no paid response in
   * the run carried it (a proxy or edge answered), never coerced to 0
   * (C-109). Present on the success AND the failed envelope whenever a paid
   * request was made in the run. Lets a multi-sport caller stop early instead
   * of burning the rest of a near-exhausted monthly credit budget.
   */
  oddsApiRemainingRequests?: number | null;
  oddsApiUsedRequests?: number | null;
  /**
   * Paid Odds API requests made in this run: the primary odds call, the NFL
   * preseason call in its window, the EU Pinnacle archive leg when enabled and
   * each licensed event-odds request. Counted when the request is sent, so a
   * request the vendor answered with an error is still counted.
   */
  paidRequestCount?: number;
  /** Line-archive snapshot rows persisted this cycle (0 when LINE_ARCHIVE_ENABLED is off). */
  lineSnapshotsPersisted?: number;
  /** Games whose line-archive capture reported an error this cycle. */
  lineArchiveErrors?: number;
  /** Games whose odds/snapshot DB writes were skipped because canonical odds slice was unchanged. */
  skippedUnchangedGames?: number;
}

export interface ProcessSportOptions {
  readonly changeHashStore?: ChangeHashStore;
}

const SHADOW_CONTEXT_CATEGORIES: SignalCategory[] = [
  "PLAYER_AVAILABILITY",
  "OFFICIALS",
  "VENUE_ENVIRONMENT",
  "PACE",
  "TEAM_RATES",
  "STANDINGS",
  "DIVISION_CONTEXT",
  "MILESTONES",
];

function buildMissingContextEvidence(fetchedAt: Date): EvidenceRecord[] {
  return SHADOW_CONTEXT_CATEGORIES.map((category) => ({
    sourceCategory: category,
    sourceName: "not-configured",
    signalKey: category.toLowerCase(),
    fetchedAt,
    trustLevel: 0,
    isBootstrap: true,
    activationStatus: "BLOCKED_MISSING_SOURCE",
    freshnessStatus: "MISSING",
    sampleSize: null,
    whyUsedOrBlocked:
      `${category.replace(/_/g, " ").toLowerCase()} is tracked in shadow mode only; ` +
      "no licensed context provider is configured, so it cannot affect confidence.",
  }));
}

/**
 * Runs the full pick generation pipeline for one sport.
 *
 * @param sport      - Sport configuration (key, name, displayName)
 * @param apiKey     - The Odds API key
 * @param gates      - Readiness gates (read once per cycle by the caller)
 * @param logPrefix  - Log prefix for distinguishing caller context, e.g. "[data-refresh]"
 */
/**
 * The side of the market a selection string represents — the pick's identity.
 * Formats are exactly what scoring emits (scoring.ts): SPREAD `"<team> -3.5"`,
 * TOTAL `"OVER 8.5"` / `"UNDER 9.0"`, MONEYLINE `"<team> ML (-150)"`. A line
 * move keeps the side ("Celtics -3.5" → "Celtics -4.0" → both "Celtics"); a
 * flip changes it ("OVER 8.5" → "UNDER 9.0"). Exported for tests.
 */
export function pickSelectionSide(pickType: string, selection: string): string {
  const trimmed = selection.trim();
  if (pickType === "TOTAL") {
    return (trimmed.split(" ")[0] ?? trimmed).toUpperCase(); // OVER | UNDER
  }
  if (pickType === "MONEYLINE") {
    const mlIdx = trimmed.indexOf(" ML");
    return mlIdx > 0 ? trimmed.slice(0, mlIdx) : trimmed; // the team name
  }
  // SPREAD: strip the trailing points token (e.g. "-3.5", "+7").
  const lastSpace = trimmed.lastIndexOf(" ");
  return lastSpace > 0 ? trimmed.slice(0, lastSpace) : trimmed;
}

/**
 * Book-line dispersion at lock for one game, per pick kind, captured once while
 * every book's line is in hand. MONEYLINE is split by SIDE because home and away
 * American prices are not complementary (vig): an away-ML pick must persist the
 * AWAY side's disagreement, not the home side's, or the CLV decomposition's
 * liquidity regressor is permanently corrupted for away-ML picks. `homeTeam` and
 * `awayTeam` let the capture resolve a pick's ML side via the canonical,
 * boundary-aware `selectionIsHomeSide` (not the spaced-prefix heuristic).
 */
interface GameDispersion {
  readonly SPREAD: number | null;
  readonly TOTAL: number | null;
  readonly moneylineHome: number | null;
  readonly moneylineAway: number | null;
  readonly homeTeam: string;
  readonly awayTeam: string;
}

/**
 * The book-line disagreement to persist as a pick's write-once
 * `bookDisagreementAtLock`. SPREAD/TOTAL dispersion is side-agnostic. MONEYLINE
 * resolves to the side the pick is actually on using the canonical
 * `selectionIsHomeSide` (boundary-aware, most-specific-match — the same side
 * resolution settlement uses; see packages/prediction-engine/src/settlement.ts)
 * — home → the home dispersion, otherwise the away dispersion. Returns null
 * when the game's dispersion was not captured or fewer than two books quoted
 * the relevant side (the per-side `<2 books → null` semantics are preserved).
 */
export function bookDisagreementForPick(
  pick: { readonly pickType: string; readonly selection: string },
  disp: GameDispersion | undefined,
): number | null {
  if (!disp) return null;
  if (pick.pickType === "SPREAD") return disp.SPREAD;
  if (pick.pickType === "TOTAL") return disp.TOTAL;
  if (pick.pickType === "MONEYLINE") {
    const pickedHome = selectionIsHomeSide(pick.selection, disp.homeTeam, disp.awayTeam);
    return pickedHome ? disp.moneylineHome : disp.moneylineAway;
  }
  return null;
}

/**
 * One line per 429, with the resume time and never a key. Opening the cooldown
 * and logging it are the same event, so they are the same call.
 */
function noteRundownRateLimit(sportKey: string, logPrefix: string): void {
  const resumeAt = openRundownCooldown(sportKey);
  console.warn(
    `${logPrefix} ${sportKey}: rundown rate_limited (HTTP 429) — skipping this sport for ` +
      `${Math.round(RUNDOWN_RATE_LIMIT_COOLDOWN_MS / 60000)}m, resumes ${resumeAt.toISOString()}`,
  );
}

/**
 * May this cycle spend ONE TheRundown call to thin-fill this sport?
 *
 * All five conditions, in the order they cost least to check (C-278a):
 *   - a key exists;
 *   - no 429 cooldown is open for this sport;
 *   - the sport is NFL or NCAAF — the boards where a missing second book is
 *     the reason MONEYLINE and TOTAL do not publish at all;
 *   - at least one game sits UNDER MIN_BOOKMAKERS (a fully covered slate is
 *     never dual-pulled — that is the whole point of the threshold filter);
 *   - at least one of those thin games is inside the board window, so a day
 *     with no live fixture for this sport spends nothing.
 *
 * A true answer authorises exactly one call for the whole sport, never one per
 * game: `fetchRundownEventsForSport` returns the sport's whole slate.
 */
function shouldThinFillFromRundown(
  sportKey: string,
  events: readonly OddsApiEvent[],
  rundownKey: string,
  cooldownMs: number,
  logPrefix: string,
): boolean {
  if (!rundownKey) return false;
  if (cooldownMs > 0) {
    console.warn(
      `${logPrefix} ${sportKey}: rundown thin-fill skipped — cooling down, resumes in ` +
        `${Math.ceil(cooldownMs / 60000)}m`,
    );
    return false;
  }
  if (!isRundownThinFillSport(sportKey)) return false;
  const thin = eventsBelowBookmakerThreshold(events, THIN_FILL_MIN_BOOKMAKERS);
  if (thin.length === 0) return false;
  return thinFillCandidates(thin, Date.now()).length > 0;
}

export async function processSport(
  sport: SportConfig,
  apiKey: string,
  gates: ReadinessGates,
  logPrefix: string = "[ingestion]",
  options: ProcessSportOptions = {},
): Promise<ProcessSportResult> {
  const changeHashStore = options.changeHashStore ?? new PrismaChangeHashStore();
  // Derive once per call — immutable within this invocation.
  // This is the single gating point for bootstrap provenance.
  const isBootstrap = !gates.canPersistCanonicalHistory;

  // The IngestionRun row is the only durable record that this cycle ran, and
  // this is the FIRST write — so a database outage lands right here, above the
  // try that records failures. Left unguarded the throw escapes processSport
  // and the owner is never told. Open the run under its own guard and report
  // through the DB-independent channels. We STOP rather than continue: every
  // write below needs a real run id (Odds.ingestionRunId is NOT NULL).
  let run: { id: string };
  try {
    run = await db.ingestionRun.create({
      data: { sport: sport.key, status: "RUNNING" },
    });
  } catch (openErr) {
    const message = openErr instanceof Error ? openErr.message : String(openErr);
    console.error(
      `${logPrefix} ${sport.key} failed: ingestion run could not be opened — ${message}`,
    );
    await notifyOwner(`GSE ingestion FAILED\nsport: ${sport.key}\nrun_open_failed: ${message}`);
    return {
      sport: sport.key,
      status: "failed",
      games: 0,
      picks: 0,
      oddsInserted: 0,
      eventsCount: 0,
      error: `run_open_failed: ${message}`,
      skippedInPlay: 0,
    };
  }

  // Paid Odds API accounting for the result envelope (contract with the odds
  // client, C-109). Declared outside the try so the failed envelope carries
  // the same readings as the success one.
  let remainingRequests: number | null = null;
  let usedRequests: number | null = null;
  let paidRequestCount = 0;
  const recordPaidResponse = (res: {
    remainingRequests?: number | null;
    usedRequests?: number | null;
  }): void => {
    // Latest response that carried the header wins; an absent header (null)
    // never erases an earlier reading and is never read as 0.
    if (res.remainingRequests != null) remainingRequests = res.remainingRequests;
    if (res.usedRequests != null) usedRequests = res.usedRequests;
  };
  const notePaidError = (err: unknown): void => {
    // OddsApiError carries x-requests-remaining / x-requests-used from a
    // failed vendor response (a 402 or 429 still reports the quota).
    if (typeof err !== "object" || err === null) return;
    const headers: { remainingRequests?: number; usedRequests?: number } = {};
    if ("remainingRequests" in err && typeof err.remainingRequests === "number") {
      headers.remainingRequests = err.remainingRequests;
    }
    if ("usedRequests" in err && typeof err.usedRequests === "number") {
      headers.usedRequests = err.usedRequests;
    }
    recordPaidResponse(headers);
  };
  const paidAccounting = (): Pick<
    ProcessSportResult,
    "oddsApiRemainingRequests" | "oddsApiUsedRequests" | "paidRequestCount"
  > =>
    paidRequestCount > 0
      ? {
          oddsApiRemainingRequests: remainingRequests,
          oddsApiUsedRequests: usedRequests,
          paidRequestCount,
        }
      : {};

  try {
    const client = new OddsApiClient(apiKey);
    const normalizer = new DataNormalizer();
    const fetchedAt = new Date();

    let events: import("@sports/types").OddsApiEvent[] = [];
    // Sentinel used when only free paths are configured (no real Odds key).
    const oddsKeyIsSentinel =
      !apiKey ||
      apiKey === "rundown-free-path" ||
      apiKey === "espn-free-path" ||
      apiKey === "absent";
    let oddsProviderTag = oddsKeyIsSentinel ? "none" : "the-odds-api";
    const eventOddsByExternalId = new Map<string, unknown>();
    // Galaxy-odds-first: the paid Odds API leg runs only when the deployment
    // explicitly selects a paid provider (ODDS_PROVIDER=odds-api or
    // the-odds-api), a real key is set, and the 402 circuit is closed.
    const oddsProviderIsPaid =
      (process.env["ODDS_PROVIDER"] ?? "").trim().toLowerCase() === "odds-api" ||
      (process.env["ODDS_PROVIDER"] ?? "").trim().toLowerCase() === "the-odds-api";

    // Galaxy/ESPN keyless (inline scoreboard odds, registry-gated) is the
    // product path. It runs FIRST (handoff §1). Never invents — soft-fails empty.
    // The second book (Kalshi via PredExon) is attached inside the fetch when
    // PREDEXON_INGEST is on.
    let rundownAttemptNote: string | null = null;
    let espnAttemptNote: string | null = null;
    try {
      const espn = await fetchEspnOddsForSport(sport.key, {
        secondBook: createGalaxySecondBook(),
      });
      if (espn.events.length > 0) {
        events = espn.events;
        oddsProviderTag = "espn_public";
        console.log(
          `${logPrefix} ${sport.key}: Galaxy/ESPN keyless path ${events.length} events` +
            (espn.error ? ` (note: ${espn.error})` : ""),
        );
      } else {
        espnAttemptNote = espn.error ?? "espn odds empty";
        console.warn(`${logPrefix} ${sport.key}: espn odds empty — ${espnAttemptNote}`);
      }
    } catch (espnErr) {
      espnAttemptNote = espnErr instanceof Error ? espnErr.message : String(espnErr);
      console.warn(`${logPrefix} ${sport.key}: espn odds failed — ${espnAttemptNote}`);
    }

    // WP-27 step 2: while the HTTP 402 payment circuit is OPEN the paid client
    // refuses every call anyway (fail-closed, no upstream request). half_open
    // still probes upstream (one call at a time) so a recovered key is noticed
    // on its own.
    const paidCircuitOpen = !oddsKeyIsSentinel && getOddsPaymentCircuitBreaker().getState() === "open";
    if (paidCircuitOpen) {
      // Never clobber a board the keyless path already fetched. Overwriting
      // `espn_public` with `paid-circuit-open` here made `isEspnPrimary` false
      // at the freshness gate, which then demanded upstream `last_update`
      // timestamps that ESPN rows do not carry: every row parsed as Invalid
      // Date and the whole run FAILED "Upstream odds are stale
      // (unparseableTimestamps=N)". Observed on NCAAF/NCAAB, where the paid
      // circuit sits open for long stretches.
      if (events.length === 0) oddsProviderTag = "paid-circuit-open";
      console.warn(
        `${logPrefix} ${sport.key}: Odds API payment circuit open — skipping paid fetch, ` +
          `using the keyless Galaxy/ESPN path`,
      );
    }

    if (events.length === 0 && oddsProviderIsPaid && !oddsKeyIsSentinel && !paidCircuitOpen) {
      // GSE-SEC-039: spend guard — refuse paid fetch when a cleared free source
      // covers the need. For "odds" the guard passes today (no free odds source
      // is cleared), so the paid call proceeds. If a free odds source is cleared
      // in the future, paidCallJustified flips to false and we skip.
      if (paidCallJustified("odds", sport.key)) {
        try {
          paidRequestCount += 1;
          const primary = await client.getOdds(sport.key, [...MARKETS]);
          events = primary.data as import("@sports/types").OddsApiEvent[];
          recordPaidResponse(primary);
          oddsProviderTag = "the-odds-api";
          if (sport.key === NFL_CANONICAL_SPORT_KEY && isNflPreseasonFetchWindow(fetchedAt)) {
            try {
              paidRequestCount += 1;
              const preseason = await client.getOdds(NFL_PRESEASON_ODDS_KEY, [...MARKETS]);
              recordPaidResponse(preseason);
              const existingRows = await db.game.findMany({
                where: {
                  sport: { key: NFL_CANONICAL_SPORT_KEY },
                  commenceTime: {
                    gte: new Date(fetchedAt.getTime() - 2 * 24 * 60 * 60 * 1000),
                    lte: new Date(fetchedAt.getTime() + 21 * 24 * 60 * 60 * 1000),
                  },
                },
                select: {
                  externalId: true,
                  homeTeamName: true,
                  awayTeamName: true,
                  commenceTime: true,
                },
              });
              const candidates = [
                ...existingRows.map((g) => ({
                  externalId: g.externalId,
                  homeTeam: g.homeTeamName,
                  awayTeam: g.awayTeamName,
                  commenceTime: g.commenceTime,
                })),
                ...normalizer.normalizeGames(events),
              ];
              const { remapped, unmatched } = remapPreseasonRows(
                preseason.data as OddsApiEvent[],
                candidates,
              );
              if (unmatched > 0) {
                console.warn(
                  `${logPrefix} ${sport.key}: preseason map skipped ${unmatched} unmatched Odds API events`,
                );
              }
              events = mergeFeedRowsById(events, remapped);
            } catch (preseasonErr) {
              notePaidError(preseasonErr);
              console.warn(
                `${logPrefix} ${sport.key}: preseason odds fetch failed — ` +
                  `${preseasonErr instanceof Error ? preseasonErr.message : preseasonErr}`,
              );
            }
          }
        } catch (primaryErr) {
          notePaidError(primaryErr);
          console.warn(
            `${logPrefix} ${sport.key}: Odds API primary failed — ` +
              `${primaryErr instanceof Error ? primaryErr.message : primaryErr}`,
          );
          events = [];
        }
      } else {
        oddsProviderTag = "free-refused-paid";
        console.warn(
          `${logPrefix} ${sport.key}: paid odds fetch refused by spend guard — ` +
            `free sources cover scores; skipping The Odds API.`,
        );
      }
    } else if (events.length === 0 && oddsProviderIsPaid && paidCircuitOpen) {
      oddsProviderTag = "paid-circuit-open";
      console.warn(
        `${logPrefix} ${sport.key}: Odds API payment circuit open — skipping paid fetch`,
      );
    }

    // Licensed event-odds (player props). Default OFF. Hard credit cap.
      // Never historical. Never throws. Persistence uses OddsLineSnapshot
      // string market/side (no new table) when LINE_ARCHIVE is on.
      if (events.length > 0) {
        // Kickoff-sorted so the credit cap does not starve late games on a
        // dense slate (Sunday 16-game). commenceByEventId maps each Odds API
        // event id to its commence_time — events with a missing time sort last.
        const commenceByEventId: Record<string, Date> = {};
        const oddsToEspnId = new Map<string, string>();
        let targetEventIds: string[] = [];

        for (const event of events) {
          if (event.id && event.commence_time) {
            commenceByEventId[event.id] = new Date(event.commence_time);
          }
        }

        // If events are ESPN-routed (id starts with "espn:"), resolve to The Odds API event IDs
        if (events.some((ev) => ev.id?.startsWith("espn:")) && !oddsKeyIsSentinel) {
          try {
            const oddsEventsRes = await client.getEvents(sport.key as SupportedSportKey);
            const oddsEvents = oddsEventsRes.data ?? [];
            for (const ev of events) {
              const evHome = (ev.home_team || "").toLowerCase().replace(/[^a-z0-9]/g, "");
              const evAway = (ev.away_team || "").toLowerCase().replace(/[^a-z0-9]/g, "");
              const match = oddsEvents.find((oe) => {
                const oeHome = (oe.home_team || "").toLowerCase().replace(/[^a-z0-9]/g, "");
                const oeAway = (oe.away_team || "").toLowerCase().replace(/[^a-z0-9]/g, "");
                return (
                  (oeHome.includes(evHome) || evHome.includes(oeHome)) &&
                  (oeAway.includes(evAway) || evAway.includes(oeAway))
                );
              });
              if (match?.id) {
                oddsToEspnId.set(match.id, ev.id);
                targetEventIds.push(match.id);
                if (ev.commence_time) {
                  commenceByEventId[match.id] = new Date(ev.commence_time);
                }
              } else if (ev.id) {
                targetEventIds.push(ev.id);
              }
            }
          } catch {
            targetEventIds = events.map((event) => event.id).filter((id): id is string => Boolean(id));
          }
        } else {
          targetEventIds = events.map((event) => event.id).filter((id): id is string => Boolean(id));
        }

        const eventOddsReport = await ingestEventOddsIfEnabled({
          client: client as unknown as EventOddsClient,
          sportKey: sport.key,
          eventIds: targetEventIds,
          commenceByEventId,
        });
        // Each licensed event-odds call is a paid request (fetched + failed =
        // requests sent); the report's last quota headers (a failed request's
        // error included) feed the envelope like any other paid response
        // (null when absent).
        paidRequestCount += eventOddsReport.fetched + eventOddsReport.failed;
        recordPaidResponse({
          remainingRequests: eventOddsReport.remainingRequests,
          usedRequests: eventOddsReport.usedRequests,
        });
        for (const snap of eventOddsReport.snapshots) {
          const id = eventOddsId(snap as { id?: string });
          if (id) {
            eventOddsByExternalId.set(id, snap);
            const espnId = oddsToEspnId.get(id);
            if (espnId) {
              eventOddsByExternalId.set(espnId, snap);
            }
          }
        }
        if (eventOddsReport.enabled && eventOddsReport.fetched > 0) {
          console.log(`${logPrefix} ${sport.key}: event-odds ${eventOddsReport.reason}`);
        }
      }

    // TheRundown: full replace when the keyless path AND the paid leg are empty;
    // thin-fill when some games sit under MIN_BOOKMAKERS. Never dual-pull a
    // fully covered slate.
    const rundownKey = resolveRundownApiKey();
    const rundownCooldownMs = rundownCooldownRemainingMs(sport.key);
    if (events.length === 0) {
      if (!rundownKey) {
        rundownAttemptNote = "rundown key ABSENT";
      } else if (rundownCooldownMs > 0) {
        // Rate-limit cooldown covers the full-replace leg too: a 429 is the
        // sport's whole daily quota talking, not this one endpoint's.
        rundownAttemptNote = `rundown cooling down ${Math.ceil(rundownCooldownMs / 60000)}m`;
        console.warn(`${logPrefix} ${sport.key}: ${rundownAttemptNote}`);
      } else {
        const rd = await fetchRundownEventsForSport(sport.key, rundownKey);
        if (rd.rateLimited) noteRundownRateLimit(sport.key, logPrefix);
        if (rd.events.length > 0 && !rd.complete) {
          // TRUNCATED fan-out: the adapter read only part of its day span
          // (a day 500'd, or a 429 aborted the rest), so the games on the
          // unread days are simply absent — indistinguishable from games
          // never scheduled. This leg REPLACES the whole board, so writing
          // a partial slate through would report SUCCESS and advance the
          // public freshness clock on half a board. Refuse it, exactly as
          // an empty read is refused; the completeness signal is the
          // adapter's own (`complete`/`failedDays` on RundownFetchResult).
          oddsProviderTag = "therundown-empty";
          rundownAttemptNote =
            rd.error ??
            `rundown truncated: ${rd.failedDays.length} day(s) unread (${rd.failedDays.join(", ")})`;
          console.warn(
            `${logPrefix} ${sport.key}: rundown truncated, refusing partial slate as the board — ${rundownAttemptNote}`,
          );
        } else if (rd.events.length > 0) {
          events = rd.events;
          oddsProviderTag = "therundown";
          console.log(
            `${logPrefix} ${sport.key}: rundown free path ${events.length} events`,
          );
        } else {
          oddsProviderTag = "therundown-empty";
          rundownAttemptNote = rd.error ?? "rundown empty: no bookmaker lines";
          console.warn(`${logPrefix} ${sport.key}: rundown empty — ${rundownAttemptNote}`);
        }
      }
    } else if (shouldThinFillFromRundown(sport.key, events, rundownKey, rundownCooldownMs, logPrefix)) {
      try {
        const rd = await fetchRundownEventsForSport(sport.key, rundownKey);
        if (rd.rateLimited) noteRundownRateLimit(sport.key, logPrefix);
        if (rd.events.length > 0) {
          const merged = mergeBookmakersIntoPrimary(events, rd.events, THIN_FILL_MIN_BOOKMAKERS);
          events = merged.events;
          if (merged.filledGameIds.length > 0) {
            oddsProviderTag = `${oddsProviderTag}+therundown-thin`;
            console.log(
              `${logPrefix} ${sport.key}: rundown thin-fill ${merged.filledGameIds.length} games` +
                (rd.error ? ` (note: ${rd.error})` : ""),
            );
          }
        }
      } catch (thinErr) {
        console.warn(
          `${logPrefix} ${sport.key}: rundown thin-fill failed — ` +
            `${thinErr instanceof Error ? thinErr.message : thinErr}`,
        );
      }
    }

    // Nothing from any path: keep the provider tag honest about which free
    // source came up empty last (the truth surface reads it).
    if (events.length === 0 && espnAttemptNote) {
      oddsProviderTag =
        oddsProviderTag === "therundown-empty" || oddsProviderTag === "none" || oddsProviderTag === "paid-circuit-open"
          ? "espn_public-empty"
          : oddsProviderTag;
    }

    try {
      await recordSourceSnapshot({
        provider: oddsProviderTag,
        sourceKind: "ODDS_EVENTS",
        sport: sport.key,
        ingestionRunId: run.id,
        fetchedAt,
        payload: events,
      });
    } catch (snapshotErr) {
      console.warn(
        `${logPrefix} Source snapshot failed for ${sport.key}: ` +
        `${snapshotErr instanceof Error ? snapshotErr.message : snapshotErr}`
      );
    }

    console.log(
      `${logPrefix} ${sport.key}: ${events.length} events via ${oddsProviderTag}` +
        (remainingRequests != null ? `, ${remainingRequests} odds-api remaining` : ""),
    );

    if (!normalizer.validateFreshness(fetchedAt)) {
      throw new Error("Freshness validation failed");
    }

    const normalizedGames = normalizer.normalizeGames(events);
    const normalizedOddsRaw = normalizer.normalizeOdds(events, fetchedAt);

    // Real freshness gate: validate the UPSTREAM odds age (per-bookmaker last_update),
    // not just our local fetch clock. Decided PER GAME — drop games whose own odds are
    // stale (so one fresh game can't mask a stale one), and stop the whole job only if the
    // entire feed is stale (dead/cached board). A fetchedAt check alone cannot catch this.
    // Time-to-game map enables the dynamic freshness gate (near-start games
    // demand fresher lines); under the default fixed mode it changes nothing.
    const commenceTimeByGame = new Map(
      normalizedGames.map((g) => [g.externalId, g.commenceTime]),
    );
    const isEspnPrimary = oddsProviderTag === "espn_public";
    const freshGameIds = isEspnPrimary
      ? new Set(normalizedOddsRaw.map((o) => o.gameExternalId))
      : normalizer.freshGameIds(normalizedOddsRaw, { commenceTimeByGame });
    if (normalizedOddsRaw.length > 0 && freshGameIds.size === 0) {
      // Self-diagnosing rejection: distinguish "env threshold not effective" vs
      // "payload shape drift (unparseable last_update)" vs "genuinely old lines"
      // from the error alone, without a redeploy-and-add-logging cycle.
      const d = normalizer.freshnessDiagnostics(normalizedOddsRaw);

      // Quiet market ≠ incident: when no game commences within the horizon,
      // books legitimately leave the board untouched for 12h+ (observed on
      // mid-week MLS). Record a clean zero-work SUCCESS and generate nothing —
      // oddsInserted stays 0, so the public freshness clock is NOT reset and
      // the kill switch still sees the surface as stale if nothing else is
      // fresh. Only an upcoming game inside the horizon makes staleness real.
      const horizonHours = quietBoardHorizonHours();
      if (isQuietBoard(commenceTimeByGame.values(), fetchedAt, horizonHours)) {
        await db.ingestionRun.update({
          where: { id: run.id },
          data: { status: "SUCCESS", gamesUpserted: 0, oddsInserted: 0, completedAt: new Date() },
        });
        console.log(
          `${logPrefix} ${sport.key}: quiet board — no game within ${horizonHours}h and no ` +
            `fresh bookmaker update (newestUpdateAgeMin=${d.newestAgeMinutes ?? "none"}); ` +
            "skipped without alarm"
        );
        return {
          sport: sport.key,
          status: "success",
          games: 0,
          picks: 0,
          oddsInserted: 0,
          provider: oddsProviderTag,
          eventsCount: events.length,
          note: "quiet_board",
          ...paidAccounting(),
        };
      }

      throw new Error(
        "Upstream odds are stale: no game has a fresh bookmaker update " +
          `(threshold=${d.thresholdHours}h, rows=${d.rows}, games=${d.games}, ` +
          `unparseableTimestamps=${d.unparseableRows}, newestUpdateAgeMin=${d.newestAgeMinutes ?? "none"})`
      );
    }
    const normalizedOdds = normalizedOddsRaw.filter((o) => freshGameIds.has(o.gameExternalId));

    const sportRecord = await db.sport.upsert({
      where: { key: sport.key },
      create: { key: sport.key, name: sport.name, displayName: sport.displayName },
      update: {},
    });

    // Upsert all games first so we have DB IDs for the rest of the pipeline.
    //
    // Identity, not just id: the SAME contest reaches this loop under an Odds
    // API id, a TheRundown event_id, or an `espn:<sport>:<id>` id depending on
    // which provider answered this cycle. Keying only on externalId created a
    // fresh row (and a second set of picks) for every feed. resolveCanonicalGame
    // reuses the row we already have when the team pair + kickoff prove it is
    // the same game; every ambiguity falls back to the original upsert.
    // createdAt rides along for the fixture guard's 30-day re-confirmation rule;
    // the STORED names ride along too, so the guard probes with what the row
    // keeps after the name guard below (never the feed's own city-only name).
    type GameRecord = { id: string; createdAt?: Date; homeTeamName: string; awayTeamName: string };
    const gameRecords: Record<string, GameRecord> = {};
    // A twin may be claimed by at most ONE feed row per cycle — two events that
    // both resolve to one row would stack two games' odds onto it.
    const claimedTwinIds = new Set<string>();
    for (const game of normalizedGames) {
      let twin: { id: string; homeTeamName: string; awayTeamName: string } | null = null;
      let alreadyClaimed = false;
      // The row already stored under THIS externalId, when the identity lookup
      // saw it: the plain upsert below must apply the same name guard as the
      // twin branch. `identityLookupComplete` is true only when the lookup ran
      // (kill switch off) and returned, so a null there means "new row" and no
      // second read is needed.
      let existingByExternalId: { homeTeamName: string; awayTeamName: string } | null = null;
      let identityLookupComplete = false;
      try {
        const resolved = await resolveCanonicalGame(db as unknown as GameIdentityDb, {
          sportId: sportRecord.id,
          sportKey: sport.key,
          externalId: game.externalId,
          homeTeamName: game.homeTeam,
          awayTeamName: game.awayTeam,
          commenceTime: game.commenceTime,
        });
        identityLookupComplete = !gameIdentityMergeDisabled();
        if (resolved && resolved.matchedBy === "externalId" && resolved.game.externalId === game.externalId) {
          existingByExternalId = resolved.game;
        }
        if (resolved && claimedTwinIds.has(resolved.game.id)) {
          // A second feed row for a contest another row already claimed this
          // cycle. Falling through to upsert-by-externalId would either stack
          // a second event's odds onto the claimed row or, when this id is a
          // merged alias, write onto the tombstone. Skip the row instead.
          alreadyClaimed = true;
        } else if (resolved) {
          if (resolved.matchedBy === "twin") {
            twin = resolved.game;
          } else if (resolved.game.externalId !== game.externalId) {
            // matchedBy "externalId" but the returned row's OWN externalId
            // differs from what we ingested: resolveCanonicalGame followed
            // this externalId to a merged-away ALIAS row and returned the
            // canonical it points to (scripts/ops/merge-duplicate-games.ts).
            // Route through the same "update the existing row" path as a
            // twin so re-ingesting the old id never writes onto the
            // tombstone — an untouched externalId match (the common case)
            // still falls through to the plain upsert below, unchanged.
            twin = resolved.game;
          }
        }
      } catch (identityErr) {
        // Never let identity resolution block ingestion — fall back to the
        // pre-existing upsert-by-externalId behaviour.
        console.warn(
          `${logPrefix} game identity lookup failed for ${game.externalId}: ` +
            `${identityErr instanceof Error ? identityErr.message : identityErr}`,
        );
      }

      if (alreadyClaimed) {
        console.warn(
          `${logPrefix} skipping feed row ${game.externalId}: its contest was already claimed this cycle`,
        );
        continue;
      }

      let record: GameRecord;
      if (twin) {
        claimedTwinIds.add(twin.id);
        record = await db.game.update({
          where: { id: twin.id },
          // Never downgrade a stored full name to a city-only feed name.
          data: {
            homeTeamName: preferLongerTeamName(twin.homeTeamName, game.homeTeam),
            awayTeamName: preferLongerTeamName(twin.awayTeamName, game.awayTeam),
            commenceTime: game.commenceTime,
          },
          select: { id: true, createdAt: true, homeTeamName: true, awayTeamName: true },
        });
      } else {
        // Same guard as the twin branch: a stored full name ("New York
        // Yankees") is never downgraded to a feed's city-only name ("New
        // York"). Until 2026-09-06 this branch overwrote it, which left ten
        // MLB game rows with city-only names that no final could be matched
        // to (ledger C-106). When the identity lookup did not run (kill
        // switch) or failed, read the stored names here; a read failure falls
        // back to the feed names, as before.
        let stored = existingByExternalId;
        if (!stored && !identityLookupComplete) {
          try {
            stored = await db.game.findUnique({
              where: { externalId: game.externalId },
              select: { homeTeamName: true, awayTeamName: true },
            });
          } catch {
            stored = null;
          }
        }
        record = await db.game.upsert({
          where: { externalId: game.externalId },
          create: {
            externalId: game.externalId,
            sportId: sportRecord.id,
            homeTeamName: game.homeTeam,
            awayTeamName: game.awayTeam,
            commenceTime: game.commenceTime,
          },
          update: {
            homeTeamName: stored
              ? preferLongerTeamName(stored.homeTeamName, game.homeTeam)
              : game.homeTeam,
            awayTeamName: stored
              ? preferLongerTeamName(stored.awayTeamName, game.awayTeam)
              : game.awayTeam,
            commenceTime: game.commenceTime,
          },
          select: { id: true, createdAt: true, homeTeamName: true, awayTeamName: true },
        });
      }
      // Odds rows, enrichment (bookmakerCoverageMax, opening lines) and picks
      // all key off this id below, so a reused twin receives this cycle's odds
      // instead of a duplicate row receiving them.
      gameRecords[game.externalId] = record;
    }

    // Pinnacle closing-line leg of the Glass Ledger forward line archive
    // (packages/ingestion-pipeline/src/pinnacle-line-archive.ts). DOUBLE-GATED
    // — no-ops (fetchOdds is never invoked, zero DB calls) unless BOTH
    // LINE_ARCHIVE_ENABLED=true AND LINE_ARCHIVE_EU_PINNACLE=true; the default
    // everywhere today is off, so this is inert. When both flags are on, it
    // makes AT MOST ONE extra Odds API request for this sport this cycle
    // (regions=eu, bookmakers=pinnacle) through this same `client`/`normalizer`
    // — no new HTTP client, no new API-key handling. Never throws — any
    // failure is caught internally and surfaced as `error` below.
    const pinnacleResult = await capturePinnacleLineSnapshotsIfEnabled({
      db,
      sport: sport.key,
      markets: [...MARKETS],
      gameRecords,
      capturedAt: fetchedAt,
      fetchOdds: async (sportKey, markets, options) => {
        // The archive leg is a paid request like any other: counted and its
        // quota headers recorded for the envelope.
        paidRequestCount += 1;
        const res = await client.getOdds(sportKey as SupportedSportKey, [...markets] as Market[], options);
        recordPaidResponse(res);
        return res;
      },
      normalizeOdds: (events, at) => normalizer.normalizeOdds(events as OddsApiEvent[], at),
    });
    if (pinnacleResult.error) {
      console.warn(
        `${logPrefix} EU Pinnacle line archive failed for ${sport.key}: ${pinnacleResult.error}`
      );
    }

    // Gate each game's canonical book/market odds slice through Three-Tier Change-Hash Gate
    // before redundant db.odds.createMany and line-archive writes.
    const oddsByGameExternalId = new Map<string, typeof normalizedOdds>();
    for (const odds of normalizedOdds) {
      const bucket = oddsByGameExternalId.get(odds.gameExternalId);
      if (bucket) bucket.push(odds);
      else oddsByGameExternalId.set(odds.gameExternalId, [odds]);
    }
    const unchangedGameExternalIds = new Set<string>();
    for (const [gameExtId, gameOddsList] of oddsByGameExternalId.entries()) {
      if (!gameRecords[gameExtId]) continue;
      const canonicalSlice = [...gameOddsList]
        .sort((a, b) => `${a.bookmaker}:${a.market}`.localeCompare(`${b.bookmaker}:${b.market}`))
        .map((o) => ({
          bookmaker: o.bookmaker,
          market: o.market,
          homePrice: o.homePrice,
          awayPrice: o.awayPrice,
          drawPrice: o.drawPrice,
          spread: o.spread,
          homeSpreadPrice: o.homeSpreadPrice,
          awaySpreadPrice: o.awaySpreadPrice,
          total: o.total,
          overPrice: o.overPrice,
          underPrice: o.underPrice,
        }));
      const gateResult = await evaluateChangeHashGate({
        source: `process_sport:${sport.key}`,
        entityId: gameExtId,
        rawPayload: canonicalSlice,
        sliceExtractor: (s) => s,
        store: changeHashStore,
        now: fetchedAt,
      });
      if (!gateResult.dbWriteRequired) {
        unchangedGameExternalIds.add(gameExtId);
      }
    }
    const skippedUnchangedGames = unchangedGameExternalIds.size;

    // Ingest all odds records
    let oddsInserted = 0;
    // Batch the odds inserts: one createMany round-trip instead of one INSERT per
    // row (games × books × markets each cycle). Odds has no unique constraint, so
    // createMany is safe (append-only snapshots). Rows for games we didn't persist
    // or whose canonical odds slice was unchanged are skipped.
    const oddsRows = normalizedOdds.flatMap((odds) => {
      if (unchangedGameExternalIds.has(odds.gameExternalId)) return [];
      const game = gameRecords[odds.gameExternalId];
      if (!game) return [];
      return [{
        gameId: game.id,
        ingestionRunId: run.id,
        bookmaker: odds.bookmaker,
        market: odds.market,
        homePrice: odds.homePrice,
        awayPrice: odds.awayPrice,
        drawPrice: odds.drawPrice,
        spread: odds.spread,
        homeSpreadPrice: odds.homeSpreadPrice,
        awaySpreadPrice: odds.awaySpreadPrice,
        total: odds.total,
        overPrice: odds.overPrice,
        underPrice: odds.underPrice,
        fetchedAt: odds.fetchedAt,
      }];
    });
    if (oddsRows.length > 0) {
      const created = await db.odds.createMany({ data: oddsRows });
      oddsInserted += created.count ?? oddsRows.length;
    }

    // Fixture confirmation guard (C-111): before any pick is generated or
    // refreshed, every game this cycle must be listed on the day's free ESPN
    // scoreboard for this sport (both teams, same UTC or US-Eastern day). One
    // fetch per sport per cycle. Odds rows above are still archived; only pick
    // generation is gated. A failed fetch skips generation for the whole sport
    // this cycle (fail-closed; the next cycle is 15 minutes away). Probes carry
    // the names the row STORES after the upsert above, not the feed's: a feed
    // can say "New York" where the row keeps "New York Yankees", and a bare
    // ambiguous city never matches a board side (game-identity.ts), so probing
    // with the feed name would refuse a real fixture and its pick would stop
    // refreshing.
    const fixtureProbes: FixtureProbe[] = normalizedGames.flatMap((game) => {
      const rec = gameRecords[game.externalId];
      return rec
        ? [{
            id: rec.id,
            homeTeamName: rec.homeTeamName,
            awayTeamName: rec.awayTeamName,
            commenceTime: game.commenceTime,
            createdAt: rec.createdAt ?? null,
          }]
        : [];
    });
    const fixtureBatch = await new FixtureConfirmer({ now: fetchedAt }).confirmBatch(
      sport.key,
      fixtureProbes,
    );
    let fixtureNote: string | undefined;
    if (fixtureBatch.status === "fetch_failed") {
      fixtureNote = "fixture_scoreboard_unavailable";
      console.warn(
        `${logPrefix} ${sport.key}: fixture scoreboard unavailable, skipping pick generation for ` +
          `${fixtureProbes.length} games this cycle: ${fixtureBatch.error}`,
      );
    } else if (fixtureBatch.status === "unsupported_sport") {
      fixtureNote = "fixture_scoreboard_unsupported";
      console.warn(
        `${logPrefix} ${sport.key}: no free ESPN scoreboard for this sport, skipping pick generation ` +
          `for ${fixtureProbes.length} games (cannot confirm fixtures)`,
      );
    }
    const fixtureFor = (gameId: string): FixtureConfirmation | null =>
      fixtureBatch.status === "ok" ? (fixtureBatch.byGameId.get(gameId) ?? null) : null;
    let fixtureUnconfirmed = 0;
    // Games refused because their kickoff had already arrived (C-299).
    let skippedInPlay = 0;
    // Games that passed the guard; the pick loop below refuses any other gameId.
    const confirmedGameIds = new Set<string>();
    const gateDecisionsToPersist: GateDecisionInput[] = [];

    // Pre-fetch ESPN injury reports for the sport (NFL or NCAAF)
    const injuryMap = await fetchEspnInjuries(sport.key).catch(() => new Map());

    // Dynamic context & situational readings per game
    const dynamicContexts = new Map<string, DynamicContextResult>();

    // Build OddsInputs with full context enrichment
    const oddsInputs: OddsInput[] = [];
    // Elo ratings fitted once per sport/day within this cycle (no fabricated ratings).
    const eloCache: EloRatingsCache = new Map();

    // Settled pick history for the mint-time calibration blind-spot screen.
    // Loaded once per sport; fail-open — undefined is silence, never a veto.
    const calibrationHistory = await loadCalibrationHistoryForSport(sport.key);

    // gameId -> per-kind book-line dispersion at lock, filled in the game loop
    // and read at pick creation (a separate loop over scoredPicks below).
    // MONEYLINE is stored per side (home/away are not complementary).
    const dispersionByGame = new Map<string, GameDispersion>();

    // Glass-Ledger line-archive outcome for this cycle. Surfaced on the result
    // so refresh-odds reports it instead of silently swallowing archive errors.
    let lineSnapshotsPersisted = 0;
    let lineArchiveErrors = 0;

    for (const game of normalizedGames) {
      const gameRecord = gameRecords[game.externalId];
      if (!gameRecord) continue;

      const fixture = fixtureFor(gameRecord.id);
      if (!fixture || fixture.status !== "confirmed") {
        fixtureUnconfirmed += 1;
        // ONE refusal, THREE different facts (2026-11-28). Every branch used to
        // store "Fixture unconfirmed on official ESPN scoreboard schedule",
        // which asserts that ESPN was consulted and does not list the game.
        // That was false for the most common branch by far: a contest ESPN DOES
        // list whose kickoff has already passed (`event_already_started`). Read
        // live on 2026-11-28 20:51Z, 34 college football rows carried that
        // sentence while ESPN showed all 34 as In Progress or Final. A failed
        // fetch had the same problem one layer down: an ESPN outage minted
        // hundreds of rows claiming ESPN had checked and disagreed.
        const refusal = fixtureRefusalCopy(fixtureBatch.status, fixture);
        gateDecisionsToPersist.push({
          gameId: gameRecord.id,
          pickId: null,
          status: "GATED",
          reasonCode: refusal.reasonCode,
          reason: refusal.reason,
          modelVersion: CANONICAL_MODEL_VERSION,
          isBootstrap,
          evaluatedAt: fetchedAt,
        });
        if (fixtureBatch.status === "ok") {
          const line = formatFixtureLine({
            id: gameRecord.id,
            homeTeamName: gameRecord.homeTeamName,
            awayTeamName: gameRecord.awayTeamName,
            commenceTime: game.commenceTime,
          });
          // A listed contest whose ESPN kickoff is already behind the run clock
          // is skipped for a different reason than an absent one; say which.
          console.warn(
            fixture?.status === "event_already_started"
              ? `${logPrefix} ${sport.key}: fixture already started per the ESPN scoreboard ` +
                  `(listed ${fixture.event.commenceTime.toISOString()}), no pick: ${line}`
              : `${logPrefix} ${sport.key}: fixture not listed on the ESPN scoreboard for its date, no pick: ${line}`,
          );
        }
        continue;
      }
      // One effective kickoff for every consumer below (enrichment, independent
      // fair values, the OddsInput the scorer reads). It is the feed's time
      // unless ESPN's correction is persisted, so the row and this cycle's
      // inputs can never disagree about when the game starts.
      let kickoff = game.commenceTime;
      if (fixture.correctedCommenceTime) {
        // Schedule correction from the free cleared source (see
        // commenceTimeCorrection in fixture-confirmation.ts): a row older than
        // 30 days carried a stale kickoff and ESPN lists the same contest, same
        // day, at a different clock. Facts only; nothing about the pick changes.
        try {
          await db.game.update({
            where: { id: gameRecord.id },
            data: { commenceTime: fixture.correctedCommenceTime },
          });
          kickoff = fixture.correctedCommenceTime;
          console.log(
            `${logPrefix} ${sport.key}: commenceTime corrected from ESPN for game ${gameRecord.id} ` +
              `${game.commenceTime.toISOString()} -> ${fixture.correctedCommenceTime.toISOString()}`,
          );
        } catch (correctionErr) {
          // The row keeps the feed time, so this cycle's inputs keep it too.
          console.warn(
            `${logPrefix} ${sport.key}: commenceTime correction failed for ${gameRecord.id}: ` +
              `${correctionErr instanceof Error ? correctionErr.message : correctionErr}`,
          );
        }
      }

      // Kickoff guard (C-299). The ESPN check above reads the SCOREBOARD's
      // clock; this reads the one we priced against, after any correction. A
      // game already under way gets no OddsInput at all, so it cannot be
      // scored, cannot create or refresh a pick, and cannot mint a receipt off
      // a live price. Placed before confirmedGameIds so the write loop's
      // existing membership test excludes it too.
      if (hasKickedOff(kickoff, fetchedAt)) {
        skippedInPlay += 1;
        console.warn(`${logPrefix} ${sport.key}: ${inPlaySkipLine(gameRecord.id, kickoff, fetchedAt)}`);
        gateDecisionsToPersist.push({
          gameId: gameRecord.id,
          pickId: null,
          status: "GATED",
          reasonCode: "IN_PLAY",
          reason: "Game already underway or completed; pre-game scoring locked",
          modelVersion: CANONICAL_MODEL_VERSION,
          isBootstrap,
          evaluatedAt: fetchedAt,
        });
        continue;
      }
      confirmedGameIds.add(gameRecord.id);

      const gameOdds = normalizedOdds.filter((o) => o.gameExternalId === game.externalId);

      // Archive OPEN/INTERIM odds snapshots for the Glass Ledger (handoff §2 P0).
      // Inert by default — captureLineSnapshotsIfEnabled no-ops (zero DB calls)
      // unless LINE_ARCHIVE_ENABLED=true, and never throws, so it can never block
      // or fail this refresh path. Persists odds already fetched above; adds no
      // new Odds API calls.
      const propSnap = eventOddsByExternalId.get(game.externalId);
      const propRows = propSnap ? toPropLineSnapshotRows(propSnap as PropEventLike) : [];
      if (!unchangedGameExternalIds.has(game.externalId) || propRows.length > 0) {
        const lineArchive = await captureLineSnapshotsIfEnabled({
          db,
          gameId: gameRecord.id,
          capturedAt: fetchedAt,
          rows: [...toLineSnapshotRows(gameOdds), ...propRows],
        });
        lineSnapshotsPersisted += lineArchive.persisted;
        if (lineArchive.error) {
          // The callee never throws; it reports failure in `error`. Discarding it
          // meant a broken archive looked byte-identical to a disabled one.
          lineArchiveErrors++;
          console.warn(
            `${logPrefix} ${sport.key}: line-archive capture failed for game ` +
            `${gameRecord.id} - ${lineArchive.error}`,
          );
        }
      }

      // Capture the book-line dispersion (max−min across books) per kind NOW,
      // while every book's line for this game is in hand. It is the CLV
      // decomposition's liquidity regressor (bookDisagreementAtLock) and cannot
      // be honestly reconstructed later; persisted write-once at pick creation.
      // MONEYLINE is captured for BOTH sides (home/away prices carry vig and are
      // not complementary); the capture below selects the published side.
      dispersionByGame.set(gameRecord.id, {
        SPREAD: bookLineDispersion("SPREAD", gameOdds),
        TOTAL: bookLineDispersion("TOTAL", gameOdds),
        moneylineHome: bookLineDispersion("MONEYLINE", gameOdds, "home"),
        moneylineAway: bookLineDispersion("MONEYLINE", gameOdds, "away"),
        homeTeam: game.homeTeam,
        awayTeam: game.awayTeam,
      });

      const bookmakerCoverageMax = new Set(gameOdds.map((o) => o.bookmaker)).size;

      const spreadOdds = gameOdds.filter((o) => o.market === "SPREADS" && o.spread !== undefined);
      const totalOdds = gameOdds.filter((o) => o.market === "TOTALS" && o.total !== undefined);
      const avgSpread =
        spreadOdds.length > 0
          ? spreadOdds.reduce((s, o) => s + (o.spread ?? 0), 0) / spreadOdds.length
          : null;
      const avgTotal =
        totalOdds.length > 0
          ? totalOdds.reduce((s, o) => s + (o.total ?? 0), 0) / totalOdds.length
          : null;
      const hasH2HMarket = gameOdds.some((o) => o.market === "H2H");

      // Enrich: opening line tracking, rest days, schedule density, data quality.
      // isBootstrap is passed explicitly so GameSignal records have correct provenance
      // regardless of which ingestion path triggered the enrichment.
      try {
        await enrichGameContext({
          gameId: gameRecord.id,
          homeTeam: game.homeTeam,
          awayTeam: game.awayTeam,
          sport: sport.key,
          commenceTime: kickoff,
          avgSpread,
          avgTotal,
          bookmakerCoverageMax,
          fetchedAt,
          hasSpreadMarket: spreadOdds.length > 0,
          hasTotalMarket: totalOdds.length > 0,
          hasH2HMarket,
          isBootstrap, // propagate for correct GameSignal.isBootstrap provenance
        });
      } catch (enrichErr) {
        // Non-fatal: picks still generated without enrichment context
        console.warn(
          `${logPrefix} Enrichment failed for ${game.externalId}: ` +
          `${enrichErr instanceof Error ? enrichErr.message : enrichErr}`
        );
      }

      // Reload game to pick up all enriched fields written by enrichGameContext:
      // openingSpread, restDaysHome/Away, isBackToBack*, scheduleDensityHome/Away
      const enrichedGame = await db.game.findUnique({ where: { id: gameRecord.id } });

      // ATS/H2H form — gated by derived history flag.
      // When off: all null → engine treats as 0 (neutral, no historical bias).
      // When on: canonicalOnly=true ensures bootstrap-era logs never enter scoring.
      const [homeAtsForm, awayAtsForm, homeAtsFormAtHome, awayAtsFormAway, homeH2HForm] =
        gates.canUseDerivedHistory
          ? await Promise.all([
              getAtsForm(game.homeTeam, sport.key, 15, undefined, true).catch(() => null),
              getAtsForm(game.awayTeam, sport.key, 15, undefined, true).catch(() => null),
              getAtsForm(game.homeTeam, sport.key, 15, "HOME", true).catch(() => null),
              getAtsForm(game.awayTeam, sport.key, 15, "AWAY", true).catch(() => null),
              getHeadToHeadForm(game.homeTeam, game.awayTeam, sport.key, 10, true).catch(() => null),
            ])
          : [null, null, null, null, null];

      const freshnessMinutes = (Date.now() - fetchedAt.getTime()) / 60_000;

      // Independent estimators (Kalshi / FPI / ClubElo / Dixon–Coles / Poisson / Elo;
      // never book-echo). Empty → conf ranking; finite trueProb → rankingP priced
      // (v5.2.1+; incl. PASS). SPEAK/LEAN is the glass-box edge claim only.
      let independentFairValues: import("@sports/types").IndependentMarketFairValue[] = [];
      try {
        independentFairValues = await buildIndependentFairValues(
          {
            sportKey: sport.key,
            homeTeam: game.homeTeam,
            awayTeam: game.awayTeam,
            commenceTime: kickoff,
            now: () => fetchedAt,
            spreadHome: avgSpread,
          },
          eloCache,
        );
      } catch (indepErr) {
        console.warn(
          `${logPrefix} Independent fair-values failed for ${game.externalId}: ` +
          `${indepErr instanceof Error ? indepErr.message : indepErr}`,
        );
      }

      // Venue information from game record or ESPN fixture
      const venueInfo: VenueInfo = {
        fullName: ((gameRecord as Record<string, unknown>).venueName as string | undefined) ?? (fixture?.event as { venue?: string } | undefined)?.venue ?? undefined,
        city: ((gameRecord as Record<string, unknown>).venueCity as string | undefined) ?? undefined,
        state: ((gameRecord as Record<string, unknown>).venueState as string | undefined) ?? undefined,
        indoor: ((gameRecord as Record<string, unknown>).isIndoor as boolean | undefined) ?? undefined,
      };

      // Dynamic context assembly & interpretSituation invocation (injuries, continuity, NWS weather)
      let dynamicCtx: DynamicContextResult | null = null;
      try {
        dynamicCtx = await buildDynamicGameContext({
          gameId: gameRecord.id,
          homeTeam: game.homeTeam,
          awayTeam: game.awayTeam,
          sportKey: sport.key,
          kickoff,
          fetchedAt,
          restDaysHome: enrichedGame?.restDaysHome ?? 7,
          restDaysAway: enrichedGame?.restDaysAway ?? 7,
          avgSpread,
          marketFairProb: null,
          venue: venueInfo,
          injuryMap,
        });
        dynamicContexts.set(gameRecord.id, dynamicCtx);
      } catch (dynErr) {
        console.warn(`${logPrefix} Dynamic context build failed for ${game.externalId}: ${dynErr instanceof Error ? dynErr.message : dynErr}`);
      }

      const context: GameContextInput = {
        openingSpread: enrichedGame?.openingSpread ?? avgSpread,
        currentSpread: avgSpread,
        openingTotal: enrichedGame?.openingTotal ?? avgTotal,
        currentTotal: avgTotal,
        restDaysHome: enrichedGame?.restDaysHome ?? null,
        restDaysAway: enrichedGame?.restDaysAway ?? null,
        isBackToBackHome: enrichedGame?.isBackToBackHome ?? false,
        isBackToBackAway: enrichedGame?.isBackToBackAway ?? false,
        // Schedule density (v5): physical game load, read from enriched game.
        // Uses all TeamGameLog entries regardless of bootstrap — schedule dates
        // are physical reality, not ATS trend data.
        scheduleDensityHome: enrichedGame?.scheduleDensityHome ?? null,
        scheduleDensityAway: enrichedGame?.scheduleDensityAway ?? null,
        // Historical signals — null when derived history is disabled (neutral scoring).
        homeAtsForm: homeAtsForm ?? null,
        awayAtsForm: awayAtsForm ?? null,
        homeAtsFormAtHome: homeAtsFormAtHome ?? null,
        awayAtsFormAway: awayAtsFormAway ?? null,
        headToHeadForm: homeH2HForm ?? null,
        bookmakerCoverageMax,
        dataFreshnessMinutes: freshnessMinutes,
        marketSpreadDispersion: dispersionByGame.get(gameRecord.id)?.SPREAD ?? null,
        marketMlDispersion: dispersionByGame.get(gameRecord.id)?.moneylineHome ?? null,
        // Biophysical & NGS tracking (Factor 2 - null defaults preserved when no provider row attached)
        injuryDesignationHome: (enrichedGame as Record<string, unknown> | null)?.injuryDesignationHome as string | null ?? null,
        injuryDesignationAway: (enrichedGame as Record<string, unknown> | null)?.injuryDesignationAway as string | null ?? null,
        practiceStatusHome: (enrichedGame as Record<string, unknown> | null)?.practiceStatusHome as string | null ?? null,
        practiceStatusAway: (enrichedGame as Record<string, unknown> | null)?.practiceStatusAway as string | null ?? null,
        dnpDaysHome: (enrichedGame as Record<string, unknown> | null)?.dnpDaysHome as number | null ?? null,
        dnpDaysAway: (enrichedGame as Record<string, unknown> | null)?.dnpDaysAway as number | null ?? null,
        injuryFreshnessHours: (enrichedGame as Record<string, unknown> | null)?.injuryFreshnessHours as number | null ?? null,
        ngsRyoeHome: (enrichedGame as Record<string, unknown> | null)?.ngsRyoeHome as number | null ?? null,
        ngsRyoeAway: (enrichedGame as Record<string, unknown> | null)?.ngsRyoeAway as number | null ?? null,
        ngsBoxStackedRateHome: (enrichedGame as Record<string, unknown> | null)?.ngsBoxStackedRateHome as number | null ?? null,
        ngsBoxStackedRateAway: (enrichedGame as Record<string, unknown> | null)?.ngsBoxStackedRateAway as number | null ?? null,
        trackingFreshnessMinutes: (enrichedGame as Record<string, unknown> | null)?.trackingFreshnessMinutes as number | null ?? null,
        hasSpreadMarket: spreadOdds.length > 0,
        hasTotalMarket: totalOdds.length > 0,
        hasH2HMarket,
        shadowEvidence: dynamicCtx
          ? [
              dynamicCtx.playerAvailabilityEvidence,
              ...buildMissingContextEvidence(fetchedAt).filter(
                (c) => c.sourceCategory !== "PLAYER_AVAILABILITY",
              ),
            ]
          : buildMissingContextEvidence(fetchedAt),
        olContinuityDelta: dynamicCtx?.gameContext.olContinuityDelta ?? null,
        dlContinuityDelta: dynamicCtx?.gameContext.dlContinuityDelta ?? null,
        dbContinuityDelta: dynamicCtx?.gameContext.dbContinuityDelta ?? null,
        altitudeFt: dynamicCtx?.gameContext.altitudeFt ?? null,
        coachAggressivenessScore: dynamicCtx?.gameContext.coachAggressivenessDelta != null
          ? 0.50 + dynamicCtx.gameContext.coachAggressivenessDelta
          : null,
        situationalReading: dynamicCtx?.situationalReading ?? null,
        // LIT-2 CORPUS ADJUSTMENT. The Layer-2 corpus evaluator's situational
        // shift for this game, wired directly into ranking probability (The Stack: Base + Reasoning).
        ...(dynamicCtx?.situationalReading?.corpusSituationalShift != null
          ? {
              corpusAdjustment: dynamicCtx.situationalReading.corpusSituationalShift,
              corpusWeight: 1.0,
            }
          : {}),
        ...(independentFairValues.length > 0
          ? { independentFairValues }
          : {}),
        ...(calibrationHistory && calibrationHistory.length > 0
          ? { calibrationHistory }
          : {}),
        ...(gates.canApplyCalibrationAdjustments
          ? {
              probabilityCalibrator: {
                predict: (p: number) => Math.min(0.99, Math.max(0.01, p)),
              },
            }
          : {}),
      };

      oddsInputs.push({
        gameId: gameRecord.id,
        homeTeam: game.homeTeam,
        awayTeam: game.awayTeam,
        commenceTime: kickoff,
        // The KEY, not the display name. OddsInput.sport has exactly one
        // functional consumer, isThreeWayMoneylineSport in the engine, and it
        // tests `startsWith("soccer")`. The display name for soccer_usa_mls is
        // "MLS", which trips nothing, so the three-way suppression guard has
        // never fired in production and 148 soccer moneylines were published
        // against a market whose draw is unpriced. Its unit test passed
        // throughout because it calls the scorer directly with the key.
        sport: sport.key,
        bookmakerOdds: gameOdds.map((o) => ({
          bookmaker: o.bookmaker,
          market: o.market,
          homePrice: o.homePrice,
          awayPrice: o.awayPrice,
          spread: o.spread,
          homeSpreadPrice: o.homeSpreadPrice,
          awaySpreadPrice: o.awaySpreadPrice,
          total: o.total,
          overPrice: o.overPrice,
          underPrice: o.underPrice,
        })),
        context,
      });
    }

    const scoredPicks = scoreGames(oddsInputs, fetchedAt);
    let picksGenerated = 0;
    const publishedGameIds = new Set<string>();
    const evaluatedPickGameIds = new Set<string>();

    // WP-0 hard write gate: DB game id -> kickoff, so the future-pick receipt
    // rule can prove the Q3a historical exemption per row.
    const kickoffByGameId = new Map<string, Date>();
    for (const g of normalizedGames) {
      const rec = gameRecords[g.externalId];
      if (rec) kickoffByGameId.set(rec.id, g.commenceTime);
    }

    for (const pick of scoredPicks) {
      // Fixture guard (C-111): no pick is created or refreshed for a game the
      // day's ESPN scoreboard did not confirm, whatever the scorer emitted.
      // C-299: this same membership test now also carries the kickoff
      // invariant. A game already under way never enters confirmedGameIds, so
      // this one line refuses the create, the PENDING refresh of selection /
      // line / confidence / factorBreakdown, AND the receipt mint below.
      if (!confirmedGameIds.has(pick.gameId)) continue;
      // Fields refreshed on every cycle (confidence, grade, market depth).
      // result, settledAt: intentionally absent — never overwritten by refresh.
      // ingestionRunId: intentionally absent from update — preserves creation run ID.
      //
      // selection / line / reasoning / reasoningShort are NOT here. Those four
      // are the published bet, and settlement grades the write-once lock, so
      // refreshing them published a bet we do not grade. See publishedTerms below.
      const dynCtx = dynamicContexts.get(pick.gameId);
      const situationalReading = dynCtx?.situationalReading;

      const pickUpdateData = {
        confidence: pick.confidence,
        edgeScore: pick.edgeScore,
        consensusPct: pick.consensusPct,
        bookmakerCount: pick.bookmakerCount,
        tier: pick.tier,
        pickGrade: pick.pickGrade,
        riskLevel: pick.riskLevel,
        factorBreakdown: {
          ...JSON.parse(JSON.stringify(pick.factorBreakdown || {})),
          ...(situationalReading
            ? {
                situationalReading: {
                  reasoningTrace: situationalReading.reasoningTrace,
                  corpusSituationalShift: situationalReading.corpusSituationalShift,
                  mindEvaluation: {
                    applicablePrinciples: situationalReading.mindEvaluation?.applicablePrinciples ?? [],
                    situationalPick: situationalReading.mindEvaluation?.situationalPick,
                    sameGameParlay: situationalReading.mindEvaluation?.sameGameParlay,
                  },
                  olContinuityDelta: dynCtx?.gameContext.olContinuityDelta ?? 0,
                  dlContinuityDelta: dynCtx?.gameContext.dlContinuityDelta ?? 0,
                  dbContinuityDelta: dynCtx?.gameContext.dbContinuityDelta ?? 0,
                  dlContinuityScore: dynCtx?.gameContext.dlContinuityScore,
                  dbContinuityScore: dynCtx?.gameContext.dbContinuityScore,
                  injuryEvidence: dynCtx?.playerAvailabilityEvidence,
                  weather: dynCtx?.weatherReading,
                },
              }
            : {}),
        },
        modelVersion: pick.modelVersion,
        dataFreshnessAt: pick.dataFreshnessAt,
      };

      // The PUBLISHED BET TERMS — write-once at creation, exactly like the CLV
      // lock they are minted alongside.
      //
      // Settlement grades SPREAD/TOTAL against `clvLockLine` (selectGradingLine),
      // which is create-only. When these four drifted on every refresh, the row
      // the customer read stopped being the row we graded:
      //
      //   Tue: created at consensus -3.0 → clvLockLine = -3.0, card "Chiefs -3.0"
      //   Thu: consensus moves to -4.5  → card now "Chiefs -4.5", line = -4.5,
      //                                    lock still -3.0
      //   Chiefs win by 4 → graded at -3.0 = WIN; every customer who opened
      //   /picks after Thursday saw -4.5 and lost.
      //
      // Freezing here fixes every surface at once. Confidence, grade, market
      // depth, factor trail and freshness still refresh: freezing the bet is
      // not freezing the row.
      const publishedTerms = {
        selection: pick.selection,
        line: pick.line,
        reasoning: pick.reasoning || situationalReading?.reasoningTrace || "",
        reasoningShort: pick.reasoningShort || (situationalReading ? `Lean: ${situationalReading.mindEvaluation?.situationalPick?.selection || pick.selection}` : ""),
      };

      // Featured promotion gate: only auto-promote when explicitly enabled.
      // In bootstrap mode, no pick is featured — grades are uncalibrated.
      // The pick-quality half now lives in `isFeaturedPromotionEligible`
      // (@sports/types), which carries the reachability caveat: the grades it
      // requires sit above the Edge Index's honest-market ceiling, so on a
      // correctly priced market this half is unsatisfiable. That is asserted,
      // not assumed — see grade-ladder-reachability.test.ts.
      const isFeatured =
        gates.canPromoteFeaturedPicks && isFeaturedPromotionEligible(pick);

      // A SETTLED pick is frozen: once it has a WIN/LOSS/PUSH result, the
      // refresh cycle must never rewrite its selection/line/confidence/grade/
      // reasoning, or the published track record stops matching the line it
      // was graded on (and calibration is corrupted). Settlement is the only
      // writer for settled rows. We can't express "update only if PENDING" in
      // a unique-key upsert, so check first and skip the rewrite when settled.
      const existingPick = await db.pick.findUnique({
        where: { gameId_pickType: { gameId: pick.gameId, pickType: pick.pickType } },
        select: { id: true, result: true, selection: true, isPublished: true, line: true },
      });

      const isPublic = gates.canExposePublicPicks;

      // Honor the commit-reveal integrity gate (GAP-23) when publicly committing picks
      if (isPublic) {
        publicCommitPick(
          {
            pickId: `${pick.gameId}_${pick.pickType}`,
            sport: sport.key,
            market: pick.pickType,
            selection: pick.selection,
            modelVersion: CANONICAL_MODEL_VERSION,
            committedAt: new Date().toISOString(),
            line: String(pick.line),
            edgeIndex: String(pick.edgeScore),
          },
          run.id,
          process.env,
        );
      }

      const pubDecision = evaluatePublication();
      const futureDecision = evaluateFuturePickPublication({
        factorBreakdown: pick.factorBreakdown,
        generatedAt: new Date(),
        gameDataFreshnessAt: pick.dataFreshnessAt,
        gameCommenceTime: kickoffByGameId.get(pick.gameId),
      });
      const createIsPublished =
        isPublic === true &&
        publicationAllowed() &&
        pubDecision.allowed &&
        futurePickPublishable({
          factorBreakdown: pick.factorBreakdown,
          generatedAt: new Date(),
          gameDataFreshnessAt: pick.dataFreshnessAt,
          gameCommenceTime: kickoffByGameId.get(pick.gameId),
        }) &&
        futureDecision.allowed;

      // The CREATE payload — shared by both fresh-mint paths below: the normal
      // empty-slot create, and the supersede create (an unpublished PENDING
      // slot-holder was voided through the settlement outbox and the slot is
      // free again). Identical fields either way: a fresh mint is a fresh mint,
      // with origin fields and write-once locks created exactly once.
      const createPickData = {
        gameId: pick.gameId,
        pickType: pick.pickType,
        ingestionRunId: run.id,
        isBootstrap,
        isFeatured,
        // Publication is FAIL-CLOSED. A pick is public only when the existing
        // gate says yes AND the publication gate says yes. The gate requires
        // PUBLIC_PICKS_ENABLED === "true", a sealed pregame verdict for this
        // game, and a passed walk-forward emission gate. The emission gate
        // reads passed:false today, so this is false in production until the
        // owner opens it. Previously this line omitted the flag entirely and
        // the schema default (true) published every pick.
        isPublished: createIsPublished,
        // CLV lock snapshot — the line/price we ACTUALLY published at, captured
        // once at creation. Absent from the updateMany above, so the refresh
        // cycle can never overwrite it. `Pick.line` is now frozen alongside it
        // (see publishedTerms), so the two agree for the row's whole life.
        // Moneyline `pick.line` holds the American price; spread/total `pick.line`
        // holds the points line. Graded against the closing line at settlement.
        clvLockLine: pick.pickType === "MONEYLINE" ? null : pick.line,
        clvLockPrice: pick.pickType === "MONEYLINE" ? Math.round(pick.line) : null,
        // Book-line dispersion at lock — the CLV decomposition's liquidity
        // regressor, captured write-once (absent from updateMany, like the
        // CLV lock). For MONEYLINE this resolves to the PUBLISHED side (home vs
        // away) via the canonical selectionIsHomeSide, so an away-ML pick
        // locks the away side's disagreement. null when <2 books quoted the
        // relevant side at publish.
        bookDisagreementAtLock: bookDisagreementForPick(
          pick,
          dispersionByGame.get(pick.gameId),
        ),
        ...pickUpdateData,
        // Minted in the same write as clvLockLine above, from the same
        // `pick.line`, so display == lock == graded line from birth.
        ...publishedTerms,
      };

      let upsertedPick: { id: string };
      let persistedIsPublished = createPickData.isPublished;
      if (
        existingPick &&
        existingPick.result === "PENDING" &&
        existingPick.isPublished === false
      ) {
        // SUPERSEDE — the slot is held by a row the stale-pick policy set
        // isPublished=false on. See supersede-unpublished-pick.ts for the full
        // lifecycle: unpublish is never undone by design, the refresh never
        // re-publishes, and the unique (gameId, pickType) slot would block
        // every future mint for this game and market forever — the measured
        // cause of zero NFL Week 3 2026 spreads/totals on the board while all
        // three scoring gates passed on every game. Void the invisible row
        // through the settlement outbox (its terminus was already VOID via the
        // zero-sit lane at kickoff+24h; this only moves that void earlier and
        // records the accurate cause), then mint the fresh, fully gated pick
        // with a new CLV lock at the current line.
        //
        // A PUBLISHED row never reaches this branch: the side-flip freeze, the
        // write-once bet terms and the settled-frozen rule below apply to it in
        // full. The stale-pick policy itself is unchanged.
        const superseded = await supersedeUnpublishedPendingPick(db, {
          pickId: existingPick.id,
          gameId: pick.gameId,
          sportKey: sport.key,
          pickType: pick.pickType,
          supersededSelection: existingPick.selection,
          supersededBySelection: pick.selection,
        });
        if (superseded) {
          try {
            upsertedPick = await db.pick.create({ data: createPickData });
          } catch (createErr) {
            // Postgres @@unique([gameId, pickType]) prevents duplicate (gameId, pickType)
            // even after voiding. Reuse the slot by updating the superseded row.
            upsertedPick = await db.pick.update({
              where: { id: existingPick.id },
              data: {
                ...createPickData,
                ...publishedTerms,
                result: "PENDING",
                // Same gated flag as the create path — never a hardcoded true
                // (WP-0 hard write gate: the supersede fallback is a mint too).
                isPublished: createPickData.isPublished,
              },
            });
          }
          persistedIsPublished = createPickData.isPublished;
        } else {
          // Lost the race: the row left the PENDING+unpublished state before
          // our scoped void could take it — a settle/void lane now owns it and
          // it is frozen exactly like the settled branch below. Nothing here
          // creates against a row we did not just free.
          console.warn(
            `${logPrefix} supersede lost race: ${sport.key} ${pick.pickType} ` +
              `slot "${existingPick.selection}" left PENDING+unpublished before ` +
              `the void; keeping it this cycle`
          );
          upsertedPick = { id: existingPick.id };
          persistedIsPublished = existingPick.isPublished;
        }
      } else if (existingPick && existingPick.result !== "PENDING") {
        // Frozen — leave the settled pick exactly as graded.
        upsertedPick = { id: existingPick.id };
        persistedIsPublished = existingPick.isPublished;
      } else if (
        existingPick &&
        pickSelectionSide(pick.pickType, existingPick.selection) !==
          pickSelectionSide(pick.pickType, pick.selection)
      ) {
        // SIDE FLIP — the model now prefers the OTHER side of this market.
        // The published pick's identity is its side: its CLV lock (create-only)
        // and proof receipt (immutable) were minted for the ORIGINAL side, so
        // rewriting selection/line here would grade the customer-visible pick
        // against the other side's locked numbers — fabricated CLV, wrong-line
        // settlement, and a receipt that provably mismatches the display. Keep
        // the pick exactly as published; surface the flip for the operator.
        console.warn(
          `${logPrefix} SIDE FLIP frozen: ${sport.key} ${pick.pickType} kept ` +
            `"${existingPick.selection}" (model now prefers "${pick.selection}"). ` +
            "Published picks are never silently reversed."
        );
        upsertedPick = { id: existingPick.id };
        persistedIsPublished = existingPick.isPublished;
      } else {
        // Race-safe upsert (GSE-SEC-043): scope the UPDATE to result:"PENDING"
        // so a concurrent settle cannot have its freshly-graded result overwritten
        // by this refresh cycle. Matches the updateMany pattern in
        // settle-sport.ts and free-settlement-runner.ts; the create half is
        // unchanged.
        const updated = await db.pick.updateMany({
          where: {
            gameId: pick.gameId,
            pickType: pick.pickType,
            result: "PENDING",
          },
          data: {
            ...pickUpdateData,
            // Re-evaluate featured status on each refresh when promotion is enabled.
            isFeatured,
            // publishedTerms are deliberately NOT here. A row created BEFORE this
            // change can already carry a selection/line that drifted off its
            // write-once clvLockLine. Freezing stops the drift going forward;
            // retro-correcting those rows is a deliberate backfill, not a
            // refresh-cycle side effect.
          },
        });

        if (updated.count > 0) {
          // Updated an existing PENDING pick — resolve its id for the snapshot
          // below. existingPick came from the findUnique above; if a concurrent
          // refresh created the row between findUnique and updateMany, re-fetch.
          if (existingPick) {
            upsertedPick = { id: existingPick.id };
            persistedIsPublished = existingPick.isPublished;
          } else {
            const refetched = await db.pick.findUnique({
              where: {
                gameId_pickType: {
                  gameId: pick.gameId,
                  pickType: pick.pickType,
                },
              },
              select: { id: true, isPublished: true },
            });
            upsertedPick = { id: refetched!.id };
            persistedIsPublished = refetched?.isPublished ?? false;
          }
        } else if (existingPick && existingPick.result !== "PENDING") {
          // Frozen by settlement between our findUnique and here — leave it graded.
          // (The skip at the top of the loop handles the common path; this guards the race.)
          upsertedPick = { id: existingPick.id };
          persistedIsPublished = existingPick.isPublished;
        } else {
          // No existing PENDING pick — create one. Create sets origin fields
          // (ingestionRunId, isBootstrap, isFeatured) and write-once locks.
          upsertedPick = await db.pick.create({ data: createPickData });
          persistedIsPublished = createPickData.isPublished;
        }
      }
      picksGenerated++;
      if (persistedIsPublished === true) {
        publishedGameIds.add(pick.gameId);
        gateDecisionsToPersist.push({
          gameId: pick.gameId,
          pickId: upsertedPick.id,
          status: "PUBLISHED",
          reasonCode: "PUBLISHED",
          reason: `Published ${pick.pickType} pick (${pick.selection} ${pick.line > 0 ? `+${pick.line}` : pick.line}) with confidence ${pick.confidence}`,
          confidence: pick.confidence,
          edgeIndex: pick.edgeScore,
          modelVersion: pick.modelVersion,
          isBootstrap,
          evaluatedAt: fetchedAt,
          evidenceRefs: {
            pickType: pick.pickType,
            selection: pick.selection,
            line: pick.line,
            bookmakerCount: pick.bookmakerCount,
            pickGrade: pick.pickGrade,
            isPublished: true,
          },
        });
      } else {
        evaluatedPickGameIds.add(pick.gameId);
        const blockedBy = [
          ...(isPublic !== true ? ["PUBLIC_PICKS_ENABLED gate closed"] : []),
          ...pubDecision.blockedBy,
          ...futureDecision.blockedBy,
        ];
        gateDecisionsToPersist.push({
          gameId: pick.gameId,
          pickId: upsertedPick.id,
          status: "GATED",
          reasonCode: "PUBLICATION_GATE_HELD",
          reason: `Pick held unpublished (${pick.pickType} ${pick.selection}): ${blockedBy.join("; ") || "publication gate closed"}`.slice(0, 240),
          confidence: pick.confidence,
          edgeIndex: pick.edgeScore,
          modelVersion: pick.modelVersion,
          isBootstrap,
          evaluatedAt: fetchedAt,
          evidenceRefs: {
            pickType: pick.pickType,
            selection: pick.selection,
            line: pick.line,
            bookmakerCount: pick.bookmakerCount,
            pickGrade: pick.pickGrade,
            isPublished: false,
            blockedBy,
          },
        });
      }

      // Capture PickSignalSnapshot — immutable record of signal state at prediction time.
      // Created ONCE (update:{} ensures existing snapshots are never overwritten).
      // This is the foundation for future outcome-anchored calibration:
      // "Given these signals at prediction time, what was the real win rate?"
      try {
        const oddsInputForPick = oddsInputs.find((o) => o.gameId === pick.gameId);
        const snapshotData = buildPickSignalSnapshot(
          upsertedPick.id,
          pick,
          oddsInputForPick?.context,
          isBootstrap,
          // usedDerivedHistory = gate was on AND at least one canonical ATS signal was non-null
          gates.canUseDerivedHistory && (
            oddsInputForPick?.context?.homeAtsForm != null ||
            oddsInputForPick?.context?.awayAtsForm != null ||
            oddsInputForPick?.context?.headToHeadForm != null
          ),
        );
        await db.pickSignalSnapshot.upsert({
          where: { pickId: upsertedPick.id },
          create: snapshotData,
          update: {}, // immutable — never overwrite an existing snapshot
        });
      } catch (snapErr) {
        // Non-fatal: snapshot failure must never kill a pick
        console.warn(
          `${logPrefix} Snapshot capture failed for pick ${upsertedPick.id}: ` +
          `${snapErr instanceof Error ? snapErr.message : snapErr}`
        );
      }

      // Freeze a tamper-evident proof receipt — the pre-result, pre-kickoff commitment
      // to exactly what we claimed. Created ONCE (update:{}), never overwritten. Mints
      // only with HONEST inputs: a real devigged market fair prob + the labeled
      // confidence heuristic, plus the independent model probability when one exists
      // (never confidence/100 — see modelProbForReceipt). Non-fatal — a receipt failure
      // must never block a pick.
      //
      // P0-2 write-guard (launch audit 2026-09-08): entryOdds must be a plausible
      // American price (|odds| >= 100). The old `entryOdds !== 0` check let a
      // non-MONEYLINE pick's raw spread/total line (e.g. -3.5) slip through the
      // Math.round(pick.line) fallback as a "price" — 199 frozen rows were poisoned
      // this way. isPlausibleEntryOdds rejects such mints at write time; frozen rows
      // are immutable, so prevention is the only cure.
      try {
        const entryOdds = pick.entryPrice ?? (pick.pickType === "MONEYLINE" ? Math.round(pick.line) : null);
        if (
          typeof pick.marketFairProb === "number" &&
          pick.marketFairProb > 0 &&
          pick.marketFairProb < 1 &&
          isPlausibleEntryOdds(entryOdds)
        ) {
          const receipt = buildPickProofReceipt(
            {
              pickId: upsertedPick.id,
              gameId: pick.gameId,
              selection: pick.selection,
              pickType: pick.pickType,
              line: pick.line,
              entryOdds,
              marketFairProb: pick.marketFairProb,
              // Name the de-vig that produced the committed number (v5.2.8
              // Phase 2). Additive: it only appears in receipts minted from
              // here on, and an older receipt still verifies against its own
              // stored payload, where an absent tag commits as "none".
              marketFairMethodTag: MARKET_FAIR_METHOD_TAG,
              confidence: pick.confidence,
              edgeScore: pick.edgeScore,
              // The REAL model probability — the independent blend from estimators
              // that never saw the book (Skellam cover for SPREAD, Poisson/Elo/
              // Dixon-Coles/Kalshi for MONEYLINE). This was hardcoded `null`, so all
              // 2,213 frozen receipts committed "none" and Brier/ECE could never be
              // computed: the consumers (clv-report.mjs, db-calibration-pull.cjs)
              // were already built and starved. Never confidence/100 — modelProbForReceipt
              // returns null (-> commits "none") whenever no honest estimate exists.
              modelProb: modelProbForReceipt(pick),
              modelVersion: pick.modelVersion,
              asOf: pick.dataFreshnessAt.toISOString(),
              // Explicit null commits featureHash=none. Omitting the key would
              // leave new receipts indistinguishable from pre-field receipts.
              // There is no feature vector on this mint yet, so none is the
              // honest seal. A later vector must be a sha256, not a label.
              featureHash: null,
            },
            sha256Hex,
          );
          await db.pickProofReceipt.upsert({
            where: { pickId: upsertedPick.id },
            create: {
              pickId: receipt.pickId,
              payload: receipt.payload,
              contentHash: receipt.contentHash,
              marketFairProb: receipt.fields.marketFairProb,
              confidence: receipt.fields.confidence,
              edgeScore: receipt.fields.edgeScore,
              modelProb: receipt.fields.modelProb ?? null,
              entryOdds: receipt.fields.entryOdds,
              line: receipt.fields.line,
              modelVersion: receipt.fields.modelVersion,
              asOf: new Date(receipt.fields.asOf),
            },
            update: {}, // immutable — a frozen receipt is never rewritten
          });

          // Glass Ledger chain append (F-9 / B-6a). Default OFF — zero DB
          // when LEDGER_CHAIN_ENABLED is not the literal "true". Fail-open:
          // a chain skip must never block the receipt or the pick.
          if (isLedgerChainEnabled()) {
            try {
              const priceDecimal = americanToDecimalOrNull(entryOdds);
              const kickoff = oddsInputs.find((o) => o.gameId === pick.gameId)?.commenceTime;
              const decisionAt = pick.dataFreshnessAt;
              if (priceDecimal && kickoff && decisionAt) {
                const chained = await appendPickToChain(db, {
                  pickId: upsertedPick.id,
                  sport: sport.name,
                  market: String(pick.pickType),
                  selection: pick.selection,
                  priceDecimal,
                  book: "consensus",
                  decisionAt: new Date(decisionAt).toISOString(),
                  kickoffAt: new Date(kickoff).toISOString(),
                  modelVersion: pick.modelVersion,
                  featureSnapshotHash: receipt.contentHash,
                });
                if (!chained.ok && chained.skipped !== "already_present" && chained.skipped !== "flag_off") {
                  console.warn(
                    `${logPrefix} Ledger chain pick-append skipped for ${upsertedPick.id}: ` +
                      `${chained.skipped}${chained.message ? ` (${chained.message})` : ""}`,
                  );
                }
              }
            } catch (chainErr) {
              console.warn(
                `${logPrefix} Ledger chain pick-append failed for pick ${upsertedPick.id}: ` +
                  `${chainErr instanceof Error ? chainErr.message : chainErr}`,
              );
            }
          }
        }
      } catch (receiptErr) {
        // Non-fatal: proof-receipt failure must never kill a pick
        console.warn(
          `${logPrefix} Proof receipt mint failed for pick ${upsertedPick.id}: ` +
          `${receiptErr instanceof Error ? receiptErr.message : receiptErr}`
        );
      }
    }

    // Record audit decisions for games evaluated in oddsInputs that produced no pick decision
    for (const input of oddsInputs) {
      if (!publishedGameIds.has(input.gameId) && !evaluatedPickGameIds.has(input.gameId)) {
        const isThin = (input.bookmakerOdds?.length ?? 0) < 2;
        gateDecisionsToPersist.push({
          gameId: input.gameId,
          pickId: null,
          status: "GATED",
          reasonCode: isThin ? "INSUFFICIENT_BOOKMAKERS" : "NO_CONVICTION_EDGE",
          reason: isThin
            ? "Insufficient independent price discovery across reference feeds"
            : "Line within market efficiency band; model conviction below publishing threshold",
          confidence: null,
          edgeIndex: null,
          modelVersion: CANONICAL_MODEL_VERSION,
          isBootstrap,
          evaluatedAt: fetchedAt,
          evidenceRefs: {
            bookmakerCount: input.bookmakerOdds?.length ?? 0,
            markets: Array.from(new Set(input.bookmakerOdds?.map((o) => o.market) ?? [])),
          },
        });
      }
    }

    // Persist immutable gate decisions audit trail (GSE-GATE-094 recovery)
    let gateDecisionsAttempted = gateDecisionsToPersist.length;
    let gateDecisionsLost = 0;
    try {
      const gateDecisionResult = await persistGateDecisions(gateDecisionsToPersist);
      gateDecisionsAttempted = gateDecisionResult.attempted;
      if (gateDecisionResult.error) {
        gateDecisionsLost = Math.max(0, gateDecisionsAttempted - gateDecisionResult.persisted);
      }
    } catch {
      gateDecisionsLost = gateDecisionsAttempted;
    }

    await db.ingestionRun.update({
      where: { id: run.id },
      data: {
        status: "SUCCESS",
        gamesUpserted: Object.keys(gameRecords).length,
        oddsInserted,
        completedAt: new Date(),
      },
    });

    console.log(
      `${logPrefix} ${sport.key}: ${Object.keys(gameRecords).length} games, ` +
      `${oddsInserted} odds, ${picksGenerated} picks (bootstrap=${isBootstrap})` +
      (fixtureUnconfirmed > 0 ? ` fixtureUnconfirmed=${fixtureUnconfirmed}` : "") +
      (skippedInPlay > 0 ? ` skippedInPlay=${skippedInPlay}` : "") +
      (skippedUnchangedGames > 0 ? ` skippedUnchangedGames=${skippedUnchangedGames}` : "") +
      ` gate_decisions_lost=${gateDecisionsLost}/${gateDecisionsAttempted}`
    );

    const emptyNote =
      oddsInserted === 0 && Object.keys(gameRecords).length === 0
        ? events.length === 0
          ? `no_events via ${oddsProviderTag}` +
            (rundownAttemptNote ? ` (${rundownAttemptNote})` : "") +
            (espnAttemptNote ? ` [${espnAttemptNote}]` : "")
          : "no_games_after_normalize"
        : oddsInserted === 0
          ? (skippedUnchangedGames > 0 ? undefined : "odds_zero_after_insert_path")
          : undefined;
    return {
      sport: sport.key,
      status: "success",
      games: Object.keys(gameRecords).length,
      picks: picksGenerated,
      oddsInserted,
      provider: oddsProviderTag,
      eventsCount: events.length,
      // The fixture-scoreboard failure is the fail-closed reason for zero
      // picks; it must stay observable even when the cycle also inserted no
      // odds (an emptiness note would otherwise mask why picks were withheld).
      note: fixtureNote ?? emptyNote,
      skippedInPlay,
      skippedUnchangedGames,
      ...paidAccounting(),
      lineSnapshotsPersisted,
      lineArchiveErrors,
    };
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    console.error(`${logPrefix} ${sport.key} failed: ${message}`);
    // The database that failed the body is the one most likely to fail THIS
    // write too. Unguarded it throws, and the throw skips the owner alert and
    // the failed envelope below — losing the failure record precisely when the
    // outage is real. Record what we can, then keep going.
    try {
      await db.ingestionRun.update({
        where: { id: run.id },
        data: { status: "FAILED", errorMessage: message, completedAt: new Date() },
      });
    } catch (recordErr) {
      console.error(
        `${logPrefix} ${sport.key}: FAILED run not recorded (database unreachable) — ` +
          `${recordErr instanceof Error ? recordErr.message : String(recordErr)}`,
      );
    }
    // Push the failure to the owner's phone (free Telegram bot; no-op until
    // TELEGRAM_BOT_TOKEN/CHAT_ID are set; never throws, never blocks).
    await notifyOwner(
      `GSE ingestion FAILED\nsport: ${sport.key}\n${message}`,
    );
    return {
      sport: sport.key,
      status: "failed",
      games: 0,
      picks: 0,
      oddsInserted: 0,
      eventsCount: 0,
      error: message,
      skippedInPlay: 0,
      // A run that fails after a paid response still spent the credits and
      // still saw the vendor's headers; the caller's governor needs both.
      ...paidAccounting(),
    };
  }
}
