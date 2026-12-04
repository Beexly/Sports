/**
 * Kickoff-aware storefront copy.
 *
 * The catalog carries a `{{PRIMETIME}}` token wherever it would otherwise have
 * to hardcode a relative date ("Today 3:00 PM ET"). That is a doctrine
 * violation twice over: the string is stale on every day except game day, and
 * once the primetime game kicks off the pack is still advertising a pregame
 * deliverable (1Q/1H script, spread calls) for a game already in progress.
 *
 * This module resolves the token from the live slate calendar and, once the
 * primetime kickoff has passed, swaps in the pack's `postKickoff` copy so no
 * public surface sells a pregame promise for a started game.
 *
 * Pure and deterministic: the caller passes `now`. No I/O, no globals.
 */

import type { PickPackageOffering } from "./catalog";
import { resolveActiveNflSlate, type ScheduledSlateWindow } from "./current-slate-meta";

export const PRIMETIME_KICKOFF_TOKEN = "{{PRIMETIME}}";

const EASTERN_TIME_ZONE = "America/New_York";

export type PrimetimePhase = "pregame" | "started";

/** Calendar-derived kickoff label, e.g. "Fri Nov 27, 3:00 PM ET". */
export function formatPrimetimeKickoffEt(tnfKickoffIso: string): string | null {
  const ms = Date.parse(tnfKickoffIso);
  if (!Number.isFinite(ms)) return null;
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: EASTERN_TIME_ZONE,
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  }).formatToParts(new Date(ms));
  const pick = (type: Intl.DateTimeFormatPartTypes): string =>
    parts.find((part) => part.type === type)?.value ?? "";
  const weekday = pick("weekday");
  const month = pick("month");
  const day = pick("day");
  const hour = pick("hour");
  const minute = pick("minute");
  const dayPeriod = pick("dayPeriod");
  if (!month || !day || !hour || !minute || !dayPeriod) return null;
  return `${weekday} ${month} ${day}, ${hour}:${minute} ${dayPeriod} ET`;
}

export function resolvePrimetimePhase(now: Date = new Date()): PrimetimePhase {
  const window = resolveActiveNflSlate(now);
  const kickoff = Date.parse(window.tnfKickoffIso);
  if (!Number.isFinite(kickoff)) return "pregame";
  return now.getTime() >= kickoff ? "started" : "pregame";
}

function fillToken(text: string, label: string | null): string {
  if (!text.includes(PRIMETIME_KICKOFF_TOKEN)) return text;
  if (label) return text.split(PRIMETIME_KICKOFF_TOKEN).join(label);
  // Unparseable calendar: drop the parenthetical rather than print a token.
  return text
    .replace(new RegExp(`\\s*\\(\\s*${PRIMETIME_KICKOFF_TOKEN}\\s*\\)`, "g"), "")
    .split(PRIMETIME_KICKOFF_TOKEN)
    .join("");
}

/**
 * Copy rewrite for packs with no hand-written `postKickoff` variant. Applied
 * only after the primetime game has started, so no public pack page can keep
 * offering a "Black Friday (DEN @ PIT)" deliverable for a live game.
 * Ordered longest-first so the specific phrasings win over the generic ones.
 */
const PRIMETIME_PROMISE_REWRITES: ReadonlyArray<readonly [RegExp, string]> = [
  [/Black Friday Showdown \+ Sunday Optimal/g, "Sunday Classic Optimal"],
  [/Black Friday Showdown \(DEN @ PIT\) and /g, ""],
  [/Black Friday Showdown & /g, ""],
  [/Black Friday \(DEN @ PIT\) and the /g, "the "],
  [/Black Friday \(DEN @ PIT\) & /g, ""],
  [/Black Friday \(DEN @ PIT\) \+ /g, ""],
  [/Black Friday \(DEN @ PIT\)/g, "Denver @ Pittsburgh"],
  [/Black Friday & Sunday/g, "Sunday"],
  [/Black Friday \+ Sunday/g, "Sunday"],
  [/Black Friday & /g, ""],
  [/DEN @ PIT & /g, ""],
];

export function scrubPrimetimePromises(text: string): string {
  let out = text;
  for (const [pattern, replacement] of PRIMETIME_PROMISE_REWRITES) {
    out = out.replace(pattern, replacement);
  }
  return out
    .replace(/\s{2,}/g, " ")
    .replace(/\s+\)/g, ")")
    .replace(/\(\s+/g, "(")
    .replace(/\(\s*\)/g, "")
    .trim();
}

export function rollSlateCopyForward(text: string, slate: ScheduledSlateWindow): string {
  if (slate.week <= 12) return text;
  const cleanMnf = slate.mnfMatchup.replace(/\s*\(MNF[^)]*\)\s*/gi, "").trim();
  const mnfDisplay = /^MNF\b/i.test(cleanMnf)
    ? cleanMnf
    : cleanMnf.includes("@")
      ? `MNF ${cleanMnf}`
      : cleanMnf;
  return text
    .replace(/Week 12 Black Friday \(DEN @ PIT\) & Sunday/g, slate.slateLabel)
    .replace(/Week 12 Black Friday & Sunday/g, slate.slateLabel)
    .replace(/Week 12 Sunday Main & MNF CAR @ TB/g, `${slate.slateLabel} (${slate.matchupsSummary})`)
    .replace(/WEEK 12 ALL-ACCESS VIP/g, `${slate.slateLabel.toUpperCase()} ALL-ACCESS VIP`)
    .replace(/WEEK 12 SUNDAY MAIN SLATE/g, `${slate.slateLabel.toUpperCase()} SUNDAY MAIN SLATE`)
    .replace(/WEEK 12 BLACK FRIDAY & SUNDAY/g, `${slate.slateLabel.toUpperCase()} FULL SLATE`)
    .replace(/Week 12 Black Friday DEN @ PIT(?: Showdown)?(?: \(#157076\))?/g, `${slate.slateLabel} Primetime`)
    .replace(/Black Friday DEN @ PIT(?: Showdown)?(?: \(#157076\))?/g, `${slate.slateLabel} Primetime`)
    .replace(/Black Friday Showdown(?: \(#157076\))?/g, `${slate.slateLabel} Primetime`)
    .replace(/DEN @ PIT/g, slate.tnfMatchup)
    .replace(/Sun Nov 29\s*-\s*Mon Nov 30/g, `${slate.sundayMainDateLabel} - ${cleanMnf}`)
    .replace(/Sunday Nov 29 Main \(10 Games\)\s*\+\s*MNF CAR @ TB/g, slate.matchupsSummary)
    .replace(/Sunday Nov 29|Sun Nov 29/g, slate.sundayMainDateLabel)
    .replace(/Mon Nov 30/g, cleanMnf)
    .replace(/MNF CAR @ TB/g, mnfDisplay)
    .replace(/WEEK 12/g, slate.slateLabel.toUpperCase())
    .replace(/Week 12/g, slate.slateLabel)
    .replace(/WK 12/g, `WK ${slate.week}`);
}

/**
 * One pack's display copy for the given moment. Pregame: tokens resolved from
 * the calendar. After kickoff: the pack's `postKickoff` override, so nothing
 * on a public surface promises coverage of a game that has already started.
 */
export function resolveStorefrontPackCopy<T extends PickPackageOffering>(
  pack: T,
  now: Date = new Date(),
): T {
  const slate = resolveActiveNflSlate(now);
  const phase = resolvePrimetimePhase(now);
  const override = pack.postKickoff;
  if (phase === "started" && override) {
    return {
      ...pack,
      title: rollSlateCopyForward(override.title ?? fillToken(pack.title, null), slate),
      subtitle: rollSlateCopyForward(override.subtitle ?? pack.subtitle, slate),
      description: rollSlateCopyForward(override.description ?? pack.description, slate),
      highlights: (override.highlights ? [...override.highlights] : pack.highlights).map((h) =>
        rollSlateCopyForward(h, slate),
      ),
      badge: override.badge
        ? rollSlateCopyForward(override.badge, slate)
        : pack.badge
          ? rollSlateCopyForward(pack.badge, slate)
          : pack.badge,
    } as T;
  }
  const label = formatPrimetimeKickoffEt(slate.tnfKickoffIso);
  if (phase === "started" && !override) {
    // No hand-written variant: scrub the primetime promise out of the live copy.
    return {
      ...pack,
      title: rollSlateCopyForward(scrubPrimetimePromises(fillToken(pack.title, label)), slate),
      subtitle: rollSlateCopyForward(scrubPrimetimePromises(fillToken(pack.subtitle, label)), slate),
      description: rollSlateCopyForward(scrubPrimetimePromises(fillToken(pack.description, label)), slate),
      highlights: pack.highlights.map((highlight) =>
        rollSlateCopyForward(scrubPrimetimePromises(fillToken(highlight, label)), slate),
      ),
      badge: pack.badge
        ? rollSlateCopyForward(scrubPrimetimePromises(fillToken(pack.badge, label)), slate)
        : pack.badge,
    } as T;
  }
  return {
    ...pack,
    title: rollSlateCopyForward(fillToken(pack.title, label), slate),
    subtitle: rollSlateCopyForward(fillToken(pack.subtitle, label), slate),
    description: rollSlateCopyForward(fillToken(pack.description, label), slate),
    highlights: pack.highlights.map((highlight) =>
      rollSlateCopyForward(fillToken(highlight, label), slate),
    ),
    badge: pack.badge ? rollSlateCopyForward(fillToken(pack.badge, label), slate) : pack.badge,
  } as T;
}

export function applyStorefrontPackCopy<T extends PickPackageOffering>(
  packs: readonly T[],
  now: Date = new Date(),
): T[] {
  return packs.map((pack) => resolveStorefrontPackCopy(pack, now));
}