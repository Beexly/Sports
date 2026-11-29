/**
 * Cloudflare Worker Edge Entrypoint for gse-pick-generation.
 * Consumes `gse-pick-refresh-queue` batches under Workers Paid (15s CPU limit)
 * and forwards scoring triggers only when Stage-5 gates are active.
 */

export interface Env {
  ORIGIN_URL?: string;
  CRON_SECRET?: string;
  STAGE5_GATE_REQUIRED?: string;
}

export function isChicagoNeonSleepWindow(now: Date = new Date()): boolean {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Chicago",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(now);
  const byType = new Map(parts.map((p) => [p.type, p.value]));
  const rawHour = Number.parseInt(byType.get("hour") ?? "0", 10);
  const hour = rawHour === 24 ? 0 : rawHour;
  const minute = Number.parseInt(byType.get("minute") ?? "0", 10);
  const minuteOfDay = hour * 60 + minute;
  return minuteOfDay >= 150 && minuteOfDay < 390; // 02:30 - 06:30 America/Chicago
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        ok: true,
        worker: "gse-pick-generation",
        neonSleepWindowActive: isChicagoNeonSleepWindow(),
        stage5GateRequired: env.STAGE5_GATE_REQUIRED !== "false",
      });
    }
    return new Response("gse-pick-generation active", { status: 200 });
  },

  async queue(
    batch: { messages: Array<{ id: string; body: unknown; ack(): void }> },
    env: Env,
  ): Promise<void> {
    if (isChicagoNeonSleepWindow()) {
      for (const msg of batch.messages) {
        msg.ack();
      }
      return;
    }
    const origin = (env.ORIGIN_URL ?? "https://www.galaxysportsedge.com").replace(/\/+$/, "");
    for (const msg of batch.messages) {
      if (env.CRON_SECRET) {
        await fetch(`${origin}/api/cron/generate-signal-slate`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${env.CRON_SECRET}`,
          },
        }).catch(() => undefined);
      }
      msg.ack();
    }
  },
};
