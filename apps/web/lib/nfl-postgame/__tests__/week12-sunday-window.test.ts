import { describe, expect, it } from "vitest";
import {
  isSlateGameKickedOff,
  resolveActiveNflSlateBanner,
  resolveWeek12SundayWindow,
  WEEK12_EARLY_KICKOFF_UTC_MS,
  WEEK12_LATE_KICKOFF_UTC_MS,
  WEEK12_MNF_FINAL_SCORELINE,
  WEEK12_MNF_KICKOFF_UTC_MS,
  WEEK12_SNF_KICKOFF_UTC_MS,
  WEEK12_SUNDAY_ONLY_GAMES,
  WEEK12_SUNDAY_SCHEDULE,
  WEEK12_WINDOW_CLOSE_UTC_MS,
  WEEK13_TNF_OPENER_ET_LABEL,
} from "../public-feed";
import { NFL_2026_SCHEDULE_WINDOWS } from "../../packages/current-slate-meta";

/**
 * WEEK 12 SUNDAY LIVE-SCHEDULE LAW.
 *
 * Production defect, measured live 2026-11-29 20:47Z (3:47 PM ET): /matchups
 * printed "Week 12 Sunday (10 games) kicks off Sun Nov 29 at 1:00 PM ET" while
 * all six 1:00 PM ET games were in the third quarter. The banner described a
 * kicked-off window as upcoming. These cases pin the fix at every boundary.
 */
describe("Week 12 Sunday window", () => {
  it("treats everything before the 1:00 PM ET kickoff as pre-kickoff", () => {
    expect(resolveWeek12SundayWindow(new Date("2026-11-28T00:00:00Z"))).toBe("PRE_KICKOFF");
    expect(resolveWeek12SundayWindow(new Date("2026-11-29T17:59:59Z"))).toBe("PRE_KICKOFF");
  });

  it("opens the early window exactly at 18:00Z", () => {
    expect(resolveWeek12SundayWindow(new Date(WEEK12_EARLY_KICKOFF_UTC_MS))).toBe("EARLY");
    expect(resolveWeek12SundayWindow(new Date("2026-11-29T21:04:59Z"))).toBe("EARLY");
  });

  it("moves to the late window at the 4:05 PM ET kickoff", () => {
    expect(resolveWeek12SundayWindow(new Date(WEEK12_LATE_KICKOFF_UTC_MS))).toBe("LATE");
    expect(resolveWeek12SundayWindow(new Date(WEEK12_SNF_KICKOFF_UTC_MS - 1))).toBe("LATE");
  });

  it("moves to Sunday Night Football at 01:20Z Monday", () => {
    expect(resolveWeek12SundayWindow(new Date(WEEK12_SNF_KICKOFF_UTC_MS))).toBe("SNF");
    expect(resolveWeek12SundayWindow(new Date(WEEK12_MNF_KICKOFF_UTC_MS - 1))).toBe("SNF");
  });

  it("moves to MNF and closes the window", () => {
    expect(resolveWeek12SundayWindow(new Date(WEEK12_MNF_KICKOFF_UTC_MS))).toBe("MNF");
    expect(resolveWeek12SundayWindow(new Date(WEEK12_WINDOW_CLOSE_UTC_MS))).toBe("CLOSED");
  });

  it("marks schedule rows kicked off only after their own verified kickoff", () => {
    const earlyGame = WEEK12_SUNDAY_SCHEDULE[0]!;
    expect(isSlateGameKickedOff(earlyGame, new Date("2026-11-29T17:59:00Z"))).toBe(false);
    expect(isSlateGameKickedOff(earlyGame, new Date("2026-11-29T18:00:00Z"))).toBe(true);

    const lateGame = WEEK12_SUNDAY_SCHEDULE.find((g) => g.matchup === "SEA @ SF")!;
    expect(isSlateGameKickedOff(lateGame, new Date("2026-11-29T20:00:00Z"))).toBe(false);
    expect(isSlateGameKickedOff(lateGame, new Date("2026-11-29T21:25:00Z"))).toBe(true);
  });

  it("never claims a row kicked off when the row carries no kickoff", () => {
    const unknown = { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "X @ Y", away: "X", home: "Y", label: "Sunday Early" };
    expect(isSlateGameKickedOff(unknown, new Date("2026-12-01T00:00:00Z"))).toBe(false);
  });

  it("schedules ten Sunday games plus the Monday night game", () => {
    expect(WEEK12_SUNDAY_ONLY_GAMES).toHaveLength(10);
    expect(WEEK12_SUNDAY_SCHEDULE).toHaveLength(11);
    expect(WEEK12_SUNDAY_SCHEDULE.every((g) => typeof g.kickoffIso === "string")).toBe(true);
  });
});

describe("resolveActiveNflSlateBanner on Week 12 Sunday", () => {
  it("keeps the future tense before kickoff", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-29T13:00:00Z"));
    expect(banner.summary).toContain("kicks off Sun Nov 29 at 1:00 PM ET");
  });

  it("stops promising a kickoff already in the past (production 20:47Z case)", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-29T20:47:00Z"));
    expect(banner.summary).not.toContain("kicks off Sun Nov 29");
    expect(banner.summary).not.toContain("(10 games) kicks off");
    expect(banner.summary).toContain("under way");
    expect(banner.headline.toLowerCase()).not.toContain("black friday");
    expect(banner.eyebrow).toContain("Week 12 Sunday");
  });

  it("tracks the late window without calling it upcoming", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-29T22:00:00Z"));
    expect(banner.summary).toContain("late window is under way");
    expect(banner.summary).not.toContain("kicks off Sun Nov 29");
  });

  it("hands off to Sunday Night Football, then Monday Night Football", () => {
    const snf = resolveActiveNflSlateBanner(new Date("2026-11-30T02:00:00Z"));
    expect(snf.headline).toContain("Sunday Night Football");
    const mnf = resolveActiveNflSlateBanner(new Date("2026-12-01T02:00:00Z"));
    expect(mnf.headline).toContain("Monday Night Football");
    expect(mnf.summary).toContain("kicked off");
  });

  it("stops calling Sunday Night Football upcoming once it has been played (production Monday case)", () => {
    // 2026-11-30 20:40Z = 3:40 PM ET Monday, eight hours after SNF closed.
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-30T20:40:00Z"));
    expect(banner.summary).toContain("Sunday Night Football LV @ CLE has closed");
    expect(banner.summary).not.toContain("at 8:20 PM ET");
    expect(banner.headline).toContain("Monday Night Football tonight");
    expect(banner.eyebrow).toContain("MNF");
  });

  it("keeps Sunday Night Football live while it is actually under way", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-11-30T03:00:00Z"));
    expect(banner.summary).toContain("LV @ CLE is under way");
    expect(banner.summary).not.toContain("has closed");
  });

  it("keeps the MNF window honest after the Monday kickoff", () => {
    const banner = resolveActiveNflSlateBanner(new Date("2026-12-01T01:30:00Z"));
    expect(banner.summary).toContain("Monday Night Football CAR @ TB kicked off at 8:15 PM ET");
    expect(banner.summary).not.toContain("tonight at 8:15 PM ET");
  });

  it("closes the week with the verified MNF final, never calling a finished game pending", () => {
    // Monday Night Football CAR @ TB has closed. The Week-12 close copy must
    // name the real result (Carolina 38 @ Tampa Bay 20) instead of restating the
    // matchup with no score - the same rule the holiday finals already follow.
    const banner = resolveActiveNflSlateBanner(new Date("2026-12-01T05:00:00Z"));
    expect(banner.summary).toContain("Week 12 closed");
    expect(banner.summary).not.toContain("kicks off Sun Nov 29");
    expect(banner.summary).toContain(WEEK12_MNF_FINAL_SCORELINE);
    expect(banner.summary.toLowerCase()).not.toContain("pending");
  });
});

describe("Week 13 opener copy", () => {
  it("names the opener on the ET calendar day, not the UTC day", () => {
    // Production read on Tuesday 2026-12-01 12:40Z: /matchups said
    // "Week 13 opens Thu Dec 4" while the calendar's Week 13 tnfKickoffIso
    // (2026-12-04T01:15:00Z) is Thursday Dec 3, 8:15 PM ET. Dec 4 is a Friday.
    const banner = resolveActiveNflSlateBanner(new Date("2026-12-01T12:40:00Z"));
    expect(banner.summary).toContain("Week 13 opens Thu Dec 3");
    expect(banner.summary).not.toContain("Thu Dec 4");
    expect(banner.headline).toContain("Thu Dec 3");
    expect(banner.headline).not.toContain("Dec 4");
    expect(banner.summary).toContain("KC @ LA");
  });

  it("keeps the copy's opener on the calendar's ET date so they cannot drift", () => {
    const wk13 = NFL_2026_SCHEDULE_WINDOWS.find((w) => w.week === 13)!;
    const etDay = new Intl.DateTimeFormat("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
      timeZone: "America/New_York",
    }).format(new Date(wk13.tnfKickoffIso));
    // Intl renders "Thu, Dec 3"; the copy uses the un-comma'd "Thu Dec 3".
    expect(etDay.replace(",", "")).toBe(WEEK13_TNF_OPENER_ET_LABEL);
    const banner = resolveActiveNflSlateBanner(new Date("2026-12-01T12:40:00Z"));
    expect(banner.summary).toContain(WEEK13_TNF_OPENER_ET_LABEL);
  });
});
