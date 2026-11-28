export * from "./fixture-key";
export * from "./pricing-math";
export * from "./injury-trigger";
export * from "./daemon";

import {
  type DaemonTickSnapshot,
  LivePricingDeskDaemon,
  type LivePricingDeskConfig,
} from "./daemon";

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

export async function main(): Promise<void> {
  const handle = startDaemonLoop(() => ({
    nowUtc: new Date(),
    fixtures: [],
    quotes: [],
    injuryAlerts: [],
  }));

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
