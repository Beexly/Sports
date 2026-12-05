/**
 * @vitest-environment jsdom
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import React from "react";
import { render, screen, cleanup } from "@testing-library/react";
import { getEntitlements, type Entitlements } from "@sports/types";
import { authModuleMock } from "@/lib/testing/auth-mock";

const mocks = vi.hoisted(() => ({
  auth: vi.fn<() => Promise<{ user?: { id?: string } } | null>>(),
  getUserEntitlements: vi.fn<(userId: string) => Promise<Entitlements>>(),
}));

vi.mock("@/lib/auth", () => authModuleMock({ auth: mocks.auth }));
vi.mock("@/lib/entitlements", () => ({ getUserEntitlements: mocks.getUserEntitlements }));

import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import { selectDfsMidTierPreview } from "@/lib/fantasy/dfs-preview";
import { DfsCommandCenter } from "@/components/fantasy/dfs-command-center";
import { POST as optimizePost } from "@/app/api/fantasy/sim-optimize/route";

describe("Members-Only DFS Optimizer Gate & QB4/RB4/WR4/TE4 Preview", () => {
  beforeEach(() => {
    cleanup();
    mocks.auth.mockReset().mockResolvedValue(null);
    mocks.getUserEntitlements.mockReset();
  });

  it("selectDfsMidTierPreview picks healthy rank #4 per offensive position (never #1)", () => {
    const mainSlate = activeDkPoolData.players.filter((p) =>
      p.slateIds.includes(157298),
    );
    const preview = selectDfsMidTierPreview(mainSlate, 4);
    expect(preview.map((e) => e.rankLabel)).toEqual(["QB4", "RB4", "WR4", "TE4"]);
    for (const entry of preview) {
      expect(entry.rank).toBeGreaterThan(1);
      expect(entry.player.salary).toBeGreaterThan(0);
      expect(entry.player.proj).toBeGreaterThan(0);
    }
  });

  it("non-members see 4 mid-tier starter preview cards and Members-Only Lock card (no full pool leak)", () => {
    render(<DfsCommandCenter canUseFullPortfolio={false} />);
    expect(screen.getByTestId("dfs-midtier-preview")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-QB4")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-RB4")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-WR4")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-TE4")).toBeInTheDocument();

    const gateCard = screen.getByTestId("dfs-members-only-gate");
    expect(gateCard.querySelector('a[href="/packages"]')).not.toBeNull();
    expect(gateCard.querySelector('a[href="/auth/signin"]')).not.toBeNull();
    expect(screen.queryByRole("button", { name: /build \d+ sim lineups/i })).toBeNull();
    expect(screen.queryByText(/Custom CSV Import/i)).toBeNull();
  });

  it("signed-in members unlock the full workbench with plain-English TOTAL OWN header", () => {
    render(<DfsCommandCenter canUseFullPortfolio={true} />);
    expect(screen.queryByTestId("dfs-midtier-preview")).toBeNull();
    expect(screen.getByRole("button", { name: /build \d+ sim lineups/i })).toBeInTheDocument();
    expect(document.body.textContent).toContain("TOTAL OWN");
    expect(document.body.textContent).not.toContain("OWN SUM");
  });

  it("POST /api/fantasy/sim-optimize returns 403 for unauthenticated/FREE users", async () => {
    const req = new Request("http://localhost/api/fantasy/sim-optimize", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.0.1" },
      body: JSON.stringify({ draftGroupId: 157298, numLineups: 3 }),
    });
    const res = await optimizePost(req);
    expect(res.status).toBe(403);
    const json = await res.json();
    expect(json.upgradeUrl).toBe("/packages");
  });

  it("POST /api/fantasy/sim-optimize unlocks for members and uses Solo QB instead of naked", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "member-1" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("FANTASY"));
    const req = new Request("http://localhost/api/fantasy/sim-optimize", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.0.2" },
      body: JSON.stringify({
        draftGroupId: 157298,
        numLineups: 3,
        qbStackCount: 0,
      }),
    });
    const res = await optimizePost(req);
    expect(res.status).toBe(200);
    const json = await res.json();
    expect(json.lineups.length).toBeGreaterThanOrEqual(1);
    for (const lu of json.lineups) {
      expect(lu.stackSummary).not.toContain("+ naked");
    }
  });
});
