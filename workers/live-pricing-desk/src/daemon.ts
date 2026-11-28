import {
  assertVenueCleared,
  type ClassifiedVenueQuote,
  joinCrossVenueQuotes,
  type RawVenueQuote,
} from "./fixture-key";
import {
  type BreakingInjuryAlert,
  evaluatePollingWindow,
  type PollingWindowEvaluation,
  type ScheduledFixture,
} from "./injury-trigger";
import {
  bakerMcHaleShrunkenKelly,
  type BakerMcHaleKellyResult,
  DEFAULT_KELLY_FRACTION,
  DEFAULT_PROB_STD_ERR,
  type DevigResult,
  MAX_BANKROLL_FRACTION_CEILING,
  multiplicativeDevig,
  powerDevig,
  resolveQuoteOdds,
  shinDevig,
} from "./pricing-math";

export type DevigMethod = "power" | "shin" | "multiplicative";

export interface LivePricingDeskConfig {
  bankrollUsd?: number;
  kellyFraction?: number;
  maxBankrollFraction?: number;
  defaultLimitUsd?: number;
  defaultProbStdErr?: number;
  devigMethod?: DevigMethod;
  minEdgeBps?: number;
  /** Maximum unquarantined probability edge in bps vs Pinnacle sharp fair prob (default 1200 = 12.0% AGENTS.md Edge Quarantine). */
  maxProbEdgeBps?: number;
  alertCooldownMs?: number;
  webhookUrl?: string;
  webhookFetch?: typeof fetch;
}

export interface DaemonTickSnapshot {
  nowUtc: string | Date;
  fixtures: ScheduledFixture[];
  quotes: RawVenueQuote[];
  injuryAlerts?: BreakingInjuryAlert[];
}

export interface ClvSnapshot {
  snapshotId: string;
  recordedAtUtc: string;
  fixtureKey: string;
  marketKey: string;
  lineKey: string;
  selectionKey: string;
  venue: string;
  takenDecimalOdds: number;
  takenImpliedProb: number;
  sharpFairProb: number;
  clvBps: number;
  probEdgeBps: number;
}

export interface AlertWebhookPayload {
  eventType: "GSE_LIVE_PRICING_EDGE";
  generatedAtUtc: string;
  dedupKey: string;
  fixtureKey: string;
  league: string;
  marketKey: string;
  lineKey: string;
  line: number | null;
  selectionKey: string;
  venue: string;
  cleared: true;
  complianceHold: false;
  sharpSource: "pinnacle";
  devigMethod: DevigMethod;
  sharpFairProb: number;
  targetImpliedProb: number;
  targetDecimalOdds: number;
  targetAmericanOdds: number;
  edgeBps: number;
  probEdgeBps: number;
  kellySizing: BakerMcHaleKellyResult;
  pollingMode: "hot" | "baseline";
  pollingTriggers: string[];
}

export interface WebhookDispatchSummary {
  dispatched: boolean;
  attempted: boolean;
  statusCode?: number;
  payloadCount: number;
  reason?: string;
  error?: string;
}

export interface DaemonTickResult {
  tickAtUtc: string;
  pollingWindow: PollingWindowEvaluation;
  joinedMarketsCount: number;
  complianceHeldCount: number;
  complianceHeldVenues: string[];
  edgesEvaluated: number;
  emittedAlerts: AlertWebhookPayload[];
  dedupedAlertsCount: number;
  clvSnapshotsRecorded: number;
  webhookDispatch: WebhookDispatchSummary;
}

/**
 * Computes Closing Line Value in basis points:
 *   round((sharpFairProb * takenDecimalOdds - 1) * 10_000)
 * Positive values indicate beating the sharp de-vigged fair price.
 */
export function computeClvBps(
  takenDecimalOdds: number,
  sharpFairProb: number,
): number {
  if (!Number.isFinite(takenDecimalOdds) || takenDecimalOdds <= 1) {
    throw new Error(`Invalid takenDecimalOdds: ${takenDecimalOdds}`);
  }
  if (!Number.isFinite(sharpFairProb) || sharpFairProb <= 0 || sharpFairProb >= 1) {
    throw new Error(`Invalid sharpFairProb: ${sharpFairProb}`);
  }
  return Math.round((sharpFairProb * takenDecimalOdds - 1) * 10_000);
}

function runDevig(method: DevigMethod, impliedProbs: number[]): DevigResult {
  switch (method) {
    case "power":
      return powerDevig(impliedProbs);
    case "shin":
      return shinDevig(impliedProbs);
    case "multiplicative":
      return multiplicativeDevig(impliedProbs);
  }
}

export class LivePricingDeskDaemon {
  private readonly bankrollUsd: number;
  private readonly kellyFraction: number;
  private readonly maxBankrollFraction: number;
  private readonly defaultLimitUsd: number;
  private readonly defaultProbStdErr: number;
  private readonly devigMethod: DevigMethod;
  private readonly minEdgeBps: number;
  private readonly maxProbEdgeBps: number;
  private readonly alertCooldownMs: number;
  private readonly webhookUrl?: string;
  private readonly webhookFetch?: typeof fetch;

  private readonly clvSnapshots: ClvSnapshot[] = [];
  private readonly lastAlertTimestampByKey = new Map<string, number>();

  constructor(config: LivePricingDeskConfig = {}) {
    this.bankrollUsd = config.bankrollUsd ?? 10_000;
    this.kellyFraction = config.kellyFraction ?? DEFAULT_KELLY_FRACTION;
    this.maxBankrollFraction =
      config.maxBankrollFraction ?? MAX_BANKROLL_FRACTION_CEILING;
    this.defaultLimitUsd = config.defaultLimitUsd ?? 250;
    this.defaultProbStdErr = config.defaultProbStdErr ?? DEFAULT_PROB_STD_ERR;
    this.devigMethod = config.devigMethod ?? "power";
    this.minEdgeBps = config.minEdgeBps ?? 150;
    this.maxProbEdgeBps = config.maxProbEdgeBps ?? 1_200;
    this.alertCooldownMs = config.alertCooldownMs ?? 120_000;
    const resolvedUrl =
      config.webhookUrl !== undefined
        ? config.webhookUrl
        : process.env.GSE_ALERT_WEBHOOK_URL;
    this.webhookUrl =
      resolvedUrl && resolvedUrl.trim().length > 0
        ? resolvedUrl.trim()
        : undefined;
    this.webhookFetch =
      config.webhookFetch ??
      (typeof globalThis.fetch === "function" ? globalThis.fetch : undefined);
  }

  public recordClvSnapshot(input: {
    recordedAtUtc: string;
    fixtureKey: string;
    marketKey: string;
    lineKey: string;
    selectionKey: string;
    venue: string;
    takenDecimalOdds: number;
    takenImpliedProb: number;
    sharpFairProb: number;
  }): ClvSnapshot {
    const clvBps = computeClvBps(input.takenDecimalOdds, input.sharpFairProb);
    const probEdgeBps = Math.round(
      (input.sharpFairProb - input.takenImpliedProb) * 10_000,
    );
    const snapshot: ClvSnapshot = {
      snapshotId: `${input.fixtureKey}|${input.marketKey}|${input.lineKey}|${input.selectionKey}|${input.venue}|${input.recordedAtUtc}`,
      recordedAtUtc: input.recordedAtUtc,
      fixtureKey: input.fixtureKey,
      marketKey: input.marketKey,
      lineKey: input.lineKey,
      selectionKey: input.selectionKey,
      venue: input.venue,
      takenDecimalOdds: input.takenDecimalOdds,
      takenImpliedProb: input.takenImpliedProb,
      sharpFairProb: input.sharpFairProb,
      clvBps,
      probEdgeBps,
    };
    this.clvSnapshots.push(snapshot);
    return snapshot;
  }

  public getClvSnapshots(): ClvSnapshot[] {
    return [...this.clvSnapshots];
  }

  public async dispatchAlerts(
    payloads: AlertWebhookPayload[],
  ): Promise<WebhookDispatchSummary> {
    if (payloads.length === 0) {
      return {
        dispatched: false,
        attempted: false,
        payloadCount: 0,
        reason: "NO_ALERTS",
      };
    }

    if (!this.webhookUrl) {
      return {
        dispatched: false,
        attempted: false,
        payloadCount: payloads.length,
        reason: "GSE_ALERT_WEBHOOK_URL_UNSET",
      };
    }

    if (!this.webhookFetch) {
      return {
        dispatched: false,
        attempted: false,
        payloadCount: payloads.length,
        reason: "FETCH_UNAVAILABLE",
      };
    }

    try {
      const response = await this.webhookFetch(this.webhookUrl, {
        method: "POST",
        headers: {
          "content-type": "application/json",
        },
        body: JSON.stringify({
          source: "gse-live-pricing-desk",
          count: payloads.length,
          alerts: payloads,
        }),
      });
      return {
        dispatched: response.ok,
        attempted: true,
        statusCode: response.status,
        payloadCount: payloads.length,
        reason: response.ok ? undefined : `HTTP_${response.status}`,
      };
    } catch (err) {
      return {
        dispatched: false,
        attempted: true,
        payloadCount: payloads.length,
        error: err instanceof Error ? err.message : String(err),
      };
    }
  }

  public async runTick(snapshot: DaemonTickSnapshot): Promise<DaemonTickResult> {
    const nowDate =
      snapshot.nowUtc instanceof Date
        ? snapshot.nowUtc
        : new Date(snapshot.nowUtc);
    if (Number.isNaN(nowDate.getTime())) {
      throw new Error(`Invalid tick nowUtc: ${String(snapshot.nowUtc)}`);
    }
    const tickAtUtc = nowDate.toISOString();
    const nowMs = nowDate.getTime();

    const pollingWindow = evaluatePollingWindow(
      nowDate,
      snapshot.fixtures,
      snapshot.injuryAlerts ?? [],
    );

    const joined = joinCrossVenueQuotes(snapshot.quotes);
    const emittedAlerts: AlertWebhookPayload[] = [];
    let dedupedAlertsCount = 0;
    let edgesEvaluated = 0;
    let clvSnapshotsRecorded = 0;

    for (const market of joined.markets) {
      const selectionEntries = Object.entries(market.quotesBySelection).sort(
        ([a], [b]) => a.localeCompare(b),
      );

      // Extract complete sharp Pinnacle board for this market bucket.
      const pinnaclePairs: Array<{
        selectionKey: string;
        quote: ClassifiedVenueQuote;
        impliedProb: number;
      }> = [];

      for (const [selectionKey, byVenue] of selectionEntries) {
        const pinny = byVenue["pinnacle"];
        if (!pinny) continue;
        assertVenueCleared({
          venueNormalized: pinny.venueNormalized,
          cleared: pinny.cleared,
          complianceHold: pinny.complianceHold,
          complianceReason: pinny.complianceReason,
        });
        const odds = resolveQuoteOdds(pinny);
        pinnaclePairs.push({
          selectionKey,
          quote: pinny,
          impliedProb: odds.impliedProb,
        });
      }

      // Require full sharp outcome vector (>= 2 sides matching available outcomes).
      if (
        pinnaclePairs.length < 2 ||
        pinnaclePairs.length !== selectionEntries.length
      ) {
        continue;
      }

      const devig = runDevig(
        this.devigMethod,
        pinnaclePairs.map((p) => p.impliedProb),
      );
      const sharpFairBySelection = new Map<string, number>();
      for (let i = 0; i < pinnaclePairs.length; i++) {
        const pair = pinnaclePairs[i];
        const fairProb = devig.fairProbs[i];
        if (pair && fairProb !== undefined) {
          sharpFairBySelection.set(pair.selectionKey, fairProb);
        }
      }

      // Compare all cleared non-Pinnacle target venues against Pinnacle de-vig fair.
      for (const [selectionKey, byVenue] of selectionEntries) {
        const sharpFairProb = sharpFairBySelection.get(selectionKey);
        if (sharpFairProb === undefined) continue;

        const venueEntries = Object.entries(byVenue).sort(([a], [b]) =>
          a.localeCompare(b),
        );

        for (const [venue, quote] of venueEntries) {
          if (venue === "pinnacle") continue;

          // Defense-in-depth compliance gate before pricing/dispatch.
          assertVenueCleared({
            venueNormalized: quote.venueNormalized,
            cleared: quote.cleared,
            complianceHold: quote.complianceHold,
            complianceReason: quote.complianceReason,
          });

          const targetOdds = resolveQuoteOdds(quote);
          edgesEvaluated++;

          const clvSnap = this.recordClvSnapshot({
            recordedAtUtc: tickAtUtc,
            fixtureKey: market.fixtureKey,
            marketKey: market.marketKey,
            lineKey: market.lineKey,
            selectionKey,
            venue,
            takenDecimalOdds: targetOdds.decimalOdds,
            takenImpliedProb: targetOdds.impliedProb,
            sharpFairProb,
          });
          clvSnapshotsRecorded++;

          if (
            clvSnap.clvBps < this.minEdgeBps ||
            sharpFairProb <= targetOdds.impliedProb ||
            clvSnap.probEdgeBps > this.maxProbEdgeBps
          ) {
            continue;
          }

          const kellySizing = bakerMcHaleShrunkenKelly({
            fairProb: sharpFairProb,
            decimalOdds: targetOdds.decimalOdds,
            bankrollUsd: this.bankrollUsd,
            limitUsd: quote.limitUsd ?? this.defaultLimitUsd,
            probStdErr: this.defaultProbStdErr,
            kellyFraction: this.kellyFraction,
            maxBankrollFraction: this.maxBankrollFraction,
          });

          if (kellySizing.stakeUsd <= 0) {
            continue;
          }

          const dedupKey = `${market.fixtureKey}|${market.marketKey}|${market.lineKey}|${selectionKey}|${venue}`;
          const lastSentMs = this.lastAlertTimestampByKey.get(dedupKey);
          if (
            lastSentMs !== undefined &&
            nowMs - lastSentMs < this.alertCooldownMs
          ) {
            dedupedAlertsCount++;
            continue;
          }

          this.lastAlertTimestampByKey.set(dedupKey, nowMs);

          const selectionLine =
            market.line === null
              ? null
              : (market.marketKey === "spread" || market.marketKey.endsWith("_spread")) &&
                  selectionKey === market.awayIso
                ? Object.is(-market.line, -0)
                  ? 0
                  : -market.line
                : market.line;

          emittedAlerts.push({
            eventType: "GSE_LIVE_PRICING_EDGE",
            generatedAtUtc: tickAtUtc,
            dedupKey,
            fixtureKey: market.fixtureKey,
            league: market.league,
            marketKey: market.marketKey,
            lineKey: market.lineKey,
            line: selectionLine,
            selectionKey,
            venue,
            cleared: true,
            complianceHold: false,
            sharpSource: "pinnacle",
            devigMethod: this.devigMethod,
            sharpFairProb,
            targetImpliedProb: targetOdds.impliedProb,
            targetDecimalOdds: targetOdds.decimalOdds,
            targetAmericanOdds: targetOdds.americanOdds,
            edgeBps: clvSnap.clvBps,
            probEdgeBps: clvSnap.probEdgeBps,
            kellySizing,
            pollingMode: pollingWindow.mode,
            pollingTriggers: pollingWindow.triggers,
          });
        }
      }
    }

    const webhookDispatch = await this.dispatchAlerts(emittedAlerts);

    return {
      tickAtUtc,
      pollingWindow,
      joinedMarketsCount: joined.markets.length,
      complianceHeldCount: joined.complianceHeld.length,
      complianceHeldVenues: Array.from(
        new Set(joined.complianceHeld.map((q) => q.venueNormalized)),
      ),
      edgesEvaluated,
      emittedAlerts,
      dedupedAlertsCount,
      clvSnapshotsRecorded,
      webhookDispatch,
    };
  }
}
