import { createElement } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { getEntitlements } from "@sports/types";
import type { Stage5GateStatus } from "@/lib/packages/stage5-gate";
import type { EvBoardPayload } from "@/app/api/ev/route";

const getStage5GateStatusMock = vi.fn<() => Promise<Stage5GateStatus>>();
const getViewerEntitlementsMock = vi.fn();
const loadEvBoardMock = vi.fn<() => Promise<EvBoardPayload>>();

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: {
    href: string;
    children: unknown;
    [key: string]: unknown;
  }) => createElement("a", { href, ...rest }, children as never),
}));

vi.mock("@/components/ui/nav", () => ({ Nav: (): null => null }));
vi.mock("@/components/ui/footer", () => ({ Footer: (): null => null }));
vi.mock("@/components/intel/SharpHoldComparisonPanel", () => ({
  SharpHoldComparisonPanel: (): null => null,
}));
vi.mock("@/components/ev/props-hit-rate-board", () => ({
  PropsHitRateBoard: (): null => null,
}));
vi.mock("@/components/nfl/nfl-analytics-tabs", () => ({
  NflAnalyticsTabs: (): null => null,
}));
vi.mock("@/lib/packages/stage5-gate", async () => {
  const actual = await vi.importActual<typeof import("@/lib/packages/stage5-gate")>(
    "@/lib/packages/stage5-gate",
  );
  return {
    ...actual,
    getStage5GateStatus: (...args: []) => getStage5GateStatusMock(...args),
  };
});
vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: () => getViewerEntitlementsMock(),
}));
vi.mock("@/app/api/ev/route", () => ({
  loadEvBoard: () => loadEvBoardMock(),
}));

import { GET as checkoutGet, POST as checkoutPost } from "@/app/api/packages/checkout/route";
import { MatchupAndToolDirectory } from "@/components/seo/MatchupAndToolDirectory";
import LinksPage from "@/app/links/page";
import EvScannerPage from "@/app/ev/page";

function makeGate(checkoutEnabled: boolean): Stage5GateStatus {
  return {
    officialPlayCount: checkoutEnabled ? 4 : 0,
    databaseOfficialPlayCount: checkoutEnabled ? 4 : 0,
    sealedMemberCardOfficialPlayCount: 0,
    source: checkoutEnabled ? "database" : "none",
    checkoutEnabled,
    reason: checkoutEnabled
      ? "Official Sunday slate active."
      : "No future Stage-5 plays published yet.",
    evaluatedAt: "2026-12-05T17:30:00Z",
  };
}

function makeSampleBoard(): EvBoardPayload {
  return {
    generated_at: "2026-12-05T17:30:00Z",
    source: "live",
    counts: {
      total_edges: 5,
      sharp_vs_soft: 5,
      cross_book_gaps: 0,
      correlated_slips: 1,
      by_sport: { NFL: 3, NBA: 1, NHL: 1, CFB: 0 },
    },
    edges: [1, 2, 3, 4, 5].map((idx) => ({
      id: `edge_${idx}`,
      edge_type: "SHARP_VS_SOFT",
      sport: idx <= 3 ? "NFL" : "NBA",
      book: "Underdog",
      compare_book: "Pinnacle",
      player_name: `Player ${idx}`,
      team: "BUF",
      stat_display: "Receptions",
      stat_key: "receptions",
      direction: "OVER",
      line: 4.5,
      soft_line: 4.5,
      sharp_line: 5.5,
      line_gap: 1.0,
      fair_prob: 0.56,
      conviction_score: 62,
      ev_5flex_pct: 6.5,
      ev_6flex_pct: 7.2,
      kelly_units: 0.5,
      snapshot_age_minutes: 1,
      start_time: "2026-12-06T18:00:00Z",
    })),
    correlated_slips: [
      {
        sport: "NFL",
        team: "BUF",
        book: "Underdog",
        correlation_rho: 0.34,
        combined_ev_score: 12.1,
        legs: ["Josh Allen OVER 245.5 Pass Yds", "Khalil Shakir OVER 54.5 Rec Yds"],
      },
    ],
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  getViewerEntitlementsMock.mockResolvedValue(getEntitlements("FREE"));
  loadEvBoardMock.mockResolvedValue(makeSampleBoard());
  getStage5GateStatusMock.mockResolvedValue(makeGate(false));
});

describe("Week 13 revenue funnel conversion paths", () => {
  it("redirects GET /api/packages/checkout?packageSlug=free-war-room cleanly with 303", async () => {
    const req = new Request(
      "https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=free-war-room",
    );
    const res = await checkoutGet(req);
    expect(res.status).toBe(303);
    expect(res.headers.get("location")).toBe("https://whop.com/checkout/plan_vrJX4trKVp9Qs");
  });

  it("treats sunday-credit-back identically across POST and GET and handles POST free-war-room", async () => {
    const prevStd = process.env.WHOP_CHECKOUT_SUNDAY_STANDARD;
    const prevCb = process.env.WHOP_CHECKOUT_SUNDAY_CREDIT_BACK;
    process.env.WHOP_CHECKOUT_SUNDAY_STANDARD = "https://whop.com/checkout/plan_sunday_std_test";
    process.env.WHOP_CHECKOUT_SUNDAY_CREDIT_BACK = "https://whop.com/checkout/plan_sunday_cb_test";
    try {
      getStage5GateStatusMock.mockResolvedValue(makeGate(true));

      const postRes = await checkoutPost(
        new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ packageSlug: "sunday-credit-back" }),
        }),
      );
      expect(postRes.status).toBe(200);
      const postBody = (await postRes.json()) as { tier?: string; url?: string };
      expect(postBody.tier).toBe("credit-back");
      expect(postBody.url).toBe("https://whop.com/checkout/plan_sunday_cb_test");

      const getRes = await checkoutGet(
        new Request(
          "https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=sunday-credit-back",
        ),
      );
      expect(getRes.status).toBe(303);
      expect(getRes.headers.get("location")).toBe("https://whop.com/checkout/plan_sunday_cb_test");

      const freePostRes = await checkoutPost(
        new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ packageSlug: "free-war-room" }),
        }),
      );
      expect(freePostRes.status).toBe(200);
      const freeBody = (await freePostRes.json()) as { tier?: string; url?: string };
      expect(freeBody.tier).toBe("free");
      expect(freeBody.url).toBe("https://whop.com/checkout/plan_vrJX4trKVp9Qs");
    } finally {
      if (prevStd === undefined) delete process.env.WHOP_CHECKOUT_SUNDAY_STANDARD;
      else process.env.WHOP_CHECKOUT_SUNDAY_STANDARD = prevStd;
      if (prevCb === undefined) delete process.env.WHOP_CHECKOUT_SUNDAY_CREDIT_BACK;
      else process.env.WHOP_CHECKOUT_SUNDAY_CREDIT_BACK = prevCb;
    }
  });

  it("renders Week 13 NFL matchup links on MatchupAndToolDirectory and excludes Week 12 stale links", () => {
    const { container } = render(createElement(MatchupAndToolDirectory));
    const hrefs = Array.from(container.querySelectorAll("a")).map((a) =>
      a.getAttribute("href"),
    );
    expect(hrefs).toContain("/preview/nfl/buffalo-bills-vs-new-england-patriots");
    expect(hrefs).toContain("/preview/nfl/dallas-cowboys-vs-seattle-seahawks");
    expect(hrefs).toContain("/preview/nfl/kansas-city-chiefs-vs-los-angeles-rams");
    expect(hrefs).not.toContain("/preview/nfl/kansas-city-chiefs-vs-buffalo-bills");
    expect(hrefs).not.toContain("/preview/nfl/chicago-bears-vs-detroit-lions");
  });

  it("wires /links with direct Pro Monthly and Rest-of-Season checkout + OfferEmailCaptureBar when Stage-5 gate is closed", async () => {
    getStage5GateStatusMock.mockResolvedValue(makeGate(false));
    const element = await LinksPage({ searchParams: { utm_source: "x" } });
    const { container } = render(element);

    const hrefs = Array.from(container.querySelectorAll("a")).map((a) =>
      a.getAttribute("href") ?? "",
    );
    expect(
      hrefs.some(
        (h) =>
          h.includes("/api/packages/checkout") &&
          h.includes("packageSlug=season-membership") &&
          h.includes("plan=founding-monthly"),
      ),
    ).toBe(true);
    expect(
      hrefs.some(
        (h) =>
          h.includes("/api/packages/checkout") &&
          h.includes("packageSlug=season-membership") &&
          h.includes("plan=rest-of-season"),
      ),
    ).toBe(true);
    expect(hrefs.some((h) => h.includes("sunday-full-slate-pack"))).toBe(false);
    expect(screen.getByTestId("offer-email-capture-bar-links_bio_hub")).toBeInTheDocument();
  });

  it("shows the Sunday Credit-Back Pack CTA on /links when Stage-5 checkout is open", async () => {
    getStage5GateStatusMock.mockResolvedValue(makeGate(true));
    const element = await LinksPage({ searchParams: {} });
    const { container } = render(element);

    const hrefs = Array.from(container.querySelectorAll("a")).map((a) =>
      a.getAttribute("href") ?? "",
    );
    expect(
      hrefs.some(
        (h) => h.includes("packageSlug=sunday-full-slate-pack") && h.includes("creditBack=true"),
      ),
    ).toBe(true);
  });

  it("wires /ev with 1-click Pro + Rest-of-Season checkout and OfferEmailCaptureBar when Stage-5 gate is closed", async () => {
    getStage5GateStatusMock.mockResolvedValue(makeGate(false));
    const element = await EvScannerPage({ searchParams: {} });
    const { container } = render(element);

    const hrefs = Array.from(container.querySelectorAll("a")).map((a) =>
      a.getAttribute("href") ?? "",
    );
    expect(
      hrefs.some(
        (h) =>
          h.includes("/api/packages/checkout") &&
          h.includes("packageSlug=season-membership") &&
          h.includes("plan=founding-monthly"),
      ),
    ).toBe(true);
    expect(
      hrefs.some(
        (h) =>
          h.includes("/api/packages/checkout") &&
          h.includes("packageSlug=season-membership") &&
          h.includes("plan=rest-of-season"),
      ),
    ).toBe(true);
    expect(hrefs).not.toContain("/packages");
    expect(screen.getByTestId("offer-email-capture-bar-ev_scanner")).toBeInTheDocument();
  });

  it("keeps the Slate Packs CTA on /ev when Stage-5 checkout is open", async () => {
    getStage5GateStatusMock.mockResolvedValue(makeGate(true));
    const element = await EvScannerPage({ searchParams: {} });
    const { container } = render(element);

    const hrefs = Array.from(container.querySelectorAll("a")).map((a) =>
      a.getAttribute("href") ?? "",
    );
    expect(hrefs).toContain("/packages");
    expect(screen.getByTestId("offer-email-capture-bar-ev_scanner")).toBeInTheDocument();
  });
});
