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
import { resolveActiveNflSlate } from "./current-slate-meta";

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
 * One pack's display copy for the given moment. Pregame: tokens resolved from
 * the calendar. After kickoff: the pack's `postKickoff` override, so nothing
 * on a public surface promises coverage of a game that has already started.
 */
export function resolveStorefrontPackCopy<T extends PickPackageOffering>(
  pack: T,
  now: Date = new Date(),
): T {
  const phase = resolvePrimetimePhase(now);
  const override = pack.postKickoff;
  if (phase === "started" && override) {
    return {
      ...pack,
      title: override.title ?? fillToken(pack.title, null),
      subtitle: override.subtitle ?? pack.subtitle,
      description: override.description ?? pack.description,
      highlights: override.highlights ? [...override.highlights] : pack.highlights,
      badge: override.badge ?? pack.badge,
    } as T;
  }
  const label = formatPrimetimeKickoffEt(resolveActiveNflSlate(now).tnfKickoffIso);
  return {
    ...pack,
    title: fillToken(pack.title, label),
    subtitle: fillToken(pack.subtitle, label),
    description: fillToken(pack.description, label),
    highlights: pack.highlights.map((highlight) => fillToken(highlight, label)),
    badge: pack.badge ? fillToken(pack.badge, label) : pack.badge,
  } as T;
}

export function applyStorefrontPackCopy<T extends PickPackageOffering>(
  packs: readonly T[],
  now: Date = new Date(),
): T[] {
  return packs.map((pack) => resolveStorefrontPackCopy(pack, now));
}