/**
 * @vitest-environment jsdom
 */
import React from "react";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { getEntitlements, type Entitlements } from "@sports/types";
import propsHitRateBoardSrc from "../components/ev/props-hit-rate-board.tsx?raw";

const mocks = vi.hoisted(() => ({
  viewer: null as Entitlements | null,
  sleepWindow: false,
}));

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => mocks.viewer ?? getEntitlements("FREE")),
}));

vi.mock("@/lib/cron/neon-sleep-window", async (importOriginal) => {
  const orig = await importOriginal<typeof import("@/lib/cron/neon-sleep-window")>();
  return {
    ...orig,
    isNeonSleepWindow: () => mocks.sleepWindow,
  };
});

import rawPropsSnapshot from "@/lib/nfl-analytics/props-hit-rates-snapshot.json";
import type { PropsHitRatesSnapshot } from "@/lib/nfl-analytics/types";
import { DFS_SLATE } from "@/lib/fantasy/dfs-slate";
import {
  FREE_OPTIMIZER_MAX_LINEUPS,
  FREE_PROPS_PREVIEW_LIMIT,
  buildPropsHitRateSnapshotForViewer,
  normalizePropPlayerKey,
  selectUniquePlayerProps,
} from "@/lib/nfl-analytics/props-preview";
import { PropsHitRateBoard } from "@/components/ev/props-hit-rate-board";
import { DfsOptimizer } from "@/components/fantasy/dfs-optimizer";
import { DfsSimOptimizerDrawer } from "@/components/fantasy/dfs-sim-optimizer-drawer";
import { ShowdownLab } from "@/components/fantasy/showdown-lab";
import { GET as getEvRoute } from "@/app/api/ev/route";
import { GET as getLeaderboardRoute } from "@/app/api/leaderboards/[board]/route";
import { GET as getNbaPropsRoute } from "@/app/api/props/nba/route";
import { POST as postDfsV2Route } from "@/app/api/fantasy/dfs-v2/route";

describe("Free-tier caps: 3 lineups max in optimizer & 3 distinct-player props max", () => {
  beforeEach(() => {
    vi.useFakeTimers({ now: new Date("2026-12-06T15:00:00Z"), toFake: ["Date"] });
    cleanup();
    mocks.viewer = getEntitlements("FREE");
  });

  afterEach(() => {
    vi.useRealTimers();
    cleanup();
    vi.restoreAllMocks();
  });

  it("PropsHitRateBoard client source never bundles raw 216-row props-hit-rates-snapshot.json", () => {
    expect(propsHitRateBoardSrc).not.toContain("props-hit-rates-snapshot.json");
  });

  it("selectUniquePlayerProps returns at most 3 props from 3 distinct player names", () => {
    const rows = [
      { player: "Josh Allen", market: "Pass Yds" },
      { player: "Josh Allen", market: "Pass TDs" },
      { player: "Josh Allen", market: "Rush Yds" },
      { player: "James Cook", market: "Rush Yds" },
      { player: "James Cook", market: "Receptions" },
      { player: "Khalil Shakir", market: "Rec Yds" },
      { player: "Dalton Kincaid", market: "Rec Yds" },
    ];
    const picked = selectUniquePlayerProps(rows, (r) => r.player, FREE_PROPS_PREVIEW_LIMIT);
    expect(picked).toHaveLength(3);
    const names = new Set(picked.map((r) => normalizePropPlayerKey(r.player)));
    expect(names.size).toBe(3);
    expect([...names]).toEqual(["josh allen", "james cook", "khalil shakir"]);
  });

  it("buildPropsHitRateSnapshotForViewer caps non-members at 3 props/names and preserves full pool for Pro", () => {
    const raw = rawPropsSnapshot as PropsHitRatesSnapshot;
    const freeView = buildPropsHitRateSnapshotForViewer(raw, false);
    const proView = buildPropsHitRateSnapshotForViewer(raw, true);

    expect(freeView.isPaidMember).toBe(false);
    expect(freeView.snapshot.rows.length).toBeLessThanOrEqual(3);
    const freeNames = new Set(freeView.snapshot.rows.map((r) => normalizePropPlayerKey(r.name)));
    expect(freeNames.size).toBe(freeView.snapshot.rows.length);
    expect(freeView.hiddenPropCount).toBe(proView.totalPropCount - freeView.snapshot.rows.length);
    expect(proView.isPaidMember).toBe(true);
    expect(proView.hiddenPropCount).toBe(0);
    expect(proView.snapshot.rows.length).toBeGreaterThan(20);
  });

  it("PropsHitRateBoard free preview renders 3 distinct players + upgrade prompt linking to /pricing (not /packages)", () => {
    const raw = rawPropsSnapshot as PropsHitRatesSnapshot;
    const freeView = buildPropsHitRateSnapshotForViewer(raw, false);
    const { container } = render(
      <PropsHitRateBoard
        snapshot={freeView.snapshot}
        isPaidMember={false}
        totalPropCount={freeView.totalPropCount}
        hiddenPropCount={freeView.hiddenPropCount}
      />,
    );

    const rows = screen.getAllByTestId("props-hit-rate-row");
    expect(rows).toHaveLength(3);
    const paywall = screen.getByTestId("props-hit-rate-paywall");
    expect(paywall.querySelector('a[href="/pricing"]')).not.toBeNull();
    expect(container.querySelector('a[href="/packages"]')).toBeNull();
  });

  it("GET /api/ev caps free callers at 3 edges across 3 distinct player names", async () => {
    const res = await getEvRoute(new Request("https://www.galaxysportsedge.com/api/ev"));
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      unlocked: boolean;
      edges: Array<{ player_name: string }>;
    };
    expect(body.unlocked).toBe(false);
    expect(body.edges.length).toBeLessThanOrEqual(3);
    const distinct = new Set(body.edges.map((e) => normalizePropPlayerKey(e.player_name)));
    expect(distinct.size).toBe(body.edges.length);
  });

  it("GET /api/leaderboards/props and /ev cap free callers at 3 distinct players with no-store Cache-Control", async () => {
    const res = await getLeaderboardRoute(
      new Request("https://www.galaxysportsedge.com/api/leaderboards/props?sport=NFL&limit=25"),
      { params: { board: "props" } },
    );
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toContain("no-store");
    const body = (await res.json()) as {
      unlocked: boolean;
      entries: Array<{ payload: { name?: string; player?: string; player_name?: string } }>;
    };
    expect(body.unlocked).toBe(false);
    expect(body.entries.length).toBeLessThanOrEqual(3);
    const names = new Set(
      body.entries.map((e) =>
        normalizePropPlayerKey(e.payload.name ?? e.payload.player_name ?? e.payload.player ?? ""),
      ),
    );
    expect(names.size).toBe(body.entries.length);
  });

  it("GET /api/props/nba caps free and FANTASY callers at 3 distinct players and unlocks full rows for Pro members", async () => {
    const freeRes = await getNbaPropsRoute(
      new Request("https://www.galaxysportsedge.com/api/props/nba"),
    );
    expect(freeRes.status).toBe(200);
    const freeBody = (await freeRes.json()) as {
      unlocked: boolean;
      rows: Array<{ player: string }>;
    };
    expect(freeBody.unlocked).toBe(false);
    expect(freeBody.rows.length).toBeLessThanOrEqual(3);
    const freeNames = new Set(freeBody.rows.map((r) => normalizePropPlayerKey(r.player)));
    expect(freeNames.size).toBe(freeBody.rows.length);

    mocks.viewer = getEntitlements("FANTASY");
    const fantasyRes = await getNbaPropsRoute(
      new Request("https://www.galaxysportsedge.com/api/props/nba"),
    );
    expect(fantasyRes.status).toBe(200);
    const fantasyBody = (await fantasyRes.json()) as {
      unlocked: boolean;
      rows: Array<{ player: string }>;
    };
    expect(fantasyBody.unlocked).toBe(false);
    expect(fantasyBody.rows.length).toBeLessThanOrEqual(3);

    mocks.viewer = getEntitlements("PRO");
    const proRes = await getNbaPropsRoute(
      new Request("https://www.galaxysportsedge.com/api/props/nba"),
    );
    expect(proRes.status).toBe(200);
    const proBody = (await proRes.json()) as {
      unlocked: boolean;
      rows: Array<{ player: string }>;
    };
    expect(proBody.unlocked).toBe(true);
    expect(proBody.rows.length).toBeGreaterThanOrEqual(freeBody.rows.length);
  });

  it("DfsOptimizer and DfsSimOptimizerDrawer cap slider max at 3 lineups for non-members", () => {
    render(
      <DfsOptimizer
        slate={DFS_SLATE}
        salaryIsReal
        slateLabel="Test Slate"
        canUseFantasyFull={false}
      />,
    );
    const slider = screen.getByLabelText("Lineups to build") as HTMLInputElement;
    expect(Number(slider.max)).toBe(FREE_OPTIMIZER_MAX_LINEUPS);
    expect(screen.getByTestId("dfs-optimizer-lineup-cap-notice")).toBeInTheDocument();

    cleanup();
    render(
      <DfsOptimizer
        slate={DFS_SLATE}
        salaryIsReal
        slateLabel="Test Slate"
        canUseFantasyFull
      />,
    );
    const proSlider = screen.getByLabelText("Lineups to build") as HTMLInputElement;
    expect(Number(proSlider.max)).toBe(20);
    expect(screen.queryByTestId("dfs-optimizer-lineup-cap-notice")).toBeNull();

    cleanup();
    render(
      <DfsSimOptimizerDrawer
        activeDgId={157298}
        mode="classic"
        activePlayers={[]}
        pinnedIds={new Set()}
        excludedIds={new Set()}
        likedIds={new Set()}
        adjustments={{}}
        isCustomCsv={false}
        canUseFullPortfolio={false}
        onLoadLineupToBuilder={() => {}}
      />,
    );
    const drawerSlider = screen.getByLabelText("Number of lineups to build") as HTMLInputElement;
    expect(Number(drawerSlider.max)).toBe(FREE_OPTIMIZER_MAX_LINEUPS);
  });

  it("POST /api/fantasy/dfs-v2 allows 3 lineups for free callers, returns 403 for >3, and unlocks >3 for members", async () => {
    const freeThree = await postDfsV2Route(
      new Request("https://www.galaxysportsedge.com/api/fantasy/dfs-v2", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.1.1" },
        body: JSON.stringify({ mode: "CLASSIC", numLineups: 3, seed: 123 }),
      }),
    );
    expect(freeThree.status).toBe(200);
    expect(freeThree.headers.get("cache-control")).toContain("no-store");
    const freeThreeBody = (await freeThree.json()) as { lineups: unknown[] };
    expect(freeThreeBody.lineups.length).toBeLessThanOrEqual(3);

    const freeFour = await postDfsV2Route(
      new Request("https://www.galaxysportsedge.com/api/fantasy/dfs-v2", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.1.2" },
        body: JSON.stringify({ mode: "CLASSIC", numLineups: 4, seed: 123 }),
      }),
    );
    expect(freeFour.status).toBe(403);
    const deniedBody = (await freeFour.json()) as { maxAllowed: number; upgradeUrl: string };
    expect(deniedBody.maxAllowed).toBe(3);
    expect(deniedBody.upgradeUrl).toBe("/pricing");

    mocks.viewer = getEntitlements("FANTASY");
    const paidFive = await postDfsV2Route(
      new Request("https://www.galaxysportsedge.com/api/fantasy/dfs-v2", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-forwarded-for": "10.0.1.3" },
        body: JSON.stringify({ mode: "CLASSIC", numLineups: 5, seed: 123 }),
      }),
    );
    expect(paidFive.status).toBe(200);
    expect(paidFive.headers.get("cache-control")).toContain("no-store");
    const paidBody = (await paidFive.json()) as { lineups: unknown[] };
    expect(paidBody.lineups.length).toBeGreaterThanOrEqual(1);
  });

  it("ShowdownLab renders at most 3 lineup cards for non-members and full builds for members", () => {
    render(<ShowdownLab canUseFantasyFull={false} />);
    const freeCards = screen.getAllByTestId("showdown-lineup");
    expect(freeCards.length).toBeLessThanOrEqual(3);
    expect(screen.getByTestId("showdown-lineup-cap-notice")).toBeInTheDocument();

    cleanup();
    render(<ShowdownLab canUseFantasyFull />);
    const proCards = screen.getAllByTestId("showdown-lineup");
    expect(proCards.length).toBeGreaterThan(3);
    expect(screen.queryByTestId("showdown-lineup-cap-notice")).toBeNull();
  });
});
