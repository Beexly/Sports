export * from "./fixture-key";
export * from "./pricing-math";
export * from "./injury-trigger";
export * from "./daemon";
export * from "./feed-adapters";

import {
  type DaemonTickResult,
  type DaemonTickSnapshot,
  LivePricingDeskDaemon,
  type LivePricingDeskConfig,
} from "./daemon";
import {
  dispatchPricingEdgesToIngest,
  type FeedAdapterOptions,
  fetchLivePinnacleGuestQuotes,
  type IngestDispatchResult,
  isNeonSleepWindowChicago,
  loadOnDiskPricingDeskSnapshot,
} from "./feed-adapters";

export interface DaemonLoopHandle {
  stop: () => void;
}

export interface LivePricingDeskWorkerEnv {
  GSE_INGEST_API_URL?: string;
  GSE_INGEST_API_KEY?: string;
  CRON_SECRET?: string;
  ENABLE_LIVE_PINNACLE_GUEST?: string;
}

export interface ScheduledControllerLike {
  scheduledTime?: number;
  cron?: string;
  noRetry?: () => void;
}

export interface ExecutionContextLike {
  waitUntil?: (promise: Promise<unknown>) => void;
  passThroughOnException?: () => void;
}

export interface LivePricingDeskScheduledResult {
  ok: boolean;
  skipped: boolean;
  reason?: string;
  alertsEmitted?: number;
  dispatched?: boolean;
}

export function startDaemonLoop(
  snapshotProvider: () => Promise<DaemonTickSnapshot> | DaemonTickSnapshot,
  config: LivePricingDeskConfig = {},
): DaemonLoopHandle {
  const daemon = new LivePricingDeskDaemon(config);
  let stopped = false;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const scheduleNext = (delayMs: number) => {
    if (stopped) return;
    timer = setTimeout(() => {
      void tick();
    }, delayMs);
  };

  const tick = async () => {
    if (stopped) return;
    try {
      if (
        process.env.NODE_ENV === "production" &&
        isNeonSleepWindowChicago(new Date())
      ) {
        scheduleNext(60_000);
        return;
      }
      const snapshot = await snapshotProvider();
      const result = await daemon.runTick(snapshot);
      await dispatchPricingEdgesToIngest(result.emittedAlerts, {
        nowUtc: result.tickAtUtc,
      });
      scheduleNext(result.pollingWindow.pollIntervalMs);
    } catch (err) {
      console.error("[live-pricing-desk] tick error:", err);
      scheduleNext(15_000);
    }
  };

  void tick();

  return {
    stop: () => {
      stopped = true;
      if (timer !== undefined) {
        clearTimeout(timer);
      }
    },
  };
}

export async function runSinglePricingDeskCycle(
  adapterOptions: FeedAdapterOptions & {
    enableLivePinnacleGuest?: boolean;
    pinnacleFetchImpl?: typeof fetch;
    ingestUrl?: string;
    ingestApiKey?: string;
    ingestFetchImpl?: typeof fetch;
  } = {},
  daemonConfig: LivePricingDeskConfig = {},
): Promise<{ tick: DaemonTickResult; ingest: IngestDispatchResult }> {
  const daemon = new LivePricingDeskDaemon(daemonConfig);
  const snapshot = loadOnDiskPricingDeskSnapshot(adapterOptions);
  if (adapterOptions.enableLivePinnacleGuest) {
    const livePinQuotes = await fetchLivePinnacleGuestQuotes({
      league: "NFL",
      nowUtc: snapshot.nowUtc,
      fetchImpl: adapterOptions.pinnacleFetchImpl,
    });
    snapshot.quotes.push(...livePinQuotes);
  }
  const tick = await daemon.runTick(snapshot);
  const ingest = await dispatchPricingEdgesToIngest(tick.emittedAlerts, {
    nowUtc: tick.tickAtUtc,
    ingestUrl: adapterOptions.ingestUrl,
    apiKey: adapterOptions.ingestApiKey,
    fetchImpl: adapterOptions.ingestFetchImpl,
  });
  return { tick, ingest };
}

export async function main(): Promise<void> {
  const handle = startDaemonLoop(() =>
    loadOnDiskPricingDeskSnapshot({ nowUtc: new Date() }),
  );

  const shutdown = () => {
    handle.stop();
    process.exit(0);
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

const worker = {
  async fetch(
    request: Request,
    _env: LivePricingDeskWorkerEnv = {},
    _ctx?: ExecutionContextLike,
  ): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return new Response(
        JSON.stringify({
          ok: true,
          worker: "gse-live-pricing-desk",
          neonSleepWindowActive: isNeonSleepWindowChicago(new Date()),
        }),
        {
          status: 200,
          headers: { "content-type": "application/json" },
        },
      );
    }
    return new Response("gse-live-pricing-desk active", { status: 200 });
  },

  async scheduled(
    controller?: ScheduledControllerLike,
    env: LivePricingDeskWorkerEnv = {},
    ctx?: ExecutionContextLike,
  ): Promise<LivePricingDeskScheduledResult> {
    const now =
      typeof controller?.scheduledTime === "number"
        ? new Date(controller.scheduledTime)
        : new Date();
    if (isNeonSleepWindowChicago(now)) {
      return {
        ok: true,
        skipped: true,
        reason: "NEON_SLEEP_WINDOW_AMERICA_CHICAGO_0230_0630",
      };
    }

    const work = (async (): Promise<LivePricingDeskScheduledResult> => {
      const cycle = await runSinglePricingDeskCycle({
        nowUtc: now,
        enableLivePinnacleGuest: env.ENABLE_LIVE_PINNACLE_GUEST === "true",
        ingestUrl: env.GSE_INGEST_API_URL,
        ingestApiKey: env.GSE_INGEST_API_KEY ?? env.CRON_SECRET,
      });
      return {
        ok: true,
        skipped: false,
        alertsEmitted: cycle.tick.emittedAlerts.length,
        dispatched: cycle.ingest.dispatched,
      };
    })();

    if (typeof ctx?.waitUntil === "function") {
      ctx.waitUntil(work);
    }
    return work;
  },
};

export default worker;

const isDirectExecution =
  typeof require !== "undefined" &&
  typeof module !== "undefined" &&
  require.main === module;

if (isDirectExecution) {
  void main();
}
