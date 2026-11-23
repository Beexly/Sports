import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { buildMemberSlateAccessPayload, isMemberUnlockedForSlate } from "../member-delivery";

describe("paid member Sniper Card & DFS CSV delivery contract", () => {
  it("test_paid_member_receives_sniper_card_public_redacted", () => {
    const repoRoot = path.resolve(__dirname, "../../../../..");
    const publicSealedPath = path.join(repoRoot, "apps/web/lib/slate/current-sealed-slate.json");
    const publicJson = JSON.parse(fs.readFileSync(publicSealedPath, "utf-8"));

    // Public route payload NEVER leaks paid published picks
    expect(publicJson.counts.publish).toBe(0);
    for (const row of [...(publicJson.main ?? []), ...(publicJson.props ?? [])]) {
      expect(row.publishAllowed).toBe(false);
    }

    const memberPayload = {
      season: 2026,
      week: 12,
      sniperCard: [
        {
          id: "CIN@WAS|full_game|total",
          matchup: "CIN@WAS",
          selection: "UNDER 55.0",
          publishAllowed: true,
          confidence: "64/100",
          tier: "SNIPER_TIER_A",
        },
      ],
      dfsCsvExports: {
        showdown: "/api/packages/mnf-showdown-csv?slug=primetime-showdown",
      },
    };

    const unauth = buildMemberSlateAccessPayload({ unlocked: false, memberData: memberPayload, publicSlate: publicJson });
    expect(unauth.unlocked).toBe(false);
    expect(unauth.sniperCard).toHaveLength(0);
    expect(unauth.dfsCsvExports).toBeNull();
    expect(isMemberUnlockedForSlate(null)).toBe(false);

    const auth = buildMemberSlateAccessPayload({ unlocked: true, memberData: memberPayload, publicSlate: publicJson });
    expect(auth.unlocked).toBe(true);
    expect(auth.sniperCard).toHaveLength(1);
    expect(auth.sniperCard[0]!.publishAllowed).toBe(true);
    expect(auth.dfsCsvExports?.showdown).toContain("primetime-showdown");
    expect(isMemberUnlockedForSlate({ paid: true, entitlementStatus: "active" })).toBe(true);
  });
});
