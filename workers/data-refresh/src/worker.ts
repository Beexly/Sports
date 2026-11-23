/**
 * Cloudflare Worker Edge Entrypoint for gse-data-refresh.
 * Dispatches 30-minute odds/injury refresh coordination on Workers Paid
 * and enqueues pick re-scoring triggers cleanly without Render build blocks.
 */

export interface Env {
  ORIGIN_URL?: string;
  CRON_SECRET?: string;
  PICK_REFRESH_QUEUE?: { send(msg: unknown): Promise<void> };
}

function isChicagoNeonSleepWindow(now: Date = new Date()): boolean {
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
  return minuteOfDay >= 150 && minuteOfDay < 390; // 02:30 - 06:30 CT
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        ok: true,
        worker: "gse-data-refresh",
        runtime: "cloudflare-workers",
        neonSleepWindowActive: isChicagoNeonSleepWindow(),
      });
    }
    if (request.method === "POST" && url.pathname === "/enqueue") {
      if (env.PICK_REFRESH_QUEUE) {
        await env.PICK_REFRESH_QUEUE.send({ trigger: "manual", requestedAt: new Date().toISOString() });
      }
      return Response.json({ ok: true, queued: Boolean(env.PICK_REFRESH_QUEUE) });
    }
    return new Response("gse-data-refresh active", { status: 200 });
  },

  async scheduled(controller: { cron: string }, env: Env): Promise<void> {
    if (isChicagoNeonSleepWindow()) {
      console.log("[gse-data-refresh] skipped scheduled tick inside 02:30-06:30 CT Neon sleep window");
      return;
    }
    if (env.PICK_REFRESH_QUEUE) {
      await env.PICK_REFRESH_QUEUE.send({
        trigger: "cron",
        cron: controller.cron,
        scheduledAt: new Date().toISOString(),
      });
    }
    const origin = (env.ORIGIN_URL ?? "https://www.galaxysportsedge.com").replace(/\/+$/, "");
    if (env.CRON_SECRET) {
      await fetch(`${origin}/api/cron/refresh-odds`, {
        method: "POST",
        headers: { Authorization: `Bearer ${env.CRON_SECRET}` },
      }).catch(() => undefined);
    }
  },
};
