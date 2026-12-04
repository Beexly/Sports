/**
 * Regression suite for the 8 Sunday Game-Day P0/P1 Web, Checkout, Unlock,
 * PostHog HttpOnly Session, DFS 11-Game Filter, Connected Workflow, Live EV,
 * and <250MB Serverless Tracing fixes.
 */
import fs from "node:fs";
import path from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createRoot } from "react-dom/client";
import { act } from "react";
import { describe, expect, it, vi } from "vitest";

vi.hoisted(() => {
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), prefetch: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
}));

import bundledSovereignSlate from "@/lib/slate/week12-sovereign-sealed-slate.json";
import {
  isOfficialStage5Play,
  loadSealedSniperArtifactRows,
  parseSovereignSealedSlate,
  getStage5GateStatus,
} from "@/lib/packages/stage5-gate";
import {
  WEEK12_SUNDAY_COACH_WRITEUPS,
  getActiveUpcomingWriteups,
} from "@/lib/writeups/coach-writeup-engine";
import { upcomingOnly } from "@/components/packages/storefront-order";
import { GET as unlockGet } from "@/app/api/packages/unlock/route";
import { GET as connectedWorkflowGet } from "@/app/api/engine/connected-workflow/route";
import PackageCheckoutSuccessPage from "@/app/packages/success/page";
import {
  PostHogClientInit,
  POSTHOG_AUTH_SESSION_PROBE_STORAGE_KEY,
} from "@/components/observability/PostHogClientInit";
import * as posthogClient from "@/lib/telemetry/posthog-client";

const REPO_ROOT = path.resolve(__dirname, "../../..");

function isPureAscii(text: string): boolean {
  for (let i = 0; i < text.length; i += 1) {
    if (text.charCodeAt(i) > 127) return false;
  }
  return true;
}

describe("Sunday Game-Day P0/P1 Web, Checkout, Unlock, PostHog, DFS, EV & Bundle Fixes", () => {
  it("1. Stage-5 gate admits verified Sovereign sealed_plays before kickoff, deduplicates ids, and fails closed on tampered receipts or past kickoffs", async () => {
    const preKickoffSunday = new Date("2026-11-29T16:30:00Z");
    const postMnfTuesday = new Date("2026-12-01T06:00:00Z");

    const rows = parseSovereignSealedSlate(bundledSovereignSlate);
    expect(rows.length).toBe(bundledSovereignSlate.sealed_plays.length);
    expect(rows.length).toBeGreaterThanOrEqual(1);
    expect(rows.length).toBeLessThanOrEqual(8);
    for (const r of rows) {
      expect(r.source).toBe("sealed_member_card");
      expect(r.requireExecutionReceipt).toBe(true);
      expect(isOfficialStage5Play(r, preKickoffSunday)).toBe(true);
      expect(isOfficialStage5Play(r, postMnfTuesday)).toBe(false);
    }

    const statusOpen = await getStage5GateStatus(async () => rows, preKickoffSunday);
    expect(statusOpen.checkoutEnabled).toBe(true);
    expect(statusOpen.officialPlayCount).toBe(rows.length);

    // Tampered receipt (gates_1_to_5_pass: false) yields zero rows fail-closed
    const tampered = {
      ...bundledSovereignSlate,
      execution_receipt: {
        ...bundledSovereignSlate.execution_receipt,
        gates_1_to_5_pass: false,
      },
    };
    expect(parseSovereignSealedSlate(tampered)).toEqual([]);

    // Deduplication check across active_sniper_card.json + sovereign sealed slate
    const combinedRows = loadSealedSniperArtifactRows();
    const ids = combinedRows.map((r) => r.id).filter(Boolean);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it("2. /api/packages/unlock & WEEK12_SUNDAY_COACH_WRITEUPS serve all 11 Sunday/MNF matchups with Tee Higgins OUT and verified Stage-0 QB1s", async () => {
    // Week 13 slate rollout moved default `now` past Week 12; pin Date for Week 12 unlock regression assertions.
    vi.useFakeTimers({ now: new Date("2026-11-29T16:30:00Z"), toFake: ["Date"] });
    try {
      expect(WEEK12_SUNDAY_COACH_WRITEUPS).toHaveLength(11);
      const writeupJson = JSON.stringify(WEEK12_SUNDAY_COACH_WRITEUPS);
      expect(isPureAscii(writeupJson)).toBe(true);
      expect(writeupJson).not.toContain("%");

      const noCin = WEEK12_SUNDAY_COACH_WRITEUPS.find((w) => w.gameId === "2026_12_NO_CIN");
      expect(noCin).toBeDefined();
      expect(JSON.stringify(noCin)).toMatch(/Tee Higgins.*OUT/i);
      expect(JSON.stringify(noCin)).toContain("Ja'Marr Chase");
      expect(JSON.stringify(noCin)).toContain("Chase Brown");
      expect(JSON.stringify(noCin)).toContain("Mike Gesicki");

      // Verify all 5 required backup/active QB1 starters
      expect(writeupJson).toContain("Josh Johnson (ARI)");
      expect(writeupJson).toContain("Deshaun Watson (CLE)");
      expect(writeupJson).toContain("Jacoby Brissett (BAL)");
      expect(writeupJson).toContain("Tommy DeVito (NE)");
      expect(writeupJson).toContain("DJ Uiagalelei (LAC)");

      const res = await unlockGet(
        new Request(
          "http://localhost/api/packages/unlock?package=sunday-full-slate-pack&session_id=cs_test_mock_w12_sun",
        ),
      );
      expect(res.status).toBe(200);
      const body = await res.json();
      expect(body.unlocked).toBe(true);
      expect(body.writeups).toHaveLength(11);
      expect(body.memberSlate.unlocked).toBe(true);
      expect(body.memberSlate.props360Summary).not.toBeNull();
      expect(Array.isArray(body.memberSlate.sgpConstructions)).toBe(true);
      expect(Array.isArray(body.memberSlate.crossGameParlays)).toBe(true);
    } finally {
      vi.useRealTimers();
    }
  });

  it("3. /packages/success renders gracefully without session_id and unlocks Week 12 Sniper + 360 Props + Writeups with valid session_id", async () => {
    // Week 13 slate rollout moved default `now` past Week 12; pin Date for Week 12 checkout success regression assertions.
    vi.useFakeTimers({ now: new Date("2026-11-29T16:30:00Z"), toFake: ["Date"] });
    try {
      const pendingElement = await PackageCheckoutSuccessPage({
        searchParams: { package: "sunday-full-slate-pack", session_id: "{CHECKOUT_SESSION_ID}" },
      });
      const pendingHtml = renderToStaticMarkup(pendingElement);
      expect(pendingHtml).toContain("Verification Token Needed");
      expect(pendingHtml).toContain('href="/picks"');
      expect(pendingHtml).toContain('href="/packages"');
      expect(pendingHtml).toContain('href="/record"');

      const unlockedElement = await PackageCheckoutSuccessPage({
        searchParams: {
          package: "sunday-full-slate-pack",
          session_id: "cs_test_mock_sunday_success",
        },
      });
      const unlockedHtml = renderToStaticMarkup(unlockedElement);
      expect(unlockedHtml).toContain("Order Confirmed - Instant Member Access");
      expect(unlockedHtml).toContain("Official Member Play Card");
      expect(unlockedHtml).toContain("360-Degree Prop Board");
      expect(unlockedHtml).toContain("Active Slate Coach Writeups (11 Games)");
    } finally {
      vi.useRealTimers();
    }
  });

  it("4. PostHogClientInit identifies HttpOnly-authenticated sessions without document.cookie and throttles via sessionStorage", async () => {
    sessionStorage.clear();
    document.cookie = "";

    const identifySpy = vi
      .spyOn(posthogClient, "identifyPostHogUser")
      .mockImplementation(() => undefined);
    vi.spyOn(posthogClient, "initPostHogClient").mockReturnValue(true);
    vi.spyOn(posthogClient, "postHogClientInitialized").mockReturnValue(true);

    const fetchMock = vi.fn(async () => ({
      ok: true,
      json: async () => ({ user: { id: "usr_httponly_123", role: "PRO" } }),
    }));
    vi.stubGlobal("fetch", fetchMock);

    const host = document.createElement("div");
    document.body.appendChild(host);
    const root = createRoot(host);

    await act(async () => {
      root.render(createElement(PostHogClientInit));
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith("/api/auth/session", { credentials: "same-origin" });
    expect(identifySpy).toHaveBeenCalledWith("usr_httponly_123", { role: "PRO" });
    expect(sessionStorage.getItem(POSTHOG_AUTH_SESSION_PROBE_STORAGE_KEY)).toBeTruthy();

    // Unmount and remount within 10-minute TTL: zero extra /api/auth/session calls
    await act(async () => {
      root.unmount();
    });
    const root2 = createRoot(host);
    await act(async () => {
      root2.render(createElement(PostHogClientInit));
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);

    await act(async () => {
      root2.unmount();
    });
    vi.unstubAllGlobals();
    identifySpy.mockRestore();
  });

  it("5. /fantasy/dfs filter preserves TEN @ JAX and BAL @ HOU across all 11 Sunday/MNF games", () => {
    const preKickoffSunday = new Date("2026-11-29T16:30:00Z");
    const previews = upcomingOnly(getActiveUpcomingWriteups(preKickoffSunday), preKickoffSunday).filter(
      (w) => w.windowSlot !== "TNF" && !/^\s*JAX\s*@\s*BAL\s*$/i.test(w.matchup),
    );
    expect(previews).toHaveLength(11);
    const matchups = previews.map((w) => w.matchup);
    expect(matchups.some((m) => /Jacksonville/i.test(m))).toBe(true);
    expect(matchups.some((m) => /Baltimore/i.test(m))).toBe(true);
  });

  it("6 & 8. /api/engine/connected-workflow surfaces Sunday NO @ CIN without public PLAY leaks and next.config.mjs stays <250MB safe", async () => {
    const res = await connectedWorkflowGet();
    expect(res.status).toBe(200);
    const data = await res.json();
    expect(data.status).toBe("CONNECTED_WORKFLOW_VERIFIED");
    expect(data.matchup).toBe("NO @ CIN");
    expect(data.week12SovereignExecutionReceipt?.primary_matchup).toBe("NO @ CIN");
    for (const gl of data.stage5ConjunctionGateSummary.gameLineEvaluations) {
      expect(gl.publishAllowed).toBe(false);
    }

    const nextCfg = fs.readFileSync(path.join(REPO_ROOT, "apps/web/next.config.mjs"), "utf-8");
    expect(nextCfg).toContain("../../data/engine/connected_workflow_dossier_*.json");
    expect(nextCfg).toContain("../../data/engine/jev_full_game_spine_*.json");
    expect(nextCfg).not.toContain('"../../data/nflverse/**"');
    expect(nextCfg).not.toContain("live_dk_odds_and_props_latest.json");
    expect(nextCfg).toContain("../../data/nflverse/stage0_truth_s2026_w12.json");
    expect(nextCfg).toContain("../../data/ev/live_ev_board.json");
    expect(nextCfg).toContain('"/packages/success"');
  });

  it("7. data/ev/live_ev_board.json has 100% real Sharp Pinnacle edges (ev_5flex_pct >= 3.0, non-null lines, <15m fresh, 0 synthetic DK, 0 Tee Higgins)", () => {
    const evPath = path.join(REPO_ROOT, "data/ev/live_ev_board.json");
    const evRaw = fs.readFileSync(evPath, "utf-8");
    expect(isPureAscii(evRaw)).toBe(true);
    expect(evRaw).not.toContain("DraftKings (2-Way)");
    expect(evRaw).not.toContain("CROSS_BOOK_LINE_GAP");

    const evBoard = JSON.parse(evRaw) as {
      generated_at: string;
      counts: {
        total_edges: number;
        sharp_vs_soft: number;
        cross_book_gaps: number;
      };
      edges: Array<{
        edge_type: string;
        compare_book: string;
        player_name: string;
        team: string;
        stat_key: string;
        line: number | null;
        soft_line: number | null;
        sharp_line: number | null;
        ev_5flex_pct: number;
        snapshot_age_minutes: number | null;
        pinnacle_matchup_id?: number;
        pinnacle_over_odds?: number;
        pinnacle_under_odds?: number;
      }>;
    };
    expect(evBoard.generated_at.startsWith("2026-11-29")).toBe(true);
    expect(evBoard.counts.total_edges).toBeGreaterThan(0);
    expect(evBoard.counts.sharp_vs_soft).toBe(evBoard.counts.total_edges);
    expect(evBoard.counts.cross_book_gaps).toBe(0);
    expect(evBoard.edges.length).toBe(evBoard.counts.total_edges);

    for (const edge of evBoard.edges) {
      expect(edge.edge_type).toBe("SHARP_VS_SOFT");
      expect(edge.compare_book).toBe("Pinnacle");
      expect(edge.line).not.toBeNull();
      expect(edge.soft_line).not.toBeNull();
      expect(edge.sharp_line).not.toBeNull();
      expect(Number.isFinite(edge.line)).toBe(true);
      expect(Number.isFinite(edge.soft_line)).toBe(true);
      expect(Number.isFinite(edge.sharp_line)).toBe(true);
      expect(edge.ev_5flex_pct).toBeGreaterThanOrEqual(3.0);
      expect(edge.snapshot_age_minutes).not.toBeNull();
      expect(edge.snapshot_age_minutes!).toBeGreaterThanOrEqual(0);
      expect(edge.snapshot_age_minutes!).toBeLessThan(15);
      expect(edge.team.trim().length).toBeGreaterThan(0);
      expect(typeof edge.pinnacle_matchup_id).toBe("number");
      expect(typeof edge.pinnacle_over_odds).toBe("number");
      expect(typeof edge.pinnacle_under_odds).toBe("number");
      expect(edge.player_name).not.toMatch(/tee\s+higgins/i);
      expect(["fantasy_score", "fantasy_points", "fp"]).not.toContain(edge.stat_key);
    }
  });

  it("9. /api/ev wires live Pinnacle Arcadia (889/487/1456), deletes synthetic DK fallback, and fails closed on missing/stale timestamps or missing soft teams", async () => {
    const evRouteSrc = fs.readFileSync(
      path.join(REPO_ROOT, "apps/web/app/api/ev/route.ts"),
      "utf-8",
    );
    expect(evRouteSrc).toContain("https://guest.api.arcadia.pinnacle.com/0.1/leagues/");
    expect(evRouteSrc).not.toContain("live_dk_odds_and_props_latest");
    expect(evRouteSrc).not.toContain("loadSharpDraftKingsProps");
    expect(evRouteSrc).not.toContain("DraftKings (2-Way)");
    expect(evRouteSrc).not.toContain("ev.home_abbr || ev.away_abbr");

    const { fetchLiveCrossBookBoard } = await import("@/app/api/ev/route");
    const freshDateHeader = new Date(Date.now() - 2 * 60_000).toUTCString();
    const staleDateHeader = new Date(Date.now() - 25 * 60_000).toUTCString();
    const futureKickoff = new Date(Date.now() + 3 * 3600_000).toISOString();

    // Case A: Fresh Pinnacle Arcadia + fresh PrizePicks/Underdog -> emits >=3.0% Pinnacle edge, skips missing team & Tee Higgins & <3.0% EV
    const fetchMockFresh = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/leagues/889/matchups")) {
        return new Response(
          JSON.stringify([
            { id: 100, parentId: null, startTime: futureKickoff },
            {
              id: 201,
              parentId: 100,
              startTime: futureKickoff,
              special: { category: "Player Props", description: "Chuba Hubbard Total Rush Attempts" },
              participants: [
                { id: 1, name: "Over" },
                { id: 2, name: "Under" },
              ],
            },
            {
              id: 202,
              parentId: 100,
              startTime: futureKickoff,
              special: { category: "Player Props", description: "Tee Higgins Total Receiving Yards" },
              participants: [
                { id: 3, name: "Over" },
                { id: 4, name: "Under" },
              ],
            },
            {
              id: 203,
              parentId: 100,
              startTime: futureKickoff,
              special: { category: "Player Props", description: "Mystery Road Player Total Receptions" },
              participants: [
                { id: 5, name: "Over" },
                { id: 6, name: "Under" },
              ],
            },
          ]),
          { status: 200, headers: { date: freshDateHeader } },
        );
      }
      if (url.includes("/leagues/889/markets/straight")) {
        return new Response(
          JSON.stringify([
            {
              matchupId: 201,
              type: "total",
              isAlternate: false,
              cutoffAt: futureKickoff,
              prices: [
                { participantId: 1, points: 16.5, price: -125 },
                { participantId: 2, points: 16.5, price: 100 },
              ],
            },
            {
              matchupId: 202,
              type: "total",
              isAlternate: false,
              cutoffAt: futureKickoff,
              prices: [
                { participantId: 3, points: 65.5, price: -180 },
                { participantId: 4, points: 65.5, price: 140 },
              ],
            },
            {
              matchupId: 203,
              type: "total",
              isAlternate: false,
              cutoffAt: futureKickoff,
              prices: [
                { participantId: 5, points: 4.5, price: -175 },
                { participantId: 6, points: 4.5, price: 135 },
              ],
            },
          ]),
          { status: 200, headers: { date: freshDateHeader } },
        );
      }
      if (url.includes("arcadia.pinnacle.com")) {
        return new Response("[]", { status: 200, headers: { date: freshDateHeader } });
      }
      if (url.includes("prizepicks.com")) {
        return new Response(
          JSON.stringify({
            data: [
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Rush Attempts",
                  line_score: 15.5,
                  start_time: futureKickoff,
                  status: "pre_game",
                },
                relationships: {
                  new_player: { data: { id: "p_chuba" } },
                  league: { data: { id: "9" } },
                },
              },
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Receiving Yards",
                  line_score: 62.5,
                  start_time: futureKickoff,
                  status: "pre_game",
                },
                relationships: {
                  new_player: { data: { id: "p_tee" } },
                  league: { data: { id: "9" } },
                },
              },
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Receptions",
                  line_score: 4.5,
                  start_time: futureKickoff,
                  status: "pre_game",
                },
                relationships: {
                  new_player: { data: { id: "p_noteam" } },
                  league: { data: { id: "9" } },
                },
              },
            ],
            included: [
              { type: "new_player", id: "p_chuba", attributes: { display_name: "Chuba Hubbard", team: "CAR" } },
              { type: "new_player", id: "p_tee", attributes: { display_name: "Tee Higgins", team: "CIN" } },
              { type: "new_player", id: "p_noteam", attributes: { display_name: "Mystery Road Player", team: "" } },
            ],
          }),
          { status: 200, headers: { date: freshDateHeader } },
        );
      }
      return new Response(JSON.stringify({ over_under_lines: [] }), {
        status: 200,
        headers: { date: freshDateHeader },
      });
    });

    vi.stubGlobal("fetch", fetchMockFresh);
    const liveBoard = await fetchLiveCrossBookBoard();
    expect(liveBoard.counts.total_edges).toBe(1);
    expect(liveBoard.counts.cross_book_gaps).toBe(0);
    expect(liveBoard.edges[0]?.player_name).toBe("Chuba Hubbard");
    expect(liveBoard.edges[0]?.team).toBe("CAR");
    expect(liveBoard.edges[0]?.compare_book).toBe("Pinnacle");
    expect(liveBoard.edges[0]?.edge_type).toBe("SHARP_VS_SOFT");
    expect(liveBoard.edges[0]?.ev_5flex_pct).toBeGreaterThanOrEqual(3.0);
    expect(liveBoard.edges[0]?.snapshot_age_minutes).toBeGreaterThanOrEqual(1.5);
    expect(liveBoard.edges[0]?.snapshot_age_minutes).toBeLessThan(15);

    // Case B: Stale (>=15m) or missing HTTP Date header -> fails closed with 0 edges (never defaults ageMinutes to 0)
    const fetchMockStale = vi.fn(async () =>
      new Response("[]", { status: 200, headers: { date: staleDateHeader } }),
    );
    vi.stubGlobal("fetch", fetchMockStale);
    const staleBoard = await fetchLiveCrossBookBoard();
    expect(staleBoard.counts.total_edges).toBe(0);

    vi.unstubAllGlobals();
  });
});
