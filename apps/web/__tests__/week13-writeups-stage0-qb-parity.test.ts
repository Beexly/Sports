import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { WEEK13_SUNDAY_COACH_WRITEUPS } from "@/lib/writeups/week13-sunday-writeups";

const REPO_ROOT = path.resolve(process.cwd(), "..", "..");
const STAGE0_PATH = path.join(REPO_ROOT, "data", "nflverse", "stage0_truth_s2026_w13.json");

interface Stage0Doc {
  confirmed_qb1: Record<string, string>;
}

describe("WEEK13_SUNDAY_COACH_WRITEUPS Stage-0 QB parity", () => {
  it("matches data/nflverse/stage0_truth_s2026_w13.json confirmed_qb1 for every Sunday game", () => {
    const stage0 = JSON.parse(readFileSync(STAGE0_PATH, "utf8")) as Stage0Doc;
    expect(WEEK13_SUNDAY_COACH_WRITEUPS.length).toBe(13);

    for (const entry of WEEK13_SUNDAY_COACH_WRITEUPS) {
      const parts = entry.gameId.split("_");
      expect(parts.length).toBe(4);
      const away = parts[2]!;
      const home = parts[3]!;
      const expectedAwayQb = stage0.confirmed_qb1[away];
      const expectedHomeQb = stage0.confirmed_qb1[home];
      expect(expectedAwayQb).toBeTruthy();
      expect(expectedHomeQb).toBeTruthy();
      expect(entry.schemeMatchup.coverageShell).toContain(
        `Expected QB pairing: ${expectedAwayQb} at ${expectedHomeQb}.`,
      );
    }
  });
});
