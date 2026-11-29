import http from "node:http";
import { afterEach, describe, expect, it } from "vitest";
import {
  assertVenueCleared,
  buildFixtureKey,
  classifyVenue,
  joinCrossVenueQuotes,
  normalizeTeamIso,
  parseFixtureKey,
  type RawVenueQuote,
} from "../fixture-key";
import {
  americanToDecimal,
  americanToImpliedProb,
  bakerMcHaleShrunkenKelly,
  decimalToAmerican,
  decimalToImpliedProb,
  impliedProbToAmerican,
  impliedProbToDecimal,
  multiplicativeDevig,
  powerDevig,
  shinDevig,
} from "../pricing-math";
import {
  BASELINE_POLL_INTERVAL_MS,
  evaluatePollingWindow,
  getEasternClock,
} from "../injury-trigger";
import { computeClvBps, LivePricingDeskDaemon } from "../daemon";

describe("fixture-key & cross-venue compliance joiner", () => {
  it("normalizes canonical fixtureKey across all 6 leagues and venue formats", () => {
    const pinnacleKey = buildFixtureKey({
      league: "NFL",
      startTimeUtc: "2026-11-29T18:00:00Z",
      awayTeam: "Kansas City Chiefs",
      homeTeam: "Baltimore Ravens",
    });
    const kalshiKey = buildFixtureKey({
      league: "nfl",
      startTimeUtc: "2026-11-29T13:00:00-05:00",
      awayTeam: "KXNFLGAME-26NOV29KCBAL-KC",
      homeTeam: "BAL (Ravens)",
    });
    const underdogKey = buildFixtureKey({
      league: "NFL",
      startTimeUtc: new Date("2026-11-29T18:00:00Z"),
      awayTeam: "Chiefs",
      homeTeam: "BLT",
    });

    expect(pinnacleKey).toBe("NFL|2026-11-29|KC|BAL");
    expect(kalshiKey).toBe(pinnacleKey);
    expect(underdogKey).toBe(pinnacleKey);
    expect(parseFixtureKey(pinnacleKey)).toEqual({
      fixtureKey: "NFL|2026-11-29|KC|BAL",
      league: "NFL",
      dateUtc: "2026-11-29",
      awayIso: "KC",
      homeIso: "BAL",
    });

    expect(
      buildFixtureKey({
        league: "NBA",
        startTimeUtc: "2026-12-01T00:30:00Z",
        awayTeam: "L.A. Lakers",
        homeTeam: "N.Y. Knicks",
      }),
    ).toBe("NBA|2026-12-01|LAL|NYK");

    expect(
      buildFixtureKey({
        league: "NHL",
        startTimeUtc: "2026-12-02T01:00:00Z",
        awayTeam: "St. Louis Blues",
        homeTeam: "Vegas Golden Knights",
      }),
    ).toBe("NHL|2026-12-02|STL|VGK");

    expect(
      buildFixtureKey({
        league: "MLB",
        startTimeUtc: "2026-07-04T17:05:00Z",
        awayTeam: "New York Yankees",
        homeTeam: "Boston Red Sox",
      }),
    ).toBe("MLB|2026-07-04|NYY|BOS");

    expect(
      buildFixtureKey({
        league: "NCAAF",
        startTimeUtc: "2026-11-28T17:00:00Z",
        awayTeam: "Michigan Wolverines",
        homeTeam: "Ohio State Buckeyes",
      }),
    ).toBe("NCAAF|2026-11-28|MICH|OSU");

    expect(
      buildFixtureKey({
        league: "NCAAB",
        startTimeUtc: "2026-03-20T23:10:00Z",
        awayTeam: "North Carolina Tar Heels",
        homeTeam: "Duke Blue Devils",
      }),
    ).toBe("NCAAB|2026-03-20|UNC|DUKE");

    expect(normalizeTeamIso("NFL", "Green Bay Packers")).toBe("GB");
  });

  it("joins quotes across all 9 cleared venues and strictly quarantines Polymarket", () => {
    const base = {
      league: "NFL",
      startTimeUtc: "2026-11-29T18:00:00Z",
      awayTeam: "Kansas City Chiefs",
      homeTeam: "Baltimore Ravens",
      marketType: "moneyline",
      timestampUtc: "2026-11-29T16:30:00Z",
    };

    const quotes: RawVenueQuote[] = [
      { ...base, venue: "pinnacle", selection: "Kansas City Chiefs", americanOdds: -125 },
      { ...base, venue: "pinnacle", selection: "Baltimore Ravens", americanOdds: 112 },
      { ...base, venue: "kalshi", selection: "KXNFLGAME-26NOV29KCBAL-KC", impliedProb: 0.52 },
      { ...base, venue: "underdog", selection: "KC", americanOdds: -115 },
      { ...base, venue: "draftkings", selection: "Chiefs", americanOdds: -110 },
      { ...base, venue: "fanduel", selection: "away", americanOdds: -112 },
      { ...base, venue: "betmgm", selection: "KC", americanOdds: -115 },
      { ...base, venue: "caesars", selection: "Kansas City", americanOdds: -118 },
      { ...base, venue: "ESPN Bet", selection: "KC", americanOdds: -115 },
      { ...base, venue: "Hard Rock Bet", selection: "KC", americanOdds: -120 },
      { ...base, venue: "polymarket", selection: "KC", impliedProb: 0.35 },
      { ...base, venue: "polymarket-gamma", selection: "BAL", impliedProb: 0.65 },
    ];

    const joined = joinCrossVenueQuotes(quotes);

    expect(joined.complianceHeld).toHaveLength(2);
    for (const held of joined.complianceHeld) {
      expect(held.venueNormalized).toBe("polymarket");
      expect(held.cleared).toBe(false);
      expect(held.complianceHold).toBe(true);
      expect(() =>
        assertVenueCleared({
          venueNormalized: held.venueNormalized,
          cleared: held.cleared,
          complianceHold: held.complianceHold,
          complianceReason: held.complianceReason,
        }),
      ).toThrow(/Compliance hold blocked/);
    }

    expect(joined.markets).toHaveLength(1);
    const market = joined.markets[0];
    expect(market).toBeDefined();
    expect(market?.fixtureKey).toBe("NFL|2026-11-29|KC|BAL");
    expect(market?.clearedQuotes).toHaveLength(10);

    const kcVenues = Object.keys(market?.quotesBySelection["KC"] ?? {});
    expect(kcVenues).toEqual(
      expect.arrayContaining([
        "pinnacle",
        "kalshi",
        "underdog",
        "draftkings",
        "fanduel",
        "betmgm",
        "caesars",
        "espnbet",
        "hardrock",
      ]),
    );
    expect(kcVenues).not.toContain("polymarket");
    expect(Object.keys(market?.quotesBySelection["BAL"] ?? {})).not.toContain(
      "polymarket",
    );

    const polyClass = classifyVenue("Polymarket");
    expect(polyClass.cleared).toBe(false);
    expect(polyClass.complianceHold).toBe(true);
  });
});

describe("pricing-math: odds conversions, de-vigging, and Baker-McHale Kelly", () => {
  it("converts American, decimal, and implied probabilities consistently", () => {
    expect(americanToDecimal(-110)).toBeCloseTo(1.9090909, 6);
    expect(americanToDecimal(150)).toBeCloseTo(2.5, 6);
    expect(decimalToAmerican(2.5)).toBe(150);
    expect(decimalToAmerican(1.9090909)).toBe(-110);

    expect(americanToImpliedProb(-200)).toBeCloseTo(2 / 3, 8);
    expect(decimalToImpliedProb(2.5)).toBeCloseTo(0.4, 8);
    expect(impliedProbToDecimal(0.4)).toBeCloseTo(2.5, 8);
    expect(impliedProbToAmerican(0.4)).toBe(150);
    expect(impliedProbToAmerican(0.75)).toBe(-300);

    expect(() => americanToDecimal(50)).toThrow();
    expect(() => decimalToAmerican(1.0)).toThrow();
  });

  it("removes overround and applies favorite-longshot bias adjustment in Power & Shin de-vig", () => {
    // Asymmetric market: strong favorite (-400 => 0.80) vs longshot (+300 => 0.25)
    // Total implied probability (overround) = 1.05
    const probs = [0.8, 0.25];

    const mult = multiplicativeDevig(probs);
    const power = powerDevig(probs);
    const shin = shinDevig(probs);

    expect(mult.overround).toBeCloseTo(1.05, 10);
    expect(power.overround).toBeCloseTo(1.05, 10);
    expect(shin.overround).toBeCloseTo(1.05, 10);

    expect(mult.fairProbs[0]! + mult.fairProbs[1]!).toBeCloseTo(1.0, 10);
    expect(power.fairProbs[0]! + power.fairProbs[1]!).toBeCloseTo(1.0, 10);
    expect(shin.fairProbs[0]! + shin.fairProbs[1]!).toBeCloseTo(1.0, 10);

    expect(power.exponentK).toBeGreaterThan(1);
    expect(shin.insiderShareZ).toBeGreaterThan(0);
    expect(shin.insiderShareZ).toBeLessThan(1);

    // Both Power and Shin shift probability away from the longshot toward the favorite
    // relative to naive multiplicative normalization.
    expect(power.fairProbs[0]!).toBeGreaterThan(mult.fairProbs[0]!);
    expect(power.fairProbs[1]!).toBeLessThan(mult.fairProbs[1]!);
    expect(shin.fairProbs[0]!).toBeGreaterThan(mult.fairProbs[0]!);
    expect(shin.fairProbs[1]!).toBeLessThan(mult.fairProbs[1]!);

    // Verify exact Power identity: sum(p_i^k) === 1
    const powerSum =
      Math.pow(probs[0]!, power.exponentK!) +
      Math.pow(probs[1]!, power.exponentK!);
    expect(powerSum).toBeCloseTo(1.0, 10);

    // Verify exact Shin identity: sum(q_i(z)) === 1
    const z = shin.insiderShareZ!;
    const s = shin.overround;
    const shinCheck = probs
      .map(
        (p) =>
          (Math.sqrt(z * z + (4 * (1 - z) * p * p) / s) - z) / (2 * (1 - z)),
      )
      .reduce((a, b) => a + b, 0);
    expect(shinCheck).toBeCloseTo(1.0, 10);
  });

  it("enforces Baker-McHale uncertainty shrinkage, <= 0.30 Kelly cap, <= 0.05 bankroll cap, and limitUsd cap", () => {
    // Low uncertainty vs high uncertainty shrinkage check
    const lowUnc = bakerMcHaleShrunkenKelly({
      fairProb: 0.56,
      decimalOdds: 2.0,
      bankrollUsd: 50_000,
      limitUsd: 1_000,
      probStdErr: 0.01,
      kellyFraction: 0.25,
    });
    const highUnc = bakerMcHaleShrunkenKelly({
      fairProb: 0.56,
      decimalOdds: 2.0,
      bankrollUsd: 50_000,
      limitUsd: 1_000,
      probStdErr: 0.06,
      kellyFraction: 0.25,
    });

    expect(lowUnc.shrinkageFactor).toBeGreaterThan(highUnc.shrinkageFactor);
    expect(lowUnc.uncappedStakeUsd).toBeGreaterThan(highUnc.uncappedStakeUsd);

    // Strict limitUsd cap (e.g. Pinnacle $250 tight limit vs $1,000 wide prop limit)
    const tightCap = bakerMcHaleShrunkenKelly({
      fairProb: 0.58,
      decimalOdds: 2.0,
      bankrollUsd: 100_000,
      limitUsd: 250,
      probStdErr: 0.01,
      kellyFraction: 0.5, // should clamp to 0.30
      maxBankrollFraction: 0.2, // should clamp to 0.05
    });

    expect(tightCap.kellyFractionApplied).toBe(0.3);
    expect(tightCap.maxBankrollFractionApplied).toBe(0.05);
    expect(tightCap.stakeUsd).toBe(250);
    expect(tightCap.limitedByBookLimit).toBe(true);
    expect(tightCap.appliedBankrollFraction).toBeLessThanOrEqual(0.05);

    const wideCap = bakerMcHaleShrunkenKelly({
      fairProb: 0.58,
      decimalOdds: 2.0,
      bankrollUsd: 100_000,
      limitUsd: 1_000,
      probStdErr: 0.01,
      kellyFraction: 0.25,
    });
    expect(wideCap.stakeUsd).toBe(1_000);
    expect(wideCap.limitedByBookLimit).toBe(true);

    // Bankroll ceiling <= 0.05 when limitUsd is huge
    const bankrollCapped = bakerMcHaleShrunkenKelly({
      fairProb: 0.72,
      decimalOdds: 2.2,
      bankrollUsd: 10_000,
      limitUsd: 5_000,
      probStdErr: 0.005,
      kellyFraction: 0.3,
    });
    expect(bankrollCapped.limitedByBankrollCeiling).toBe(true);
    expect(bankrollCapped.stakeUsd).toBeLessThanOrEqual(500);
    expect(bankrollCapped.appliedBankrollFraction).toBeLessThanOrEqual(0.05);

    // Negative EV produces zero stake
    const negativeEv = bakerMcHaleShrunkenKelly({
      fairProb: 0.45,
      decimalOdds: 2.0,
      bankrollUsd: 10_000,
      limitUsd: 500,
    });
    expect(negativeEv.stakeUsd).toBe(0);
  });
});

describe("injury-trigger: dynamic sub-5s cadence windows", () => {
  it("switches to sub-5s cadence inside T-90m NFL pre-kickoff inactive window", () => {
    const nflFixture = {
      league: "NFL",
      startTimeUtc: "2026-11-29T18:00:00Z",
      awayTeam: "Kansas City Chiefs",
      homeTeam: "Baltimore Ravens",
    };

    const beforeWindow = evaluatePollingWindow("2026-11-29T16:15:00Z", [
      nflFixture,
    ]);
    expect(beforeWindow.mode).toBe("baseline");
    expect(beforeWindow.pollIntervalMs).toBe(BASELINE_POLL_INTERVAL_MS);
    expect(beforeWindow.triggers).toEqual([]);

    const insideWindow = evaluatePollingWindow("2026-11-29T16:35:00Z", [
      nflFixture,
    ]);
    expect(insideWindow.mode).toBe("hot");
    expect(insideWindow.pollIntervalMs).toBeLessThanOrEqual(4_000);
    expect(insideWindow.triggers).toContain("NFL_T_MINUS_90M");
    expect(insideWindow.activeFixtureKeys).toContain("NFL|2026-11-29|KC|BAL");
  });

  it("handles 5:30 PM ET NBA injury report across both EST (22:30 UTC) and EDT (21:30 UTC)", () => {
    // January 15 (EST, UTC-5): 5:30 PM ET = 22:30 UTC
    const janNbaFixture = {
      league: "NBA",
      startTimeUtc: "2026-01-16T00:30:00Z", // 7:30 PM ET on Jan 15
      awayTeam: "Boston Celtics",
      homeTeam: "New York Knicks",
    };

    const estOffWindow = evaluatePollingWindow("2026-01-15T21:30:00Z", [
      janNbaFixture,
    ]);
    expect(estOffWindow.etClock.isDst).toBe(false);
    expect(estOffWindow.etClock.hour).toBe(16);
    expect(estOffWindow.mode).toBe("baseline");
    expect(estOffWindow.pollIntervalMs).toBe(BASELINE_POLL_INTERVAL_MS);

    const estHotWindow = evaluatePollingWindow("2026-01-15T22:30:00Z", [
      janNbaFixture,
    ]);
    expect(estHotWindow.etClock.isDst).toBe(false);
    expect(estHotWindow.etClock.hour).toBe(17);
    expect(estHotWindow.etClock.minute).toBe(30);
    expect(estHotWindow.mode).toBe("hot");
    expect(estHotWindow.pollIntervalMs).toBeLessThanOrEqual(4_000);
    expect(estHotWindow.triggers).toContain("NBA_INJURY_REPORT_1730_ET");

    // April 15 (EDT, UTC-4): 5:30 PM ET = 21:30 UTC
    const aprNbaFixture = {
      league: "NBA",
      startTimeUtc: "2026-04-15T23:30:00Z", // 7:30 PM ET on Apr 15
      awayTeam: "Los Angeles Lakers",
      homeTeam: "Golden State Warriors",
    };

    const edtClock = getEasternClock("2026-04-15T21:30:00Z");
    expect(edtClock.isDst).toBe(true);
    expect(edtClock.hour).toBe(17);
    expect(edtClock.minute).toBe(30);

    const edtHotWindow = evaluatePollingWindow("2026-04-15T21:30:00Z", [
      aprNbaFixture,
    ]);
    expect(edtHotWindow.mode).toBe("hot");
    expect(edtHotWindow.pollIntervalMs).toBeLessThanOrEqual(4_000);
    expect(edtHotWindow.triggers).toContain("NBA_INJURY_REPORT_1730_ET");
  });

  it("activates sub-5s cadence on breaking-news injury alerts until TTL expires", () => {
    const alert = {
      id: "inj-mahomes-01",
      fixtureKey: "NFL|2026-11-29|KC|BAL",
      league: "NFL",
      player: "Starter QB",
      status: "Questionable",
      reportedAtUtc: "2026-11-29T12:00:00Z",
      ttlMs: 10 * 60_000,
    };

    const active = evaluatePollingWindow(
      "2026-11-29T12:04:00Z",
      [],
      [alert],
    );
    expect(active.mode).toBe("hot");
    expect(active.pollIntervalMs).toBeLessThanOrEqual(4_000);
    expect(active.triggers).toContain("BREAKING_INJURY_ALERT");
    expect(active.activeAlertIds).toEqual(["inj-mahomes-01"]);

    const expired = evaluatePollingWindow(
      "2026-11-29T12:15:00Z",
      [],
      [alert],
    );
    expect(expired.mode).toBe("baseline");
    expect(expired.pollIntervalMs).toBe(BASELINE_POLL_INTERVAL_MS);
  });
});

describe("LivePricingDeskDaemon: end-to-end ticks, CLV, dedup, and webhook safety", () => {
  const serversToClose: http.Server[] = [];

  afterEach(async () => {
    while (serversToClose.length > 0) {
      const server = serversToClose.pop();
      if (server) {
        await new Promise<void>((resolve) => server.close(() => resolve()));
      }
    }
  });

  it("computes CLV bps accurately", () => {
    // Taken +110 (2.10 decimal) when sharp fair prob is 0.50 => +500 bps EV CLV
    expect(computeClvBps(2.1, 0.5)).toBe(500);
    // Taken even money (2.00) when sharp fair is 0.50 => 0 bps
    expect(computeClvBps(2.0, 0.5)).toBe(0);
    // Taken -110 (1.90909) when sharp fair is 0.50 => -455 bps
    expect(computeClvBps(1 / 0.5238095238, 0.5)).toBe(-455);
  });

  it("computes Pinnacle fair -> prices books -> tracks CLV -> excludes Polymarket -> deduplicates alerts -> handles unset webhook safely", async () => {
    const previousEnv = process.env.GSE_ALERT_WEBHOOK_URL;
    delete process.env.GSE_ALERT_WEBHOOK_URL;

    try {
      const daemon = new LivePricingDeskDaemon({
        bankrollUsd: 20_000,
        kellyFraction: 0.25,
        defaultLimitUsd: 250,
        devigMethod: "power",
        minEdgeBps: 150,
        alertCooldownMs: 120_000,
      });

      const fixture = {
        league: "NFL",
        startTimeUtc: "2026-11-29T18:00:00Z",
        awayTeam: "Kansas City Chiefs",
        homeTeam: "Baltimore Ravens",
      };

      const baseQuotes: RawVenueQuote[] = [
        // Sharp Pinnacle two-way moneyline: KC -150 (0.60), BAL +135 (~0.42553)
        // Power de-vig fair KC ~ 0.5877, BAL ~ 0.4123
        {
          venue: "pinnacle",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "Kansas City Chiefs",
          homeTeam: "Baltimore Ravens",
          marketType: "moneyline",
          selection: "Kansas City Chiefs",
          americanOdds: -150,
          timestampUtc: "2026-11-29T16:40:00Z",
        },
        {
          venue: "pinnacle",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "Kansas City Chiefs",
          homeTeam: "Baltimore Ravens",
          marketType: "moneyline",
          selection: "Baltimore Ravens",
          americanOdds: 135,
          timestampUtc: "2026-11-29T16:40:00Z",
        },
        // Stale DraftKings KC -115 (decimal 1.8696 => implied 0.5349 vs fair 0.5877 => strong +EV)
        {
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "Kansas City Chiefs",
          homeTeam: "Baltimore Ravens",
          marketType: "moneyline",
          selection: "KC",
          americanOdds: -115,
          limitUsd: 250,
          timestampUtc: "2026-11-29T16:40:00Z",
        },
        // Kalshi KC at 52c (implied 0.52 => decimal 1.9231 => strong +EV)
        {
          venue: "kalshi",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "KXNFLGAME-26NOV29KCBAL-KC",
          homeTeam: "BAL",
          marketType: "moneyline",
          selection: "KXNFLGAME-26NOV29KCBAL-KC",
          impliedProb: 0.52,
          limitUsd: 1_000,
          timestampUtc: "2026-11-29T16:40:00Z",
        },
        // Fair/unprofitable FanDuel BAL +120 (decimal 2.20 => implied 0.4545 vs fair 0.4123 => -EV)
        {
          venue: "fanduel",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "Kansas City Chiefs",
          homeTeam: "Baltimore Ravens",
          marketType: "moneyline",
          selection: "BAL",
          americanOdds: 120,
          timestampUtc: "2026-11-29T16:40:00Z",
        },
        // Polymarket artificial +300 quote: MUST be compliance held & never dispatched
        {
          venue: "polymarket",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "Kansas City Chiefs",
          homeTeam: "Baltimore Ravens",
          marketType: "moneyline",
          selection: "KC",
          impliedProb: 0.25,
          timestampUtc: "2026-11-29T16:40:00Z",
        },
      ];

      // Tick 1: inside T-90m NFL window (16:40 UTC for 18:00 UTC kickoff)
      const tick1 = await daemon.runTick({
        nowUtc: "2026-11-29T16:40:00Z",
        fixtures: [fixture],
        quotes: baseQuotes,
      });

      expect(tick1.pollingWindow.mode).toBe("hot");
      expect(tick1.pollingWindow.pollIntervalMs).toBeLessThanOrEqual(4_000);
      expect(tick1.complianceHeldCount).toBe(1);
      expect(tick1.complianceHeldVenues).toEqual(["polymarket"]);
      expect(tick1.edgesEvaluated).toBe(3); // draftkings, kalshi, fanduel
      expect(tick1.clvSnapshotsRecorded).toBe(3);
      expect(tick1.emittedAlerts).toHaveLength(2); // draftkings & kalshi; fanduel is -EV, polymarket blocked
      expect(tick1.emittedAlerts.map((a) => a.venue).sort()).toEqual([
        "draftkings",
        "kalshi",
      ]);
      for (const alert of tick1.emittedAlerts) {
        expect(alert.cleared).toBe(true);
        expect(alert.complianceHold).toBe(false);
        expect(alert.edgeBps).toBeGreaterThanOrEqual(150);
        expect(alert.kellySizing.stakeUsd).toBeLessThanOrEqual(
          alert.kellySizing.limitUsd,
        );
      }
      // Missing GSE_ALERT_WEBHOOK_URL fails safely with zero crash
      expect(tick1.webhookDispatch.dispatched).toBe(false);
      expect(tick1.webhookDispatch.attempted).toBe(false);
      expect(tick1.webhookDispatch.reason).toBe("GSE_ALERT_WEBHOOK_URL_UNSET");

      // Tick 2 (30s later, inside 120s cooldown): alerts deduplicated
      const tick2 = await daemon.runTick({
        nowUtc: "2026-11-29T16:40:30Z",
        fixtures: [fixture],
        quotes: baseQuotes,
      });
      expect(tick2.emittedAlerts).toHaveLength(0);
      expect(tick2.dedupedAlertsCount).toBe(2);
      expect(daemon.getClvSnapshots()).toHaveLength(6);

      // Tick 3 (150s after Tick 1, outside 120s cooldown): alerts re-emitted
      const tick3 = await daemon.runTick({
        nowUtc: "2026-11-29T16:42:30Z",
        fixtures: [fixture],
        quotes: baseQuotes,
      });
      expect(tick3.emittedAlerts).toHaveLength(2);
      expect(tick3.dedupedAlertsCount).toBe(0);
    } finally {
      if (previousEnv !== undefined) {
        process.env.GSE_ALERT_WEBHOOK_URL = previousEnv;
      }
    }
  });

  it("dispatches formatted webhook JSON cleanly when GSE_ALERT_WEBHOOK_URL is configured", async () => {
    const receivedBodies: unknown[] = [];
    const server = http.createServer((req, res) => {
      const chunks: Buffer[] = [];
      req.on("data", (chunk: Buffer) => chunks.push(chunk));
      req.on("end", () => {
        receivedBodies.push(JSON.parse(Buffer.concat(chunks).toString("utf8")));
        res.writeHead(200, { "content-type": "application/json" });
        res.end(JSON.stringify({ ok: true }));
      });
    });

    await new Promise<void>((resolve) =>
      server.listen(0, "127.0.0.1", () => resolve()),
    );
    serversToClose.push(server);

    const address = server.address();
    if (!address || typeof address === "string") {
      throw new Error("Failed to bind local test webhook server");
    }

    const daemon = new LivePricingDeskDaemon({
      webhookUrl: `http://127.0.0.1:${address.port}/alerts`,
      devigMethod: "shin",
      minEdgeBps: 100,
    });

    const result = await daemon.runTick({
      nowUtc: "2026-11-29T16:45:00Z",
      fixtures: [
        {
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "KC",
          homeTeam: "BAL",
        },
      ],
      quotes: [
        {
          venue: "pinnacle",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "KC",
          homeTeam: "BAL",
          marketType: "total",
          selection: "OVER",
          line: 47.5,
          americanOdds: -140,
          timestampUtc: "2026-11-29T16:45:00Z",
        },
        {
          venue: "pinnacle",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "KC",
          homeTeam: "BAL",
          marketType: "total",
          selection: "UNDER",
          line: 47.5,
          americanOdds: 125,
          timestampUtc: "2026-11-29T16:45:00Z",
        },
        {
          venue: "underdog",
          league: "NFL",
          startTimeUtc: "2026-11-29T18:00:00Z",
          awayTeam: "KC",
          homeTeam: "BAL",
          marketType: "total",
          selection: "Over",
          line: 47.5,
          americanOdds: -110,
          limitUsd: 500,
          timestampUtc: "2026-11-29T16:45:00Z",
        },
      ],
    });

    expect(result.emittedAlerts).toHaveLength(1);
    expect(result.webhookDispatch.dispatched).toBe(true);
    expect(result.webhookDispatch.statusCode).toBe(200);
    expect(receivedBodies).toHaveLength(1);
  });

  it("loads real on-disk Pinnacle (periods+props), crossbook, DK, Kalshi & ESPN/nflverse injury feeds, supports live Pinnacle guest API, keeps 15s baseline polling, and enforces DST-aware America/Chicago Bearer ?pack=intel ingest", async () => {
    const {
      dispatchPricingEdgesToIngest,
      fetchLivePinnacleGuestQuotes,
      isNeonSleepWindowChicago,
      isNeonSleepWindowUtc,
      LivePricingDeskDaemon,
      loadEspnInjuryAlerts,
      loadOnDiskPricingDeskSnapshot,
      loadPinnacleCsvSummaries,
      runSinglePricingDeskCycle,
      verifyVenueClearedOrThrow,
    } = await import("../index");

    const pinSummary = loadPinnacleCsvSummaries();
    expect(pinSummary.pinPeriodsRows).toBe(7618);
    expect(pinSummary.pinPropsRows).toBe(2876);
    expect(pinSummary.sportsCovered).toEqual(
      expect.arrayContaining(["NBA", "NFL", "NHL"]),
    );

    expect(() => verifyVenueClearedOrThrow("polymarket")).toThrow(
      /Compliance hold blocked/,
    );
    expect(verifyVenueClearedOrThrow("kalshi")).toBe("kalshi");

    // Verify ESPN injury loader reads true upstream report timestamps (never nowIso)
    const espnAlerts = loadEspnInjuryAlerts();
    expect(espnAlerts.length).toBeGreaterThan(0);
    expect(espnAlerts[0]!.reportedAtUtc).toContain("2026-11-");

    // Verify live Pinnacle Arcadia Guest API client parses matchups & straight markets cleanly
    const mockGuestQuotes = await fetchLivePinnacleGuestQuotes({
      league: "NFL",
      nowUtc: "2026-11-28T14:00:00Z",
      fetchImpl: (async (url: string | URL) => {
        const u = String(url);
        if (u.endsWith("/sports/15/matchups")) {
          return new Response(
            JSON.stringify([
              {
                id: 991001,
                type: "matchup",
                hasMarkets: true,
                startTime: "2026-11-29T18:00:00Z",
                league: { name: "NFL" },
                participants: [
                  { name: "New Orleans Saints", alignment: "away" },
                  { name: "Cincinnati Bengals", alignment: "home" },
                ],
              },
            ]),
            { status: 200 },
          );
        }
        return new Response(
          JSON.stringify([
            {
              type: "moneyline",
              period: 0,
              isAlternate: false,
              limits: [{ amount: 2000 }],
              prices: [
                { designation: "away", price: 420 },
                { designation: "home", price: -540 },
              ],
            },
          ]),
          { status: 200 },
        );
      }) as typeof fetch,
    });
    expect(mockGuestQuotes).toHaveLength(2);
    expect(mockGuestQuotes[0]!.venue).toBe("pinnacle");

    // Load full on-disk snapshot outside any T-90m kickoff window -> must remain in 15,000ms baseline polling!
    const snap = loadOnDiskPricingDeskSnapshot({
      nowUtc: "2026-11-28T14:00:00Z",
    });
    expect(snap.fixtures.length).toBeGreaterThanOrEqual(20);
    expect(snap.quotes.length).toBeGreaterThanOrEqual(400);
    expect(snap.injuryAlerts?.length ?? 0).toBeGreaterThan(0);
    expect(
      snap.quotes.some((q) => String(q.rawId ?? "").startsWith("pin_periods_")),
    ).toBe(true);
    expect(
      snap.quotes.some((q) => String(q.rawId ?? "").startsWith("pin_props_")),
    ).toBe(true);

    const inspectDaemon = new LivePricingDeskDaemon({ minEdgeBps: 50 });
    const tick = await inspectDaemon.runTick(snap);
    expect(tick.pollingWindow.mode).toBe("baseline");
    expect(tick.pollingWindow.pollIntervalMs).toBe(15_000);
    expect(tick.joinedMarketsCount).toBeGreaterThan(20);
    expect(tick.edgesEvaluated).toBeGreaterThan(30);
    expect(tick.emittedAlerts.length).toBeGreaterThan(0);
    expect(tick.complianceHeldVenues).not.toContain("kalshi");

    const clvSnaps = inspectDaemon.getClvSnapshots();
    const dkEvaluated = clvSnaps.filter((s) => s.venue === "draftkings");
    const kalshiEvaluated = clvSnaps.filter((s) => s.venue === "kalshi");
    const propEvaluated = clvSnaps.filter((s) => s.marketKey.startsWith("prop_"));
    expect(dkEvaluated.length).toBeGreaterThan(0);
    expect(kalshiEvaluated.length).toBeGreaterThan(0);
    expect(propEvaluated.length).toBeGreaterThan(0);

    // Verify zero away-spread sign inversion and zero >12% probEdgeBps unquarantined alerts
    for (const alert of tick.emittedAlerts) {
      expect(alert.probEdgeBps).toBeLessThanOrEqual(1_200);
      if (
        (alert.marketKey === "spread" || alert.marketKey.endsWith("_spread")) &&
        alert.line !== null
      ) {
        const parsedFx = alert.fixtureKey.split("|");
        const awayIso = parsedFx[2];
        const bucketLine = Number(alert.lineKey);
        if (alert.selectionKey === awayIso) {
          expect(alert.line).toBeCloseTo(-bucketLine, 4);
        } else {
          expect(alert.line).toBeCloseTo(bucketLine, 4);
        }
      }
    }

    // Verify directional NCAA programs ("W. Kentucky" -> "WKU") never collide with flagship ("Kentucky" -> "UK")
    expect(
      buildFixtureKey({
        league: "NCAAF",
        startTimeUtc: "2026-11-28T18:00:00Z",
        awayTeam: "W. Kentucky",
        homeTeam: "Kentucky",
      }),
    ).toBe("NCAAF|2026-11-28|WKU|UK");

    const cycle = await runSinglePricingDeskCycle(
      { nowUtc: "2026-11-28T14:00:00Z" },
      { minEdgeBps: 50 },
    );
    expect(cycle.tick.edgesEvaluated).toBeGreaterThan(30);

    // Verify DST-aware 02:30-06:30 America/Chicago Neon sleep window (CST in Nov = 08:30-12:30 UTC; CDT in Jul = 07:30-11:30 UTC)
    expect(isNeonSleepWindowUtc("2026-11-28T09:15:00Z")).toBe(true);
    expect(isNeonSleepWindowUtc("2026-11-28T07:45:00Z")).toBe(false);
    expect(isNeonSleepWindowChicago("2026-07-15T07:45:00Z")).toBe(true); // 02:45 CDT
    expect(isNeonSleepWindowChicago("2026-07-15T12:00:00Z")).toBe(false); // 07:00 CDT

    const sleepBlocked = await dispatchPricingEdgesToIngest(
      cycle.tick.emittedAlerts,
      {
        nowUtc: "2026-11-28T10:00:00Z",
        ingestUrl: "http://127.0.0.1:9999/api/ingest",
      },
    );
    expect(sleepBlocked.dispatched).toBe(false);
    expect(sleepBlocked.skippedSleepWindow).toBe(true);
    expect(sleepBlocked.reason).toBe(
      "NEON_SLEEP_WINDOW_AMERICA_CHICAGO_0230_0630",
    );

    // Verify awake dispatch sends Authorization: Bearer <token> and appends ?pack=intel
    let capturedUrl = "";
    let capturedAuth = "";
    const awakeDispatched = await dispatchPricingEdgesToIngest(
      cycle.tick.emittedAlerts,
      {
        nowUtc: "2026-11-28T15:00:00Z",
        ingestUrl: "https://www.galaxysportsedge.com/api/ingest",
        apiKey: "test-ingest-bearer-token",
        fetchImpl: (async (url: string | URL, init?: RequestInit) => {
          capturedUrl = String(url);
          const hdrs = (init?.headers ?? {}) as Record<string, string>;
          capturedAuth = hdrs["authorization"] ?? "";
          return new Response(JSON.stringify({ ok: true }), { status: 200 });
        }) as typeof fetch,
      },
    );
    expect(awakeDispatched.dispatched).toBe(true);
    expect(capturedUrl).toBe(
      "https://www.galaxysportsedge.com/api/ingest?pack=intel",
    );
    expect(capturedAuth).toBe("Bearer test-ingest-bearer-token");
  });
});

describe("Cloudflare Worker entrypoint (fetch /health & scheduled Neon sleep guard)", () => {
  it("serves /health JSON and skips scheduled cycles during 02:30-06:30 America/Chicago across CST and CDT", async () => {
    const mod = await import("../index");
    const worker = mod.default;

    const healthRes = await worker.fetch(
      new Request("https://desk.galaxysportsedge.com/health"),
      {},
    );
    expect(healthRes.status).toBe(200);
    const healthJson = (await healthRes.json()) as {
      ok: boolean;
      worker: string;
      neonSleepWindowActive: boolean;
    };
    expect(healthJson.ok).toBe(true);
    expect(healthJson.worker).toBe("gse-live-pricing-desk");
    expect(typeof healthJson.neonSleepWindowActive).toBe("boolean");

    const rootRes = await worker.fetch(
      new Request("https://desk.galaxysportsedge.com/"),
      {},
    );
    expect(rootRes.status).toBe(200);
    expect(await rootRes.text()).toContain("gse-live-pricing-desk active");

    // CST sleep window: 2026-11-29T09:15:00Z == 03:15 CST -> skipped
    const cstSkip = await worker.scheduled(
      {
        scheduledTime: Date.parse("2026-11-29T09:15:00Z"),
        cron: "*/5 0-6,13-23 * * *",
      },
      {},
    );
    expect(cstSkip).toEqual({
      ok: true,
      skipped: true,
      reason: "NEON_SLEEP_WINDOW_AMERICA_CHICAGO_0230_0630",
    });

    // CDT sleep window: 2026-07-15T07:45:00Z == 02:45 CDT -> skipped
    const cdtSkip = await worker.scheduled(
      {
        scheduledTime: Date.parse("2026-07-15T07:45:00Z"),
        cron: "*/5 0-6,13-23 * * *",
      },
      {},
    );
    expect(cdtSkip).toEqual({
      ok: true,
      skipped: true,
      reason: "NEON_SLEEP_WINDOW_AMERICA_CHICAGO_0230_0630",
    });

    // Awake window: 2026-11-28T15:00:00Z == 09:00 CST -> executes cycle
    let waitedPromise: Promise<unknown> | undefined;
    const awakeRes = await worker.scheduled(
      {
        scheduledTime: Date.parse("2026-11-28T15:00:00Z"),
        cron: "*/5 0-6,13-23 * * *",
      },
      {},
      {
        waitUntil: (p) => {
          waitedPromise = p;
        },
      },
    );
    await waitedPromise;
    expect(awakeRes.ok).toBe(true);
    expect(awakeRes.skipped).toBe(false);
    expect(awakeRes.alertsEmitted).toBeGreaterThan(0);
  });
});


