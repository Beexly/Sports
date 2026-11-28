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
  loadOnDiskPricingDeskSnapshot,
} from "./feed-adapters";

export interface DaemonLoopHandle {
  stop: () => void;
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

if (typeof require !== "undefined" && require.main === module) {
  void main();
}
