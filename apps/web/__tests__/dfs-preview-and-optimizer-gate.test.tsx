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

import fs from "node:fs";
import path from "node:path";
import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import { selectDfsMidTierPreview } from "@/lib/fantasy/dfs-preview";
import { DfsCommandCenter, type GameOddsMeta, type SlateMeta } from "@/components/fantasy/dfs-command-center";
import type { DfsCommandPlayer } from "@/components/fantasy/dfs-pool-grid";
import { POST as optimizePost } from "@/app/api/fantasy/sim-optimize/route";

describe("Members-Only DFS Optimizer Gate & QB4/RB4/WR4/TE4 Preview", () => {
  beforeEach(() => {
    cleanup();
    mocks.auth.mockReset().mockResolvedValue(null);
    mocks.getUserEntitlements.mockReset();
  });

  it("DfsCommandCenter client bundle never statically imports active-dk-nfl-pool.json", () => {
    const srcPath = path.resolve(
      process.cwd(),
      "components/fantasy/dfs-command-center.tsx",
    );
    const src = fs.readFileSync(srcPath, "utf8");
    expect(src).not.toContain("active-dk-nfl-pool.json");
  });

  it("selectDfsMidTierPreview picks exact healthy rank #4 per offensive position (never #1 or Q)", () => {
    const excluded = new Set(["O", "OUT", "IR", "D", "DOUBTFUL", "Q", "QUESTIONABLE", "BYE", "SUSP", "SUSPENDED", "PUP"]);
    const mainSlate = activeDkPoolData.players
      .filter((p) => p.slateIds.includes(157298))
      .map((p) => ({
        ...p,
        salary: (p.draftableByDg as Record<string, { salary?: number }>)["157298"]?.salary ?? p.salary,
      }));
    const preview = selectDfsMidTierPreview(mainSlate, 4);
    expect(preview.map((e) => e.rankLabel)).toEqual(["QB4", "RB4", "WR4", "TE4"]);
    for (const entry of preview) {
      const expectedSorted = mainSlate
        .filter(
          (p) =>
            p.pos.trim().toUpperCase() === entry.pos &&
            !excluded.has(p.status.trim().toUpperCase()) &&
            p.salary > 0 &&
            p.proj > 0,
        )
        .sort((a, b) => b.proj - a.proj || b.salary - a.salary || a.name.localeCompare(b.name));
      expect(entry.rank).toBe(4);
      expect(entry.player.id).toBe(expectedSorted[3]!.id);
      expect(entry.player.status.toUpperCase()).not.toBe("Q");
      expect(entry.player.salary).toBeGreaterThan(0);
      expect(entry.player.proj).toBeGreaterThan(0);
    }
  });

  it("non-members see server-passed 4 mid-tier preview cards with scaled % own and Members-Only gate", () => {
    const mainSlate = activeDkPoolData.players
      .filter((p) => p.slateIds.includes(157298))
      .map((p) => ({
        id: p.id,
        name: p.name,
        pos: p.pos,
        team: p.team,
        opp: p.opp,
        salary: (p.draftableByDg as Record<string, { salary?: number }>)["157298"]?.salary ?? p.salary,
        proj: p.proj,
        status: p.status,
        floor: p.floor,
        ceiling: p.ceiling,
        projOwn: p.projOwn,
      }));
    const serverPreview = selectDfsMidTierPreview(mainSlate, 4);
    render(
      <DfsCommandCenter
        canUseFullPortfolio={false}
        midTierPreview={serverPreview}
      />,
    );
    expect(screen.getByTestId("dfs-midtier-preview")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-QB4")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-RB4")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-WR4")).toBeInTheDocument();
    expect(screen.getByTestId("dfs-preview-card-TE4")).toBeInTheDocument();

    const qbCard = screen.getByTestId("dfs-preview-card-QB4");
    const expectedPct = `${((serverPreview[0]!.player.projOwn ?? 0) * 100).toFixed(1)}%`;
    expect(qbCard.textContent).toContain(expectedPct);

    const gateCard = screen.getByTestId("dfs-members-only-gate");
    expect(gateCard.querySelector('a[href="/packages"]')).not.toBeNull();
    expect(gateCard.querySelector('a[href="/auth/signin"]')).not.toBeNull();
    expect(screen.queryByRole("button", { name: /build \d+ sim lineups/i })).toBeNull();
    expect(screen.queryByText(/Custom CSV Import/i)).toBeNull();
  });

  it("signed-in members unlock the full workbench with plain-English TOTAL OWN header", () => {
    render(
      <DfsCommandCenter
        canUseFullPortfolio={true}
        slates={activeDkPoolData.slates as unknown as readonly SlateMeta[]}
        games={activeDkPoolData.games as unknown as readonly GameOddsMeta[]}
        fullPoolPlayers={activeDkPoolData.players as unknown as readonly DfsCommandPlayer[]}
      />,
    );
    expect(screen.queryByTestId("dfs-midtier-preview")).toBeNull();
    expect(screen.getByRole("button", { name: /build \d+ sim lineups/i })).toBeInTheDocument();
    expect(document.body.textContent).toContain("TOTAL OWN");
    expect(document.body.textContent).not.toContain("OWN SUM");
  });

  it("POST /api/fantasy/sim-optimize returns 401 no-store for anonymous callers and 403 for FREE tier", async () => {
    const anonReq = new Request("http://localhost/api/fantasy/sim-optimize", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.0.1" },
      body: JSON.stringify({ draftGroupId: 157298, numLineups: 3 }),
    });
    const anonRes = await optimizePost(anonReq);
    expect(anonRes.status).toBe(401);
    expect(anonRes.headers.get("cache-control")).toContain("no-store");

    mocks.auth.mockResolvedValue({ user: { id: "free-user-1" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("FREE"));
    const freeReq = new Request("http://localhost/api/fantasy/sim-optimize", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.0.1" },
      body: JSON.stringify({ draftGroupId: 157298, numLineups: 3 }),
    });
    const freeRes = await optimizePost(freeReq);
    expect(freeRes.status).toBe(403);
    expect(freeRes.headers.get("cache-control")).toContain("no-store");
    const freeJson = await freeRes.json();
    expect(freeJson.upgradeUrl).toBe("/packages");
  });

  it("POST /api/fantasy/sim-optimize unlocks for members with no-store and uses Solo QB", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "member-1" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("FANTASY"));
    // Build a deterministic 9-player Classic custom slate where QB's team has NO WR/TE teammates
    const customPlayers = [
      { id: "q1", name: "Solo Passer", pos: "QB", team: "BUF", opp: "NE", salary: 7000, proj: 24.0, floor: 16, ceiling: 34, own: 0.12 },
      { id: "r1", name: "Runner One", pos: "RB", team: "KC", opp: "LAR", salary: 6500, proj: 18.0, floor: 10, ceiling: 28, own: 0.15 },
      { id: "r2", name: "Runner Two", pos: "RB", team: "DET", opp: "ATL", salary: 6200, proj: 16.5, floor: 9, ceiling: 25, own: 0.14 },
      { id: "r3", name: "Runner Three", pos: "RB", team: "SF", opp: "NYG", salary: 5200, proj: 13.0, floor: 7, ceiling: 21, own: 0.08 },
      { id: "w1", name: "Wideout One", pos: "WR", team: "KC", opp: "LAR", salary: 6800, proj: 19.0, floor: 10, ceiling: 30, own: 0.16 },
      { id: "w2", name: "Wideout Two", pos: "WR", team: "DET", opp: "ATL", salary: 5800, proj: 15.0, floor: 7, ceiling: 24, own: 0.11 },
      { id: "w3", name: "Wideout Three", pos: "WR", team: "SF", opp: "NYG", salary: 5000, proj: 12.5, floor: 6, ceiling: 20, own: 0.09 },
      { id: "t1", name: "Tight End One", pos: "TE", team: "CHI", opp: "JAX", salary: 4200, proj: 11.0, floor: 5, ceiling: 19, own: 0.10 },
      { id: "d1", name: "Defense One", pos: "DST", team: "DEN", opp: "MIA", salary: 3000, proj: 8.5, floor: 3, ceiling: 16, own: 0.07 },
    ];
    const req = new Request("http://localhost/api/fantasy/sim-optimize", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.0.2" },
      body: JSON.stringify({
        draftGroupId: 157298,
        numLineups: 2,
        qbStackCount: 0,
        customPlayers,
      }),
    });
    const res = await optimizePost(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toContain("no-store");
    const json = await res.json();
    expect(json.lineups.length).toBeGreaterThanOrEqual(1);
    for (const lu of json.lineups) {
      expect(lu.stackSummary).toContain("Solo QB");
      expect(lu.stackSummary).not.toContain("+ naked");
    }
  });
});
