import { describe, expect, it } from "vitest";
import { fixtureRefusalCopy, type FixtureConfirmation } from "./fixture-confirmation.js";

/**
 * A refusal may only claim what the free ESPN board actually said.
 *
 * The publisher stored "Fixture unconfirmed on official ESPN scoreboard
 * schedule" for all three refusal branches. That sentence asserts ESPN was
 * consulted and does not list the contest. Measured live 2026-11-28 20:51Z:
 * 34 college football rows carried it in the public pass lane while ESPN
 * showed every one of them as In Progress or Final.
 */

const STARTED_EVENT = {
  status: "event_already_started",
  event: {
    externalId: "401",
    homeTeamName: "Ohio State Buckeyes",
    awayTeamName: "Michigan Wolverines",
    commenceTime: new Date("2026-11-28T17:00:00.000Z"),
  },
} as unknown as FixtureConfirmation;

const NOT_LISTED: FixtureConfirmation = { status: "not_listed" };

describe("fixtureRefusalCopy", () => {
  it("says a listed-but-started game is underway, not unconfirmed", () => {
    const copy = fixtureRefusalCopy("ok", STARTED_EVENT);
    expect(copy.reasonCode).toBe("IN_PLAY");
    expect(copy.reason).toContain("already underway");
    expect(copy.reason).not.toMatch(/unconfirmed/i);
  });

  it("keeps the unconfirmed wording only for a genuinely absent fixture", () => {
    const copy = fixtureRefusalCopy("ok", NOT_LISTED);
    expect(copy.reasonCode).toBe("UNCONFIRMED_FIXTURE");
    expect(copy.reason).toBe("Fixture unconfirmed on official ESPN scoreboard schedule");
  });

  it("never claims ESPN checked when the scoreboard could not be fetched", () => {
    for (const status of ["fetch_failed", "unsupported_sport"] as const) {
      const copy = fixtureRefusalCopy(status, null);
      expect(copy.reasonCode).toBe("FIXTURE_CHECK_UNAVAILABLE");
      expect(copy.reason).not.toMatch(/unconfirmed/i);
      expect(copy.reason).toContain("unavailable");
    }
  });
});