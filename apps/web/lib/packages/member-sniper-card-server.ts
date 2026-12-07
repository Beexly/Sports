/**
 * Server-only loader for the verified Week 12 Sniper-5 member card, Merkle
 * commitment receipt, and rich member pack extensions (360 props summary,
 * correlated SGP constructions, and cross-game parlays).
 *
 * FAIL-CLOSED INVARIANT:
 * - Never reads or returns any sniper play or pack extension when `unlocked !== true`.
 * - Resolves card & Merkle commitment paths dynamically via
 *   `data/published/active_member_delivery_manifest.json` (with safe path
 *   validation strictly confined under `data/`) before falling back to the
 *   pinned default paths.
 * - Fails closed (`unlocked: false`, `sniperPlays: []`) if `manifest.expected_merkle_root`
 *   does not match `commitment.merkle_root`.
 * - Routes every unlocked payload through `buildMemberSlateAccessPayload` so
 *   `member-delivery.ts` enforces the redaction/delivery contract.
 * - Strips internal math/model fields (`p_mean`, `p_low_90`, `p_high_90`,
 *   `edge`, `walkforward_record`), excludes scratched Tee Higgins active recommendations,
 *   and enforces `XX/100` confidence notation (zero `%`).
 */

import fs from "node:fs";
import path from "node:path";
import { db, isStubMode } from "@sports/db";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";
import { verifySaltedMerkleCommitment } from "./salted-merkle";
import {
  buildMemberSlateAccessPayload,
  type MemberSlateAccessPayload,
} from "./member-delivery";

const DEFAULT_SLATE_KEY = "w12_sunday_11game_sniper";
const MANIFEST_RELPATH = "data/published/active_member_delivery_manifest.json";
const DEFAULT_CARD_RELPATH = "data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json";
const DEFAULT_COMMITMENT_RELPATH = "data/engine/week12_sunday_merkle_commitment.json";
const SUNDAY_PACK_RELPATH = "data/engine/week12_sunday_pack_2026_11_29.json";

export interface MemberSniperPlay {
  readonly pickId: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly market: string;
  readonly selection: string;
  readonly line: number | null;
  readonly americanOdds: number;
  readonly grade: string;
  readonly confidence: string;
  readonly units: string;
  readonly environment: string;
  readonly kickoffUtc: string;
}

export interface MemberParlayLeg {
  readonly matchup: string;
  readonly selection: string;
  readonly market: string;
  readonly confidence: string;
}

export interface MemberParlayConstruction {
  readonly id: string;
  readonly title: string;
  readonly matchup: string;
  readonly marketOdds: string;
  readonly fairOdds: string;
  readonly confidence: string;
  readonly rationale: string;
  readonly legs: readonly MemberParlayLeg[];
}

export interface MemberProp360Highlight {
  readonly matchup: string;
  readonly player: string;
  readonly team: string;
  readonly position: string;
  readonly market: string;
  readonly rangeLow: number;
  readonly medianProjection: number;
  readonly rangeHigh: number;
  readonly matchupRead: string;
  readonly confidence: string;
}

export interface MemberProps360Summary {
  readonly totalProjections: number;
  readonly gamesCovered: number;
  readonly highlights: readonly MemberProp360Highlight[];
}

export interface VerifiedMemberSniperDelivery extends MemberSlateAccessPayload {
  readonly sniperPlays: readonly MemberSniperPlay[];
  readonly merkleRoot: string | null;
  readonly generatedAtUtc: string | null;
  readonly slateKey: string;
  readonly sgpConstructions?: readonly MemberParlayConstruction[];
  readonly crossGameParlays?: readonly MemberParlayConstruction[];
  readonly props360Summary?: MemberProps360Summary | null;
}

function isSafeDataRelpath(relpath: unknown): relpath is string {
  if (typeof relpath !== "string") return false;
  const trimmed = relpath.trim().replace(/\\/g, "/");
  if (!trimmed.startsWith("data/") || trimmed.includes("..") || trimmed.startsWith("/")) {
    return false;
  }
  return trimmed.endsWith(".json");
}

function readJsonFromSafeRelpath(relpath: string): Record<string, unknown> | null {
  if (!isSafeDataRelpath(relpath)) return null;
  const parts = relpath.trim().replace(/\\/g, "/").split("/");
  const roots = [process.cwd(), path.resolve(process.cwd(), "..", "..")];
  for (const baseRoot of roots) {
    try {
      const dataRoot = path.resolve(baseRoot, "data");
      const filePath = path.resolve(baseRoot, ...parts);
      if (!filePath.startsWith(dataRoot + path.sep)) continue;
      if (!fs.existsSync(filePath)) continue;
      const parsed: unknown = JSON.parse(fs.readFileSync(filePath, "utf-8"));
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, unknown>;
      }
    } catch {
      return null;
    }
  }
  return null;
}

function stripPercentAndInternalMath(text: unknown): string {
  return String(text ?? "")
    .replace(new RegExp("\\x25", "g"), " pct")
    .replace(
      /\b(jev|sinkhorn[-\s]*knopp|sinkhorn|cholesky|hmnn|dropconnect|tau_hat|romano\s*cqr|10,000\s*worlds|copula|hurdle_gamma)\b/gi,
      "matchup",
    )
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\s{2,}/g, " ")
    .trim();
}

function formatStrictConfidence100(raw: unknown, fallback = 60): string {
  if (typeof raw === "number" && Number.isFinite(raw)) {
    const scaled = raw <= 1 ? Math.round(raw * 100) : Math.round(raw);
    const bounded = Math.min(78, Math.max(50, scaled));
    return `${bounded}/100`;
  }
  const cleaned = String(raw ?? "")
    .trim()
    .replace(new RegExp("\\x25", "g"), "");
  const m = cleaned.match(/^(\d{1,3})(?:\/100)?$/);
  if (m) {
    const bounded = Math.min(78, Math.max(50, Number(m[1])));
    return `${bounded}/100`;
  }
  return `${Math.min(78, Math.max(50, fallback))}/100`;
}

function containsScratchedTeeHiggins(text: string): boolean {
  return /tee\s+higgins/i.test(text);
}

function mapRawPlay(item: unknown): MemberSniperPlay | null {
  if (!item || typeof item !== "object" || Array.isArray(item)) return null;
  const r = item as Record<string, unknown>;
  const pickId = stripPercentAndInternalMath(r.pickId);
  const matchup = stripPercentAndInternalMath(r.matchup);
  const market = stripPercentAndInternalMath(r.market);
  const selection = stripPercentAndInternalMath(r.selection);
  if (!pickId || !matchup || !market || !selection) return null;
  if (containsScratchedTeeHiggins(selection)) return null;

  return {
    pickId,
    gameId: stripPercentAndInternalMath(r.gameId) || pickId,
    matchup,
    market,
    selection,
    line: typeof r.line === "number" && Number.isFinite(r.line) ? r.line : null,
    americanOdds:
      typeof r.american_odds === "number" && Number.isFinite(r.american_odds)
        ? r.american_odds
        : -110,
    grade: stripPercentAndInternalMath(r.grade) || "STRONG_PLAY",
    confidence: formatStrictConfidence100(r.confidence, 59),
    units: stripPercentAndInternalMath(r.units) || "0.5u",
    environment: stripPercentAndInternalMath(r.environment) || "standard",
    kickoffUtc: stripPercentAndInternalMath(r.kickoff_utc),
  };
}

function mapRawParlayList(rawList: unknown, prefix: string): MemberParlayConstruction[] {
  if (!Array.isArray(rawList)) return [];
  const out: MemberParlayConstruction[] = [];
  for (let idx = 0; idx < rawList.length; idx += 1) {
    const item = rawList[idx];
    if (!item || typeof item !== "object" || Array.isArray(item)) continue;
    const rec = item as Record<string, unknown>;
    if (rec.decision === "PASS") continue;

    const rawLegs = Array.isArray(rec.legs) ? rec.legs : [];
    const legs: MemberParlayLeg[] = [];
    let hasScratched = false;
    for (const rawLeg of rawLegs) {
      if (typeof rawLeg === "string") {
        const sel = stripPercentAndInternalMath(rawLeg);
        if (containsScratchedTeeHiggins(sel)) {
          hasScratched = true;
          break;
        }
        if (sel) {
          legs.push({
            matchup: stripPercentAndInternalMath(rec.matchup) || "Week 12",
            selection: sel,
            market: "LEG",
            confidence: formatStrictConfidence100(rec.confidence ?? rec.conviction, 62),
          });
        }
      } else if (rawLeg && typeof rawLeg === "object" && !Array.isArray(rawLeg)) {
        const lObj = rawLeg as Record<string, unknown>;
        const sel = stripPercentAndInternalMath(
          lObj.selection ?? lObj.description ?? lObj.pick ?? "",
        );
        if (containsScratchedTeeHiggins(sel)) {
          hasScratched = true;
          break;
        }
        if (!sel) continue;
        legs.push({
          matchup:
            stripPercentAndInternalMath(lObj.matchup ?? rec.matchup) || "Week 12",
          selection: sel,
          market: stripPercentAndInternalMath(lObj.market ?? lObj.pickType) || "LEG",
          confidence: formatStrictConfidence100(lObj.confidence ?? lObj.conviction, 62),
        });
      }
    }
    if (hasScratched || legs.length === 0) continue;

    const title =
      stripPercentAndInternalMath(rec.title ?? rec.name) ||
      `${stripPercentAndInternalMath(rec.matchup) || "Week 12"} Correlated Construction`;
    if (containsScratchedTeeHiggins(title)) continue;

    out.push({
      id: stripPercentAndInternalMath(rec.id) || `${prefix}_${idx + 1}`,
      title,
      matchup: stripPercentAndInternalMath(rec.matchup) || legs[0]!.matchup,
      marketOdds: stripPercentAndInternalMath(rec.marketOdds ?? rec.market_odds ?? rec.american_odds) || "+180",
      fairOdds: stripPercentAndInternalMath(rec.fairOdds ?? rec.fair_odds) || "+165",
      confidence: formatStrictConfidence100(rec.confidence ?? rec.conviction ?? rec.conviction_score, 62),
      rationale:
        stripPercentAndInternalMath(rec.rationale ?? rec.correlationRationale ?? rec.notes) ||
        "Correlated game-script construction aligned across active Week 12 roles.",
      legs,
    });
  }
  return out;
}

export async function loadVerifiedMemberSniperCardAsync(
  unlocked: boolean,
  opts?: { readonly now?: Date; readonly forceNeon?: boolean },
): Promise<VerifiedMemberSniperDelivery> {
  if (!unlocked) {
    return failClosedResult();
  }

  const sleepBlocked = !opts?.forceNeon && isNeonSleepWindow(opts?.now);
  const canQueryNeon = !isStubMode() && !sleepBlocked && typeof db.nbaSealedSlatePacket?.findUnique === "function";

  if (canQueryNeon) {
    try {
      const row = await db.nbaSealedSlatePacket.findUnique({
        where: { id: "member_sniper_card_v1_latest" },
      });
      if (row && row.payloadJson && typeof row.payloadJson === "object" && !Array.isArray(row.payloadJson)) {
        const pkt = row.payloadJson as Record<string, unknown>;
        const rawPlays = Array.isArray(pkt.sniper_card) ? pkt.sniper_card : [];
        const rawCommitment =
          pkt.commitment && typeof pkt.commitment === "object" && !Array.isArray(pkt.commitment)
            ? (pkt.commitment as Record<string, unknown>)
            : null;
        const rawSalts =
          pkt.salts && typeof pkt.salts === "object" && !Array.isArray(pkt.salts)
            ? (pkt.salts as Record<string, unknown>)
            : null;

        if (!rawCommitment || rawPlays.length === 0) {
          return failClosedResult();
        }

        const verified = verifySaltedMerkleCommitment(
          rawCommitment,
          rawPlays.filter((p): p is Record<string, unknown> => Boolean(p && typeof p === "object" && !Array.isArray(p))),
          rawSalts,
        );
        if (!verified.valid) {
          return failClosedResult();
        }

        const sniperPlays: MemberSniperPlay[] = [];
        for (const item of rawPlays) {
          const mapped = mapRawPlay(item);
          if (mapped) sniperPlays.push(mapped);
        }
        const sgpConstructions = mapRawParlayList(pkt.sgp_constructions, "sgp");
        const crossGameParlays = mapRawParlayList(pkt.cross_game_parlays, "cgp");
        const props360Summary = buildProps360Summary(pkt, pkt);
        const slateKey =
          typeof pkt.slate_key === "string" && pkt.slate_key.trim()
            ? pkt.slate_key.trim()
            : typeof rawCommitment.slateKey === "string" && rawCommitment.slateKey.trim()
              ? rawCommitment.slateKey.trim()
              : "w13_sunday_13game_sniper";

        const access: MemberSlateAccessPayload = buildMemberSlateAccessPayload({
          unlocked: true,
          publicSlate: {
            slateKey,
            merkleRoot: verified.merkle_root ?? null,
          },
          memberData: {
            season: typeof pkt.season === "number" ? pkt.season : undefined,
            week: typeof pkt.week === "number" ? pkt.week : undefined,
            sniperCard: sniperPlays.map((p) => ({
              pickId: p.pickId,
              gameId: p.gameId,
              matchup: p.matchup,
              market: p.market,
              selection: p.selection,
              line: p.line,
              american_odds: p.americanOdds,
              grade: p.grade,
              confidence: p.confidence,
              units: p.units,
              environment: p.environment,
              kickoff_utc: p.kickoffUtc,
            })),
          },
        });

        return {
          unlocked: true,
          generatedAtUtc:
            typeof pkt.frozen_at_utc === "string" && pkt.frozen_at_utc.trim()
              ? pkt.frozen_at_utc.trim()
              : typeof rawCommitment.frozenAtUtc === "string" && rawCommitment.frozenAtUtc.trim()
                ? rawCommitment.frozenAtUtc.trim()
                : new Date().toISOString(),
          publicSlate: access.publicSlate,
          dfsCsvExports: access.dfsCsvExports,
          sniperCard: access.sniperCard,
          sniperPlays,
          sgpConstructions,
          crossGameParlays,
          props360Summary,
          merkleRoot: verified.merkle_root ?? null,
          slateKey,
        };
      }
    } catch {
      // Fall through cleanly to local transition loader on transient DB error
    }
  }

  return loadVerifiedMemberSniperCard(true);
}

const HUMAN_PROP_MARKET_LABELS: Readonly<Record<string, string>> = {
  pass_yds: "Passing Yards",
  rush_yds: "Rushing Yards",
  rec_yds: "Receiving Yards",
  receptions: "Receptions",
  rush_rec_yds: "Rush + Rec Yards",
  pass_tds: "Passing TDs",
  pass_completions: "Pass Completions",
};

function mapMatchupGradeToRead(rawGrade: unknown): { read: string; conf: number } {
  const g = String(rawGrade ?? "").toUpperCase();
  if (g.includes("FAVORABLE_OVER")) {
    return { read: "Favorable usage & coverage matchup (Over lean)", conf: 64 };
  }
  if (g.includes("TOUGH_UNDER")) {
    return { read: "Tight defensive matchup & pressure funnel (Under lean)", conf: 63 };
  }
  return { read: "Balanced role projection", conf: 58 };
}

function buildProps360Summary(
  packDoc: Record<string, unknown> | null,
  cardDoc: Record<string, unknown> | null,
): MemberProps360Summary | null {
  const prebuilt =
    cardDoc?.props_360_summary ??
    cardDoc?.props360Summary ??
    packDoc?.props_360_summary ??
    packDoc?.props360Summary;

  if (prebuilt && typeof prebuilt === "object" && !Array.isArray(prebuilt)) {
    const pb = prebuilt as Record<string, unknown>;
    const rawHighlights = Array.isArray(pb.highlights)
      ? pb.highlights
      : Array.isArray(pb.top_props)
        ? pb.top_props
        : [];
    const highlights: MemberProp360Highlight[] = [];
    for (const item of rawHighlights.slice(0, 18)) {
      if (!item || typeof item !== "object" || Array.isArray(item)) continue;
      const r = item as Record<string, unknown>;
      const player = stripPercentAndInternalMath(r.player ?? r.player_name);
      if (!player || containsScratchedTeeHiggins(player)) continue;
      const rawMarket = stripPercentAndInternalMath(r.market);
      const gradeInfo = mapMatchupGradeToRead(r.matchup_grade ?? r.matchupRead);
      highlights.push({
        matchup: stripPercentAndInternalMath(r.matchup),
        player,
        team: stripPercentAndInternalMath(r.team),
        position: stripPercentAndInternalMath(r.position),
        market: HUMAN_PROP_MARKET_LABELS[rawMarket] ?? rawMarket,
        rangeLow: typeof r.rangeLow === "number" ? r.rangeLow : Number(r.q25 ?? 0),
        medianProjection:
          typeof r.medianProjection === "number" ? r.medianProjection : Number(r.q50 ?? 0),
        rangeHigh: typeof r.rangeHigh === "number" ? r.rangeHigh : Number(r.q75 ?? 0),
        matchupRead:
          stripPercentAndInternalMath(r.matchupRead) || gradeInfo.read,
        confidence: formatStrictConfidence100(r.confidence, gradeInfo.conf),
      });
    }
    return {
      totalProjections:
        typeof pb.totalProjections === "number"
          ? pb.totalProjections
          : typeof pb.total_projections === "number"
            ? pb.total_projections
            : highlights.length,
      gamesCovered:
        typeof pb.gamesCovered === "number"
          ? pb.gamesCovered
          : typeof pb.games_covered === "number"
            ? pb.games_covered
            : new Set(highlights.map((h) => h.matchup)).size,
      highlights,
    };
  }

  const rawProjs = Array.isArray(packDoc?.player_prop_projections)
    ? packDoc.player_prop_projections
    : Array.isArray(cardDoc?.player_prop_projections)
      ? cardDoc.player_prop_projections
      : [];
  if (rawProjs.length === 0) return null;

  const cleanRows: MemberProp360Highlight[] = [];
  const gamesSet = new Set<string>();
  for (const item of rawProjs) {
    if (!item || typeof item !== "object" || Array.isArray(item)) continue;
    const r = item as Record<string, unknown>;
    const player = stripPercentAndInternalMath(r.player ?? r.player_name);
    if (!player || containsScratchedTeeHiggins(player)) continue;
    const matchup = stripPercentAndInternalMath(r.matchup);
    if (matchup) gamesSet.add(matchup);
    const rawMarket = stripPercentAndInternalMath(r.market);
    const gradeInfo = mapMatchupGradeToRead(r.matchup_grade);
    cleanRows.push({
      matchup,
      player,
      team: stripPercentAndInternalMath(r.team),
      position: stripPercentAndInternalMath(r.position),
      market: HUMAN_PROP_MARKET_LABELS[rawMarket] ?? rawMarket,
      rangeLow: Number(Number(r.q25 ?? 0).toFixed(1)),
      medianProjection: Number(Number(r.q50 ?? 0).toFixed(1)),
      rangeHigh: Number(Number(r.q75 ?? 0).toFixed(1)),
      matchupRead: gradeInfo.read,
      confidence: formatStrictConfidence100(r.confidence, gradeInfo.conf),
    });
  }

  // Prioritize directional matchup reads (FAVORABLE_OVER / TOUGH_UNDER) in top 16 highlights
  const sortedHighlights = [...cleanRows]
    .sort((a, b) => {
      const aDir = a.matchupRead.includes("Balanced") ? 0 : 1;
      const bDir = b.matchupRead.includes("Balanced") ? 0 : 1;
      if (bDir !== aDir) return bDir - aDir;
      return b.medianProjection - a.medianProjection;
    })
    .slice(0, 16);

  return {
    totalProjections: cleanRows.length,
    gamesCovered: gamesSet.size,
    highlights: sortedHighlights,
  };
}

function failClosedResult(slateKey: string = DEFAULT_SLATE_KEY): VerifiedMemberSniperDelivery {
  const base = buildMemberSlateAccessPayload({
    unlocked: false,
    publicSlate: { slateKey },
    memberData: null,
  });
  return {
    ...base,
    sniperPlays: [],
    merkleRoot: null,
    generatedAtUtc: null,
    slateKey,
    sgpConstructions: [],
    crossGameParlays: [],
    props360Summary: null,
  };
}

export function loadVerifiedMemberSniperCard(
  unlocked: boolean,
): VerifiedMemberSniperDelivery {
  if (unlocked !== true) {
    return failClosedResult(DEFAULT_SLATE_KEY);
  }

  const manifest = readJsonFromSafeRelpath(MANIFEST_RELPATH);
  const cardRelpath =
    manifest && isSafeDataRelpath(manifest.calibrated_card_relpath)
      ? manifest.calibrated_card_relpath
      : DEFAULT_CARD_RELPATH;
  const commitmentRelpath =
    manifest && isSafeDataRelpath(manifest.merkle_commitment_relpath)
      ? manifest.merkle_commitment_relpath
      : DEFAULT_COMMITMENT_RELPATH;

  const card = readJsonFromSafeRelpath(cardRelpath);
  const commitment = readJsonFromSafeRelpath(commitmentRelpath);

  const expectedRoot =
    manifest && typeof manifest.expected_merkle_root === "string"
      ? manifest.expected_merkle_root.trim()
      : "";
  const actualRoot =
    typeof commitment?.merkle_root === "string"
      ? commitment.merkle_root.trim()
      : "";

  if (expectedRoot && expectedRoot !== actualRoot) {
    return failClosedResult(DEFAULT_SLATE_KEY);
  }

  const packDoc = readJsonFromSafeRelpath(SUNDAY_PACK_RELPATH);

  const rawItems = Array.isArray(card?.sniper_card) ? card.sniper_card : [];
  const sniperPlays = rawItems
    .map(mapRawPlay)
    .filter((p): p is MemberSniperPlay => p !== null);

  const sgpConstructions = mapRawParlayList(
    card?.sgp_constructions ??
      card?.sgpConstructions ??
      packDoc?.sgp_constructions ??
      packDoc?.sgpConstructions ??
      packDoc?.correlated_sgps,
    "w12_sgp",
  );
  const crossGameParlays = mapRawParlayList(
    card?.cross_game_parlays ??
      card?.crossGameParlays ??
      card?.official_tracked_giveaway_x_high_conf_parlays ??
      packDoc?.cross_game_parlays ??
      packDoc?.crossGameParlays ??
      packDoc?.plus_money_parlays,
    "w12_parlay",
  );
  const props360Summary = buildProps360Summary(packDoc, card);

  const slateKey =
    typeof commitment?.slateKey === "string" && commitment.slateKey.trim()
      ? commitment.slateKey.trim()
      : manifest && typeof manifest.slate_key === "string" && manifest.slate_key.trim()
        ? manifest.slate_key.trim()
        : DEFAULT_SLATE_KEY;
  const merkleRoot = actualRoot || null;
  const generatedAtUtc =
    typeof card?.generated_at_utc === "string" && card.generated_at_utc.trim()
      ? card.generated_at_utc.trim()
      : null;

  const base = buildMemberSlateAccessPayload({
    unlocked: true,
    publicSlate: {
      slateKey,
      generatedAtUtc,
      merkleRoot,
    },
    memberData: {
      season: 2026,
      week: typeof manifest?.week === "number" ? manifest.week : 12,
      sniperCard: sniperPlays as unknown as Record<string, unknown>[],
    },
  });

  return {
    ...base,
    sniperPlays,
    merkleRoot,
    generatedAtUtc,
    slateKey,
    sgpConstructions,
    crossGameParlays,
    props360Summary,
  };
}
