/**
 * Single Source of Truth for the auto-rotating 2026 NFL slate calendar.
 *
 * Automatically transitions week-by-week from Week 11 MNF -> Week 12 Thanksgiving
 * -> Week 12 Sunday -> Weeks 13-18 -> NFL Playoffs without manual code edits.
 */

import type { PackWindowSlot } from "@/lib/packages/two-door-offers";

export interface ScheduledSlateWindow {
  readonly season: number;
  readonly week: number;
  readonly slateKey: string;
  readonly slateLabel: string;
  readonly primetimeLabel: string;
  readonly tnfMatchup: string;
  readonly tnfKickoffIso: string;
  readonly sundayMainDateLabel: string;
  readonly sundayKickoffIso?: string;
  readonly mnfMatchup: string;
  readonly mnfKickoffIso?: string;
  readonly mnfCutoffIso: string;
  readonly matchupsSummary: string;
  readonly startsAtIso: string;
  readonly endsAtIso: string;
}

export const NFL_2026_SCHEDULE_WINDOWS: readonly ScheduledSlateWindow[] = [
  {
    season: 2026,
    week: 11,
    slateKey: "week-11-mnf",
    slateLabel: "Week 11",
    primetimeLabel: "MNF CIN @ WAS",
    tnfMatchup: "IND @ HOU",
    tnfKickoffIso: "2026-11-20T01:15:00Z",
    sundayMainDateLabel: "Sun Nov 22",
    mnfMatchup: "CIN @ WAS",
    mnfCutoffIso: "2026-11-24T04:30:00Z",
    matchupsSummary: "MNF CIN @ WAS - Up Next: Week 12 Thanksgiving 5-Game Slate",
    startsAtIso: "2026-11-18T00:00:00Z",
    endsAtIso: "2026-11-24T04:30:00Z",
  },
  {
    season: 2026,
    week: 12,
    slateKey: "week-12-sunday",
    slateLabel: "Week 12 Sunday Main Slate",
    primetimeLabel: "Sunday Nov 29 Full Board (10 Games) + MNF CAR @ TB",
    tnfMatchup: "DEN @ PIT (Black Friday)",
    tnfKickoffIso: "2026-11-27T20:00:00Z",
    sundayMainDateLabel: "Sun Nov 29 - Mon Nov 30",
    sundayKickoffIso: "2026-11-29T18:00:00Z",
    mnfMatchup: "CAR @ TB (MNF Nov 30)",
    mnfKickoffIso: "2026-12-01T01:15:00Z",
    mnfCutoffIso: "2026-12-01T04:30:00Z",
    matchupsSummary: "Sun Nov 29 Main Slate (10 Games) + MNF CAR @ TB",
    startsAtIso: "2026-11-24T04:30:00Z",
    endsAtIso: "2026-12-01T04:30:00Z",
  },
  {
    season: 2026,
    week: 13,
    slateKey: "week-13",
    slateLabel: "Week 13",
    primetimeLabel: "TNF KC @ LA + Sun Dec 6 Main + MNF DAL @ SEA",
    tnfMatchup: "KC @ LA",
    tnfKickoffIso: "2026-12-04T01:15:00Z",
    sundayMainDateLabel: "Sun Dec 6",
    sundayKickoffIso: "2026-12-06T18:00:00Z",
    mnfMatchup: "DAL @ SEA",
    mnfKickoffIso: "2026-12-08T01:15:00Z",
    mnfCutoffIso: "2026-12-08T04:30:00Z",
    matchupsSummary: "TNF KC @ LA - Sun Dec 6 Main Slate - MNF DAL @ SEA",
    startsAtIso: "2026-12-01T04:30:00Z",
    endsAtIso: "2026-12-08T04:30:00Z",
  },
  {
    season: 2026,
    week: 14,
    slateKey: "week-14",
    slateLabel: "Week 14",
    primetimeLabel: "Week 14 Primetime + Sunday Main",
    tnfMatchup: "Week 14 TNF",
    tnfKickoffIso: "2026-12-11T01:15:00Z",
    sundayMainDateLabel: "Sun Dec 13",
    sundayKickoffIso: "2026-12-13T18:00:00Z",
    mnfMatchup: "Week 14 MNF",
    mnfCutoffIso: "2026-12-15T04:30:00Z",
    matchupsSummary: "Week 14 Full NFL Card + Live +EV Props & Pick'em Edges",
    startsAtIso: "2026-12-08T04:30:00Z",
    endsAtIso: "2026-12-15T04:30:00Z",
  },
  {
    season: 2026,
    week: 15,
    slateKey: "week-15",
    slateLabel: "Week 15",
    primetimeLabel: "Week 15 Primetime + Sunday Main",
    tnfMatchup: "Week 15 TNF",
    tnfKickoffIso: "2026-12-18T01:15:00Z",
    sundayMainDateLabel: "Sun Dec 20",
    sundayKickoffIso: "2026-12-20T18:00:00Z",
    mnfMatchup: "Week 15 MNF",
    mnfCutoffIso: "2026-12-22T04:30:00Z",
    matchupsSummary: "Week 15 Full NFL Card + Live +EV Props & Pick'em Edges",
    startsAtIso: "2026-12-15T04:30:00Z",
    endsAtIso: "2026-12-22T04:30:00Z",
  },
  {
    season: 2026,
    week: 16,
    slateKey: "week-16",
    slateLabel: "Week 16",
    primetimeLabel: "Week 16 Holiday + Sunday Main",
    tnfMatchup: "Week 16 TNF",
    tnfKickoffIso: "2026-12-25T01:15:00Z",
    sundayMainDateLabel: "Sun Dec 27",
    sundayKickoffIso: "2026-12-27T18:00:00Z",
    mnfMatchup: "Week 16 MNF",
    mnfCutoffIso: "2026-12-29T04:30:00Z",
    matchupsSummary: "Week 16 Playoff Push Slate + Live +EV Props & DK DFS",
    startsAtIso: "2026-12-22T04:30:00Z",
    endsAtIso: "2026-12-29T04:30:00Z",
  },
  {
    season: 2026,
    week: 17,
    slateKey: "week-17",
    slateLabel: "Week 17",
    primetimeLabel: "Week 17 Clincher Slate",
    tnfMatchup: "Week 17 TNF",
    tnfKickoffIso: "2027-01-01T01:15:00Z",
    sundayMainDateLabel: "Sun Jan 3",
    sundayKickoffIso: "2027-01-03T18:00:00Z",
    mnfMatchup: "Week 17 MNF",
    mnfCutoffIso: "2027-01-05T04:30:00Z",
    matchupsSummary: "Week 17 NFL Playoff Clinchers + Multi-Sport +EV Board",
    startsAtIso: "2026-12-29T04:30:00Z",
    endsAtIso: "2027-01-05T04:30:00Z",
  },
  {
    season: 2026,
    week: 18,
    slateKey: "week-18",
    slateLabel: "Week 18",
    primetimeLabel: "Week 18 Finale + Incentive Slate",
    tnfMatchup: "Week 18 Sat",
    tnfKickoffIso: "2027-01-09T21:30:00Z",
    sundayMainDateLabel: "Sun Jan 10",
    sundayKickoffIso: "2027-01-10T18:00:00Z",
    mnfMatchup: "Season Finale",
    mnfCutoffIso: "2027-01-12T04:30:00Z",
    matchupsSummary: "Week 18 Seeding & Contract Incentives Slate",
    startsAtIso: "2027-01-05T04:30:00Z",
    endsAtIso: "2027-01-12T04:30:00Z",
  },
  {
    season: 2026,
    week: 19,
    slateKey: "postseason",
    slateLabel: "NFL Playoffs",
    primetimeLabel: "NFL Postseason Slate",
    tnfMatchup: "Playoff Opener",
    tnfKickoffIso: "2027-01-16T21:30:00Z",
    sundayMainDateLabel: "Jan - Feb 2027",
    mnfMatchup: "Super Bowl LXI",
    mnfCutoffIso: "2027-02-15T06:00:00Z",
    matchupsSummary: "NFL Playoffs + Daily Multi-Sport NBA/NHL/CFB +EV Scanner",
    startsAtIso: "2027-01-12T04:30:00Z",
    endsAtIso: "2027-06-01T00:00:00Z",
  },
];

export function resolveActiveNflSlate(now: Date = new Date()): ScheduledSlateWindow {
  const ms = now.getTime();
  for (const w of NFL_2026_SCHEDULE_WINDOWS) {
    if (ms < Date.parse(w.endsAtIso)) {
      return w;
    }
  }
  return NFL_2026_SCHEDULE_WINDOWS[NFL_2026_SCHEDULE_WINDOWS.length - 1]!;
}

export interface ActiveSlateMeta {
  readonly season: number;
  readonly week: number;
  readonly slateLabel: string;
  readonly primetimeLabel: string;
  readonly headerLabel: string;
  readonly deskEyebrow: string;
  readonly tnfMatchup: string;
  readonly tnfKickoffIso: string;
  readonly sundayMainDateLabel: string;
  readonly mnfMatchup: string;
  readonly slateWindowLabel: string;
  readonly matchupsSummary: string;
}

export function getActiveSlateMeta(now: Date = new Date()): ActiveSlateMeta {
  const active = resolveActiveNflSlate(now);
  return {
    season: active.season,
    week: active.week,
    slateLabel: active.slateLabel,
    primetimeLabel: active.primetimeLabel,
    headerLabel: `Galaxy Sports Edge - ${active.slateLabel} - Live Price Gaps & Galaxy Picks`,
    deskEyebrow: `GALAXY SPORTS EDGE - ${active.slateLabel.toUpperCase()} DESK`,
    tnfMatchup: active.tnfMatchup,
    tnfKickoffIso: active.tnfKickoffIso,
    sundayMainDateLabel: active.sundayMainDateLabel,
    mnfMatchup: active.mnfMatchup,
    slateWindowLabel: `${active.slateLabel}: ${active.matchupsSummary}`,
    matchupsSummary: active.matchupsSummary,
  };
}

export const ACTIVE_SLATE_META: ActiveSlateMeta = getActiveSlateMeta();

export interface ActiveSlateWindow extends ScheduledSlateWindow {
  readonly windowOpenThroughIso: string;
  readonly isSundayWindowOpen: boolean;
}

export function getActiveSlateWindow(now: Date = new Date()): ActiveSlateWindow {
  const active = resolveActiveNflSlate(now);
  const windowOpenThroughIso = active.mnfKickoffIso ?? active.mnfCutoffIso;
  return {
    ...active,
    windowOpenThroughIso,
    isSundayWindowOpen: isPackWindowOpen("SUNDAY_FULL", now),
  };
}

/**
 * Computes whether a package window slot is still open at `now`.
 * Keeps `SUNDAY_FULL` (`sunday-full-slate-pack`) and weekly/weekend passes open
 * through `mnfCutoffIso` so Sunday Late, SNF, and MNF buyers stay served while
 * `SUN_EARLY` closes strictly at `sundayKickoffIso` (12:00 PM CT).
 */
export function isPackWindowOpen(windowSlot: PackWindowSlot | string, now: Date = new Date()): boolean {
  const active = resolveActiveNflSlate(now);
  const nowMs = now.getTime();
  const cutoffMs = Date.parse(active.mnfCutoffIso);
  if (windowSlot === "TNF" || windowSlot === "PRIMETIME") {
    return nowMs < Date.parse(active.tnfKickoffIso);
  }
  if (windowSlot === "THANKSGIVING_SLATE") {
    return nowMs < Date.parse("2026-11-27T20:00:00Z");
  }
  if (windowSlot === "SUN_EARLY") {
    const sunCutoff = active.sundayKickoffIso ? Date.parse(active.sundayKickoffIso) : cutoffMs;
    if (Number.isFinite(sunCutoff)) return nowMs < sunCutoff;
  }
  if (windowSlot === "SUNDAY_FULL" || windowSlot === "SUN_MAIN") {
    if (Number.isFinite(cutoffMs)) return nowMs < cutoffMs;
  }
  if (windowSlot === "MNF") {
    const mnfStart = active.mnfKickoffIso ? Date.parse(active.mnfKickoffIso) : cutoffMs;
    if (Number.isFinite(mnfStart)) return nowMs < mnfStart;
  }
  if (!Number.isFinite(cutoffMs)) return true;
  return nowMs < cutoffMs;
}
