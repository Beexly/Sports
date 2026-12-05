import { describe, expect, it } from "vitest";
import { verifiedLedger } from "@/lib/ledger/verified-ledger-view";
import { getSportBadgeClass, getSportTabClass } from "@/lib/ui/sport-colors";

describe("Verified ledger consistency and distinct sport colors", () => {
  it("reconciles official settled count (52) identically across WLP, coveredPicks, gate, and confidence buckets", () => {
    const { wlp, units, gate, confidenceBuckets } = verifiedLedger.official;
    const bucketSum = confidenceBuckets.reduce((acc, b) => acc + b.count, 0);

    expect(wlp.wins + wlp.losses + wlp.pushes).toBe(wlp.settled);
    expect(wlp.settled).toBe(52);
    expect(units.coveredPicks).toBe(wlp.settled);
    expect(gate.clvBackedSettled).toBe(wlp.settled);
    expect(bucketSum).toBe(wlp.settled);
  });

  it("assigns distinct visual color classes to NFL, NBA, NHL, CFB, and ALL", () => {
    const sports = ["NFL", "NBA", "NHL", "CFB"] as const;
    const badges = sports.map((s) => getSportBadgeClass(s));
    const activeTabs = sports.map((s) => getSportTabClass(s, true));
    const inactiveTabs = sports.map((s) => getSportTabClass(s, false));

    expect(new Set(badges).size).toBe(sports.length);
    expect(new Set(activeTabs).size).toBe(sports.length);
    expect(new Set(inactiveTabs).size).toBe(sports.length);
    expect(getSportBadgeClass("ALL")).not.toBe(getSportBadgeClass("NFL"));
  });
});
