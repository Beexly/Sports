import { describe, expect, it } from "vitest";
import {
  normalizeMatchup,
  sealedPacketInProgressCopy,
  sealedPacketKickoffIso,
  sealedPacketState,
  slateHasLaterWindows,
  slateHasMnfAhead,
} from "./sealed-pack-freshness";

// Week 12 window (2026-11-24T04:30Z .. 2026-12-01T04:30Z):
//   TNF    DEN @ PIT  2026-11-27T20:00Z
//   SUN    main       2026-11-29T18:00Z
//   MNF    CAR @ TB   2026-12-01T01:15Z
const THANKSGIVING_EVENING = new Date("2026-11-27T23:00:00Z");
const BLACK_FRIDAY_MORNING = new Date("2026-11-27T16:00:00Z");
const SATURDAY = new Date("2026-11-28T16:40:00Z");
const SUNDAY_LATE = new Date("2026-11-29T20:00:00Z");

describe("normalizeMatchup", () => {
  it("drops the parenthetical the schedule carries", () => {
    expect(normalizeMatchup("DEN @ PIT (Black Friday)")).toBe("DEN @ PIT");
    expect(normalizeMatchup("CAR @ TB (MNF Nov 30)")).toBe("CAR @ TB");
  });

  it("is case and whitespace tolerant", () => {
    expect(normalizeMatchup("  den  @  pit ")).toBe("DEN @ PIT");
  });
});

describe("sealedPacketKickoffIso", () => {
  it("binds the Thursday game to the TNF kickoff", () => {
    expect(sealedPacketKickoffIso("DEN @ PIT", SATURDAY)).toBe("2026-11-27T20:00:00Z");
  });

  it("binds the Monday game to the MNF kickoff", () => {
    expect(sealedPacketKickoffIso("CAR @ TB", SATURDAY)).toBe("2026-12-01T01:15:00Z");
  });

  it("binds a Sunday game to the Sunday window", () => {
    expect(sealedPacketKickoffIso("GB @ LAR", SATURDAY)).toBe("2026-11-29T18:00:00Z");
  });

  it("returns null for an empty matchup", () => {
    expect(sealedPacketKickoffIso("", SATURDAY)).toBeNull();
  });
});

describe("sealedPacketState", () => {
  it("is PRE_KICKOFF before the Thursday kickoff", () => {
    expect(sealedPacketState("DEN @ PIT", BLACK_FRIDAY_MORNING)).toBe("PRE_KICKOFF");
  });

  it("is KICKED_OFF once that game has started", () => {
    expect(sealedPacketState("DEN @ PIT", THANKSGIVING_EVENING)).toBe("KICKED_OFF");
    expect(sealedPacketState("DEN @ PIT", SATURDAY)).toBe("KICKED_OFF");
  });

  it("keeps a Sunday packet live on Saturday", () => {
    expect(sealedPacketState("GB @ LAR", SATURDAY)).toBe("PRE_KICKOFF");
  });

  it("closes a Sunday packet at the first Sunday kickoff, not its own", () => {
    // Deliberate conservative bound: the packet leaves the page early rather
    // than advertising itself as live into a game that already started.
    expect(sealedPacketState("GB @ LAR", SUNDAY_LATE)).toBe("KICKED_OFF");
  });

  it("treats an unknown matchup as live rather than hiding it", () => {
    expect(sealedPacketKickoffIso("XXX @ YYY", SATURDAY)).toBe("2026-11-29T18:00:00Z");
    expect(sealedPacketState("XXX @ YYY", SUNDAY_LATE)).toBe("KICKED_OFF");
  });
});

describe("slateHasLaterWindows", () => {
  it("is true on Sunday afternoon while Monday night is still ahead", () => {
    expect(slateHasLaterWindows(new Date("2026-11-29T18:30:00Z"))).toBe(true);
  });

  it("is false once the Monday night game has kicked off", () => {
    expect(slateHasLaterWindows(new Date("2026-12-01T01:30:00Z"))).toBe(false);
  });
});

// Production 2026-11-29T00:42Z = 7:42pm ET: both afternoon windows had kicked
// off and the late games were final, yet /picks still promised "the late Sunday
// window and Monday night are still ahead".
const SUNDAY_LATE_AFTERNOON = new Date("2026-11-29T20:00:00Z"); // 3:00pm ET, late window ahead
const SUNDAY_EVENING = new Date("2026-11-30T00:42:00Z"); // 7:42pm ET, late window already kicked off

describe("slateHasMnfAhead", () => {
  it("is true all Sunday until the Monday kickoff", () => {
    expect(slateHasMnfAhead(SUNDAY_LATE_AFTERNOON)).toBe(true);
    expect(slateHasMnfAhead(SUNDAY_EVENING)).toBe(true);
  });

  it("is false once Monday night has kicked off", () => {
    expect(slateHasMnfAhead(new Date("2026-12-01T01:30:00Z"))).toBe(false);
  });
});

describe("sealedPacketInProgressCopy", () => {
  it("names only the window still genuinely ahead", () => {
    for (const now of [SUNDAY_LATE_AFTERNOON, SUNDAY_EVENING]) {
      const copy = sealedPacketInProgressCopy(now);
      expect(copy).toContain("Monday night is still ahead.");
      // Regression: the old blurb over-promised a window that had already started.
      expect(copy).not.toContain("late Sunday window");
      expect(copy).not.toContain("early games are underway");
    }
  });

  it("stops promising a window once none remain", () => {
    expect(sealedPacketInProgressCopy(new Date("2026-12-01T01:30:00Z"))).toContain(
      "No further games remain on this slate.",
    );
  });
});
