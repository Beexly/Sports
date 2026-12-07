/**
 * @vitest-environment jsdom
 */
import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { getEntitlements, type Entitlements } from "@sports/types";

const mocks = vi.hoisted(() => ({
  viewer: null as Entitlements | null,
  sealedFreeLimits: [] as Array<number | undefined>,
  nbaRedactedCount: 0,
}));

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => mocks.viewer ?? getEntitlements("FREE")),
}));

vi.mock("@/components/ui/nav", () => ({
  Nav: () => <nav data-testid="nav" />,
}));

vi.mock("@/components/ui/footer", () => ({
  Footer: () => <footer data-testid="footer" />,
}));

vi.mock("@/components/ui/nav-auth-client", () => ({
  NavAuthClient: () => <div data-testid="nav-auth-client" />,
}));

vi.mock("@/lib/week8/card-freshness", () => ({
  cardFreshness: () => ({ stale: false, ageDays: 0, generatedAt: "2026-12-06T00:00:00Z" }),
}));

vi.mock("@/lib/slate/sealed-slate-store", () => ({
  loadActiveSealedSlate: async () => ({
    board: {
      generated_at: "2026-12-06T00:00:00Z",
      props: Array.from({ length: 5 }, (_, idx) => ({
        id: `p_${idx}`,
        gameId: `g_${idx}`,
        matchup: "HOU @ PIT",
        selection: `Player ${idx} Over 50.5`,
        market: "Receiving Yards",
        decision: "PUBLISH",
        publishAllowed: true,
        confidence: "62/100",
        expectedClv: 0.04,
      })),
      watch: { one_q: [], kicking: [], idp: [], atd: [] },
      passes: [],
    },
  }),
}));

vi.mock("@/components/week8/sealed-table", () => ({
  SealedTable: ({ freeLimit }: { freeLimit?: number }) => {
    mocks.sealedFreeLimits.push(freeLimit);
    return <div data-testid="sealed-table" data-free-limit={String(freeLimit ?? "unlimited")} />;
  },
}));

vi.mock("@/app/api/props/nba/route", () => ({
  buildNbaPropsPayload: () => ({ redacted: false, rows: [{ player: "Jokic" }] }),
  redactNbaPropsPayloadForFreeViewer: () => {
    mocks.nbaRedactedCount += 1;
    return { redacted: true, rows: [] };
  },
}));

vi.mock("@/components/props/NbaPropCheatsheet", () => ({
  PropsSportTabs: ({
    nflContent,
    nbaInitialData,
  }: {
    nflContent: React.ReactNode;
    nbaInitialData: { redacted: boolean };
  }) => (
    <div data-testid="props-tabs" data-nba-redacted={String(nbaInitialData.redacted)}>
      {nflContent}
    </div>
  ),
}));

import PropsPage from "@/app/props/page";

describe("/props founder & Pro/Elite entitlement gating", () => {
  beforeEach(() => {
    mocks.sealedFreeLimits = [];
    mocks.nbaRedactedCount = 0;
  });

  it("applies freeLimit=3 and redacts NBA payload for FREE anonymous viewers", async () => {
    mocks.viewer = getEntitlements("FREE");
    render(await PropsPage());

    expect(mocks.sealedFreeLimits[0]).toBe(3);
    expect(mocks.nbaRedactedCount).toBe(1);
    expect(screen.getByTestId("props-tabs").getAttribute("data-nba-redacted")).toBe("true");
  });

  it("unlocks unlimited NFL props and unredacted NBA payload for founder ELITE sessions", async () => {
    mocks.viewer = getEntitlements("ELITE");
    render(await PropsPage());

    expect(mocks.sealedFreeLimits[0]).toBeUndefined();
    expect(mocks.nbaRedactedCount).toBe(0);
    expect(screen.getByTestId("props-tabs").getAttribute("data-nba-redacted")).toBe("false");
  });
});
