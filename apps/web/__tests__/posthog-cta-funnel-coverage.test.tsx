/**
 * @vitest-environment jsdom
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import React from "react";
import { cleanup, fireEvent, render, waitFor, within } from "@testing-library/react";

vi.mock("@/components/brand/brand-lockup", () => ({
  BrandLockup: () => <span data-testid="brand-lockup">Galaxy Sports Edge</span>,
}));

vi.mock("@/lib/auth", () => ({
  auth: vi.fn().mockResolvedValue(null),
  isAdminEmail: () => false,
}));

import { NavAuthClient } from "@/components/ui/nav-auth-client";
import { NavAuthFallback } from "@/components/ui/nav-auth";
import { MobileNav } from "@/components/ui/mobile-nav";
import { Footer } from "@/components/ui/footer";
import { DfsCommandCenter } from "@/components/fantasy/dfs-command-center";

const WEB_ROOT = resolve(__dirname, "..");

function readWebFile(relPath: string): string {
  return readFileSync(resolve(WEB_ROOT, relPath), "utf8");
}

async function readBlobAsText(blob: Blob): Promise<string> {
  if (typeof (blob as { text?: () => Promise<string> }).text === "function") {
    return await (blob as { text: () => Promise<string> }).text();
  }
  return await new Promise<string>((resolveText, rejectText) => {
    const reader = new FileReader();
    reader.onload = () => resolveText(String(reader.result ?? ""));
    reader.onerror = () => rejectText(reader.error ?? new Error("Failed to read Blob"));
    reader.readAsText(blob);
  });
}

async function decodeBeaconEvents(
  sendBeaconMock: ReturnType<typeof vi.fn>,
): Promise<Array<{ event?: string; properties?: Record<string, unknown> }>> {
  const out: Array<{ event?: string; properties?: Record<string, unknown> }> = [];
  for (const call of sendBeaconMock.mock.calls) {
    const body = call[1];
    if (body instanceof Blob) {
      const text = await readBlobAsText(body);
      out.push(JSON.parse(text) as { event?: string; properties?: Record<string, unknown> });
    } else if (typeof body === "string") {
      out.push(JSON.parse(body) as { event?: string; properties?: Record<string, unknown> });
    }
  }
  return out;
}

describe("PostHog checkout_cta_clicked instrumentation across high-traffic surfaces", () => {
  const origAnalyticsEnabled = process.env.NEXT_PUBLIC_ANALYTICS_ENABLED;
  const origPosthogKey = process.env.NEXT_PUBLIC_POSTHOG_KEY;
  let sendBeaconMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    cleanup();
    vi.restoreAllMocks();
    process.env.NEXT_PUBLIC_ANALYTICS_ENABLED = "true";
    process.env.NEXT_PUBLIC_POSTHOG_KEY = "phc_test_funnel_coverage";
    sendBeaconMock = vi.fn().mockReturnValue(true);
    Object.defineProperty(window.navigator, "sendBeacon", {
      value: sendBeaconMock,
      configurable: true,
      writable: true,
    });
  });

  afterEach(() => {
    cleanup();
    if (origAnalyticsEnabled === undefined) {
      delete process.env.NEXT_PUBLIC_ANALYTICS_ENABLED;
    } else {
      process.env.NEXT_PUBLIC_ANALYTICS_ENABLED = origAnalyticsEnabled;
    }
    if (origPosthogKey === undefined) {
      delete process.env.NEXT_PUBLIC_POSTHOG_KEY;
    } else {
      process.env.NEXT_PUBLIC_POSTHOG_KEY = origPosthogKey;
    }
  });

  it("NavAuthClient fires checkout_cta_clicked on both compact and desktop primary CTAs", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          authenticated: false,
          isFounder: false,
          role: "ANON",
          tier: "FREE",
          user: null,
        }),
      }),
    );

    const compactRender = render(<NavAuthClient compact />);
    const compactLink = compactRender.container.querySelector(
      'a[href="/packages"]',
    ) as HTMLAnchorElement;
    expect(compactLink).not.toBeNull();
    compactLink.addEventListener("click", (ev) => ev.preventDefault());
    fireEvent.click(compactLink);

    await waitFor(async () => {
      const events = await decodeBeaconEvents(sendBeaconMock);
      expect(
        events.some(
          (e) =>
            e.event === "checkout_cta_clicked" &&
            e.properties?.surface === "global_nav_compact" &&
            e.properties?.cta_label === "nav_compact_get_picks",
        ),
      ).toBe(true);
    });

    sendBeaconMock.mockClear();
    cleanup();

    const desktopRender = render(<NavAuthClient />);
    const desktopLink = desktopRender.container.querySelector(
      'a[href="/packages"]',
    ) as HTMLAnchorElement;
    expect(desktopLink).not.toBeNull();
    desktopLink.addEventListener("click", (ev) => ev.preventDefault());
    fireEvent.click(desktopLink);

    await waitFor(async () => {
      const events = await decodeBeaconEvents(sendBeaconMock);
      expect(
        events.some(
          (e) =>
            e.event === "checkout_cta_clicked" &&
            e.properties?.surface === "global_nav_desktop" &&
            e.properties?.cta_label === "nav_get_todays_picks",
        ),
      ).toBe(true);
    });
  });

  it("NavAuthFallback, MobileNav Pricing & Packs, Footer Packs, and DFS Optimizer Gate fire checkout_cta_clicked", async () => {
    const navFallback = render(<NavAuthFallback />);
    const navFallbackLink = navFallback.container.querySelector(
      'a[href="/packages"]',
    ) as HTMLAnchorElement;
    navFallbackLink.addEventListener("click", (ev) => ev.preventDefault());
    fireEvent.click(navFallbackLink);

    const mobileNav = render(<MobileNav />);
    fireEvent.click(within(mobileNav.container).getByRole("button", { name: "Open menu" }));
    const mobilePricingLink = mobileNav.container.querySelector(
      'a[href="/pricing"]',
    ) as HTMLAnchorElement;
    expect(mobilePricingLink).not.toBeNull();
    mobilePricingLink.addEventListener("click", (ev) => ev.preventDefault());
    fireEvent.click(mobilePricingLink);

    const footerRender = render(<Footer />);
    const footerPacksLink = footerRender.container.querySelector(
      'footer nav[aria-label="Footer"] a[href="/packages"]',
    ) as HTMLAnchorElement;
    expect(footerPacksLink).not.toBeNull();
    footerPacksLink.addEventListener("click", (ev) => ev.preventDefault());
    fireEvent.click(footerPacksLink);

    const dfsRender = render(
      <DfsCommandCenter canUseFullPortfolio={false} week={14} midTierPreview={[]} />,
    );
    const dfsGate = dfsRender.getByTestId("dfs-members-only-gate");
    expect(dfsGate.textContent).toContain("Week 14");
    const dfsUnlockLink = dfsGate.querySelector('a[href="/packages"]') as HTMLAnchorElement;
    expect(dfsUnlockLink).not.toBeNull();
    dfsUnlockLink.addEventListener("click", (ev) => ev.preventDefault());
    fireEvent.click(dfsUnlockLink);

    await waitFor(async () => {
      const events = await decodeBeaconEvents(sendBeaconMock);
      const surfaces = new Set(
        events
          .filter((e) => e.event === "checkout_cta_clicked")
          .map((e) => e.properties?.surface),
      );
      expect(surfaces.has("global_nav_server")).toBe(true);
      expect(surfaces.has("global_nav_mobile")).toBe(true);
      expect(surfaces.has("global_footer")).toBe(true);
      expect(surfaces.has("dfs_optimizer_gate")).toBe(true);
    });
  });

  it("wires TrackedCheckoutLink / checkout_cta_clicked across /fantasy/dfs, /picks, TierGatePanel, and RedlineWorld while keeping /weather free of main checkout links", () => {
    const dfsPageSrc = readWebFile("app/fantasy/dfs/page.tsx");
    expect(dfsPageSrc).toContain('data-testid="dfs-top-conversion-strip"');
    expect(dfsPageSrc).toContain('surface="dfs_hero_strip"');
    expect(dfsPageSrc).toContain('ctaLabel="dfs_hero_single_slate_packs"');
    expect(dfsPageSrc).toContain('ctaLabel="dfs_hero_pro_monthly"');
    expect(dfsPageSrc).toContain('surface="dfs_footer_packs"');

    const picksPageSrc = readWebFile("app/picks/page.tsx");
    expect(picksPageSrc).toContain('surface="picks_bottom_bar"');
    expect(picksPageSrc).toContain('ctaLabel="picks_bottom_packages"');

    const tierGateSrc = readWebFile("components/pricing/tier-gate-panel.tsx");
    expect(tierGateSrc).toContain("<TrackedCheckoutLink");
    expect(tierGateSrc).toContain("surface={`tier_gate_${need.toLowerCase()}`}");

    const redlineSrc = readWebFile("components/redline/redline-world.tsx");
    expect(redlineSrc).toContain('surface: "redline_plate_a"');
    expect(redlineSrc).toContain('surface: "redline_plate_c"');
    expect(redlineSrc).toContain('cta_label: "all_slate_packs"');
    expect(redlineSrc).toContain('cta_label: "full_pack_catalog"');
    expect(redlineSrc).toContain('ctaLabel="redline_open_active_slate_packs"');

    const weatherPageSrc = readWebFile("app/weather/page.tsx");
    expect(weatherPageSrc).not.toContain('href="/packages"');
    expect(weatherPageSrc).not.toContain('href="/pricing"');
  });
});
