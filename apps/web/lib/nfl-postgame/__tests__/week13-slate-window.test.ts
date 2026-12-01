import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  etDayLabel,
  etTimeLabel,
  isSlateGameKickedOff,
  resolveActiveNflSlateBanner,
  resolveWeek13SlateWindow,
  WEEK12_WINDOW_CLOSE_UTC_MS,
  WEEK13_BANNER_UTC_MS,
  WEEK13_MNF_KICKOFF_UTC_MS,
  WEEK13_MNF_MATCHUP,
  WEEK13_SCHEDULE,
  WEEK13_SNF_KICKOFF_UTC_MS,
  WEEK13_SNF_FINAL_UTC_MS,
  WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS,
  WEEK13_SUNDAY_LATE2_KICKOFF_UTC_MS,
  WEEK13_SUNDAY_LATE_KICKOFF_UTC_MS,
  WEEK13_SUNDAY_ONLY_GAMES,
  WEEK13_TNF_FINAL_UTC_MS,
  WEEK13_TNF_KICKOFF_UTC_MS,
  WEEK13_TNF_MATCHUP,
  WEEK13_TNF_OPENER_ET_LABEL,
  WEEK13_WINDOW_CLOSE_UTC_MS,
} from "../public-feed";
import { NFL_2026_SCHEDULE_WINDOWS } from "../../packages/current-slate-meta";

/**
 * WEEK 13 SLATE LAW.
 *
 * Production read on 2026-12-01 (Tuesday after MNF closed Week 12): /matchups
 * still rendered Week-12 close copy and had no Week-13 branch at all, so the
 * banner would describe a closed week until someone remembered to edit it. The
 * fixtures are the committed ESPN artifact; these cases pin the handoff, every
 * window boundary, and the ET labels derived from the UTC kickoffs.
 */
describe("Week 12 -> Week 13 handoff", () => {
  it("keeps the verified Week-12 final through the Tuesday-morning window", () => {
    const banner = resolveActiveNflSlateBanner(new Date(WEEK12_WINDOW_CLOSE_UTC_MS + 30 * 60 * 1000));
    expect(banner.phase).toBe("WEEK_12_SUNDAY");
    expect(banner.summary).toContain("Week 12 closed");
  });

  it("rolls to the Week-13 banner at the handoff and never repeats Week-12 copy", () => {
    const before = resolveActiveNflSlateBanner(new Date(WEEK13_BANNER_UTC_MS - 1));
    const after = resolveActiveNflSlateBanner(new Date(WEEK13_BANNER_UTC_MS));
    expect(before.phase).toBe("WEEK_12_SUNDAY");
    expect(after.phase).toBe("WEEK_13");
    expect(after.week).toBe(13);
    expect(after.summary).toContain("Week 13 opens");
    expect(after.headline).toContain(WEEK13_TNF_OPENER_ET_LABEL);
    expect(after.headline).not.toContain("Week 12 complete");
  });
});

describe("Week 13 schedule provenance", () => {
  it("carries all 14 games with a verified UTC kickoff", () => {
    expect(WEEK13_SCHEDULE).toHaveLength(14);
    expect(WEEK13_SUNDAY_ONLY_GAMES).toHaveLength(12);
    expect(WEEK13_SCHEDULE.every((game) => typeof game.kickoffIso === "string")).toBe(true);
  });

  it("matches the committed ESPN Week 13 artifact row for row", () => {
    const artifactPath = resolve(
      __dirname,
      "../../../../../data/engine/espn_2026_week13_scoreboard.json",
    );
    const artifact = JSON.parse(readFileSync(artifactPath, "utf-8")) as {
      week?: { number?: number };
      events?: {
        date: string;
        competitions: {
          competitors: { homeAway: string; team: { abbreviation: string } }[];
        }[];
      }[];
    };
    expect(artifact.week?.number).toBe(13);

    const rows = new Map(WEEK13_SCHEDULE.map((game) => [game.matchup, game]));
    const events = artifact.events ?? [];
    expect(events).toHaveLength(WEEK13_SCHEDULE.length);

    // ESPN abbreviates Washington `WSH`; every public row in this feed (Week 12
    // included) uses the NFL's `WAS`. Keep the site form and translate here so
    // the check still compares every fixture to the artifact.
    const ESPN_TO_SITE: Readonly<Record<string, string>> = { WSH: "WAS" };

    for (const event of events) {
      const competitors = event.competitions[0]!.competitors;
      const away = ESPN_TO_SITE[competitors.find((c) => c.homeAway === "away")!.team.abbreviation] ?? competitors.find((c) => c.homeAway === "away")!.team.abbreviation;
      const home = ESPN_TO_SITE[competitors.find((c) => c.homeAway === "home")!.team.abbreviation] ?? competitors.find((c) => c.homeAway === "home")!.team.abbreviation;
      const row = rows.get(`${away} @ ${home}`);
      expect(row, `missing schedule row for ${away} @ ${home}`).toBeDefined();
      // ESPN reports `2026-12-04T01:15Z`; Date.parse reads it as the same instant.
      expect(Date.parse(row!.kickoffIso!)).toBe(Date.parse(event.date));
    }
  });

  it("derives every ET label from the UTC kickoff instead of typing it", () => {
    for (const game of WEEK13_SCHEDULE) {
      const kickoff = new Date(Date.parse(game.kickoffIso!));
      expect(game.timeEt).toBe(etTimeLabel(kickoff));
      expect(game.date).toBe(
        new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" }).format(kickoff),
      );
      const etDay = new Intl.DateTimeFormat("en-US", {
        weekday: "short",
        timeZone: "America/New_York",
      }).format(kickoff);
      expect(game.day).toBe(etDay);
    }
  });

  it("agrees with the single-source slate calendar on the primetime kickoffs", () => {
    const wk13 = NFL_2026_SCHEDULE_WINDOWS.find((window) => window.week === 13)!;
    expect(WEEK13_TNF_KICKOFF_UTC_MS).toBe(Date.parse(wk13.tnfKickoffIso));
    expect(WEEK13_MNF_KICKOFF_UTC_MS).toBe(Date.parse(wk13.mnfKickoffIso!));
    expect(WEEK13_WINDOW_CLOSE_UTC_MS).toBe(Date.parse(wk13.mnfCutoffIso));
    expect(WEEK13_TNF_MATCHUP).toBe(wk13.tnfMatchup);
    expect(WEEK13_MNF_MATCHUP).toBe(wk13.mnfMatchup);
    expect(etDayLabel(new Date(WEEK13_TNF_KICKOFF_UTC_MS))).toBe(WEEK13_TNF_OPENER_ET_LABEL);
  });

  it("never claims a row kicked off before its own verified kickoff", () => {
    for (const game of WEEK13_SCHEDULE) {
      const kickoff = Date.parse(game.kickoffIso!);
      expect(isSlateGameKickedOff(game, new Date(kickoff - 1))).toBe(false);
      expect(isSlateGameKickedOff(game, new Date(kickoff))).toBe(true);
    }
  });
});

describe("Week 13 window boundaries", () => {
  it("walks TNF -> closed -> Sunday -> late -> SNF -> MNF -> closed", () => {
    expect(resolveWeek13SlateWindow(new Date(WEEK13_TNF_KICKOFF_UTC_MS - 1))).toBe("PRE_KICKOFF");
    expect(resolveWeek13SlateWindow(new Date(WEEK13_TNF_KICKOFF_UTC_MS))).toBe("TNF");
    expect(resolveWeek13SlateWindow(new Date(WEEK13_TNF_FINAL_UTC_MS))).toBe("TNF_CLOSED");
    expect(resolveWeek13SlateWindow(new Date(WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS))).toBe(
      "SUNDAY_EARLY",
    );
    expect(resolveWeek13SlateWindow(new Date(WEEK13_SUNDAY_LATE_KICKOFF_UTC_MS))).toBe(
      "SUNDAY_LATE",
    );
    expect(resolveWeek13SlateWindow(new Date(WEEK13_SNF_KICKOFF_UTC_MS))).toBe("SNF");
    expect(resolveWeek13SlateWindow(new Date(WEEK13_MNF_KICKOFF_UTC_MS))).toBe("MNF");
    expect(resolveWeek13SlateWindow(new Date(WEEK13_WINDOW_CLOSE_UTC_MS))).toBe("CLOSED");
  });

  it("says TNF is under way only while it is, then says it closed", () => {
    const live = resolveActiveNflSlateBanner(new Date(WEEK13_TNF_KICKOFF_UTC_MS + 60 * 1000));
    expect(live.headline).toContain("under way");
    expect(live.summary).toContain("kicked off at 8:15 PM ET");
    const closed = resolveActiveNflSlateBanner(new Date(WEEK13_TNF_FINAL_UTC_MS));
    expect(closed.summary).toContain("has closed");
    expect(closed.summary).not.toContain("is under way");
    expect(closed.headline).toContain("Week 13 continues");
  });

  it("tracks the Sunday windows without calling a kicked-off window upcoming", () => {
    const early = resolveActiveNflSlateBanner(new Date(WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS));
    expect(early.summary).toContain("1:00 PM ET window has kicked off");
    expect(early.summary).not.toContain("kicks off");
    expect(early.eyebrow).toContain("Week 13");

    const lateFirst = resolveActiveNflSlateBanner(new Date(WEEK13_SUNDAY_LATE_KICKOFF_UTC_MS));
    expect(lateFirst.summary).toContain("late window is under way with the 4:05 PM ET kickoffs");
    const lateSecond = resolveActiveNflSlateBanner(new Date(WEEK13_SUNDAY_LATE2_KICKOFF_UTC_MS));
    expect(lateSecond.summary).toContain("through the 4:25 PM ET kickoffs");
  });

  it("hands off from Sunday Night to Monday Night and closes the week", () => {
    const snf = resolveActiveNflSlateBanner(new Date(WEEK13_SNF_KICKOFF_UTC_MS));
    expect(snf.headline).toContain("Sunday Night Football");
    expect(snf.summary).toContain("is under way at 8:20 PM ET");

    const afterSnf = resolveActiveNflSlateBanner(new Date(WEEK13_SNF_FINAL_UTC_MS));
    expect(afterSnf.summary).toContain("has closed");
    expect(afterSnf.headline).toContain("Monday Night Football tonight");

    const mnf = resolveActiveNflSlateBanner(new Date(WEEK13_MNF_KICKOFF_UTC_MS));
    expect(mnf.headline).toBe("Monday Night Football: DAL @ SEA");
    expect(mnf.summary).toContain("kicked off at 8:15 PM ET");
    expect(mnf.summary).not.toContain("tonight at 8:15 PM ET");
  });

  it("ends Week 13 with no invented score and names the next opener from the calendar", () => {
    const closed = resolveActiveNflSlateBanner(new Date(WEEK13_WINDOW_CLOSE_UTC_MS - 1));
    expect(closed.summary).toContain("it closes Week 13");
    const next = resolveActiveNflSlateBanner(new Date(WEEK13_WINDOW_CLOSE_UTC_MS));
    expect(next.phase).toBe("FUTURE_SLATE");
    expect(next.week).toBe(14);
    expect(next.headline).toContain("Week 14");
    expect(next.headline).toContain("Thu Dec 10");
    expect(next.headline).not.toContain("Week 13");
    expect(next.summary).not.toMatch(/\d{2,3}\s*@\s*\d{2,3}/);
    expect(next.games).toHaveLength(0);
  });
});