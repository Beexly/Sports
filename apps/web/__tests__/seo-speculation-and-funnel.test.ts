import { act, createElement } from "react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRoot } from "react-dom/client";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import posthog from "posthog-js";

let mockedPathname = "/";
vi.mock("next/navigation", () => ({
  usePathname: () => mockedPathname,
}));

import robots from "@/app/robots";
import sitemap from "@/app/sitemap";
import { GET as getLlmsTxt } from "@/app/llms.txt/route";
import { middleware, PROTECTED_ROUTES } from "@/middleware";
import { isPublicStorefrontOrPreviewRoute } from "@/lib/conversion/week12-primetime-config";
import {
  SPECULATION_DISALLOWED_HREF_PATTERNS,
  SPECULATION_PREFETCH_URLS,
  SpeculationRules,
  buildSpeculationRulesJson,
  isUrlAllowedBySpeculationDocumentRule,
} from "@/components/navigation/speculation-rules";
import {
  POSTHOG_9_FUNNEL_EVENTS,
  createRouteFunnelTracker,
  isAutomatedCrawlerOrHeadlessClient,
  isPostHogFunnelEvent,
  sanitizePostHogFunnelProps,
} from "@/lib/analytics/posthog-config";
import { PostHogClientInit } from "@/components/observability/PostHogClientInit";
import { PromoEvUnifiedWorkbench } from "@/app/tools/promo-ev/promo-ev-client";
import { MembershipPlans } from "@/app/packages/_components/two-door-checkout";
import { RewardsClient } from "@/app/rewards/rewards-client";
import type { Stage5GateStatus } from "@/lib/packages/stage5-gate";
import { SITE_URL } from "@/lib/seo/site-url";

const PUBLIC_CRAWL_TARGETS = [
  "/record",
  "/calibration",
  "/packages",
  "/tools",
  "/tools/promo-ev",
  "/rewards",
  "/ev",
] as const;

describe("SEO crawler unblock, Speculation Rules & PostHog 9-event funnel", () => {
  beforeEach(() => {
    mockedPathname = "/";
    // Ensure jsdom userAgent is treated as a standard interactive browser so initPostHogClient runs
    Object.defineProperty(window.navigator, "webdriver", {
      value: false,
      configurable: true,
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it("keeps all 7 public conversion/proof surfaces in sitemap.xml and /llms.txt crawler-accessible via robots and middleware while protecting operator routes", async () => {
    const robotsConfig = robots();
    const rules = Array.isArray(robotsConfig.rules) ? robotsConfig.rules : [robotsConfig.rules];
    const starRule = rules.find((r) => r.userAgent === "*");
    expect(starRule).toBeTruthy();

    const disallowed = Array.isArray(starRule?.disallow)
      ? starRule.disallow
      : starRule?.disallow
        ? [starRule.disallow]
        : [];
    const allowed = Array.isArray(starRule?.allow)
      ? starRule.allow
      : starRule?.allow
        ? [starRule.allow]
        : [];

    for (const protectedPrefix of ["/admin", "/dashboard", "/cockpit", "/account"]) {
      if (protectedPrefix === "/account") {
        expect(disallowed).toContain("/account$");
        expect(disallowed).toContain("/account/");
      } else {
        expect(disallowed).toContain(protectedPrefix);
      }
      expect(PROTECTED_ROUTES).toContain(protectedPrefix);
      expect(isPublicStorefrontOrPreviewRoute(protectedPrefix)).toBe(false);

      const res = middleware(
        new NextRequest(`https://www.galaxysportsedge.com${protectedPrefix}`, {
          headers: { accept: "application/json" },
        }),
      );
      expect(res.status).toBe(401);
    }
    expect(disallowed.some((rule) => "/accountability".startsWith(rule))).toBe(false);

    expect(allowed).toContain("/api/proof/");
    expect(allowed).toContain("/llms.txt");

    const sitemapEntries = await sitemap();
    const sitemapPaths = new Set(
      sitemapEntries.map((entry) => entry.url.replace(SITE_URL, "") || "/"),
    );

    expect(sitemapPaths.has("/llms.txt")).toBe(false);
    expect(isPublicStorefrontOrPreviewRoute("/llms.txt")).toBe(true);
    expect(middleware(new NextRequest(`https://www.galaxysportsedge.com/llms.txt`)).status).toBe(200);

    for (const publicPath of PUBLIC_CRAWL_TARGETS) {
      expect(sitemapPaths.has(publicPath), `${publicPath} must be in sitemap.xml`).toBe(true);
      expect(isPublicStorefrontOrPreviewRoute(publicPath)).toBe(true);

      const blockedByRobots = disallowed.some(
        (d) => d !== "/" && (publicPath === d || publicPath.startsWith(d.endsWith("/") ? d : `${d}/`)),
      );
      expect(blockedByRobots, `${publicPath} must not be disallowed in robots.txt`).toBe(false);

      const mwRes = middleware(new NextRequest(`https://www.galaxysportsedge.com${publicPath}`));
      expect(mwRes.status).toBe(200);
    }

    const staticLlms = readFileSync(resolve(__dirname, "../public/llms.txt"), "utf8");
    const dynamicLlms = await (await getLlmsTxt()).text();
    for (const requiredToken of [
      "/ev",
      "/record",
      "/calibration",
      "/packages",
      "/tools",
      "/tools/promo-ev",
      "/rewards",
      "/api/proof/epochs",
    ]) {
      expect(staticLlms).toContain(requiredToken);
      expect(dynamicLlms).toContain(requiredToken);
    }
  });

  it("emits standards-compliant Speculation Rules JSON that preserves /accountability while excluding operator, API, checkout, logout, and /go/* routes", () => {
    const parsed = JSON.parse(buildSpeculationRulesJson()) as {
      prefetch: Array<{
        source: string;
        urls?: string[];
        eagerness: string;
        where?: { and: Array<Record<string, unknown>> };
      }>;
    };
    expect(parsed.prefetch).toHaveLength(2);
    expect(parsed.prefetch[0]?.urls).toEqual([...SPECULATION_PREFETCH_URLS]);
    expect(parsed.prefetch[0]?.eagerness).toBe("moderate");

    const serialized = JSON.stringify(parsed.prefetch[1]?.where);
    for (const pattern of SPECULATION_DISALLOWED_HREF_PATTERNS) {
      expect(serialized).toContain(pattern);
    }
    expect(SPECULATION_DISALLOWED_HREF_PATTERNS).not.toContain("/account*");

    expect(isUrlAllowedBySpeculationDocumentRule("/accountability")).toBe(true);
    expect(isUrlAllowedBySpeculationDocumentRule("/tools/promo-ev")).toBe(true);
    for (const forbiddenUrl of [
      "/account",
      "/account/billing",
      "/admin",
      "/dashboard/picks",
      "/cockpit",
      "/api/proof/epochs",
      "/checkout",
      "/checkout/session",
      "/logout",
      "/go/partner",
    ]) {
      expect(isUrlAllowedBySpeculationDocumentRule(forbiddenUrl), forbiddenUrl).toBe(false);
    }

    const html = renderToStaticMarkup(createElement(SpeculationRules));
    expect(html).toContain('type="speculationrules"');
    expect(html).toContain("/tools/promo-ev");
  });

  it("end-to-end fires all 9 canonical PostHog funnel events into posthog.capture across SPA navigation, Promo EV, Checkout, and Rewards without passive-mount misfires or PII", async () => {
    expect(POSTHOG_9_FUNNEL_EVENTS).toHaveLength(9);
    for (const ev of POSTHOG_9_FUNNEL_EVENTS) {
      expect(isPostHogFunnelEvent(ev)).toBe(true);
    }
    expect(isPostHogFunnelEvent("unknown_custom_event")).toBe(false);

    vi.spyOn(posthog, "init").mockImplementation(() => posthog);
    const captureSpy = vi.spyOn(posthog, "capture").mockImplementation(() => undefined);

    // 1. Direct tracker deduplication check
    const recorded: string[] = [];
    const tracker = createRouteFunnelTracker((ev) => recorded.push(ev));
    tracker.onRouteChange("/");
    tracker.onRouteChange("/ev");
    tracker.onRouteChange("/ev");
    expect(recorded).toEqual(["landing_viewed", "ev_scanner_opened"]);

    // 2. Mount real PostHogClientInit and navigate client-side via pushState + usePathname (no popstate)
    window.history.replaceState({}, "", "/");
    mockedPathname = "/";
    const host = document.createElement("div");
    document.body.appendChild(host);
    const root = createRoot(host);

    act(() => {
      root.render(createElement(PostHogClientInit));
    });
    expect(captureSpy).toHaveBeenCalledWith("landing_viewed", { path: "/" });

    act(() => {
      window.history.pushState({}, "", "/ev");
      mockedPathname = "/ev";
      root.render(createElement(PostHogClientInit));
    });
    expect(captureSpy).toHaveBeenCalledWith("ev_scanner_opened", { path: "/ev" });

    const countAfterEv = captureSpy.mock.calls.length;
    act(() => {
      root.render(createElement(PostHogClientInit));
    });
    // Re-rendering on the same route does NOT duplicate ev_scanner_opened
    expect(captureSpy.mock.calls.length).toBe(countAfterEv);

    act(() => {
      window.history.pushState({}, "", "/record");
      mockedPathname = "/record";
      root.render(createElement(PostHogClientInit));
    });
    expect(captureSpy).toHaveBeenCalledWith("record_ledger_inspected", { path: "/record" });

    act(() => {
      window.history.pushState({}, "", "/calibration");
      mockedPathname = "/calibration";
      root.render(createElement(PostHogClientInit));
    });
    expect(captureSpy).toHaveBeenCalledWith("calibration_proof_viewed", {
      path: "/calibration",
    });

    act(() => {
      window.history.pushState({}, "", "/packages?checkout=success");
      mockedPathname = "/packages";
      root.render(createElement(PostHogClientInit));
    });
    expect(captureSpy).toHaveBeenCalledWith("checkout_completed", { path: "/packages" });

    // 3. Mount PromoEvUnifiedWorkbench: ZERO passive fires on mount, then fire on calculator tab + preset click
    vi.useFakeTimers();
    captureSpy.mockClear();

    const promoHost = document.createElement("div");
    document.body.appendChild(promoHost);
    const promoRoot = createRoot(promoHost);

    act(() => {
      promoRoot.render(createElement(PromoEvUnifiedWorkbench));
    });
    act(() => {
      vi.advanceTimersByTime(500);
    });
    expect(captureSpy).not.toHaveBeenCalled();

    const depositMatchTab = Array.from(promoHost.querySelectorAll('button[role="tab"]')).find((b) =>
      b.textContent?.includes("Deposit Match"),
    ) as HTMLButtonElement | undefined;
    expect(depositMatchTab).toBeTruthy();

    act(() => {
      depositMatchTab!.click();
    });
    act(() => {
      vi.advanceTimersByTime(350);
    });
    expect(captureSpy).toHaveBeenCalledWith(
      "promo_ev_calculated",
      expect.objectContaining({
        surface: "structured_calculator",
        mode: "deposit-match",
      }),
    );

    const casinoPresetBtn = Array.from(promoHost.querySelectorAll("button")).find((b) =>
      b.textContent?.includes("$2,000 casino at 35x rollover"),
    ) as HTMLButtonElement | undefined;
    expect(casinoPresetBtn).toBeTruthy();
    act(() => {
      casinoPresetBtn!.click();
    });
    expect(captureSpy).toHaveBeenCalledWith(
      "promo_ev_calculated",
      expect.objectContaining({
        surface: "summary_preset",
        ev_per_100: -87.5,
      }),
    );

    vi.useRealTimers();

    // 4. Mount MembershipPlans & click Founding plan -> emits package_selected + checkout_initiated
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/api/rewards/referral?code=")) {
          return new Response(
            JSON.stringify({
              ok: true,
              code: "GSE-TEST99",
              verifiedCount: 0,
              pendingCount: 0,
              currentTier: {
                tierKey: "starter",
                title: "Starter",
                rewardLabel: "Link active",
              },
              nextTier: null,
              tiers: [],
              redactedReferees: [],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        if (url.includes("/api/rewards/referral")) {
          return new Response(
            JSON.stringify({ ok: true, code: "GSE-TEST99", referralPath: "/rewards?ref=GSE-TEST99" }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        return new Response(
          JSON.stringify({ checkoutEnabled: false, reason: "Test harness halt" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );

    const gateStub: Stage5GateStatus = {
      checkoutEnabled: true,
      officialPlayCount: 3,
      slateLabel: "Week 12",
      evaluatedAt: "2026-11-28T00:00:00Z",
      reason: "Official plays active",
    } as unknown as Stage5GateStatus;

    const checkoutHost = document.createElement("div");
    document.body.appendChild(checkoutHost);
    const checkoutRoot = createRoot(checkoutHost);
    act(() => {
      checkoutRoot.render(
        createElement(MembershipPlans, {
          gate: gateStub,
          availability: {
            "founding-monthly": true,
            "standard-monthly": true,
            "rest-of-season": true,
          },
        }),
      );
    });
    const foundingBtn = checkoutHost.querySelector("button") as HTMLButtonElement | null;
    expect(foundingBtn).toBeTruthy();
    await act(async () => {
      foundingBtn!.click();
    });
    expect(captureSpy).toHaveBeenCalledWith(
      "package_selected",
      expect.objectContaining({
        package_slug: "season-membership",
        plan: "founding-monthly",
      }),
    );
    expect(captureSpy).toHaveBeenCalledWith(
      "checkout_initiated",
      expect.objectContaining({
        package_slug: "season-membership",
        plan: "founding-monthly",
      }),
    );

    // 5. Mount RewardsClient & submit referral link registration -> emits referral_reward_shared with zero PII
    const rewardsHost = document.createElement("div");
    document.body.appendChild(rewardsHost);
    const rewardsRoot = createRoot(rewardsHost);
    act(() => {
      rewardsRoot.render(createElement(RewardsClient));
    });
    const emailInput = rewardsHost.querySelector(
      'input[aria-label="Your email for referral code"]',
    ) as HTMLInputElement | null;
    const registerForm = emailInput?.closest("form") as HTMLFormElement | null;
    expect(emailInput && registerForm).toBeTruthy();

    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
      setter?.call(emailInput!, "member@example.com");
      emailInput!.dispatchEvent(new Event("input", { bubbles: true }));
      registerForm!.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });
    expect(captureSpy).toHaveBeenCalledWith(
      "referral_reward_shared",
      expect.objectContaining({
        action: "register_link_ready",
        has_code: true,
      }),
    );

    // Confirm all 9 canonical funnel events fired through posthog.capture during this end-to-end test!
    // Re-collect across all captureSpy calls (note we cleared once before PromoEv, so check union):
    const postClearEvents = new Set(captureSpy.mock.calls.map((c) => String(c[0])));
    expect(postClearEvents.has("promo_ev_calculated")).toBe(true);
    expect(postClearEvents.has("package_selected")).toBe(true);
    expect(postClearEvents.has("checkout_initiated")).toBe(true);
    expect(postClearEvents.has("referral_reward_shared")).toBe(true);

    // Verify zero email PII leaked into any capture payload
    expect(JSON.stringify(captureSpy.mock.calls)).not.toContain("member@example.com");

    const cleaned = sanitizePostHogFunnelProps({
      package_slug: "sunday-full-slate-pack",
      email: "leak@example.com",
      ip_address: "203.0.113.5",
      ev_per_100: 650,
    });
    expect(cleaned).toEqual({
      package_slug: "sunday-full-slate-pack",
      ev_per_100: 650,
    });
    expect(isAutomatedCrawlerOrHeadlessClient("Mozilla/5.0 (compatible; Googlebot/2.1)")).toBe(
      true,
    );

    act(() => {
      root.unmount();
      promoRoot.unmount();
      checkoutRoot.unmount();
      rewardsRoot.unmount();
    });
    host.remove();
    promoHost.remove();
    checkoutHost.remove();
    rewardsHost.remove();
  });
});
