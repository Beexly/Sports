import type { EvOpportunityRow } from "@/app/api/ev/route";

export type CdcEventType = "INSERT" | "MODIFY";

export interface OddsCdcEvent {
  readonly eventType: CdcEventType;
  readonly pk: string;
  readonly sk: string;
  readonly sport: string;
  readonly team: string;
  readonly book: string;
  readonly playerName: string;
  readonly statDisplay: string;
  readonly statKey: string;
  readonly direction: string;
  readonly softLine: number;
  readonly sharpLine: number;
  readonly lineDelta: number;
  readonly ev5FlexPct: number;
  readonly ttlEpochSec: number;
  readonly observedAtUtc: string;
}

export interface OddsCdcStreamPayload {
  readonly schema: "gse.odds_cdc_stream.v1";
  readonly generatedAtUtc: string;
  readonly counts: {
    readonly totalEvents: number;
    readonly inserts: number;
    readonly modifies: number;
    readonly bySport: Readonly<Record<string, number>>;
  };
  readonly sportVelocity: Readonly<Record<string, number>>;
  readonly events: readonly OddsCdcEvent[];
}

export interface DynamoDbEmulatorPutRequest {
  readonly PutRequest: {
    readonly Item: {
      readonly PK: { readonly S: string };
      readonly SK: { readonly S: string };
      readonly SPORT: { readonly S: string };
      readonly TEAM: { readonly S: string };
      readonly BOOK: { readonly S: string };
      readonly PLAYER: { readonly S: string };
      readonly STAT_KEY: { readonly S: string };
      readonly DIRECTION: { readonly S: string };
      readonly SOFT_LINE: { readonly N: string };
      readonly SHARP_LINE: { readonly N: string };
      readonly EV_5FLEX_PCT: { readonly N: string };
      readonly TTL_EXPIRY: { readonly N: string };
    };
  };
}

function normalizePlayerKey(name: string): string {
  return name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

/**
 * Computes DynamoDB/Kinesis-style Change-Data-Capture INSERT/MODIFY events
 * from consecutive soft-book discrepancy snapshots with zero AWS runtime cost.
 */
export function computeOddsCdcDeltas(
  prevEdges: readonly EvOpportunityRow[] | null,
  currEdges: readonly EvOpportunityRow[],
  nowIso: string = new Date().toISOString(),
  maxEvents = 40,
): OddsCdcStreamPayload {
  const epochMs = Math.max(0, Date.parse(nowIso) || Date.now());
  const ttlEpochSec = Math.floor(epochMs / 1000) + 365 * 24 * 60 * 60;
  const prevById = new Map<string, EvOpportunityRow>();
  for (const edge of prevEdges ?? []) {
    prevById.set(edge.id, edge);
  }

  const events: OddsCdcEvent[] = [];
  const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };
  let inserts = 0;
  let modifies = 0;

  for (const curr of currEdges) {
    const prev = prevById.get(curr.id);
    let eventType: CdcEventType | null = null;
    let lineDelta = curr.line_gap ?? Math.round(Math.abs(curr.sharp_line - curr.soft_line) * 100) / 100;

    if (!prev) {
      eventType = "INSERT";
    } else {
      const softDiff = Math.round((curr.soft_line - prev.soft_line) * 100) / 100;
      const sharpDiff = Math.round((curr.sharp_line - prev.sharp_line) * 100) / 100;
      const evDiff = Math.abs(curr.ev_5flex_pct - prev.ev_5flex_pct);
      if (softDiff !== 0 || sharpDiff !== 0 || evDiff >= 0.25) {
        eventType = "MODIFY";
        lineDelta = softDiff !== 0 ? softDiff : sharpDiff;
      }
    }

    if (!eventType) continue;
    const sport = curr.sport.toUpperCase();
    const team = (curr.team || "UNK").trim().toUpperCase() || "UNK";
    const pk = `${sport}#${team}#${normalizePlayerKey(curr.player_name)}`;
    const sk = `ODDS#${epochMs}#${curr.book.toUpperCase()}#${curr.stat_key}`;

    if (eventType === "INSERT") inserts += 1;
    else modifies += 1;
    bySport[sport] = (bySport[sport] ?? 0) + 1;

    events.push({
      eventType,
      pk,
      sk,
      sport,
      team,
      book: curr.book,
      playerName: curr.player_name,
      statDisplay: curr.stat_display,
      statKey: curr.stat_key,
      direction: curr.direction,
      softLine: curr.soft_line,
      sharpLine: curr.sharp_line,
      lineDelta,
      ev5FlexPct: curr.ev_5flex_pct,
      ttlEpochSec,
      observedAtUtc: nowIso,
    });
  }

  events.sort((a, b) => {
    if (a.eventType !== b.eventType) return a.eventType === "MODIFY" ? -1 : 1;
    return b.ev5FlexPct - a.ev5FlexPct;
  });

  return {
    schema: "gse.odds_cdc_stream.v1",
    generatedAtUtc: nowIso,
    counts: {
      totalEvents: events.length,
      inserts,
      modifies,
      bySport,
    },
    sportVelocity: bySport,
    events: events.slice(0, maxEvents),
  };
}

/** Formats CDC events into BatchWriteItem PutRequest envelopes for aws/aws-emulator local dev. */
export function formatDynamoDbEmulatorPutRequests(
  events: readonly OddsCdcEvent[],
): DynamoDbEmulatorPutRequest[] {
  return events.map((ev) => ({
    PutRequest: {
      Item: {
        PK: { S: ev.pk },
        SK: { S: ev.sk },
        SPORT: { S: ev.sport },
        TEAM: { S: ev.team },
        BOOK: { S: ev.book },
        PLAYER: { S: ev.playerName },
        STAT_KEY: { S: ev.statKey },
        DIRECTION: { S: ev.direction },
        SOFT_LINE: { N: String(ev.softLine) },
        SHARP_LINE: { N: String(ev.sharpLine) },
        EV_5FLEX_PCT: { N: String(ev.ev5FlexPct) },
        TTL_EXPIRY: { N: String(ev.ttlEpochSec) },
      },
    },
  }));
}

let lastBoardEdges: readonly EvOpportunityRow[] | null = null;

export function getOddsCdcStreamBaseline(): readonly EvOpportunityRow[] | null {
  return lastBoardEdges;
}

export function setOddsCdcStreamBaseline(edges: readonly EvOpportunityRow[]): void {
  lastBoardEdges = edges;
}

export function resetOddsCdcStreamBaseline(): void {
  lastBoardEdges = null;
}
