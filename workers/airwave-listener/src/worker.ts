import {
  assertAirwaveLegalGatesOpen,
  transcribeEphemeralAudio,
  type AirwaveLegalGates,
} from "./transcribe-adapter.js";

export interface Env extends AirwaveLegalGates {
  AIRWAVE_OPERATOR_STATUS?: string;
  AIRWAVE_INGEST_SECRET?: string;
}

async function constantTimeSecretEquals(a: string, b: string): Promise<boolean> {
  const enc = new TextEncoder();
  const [hashA, hashB] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(a)),
    crypto.subtle.digest("SHA-256", enc.encode(b)),
  ]);
  const bytesA = new Uint8Array(hashA);
  const bytesB = new Uint8Array(hashB);
  let diff = bytesA.length ^ bytesB.length;
  for (let i = 0; i < bytesA.length; i += 1) {
    diff |= (bytesA[i] ?? 0) ^ (bytesB[i] ?? 0);
  }
  return diff === 0;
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
  return minuteOfDay >= 150 && minuteOfDay < 390;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        ok: true,
        worker: "gse-airwave-listener",
        enabled: env.AIRWAVE_ENABLED === "true",
        legalAck: env.AIRWAVE_SIRIUSXM_LEGAL_ACK === "true",
        neonSleepWindowActive: isChicagoNeonSleepWindow(),
        operatorStatus: "DRAFT",
        publicSafe: false,
      });
    }
    if (request.method === "POST" && url.pathname === "/ingest-paraphrase") {
      try {
        const configuredSecret = env.AIRWAVE_INGEST_SECRET?.trim();
        if (configuredSecret) {
          const authHeader = (request.headers.get("Authorization") ?? "").trim();
          const authorized = await constantTimeSecretEquals(authHeader, `Bearer ${configuredSecret}`);
          if (!authorized) {
            return Response.json({ error: "Unauthorized airwave ingest bearer token." }, { status: 401 });
          }
        } else if (env.AIRWAVE_ENABLED === "true" && env.AIRWAVE_SIRIUSXM_LEGAL_ACK === "true") {
          return Response.json(
            { error: "AIRWAVE_INGEST_SECRET must be configured when airwave ingestion is enabled." },
            { status: 503 },
          );
        }
        assertAirwaveLegalGatesOpen(env);
        const bytes = new Uint8Array(await request.arrayBuffer());
        const result = await transcribeEphemeralAudio(bytes, env);
        return Response.json(result, { status: 200 });
      } catch (err) {
        return Response.json(
          { error: err instanceof Error ? err.message : "Gate closed" },
          { status: 403 },
        );
      }
    }
    return new Response("gse-airwave-listener idle (fail-closed legal gates)", { status: 200 });
  },

  async scheduled(_controller: { cron: string }, env: Env): Promise<void> {
    if (isChicagoNeonSleepWindow()) {
      return;
    }
    if (env.AIRWAVE_ENABLED !== "true" || env.AIRWAVE_SIRIUSXM_LEGAL_ACK !== "true") {
      return;
    }
  },
};
