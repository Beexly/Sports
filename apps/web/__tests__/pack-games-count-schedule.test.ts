/**
 * One number for one bundle.
 *
 * Live defect, 2026-11-28 21:00Z: /fantasy/dfs printed "13 games" on the Week 12
 * Sunday All-Access price card, directly beneath a highlight reading
 * "Active Week 12 Slate: Sunday Nov 29 Main (10 Games) + MNF CAR @ TB". The
 * catalogue's `gamesCount` had been 13 for weeks of slate edits, and the number
 * it is printed beside is derived from the real schedule array. Two counts,
 * one card, off by two.
 *
 * The pinned source is WEEK12_SUNDAY_ONLY_GAMES (the same array /matchups counts
 * its Sunday header from) plus the MNF fixture the packs advertise by name.
 * Any pack that says "10 Games + MNF" must print the length of that array + 1.
 */
import { describe, expect, it } from "vitest";
import { LIVE_PACKAGE_CATALOG } from "@/lib/packages/catalog";
import { TWO_DOOR_PACK_OFFERS } from "@/lib/packages/two-door-offers";
import { WEEK12_SUNDAY_ONLY_GAMES } from "@/lib/nfl-postgame/public-feed";

const SUNDAY_PLUS_MNF = WEEK12_SUNDAY_ONLY_GAMES.length + 1;

function copyOf(pack: {
  title: string;
  subtitle: string;
  description: string;
  highlights: readonly string[];
}): string {
  return [pack.title, pack.subtitle, pack.description, ...pack.highlights].join(" ");
}

describe("Week 12 Sunday pack counts", () => {
  it("canonical Sunday card is 10 games, so Sunday + MNF is 11", () => {
    expect(WEEK12_SUNDAY_ONLY_GAMES.length).toBe(10);
    expect(SUNDAY_PLUS_MNF).toBe(11);
  });

  it("no pack advertises a print count the schedule does not support", () => {
    const offenders = LIVE_PACKAGE_CATALOG.concat(TWO_DOOR_PACK_OFFERS as never)
      .filter((pack) => pack.forSale !== false)
      .filter((pack) => {
        const copy = copyOf(pack);
        // A closed archived pack cross-sells the open Sunday card in its
        // highlights; its own count describes its own finished window.
        return /MNF CAR @ TB/.test(copy) && pack.gamesCount > 1;
      })
      .filter((pack) => pack.gamesCount !== SUNDAY_PLUS_MNF)
      .map((pack) => `${pack.slug}: prints ${pack.gamesCount}, schedule says ${SUNDAY_PLUS_MNF}`);

    expect(offenders).toEqual([]);
  });

  it("keeps the closed holiday pack on its own five-game count", () => {
    const holiday = TWO_DOOR_PACK_OFFERS.find((p) => p.slateKey === "thanksgiving-slate");
    expect(holiday?.gamesCount).toBe(5);
    expect(holiday?.forSale).toBe(false);
  });
});