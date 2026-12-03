// @vitest-environment jsdom
import fs from "node:fs";
import path from "node:path";
import React from "react";
import { describe, expect, it, vi, afterEach } from "vitest";
import { render, fireEvent, screen } from "@testing-library/react";
import {
  GET,
  buildNbaPropsPayload,
  clampConviction,
  type NbaPropsApiPayload,
} from "@/app/api/props/nba/route";
import {
  NbaPropCheatsheet,
  PropsSportTabs,
} from "@/components/props/NbaPropCheatsheet";

const OWNED_FILES = [
  "app/api/props/nba/route.ts",
  "components/props/NbaPropCheatsheet.tsx",
  "app/props/page.tsx",
  "__tests__/nba-props-cheatsheet.test.ts",
] as const;

const JARGON_PATTERN =
  /\b(JEV|Sinkhorn|Cholesky|HMNN|DropConnect|tau_hat|CRPS|LRAPM|Kalman|Brier|ECE)\b|10,000\s+worlds|Romano\s+CQR|\bL(?:0[1-9]|1[1-9]|2[0-6])\b|\bL10_/i;

const BANNED_HYPE_PATTERN =
  /\b(lock|locked|locks|guaranteed|hammer|smash|free money|easy money|sure thing|sharp money|smart money|can't lose|cant lose)\b/i;

function readOwnedWebFile(relPath: string): string {
  const candidates = [
    path.resolve(process.cwd(), relPath),
    path.resolve(process.cwd(), "apps", "web", relPath),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) {
      return fs.readFileSync(p, "utf-8");
    }
  }
  throw new Error(`Could not locate ${relPath}`);
}

describe("NBA Props Cheatsheet API and UI", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("returns sleep-window-safe NBA prop cheatsheet rows from /api/props/nba", async () => {
    const req = new Request("http://localhost:3000/api/props/nba");
    const res = await GET(req);
    expect(res.status).toBe(200);

    const payload = (await res.json()) as NbaPropsApiPayload;
    expect(payload.ok).toBe(true);
    expect(payload.sport).toBe("NBA");
    expect(payload.tierStatus).toBe("TIER_B");
    expect(payload.readinessTier).toBe("TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING");
    expect(payload.badge).toBe("Shadow Calibration Research");
    expect(payload.convictionCap).toBe(78);
    expect(payload.sleepWindow.neonTouched).toBe(false);
    expect(payload.rows.length).toBeGreaterThan(0);

    for (const row of payload.rows) {
      expect(row.conviction).toBeLessThanOrEqual(78);
      expect(row.conviction).toBeGreaterThanOrEqual(0);
      expect(row.convictionDisplay).toMatch(/^\d{1,2}\/100$/);
      expect(row.badge).toBe("Shadow Calibration Research");
      expect(row.tierStatus).toBe("TIER_B");
      expect(["OVER", "UNDER"]).toContain(row.side);
      expect(typeof row.fairLine).toBe("number");
      expect(typeof row.edgePct).toBe("number");
      expect(row.reason.length).toBeGreaterThan(10);
      expect(row.reason).not.toMatch(JARGON_PATTERN);
      expect(row.reason).not.toMatch(BANNED_HYPE_PATTERN);
    }
  });

  it("caps conviction strictly at <= 78/100", () => {
    expect(clampConviction(99)).toBe(78);
    expect(clampConviction(79)).toBe(78);
    expect(clampConviction(78)).toBe(78);
    expect(clampConviction(64.4)).toBe(64);
    expect(clampConviction(-5)).toBe(0);
  });

  it("respects Neon sleep window (08:30-12:30 UTC) without touching Neon", async () => {
    // 10:00 UTC = 04:00 CT (inside 02:30-06:30 CT sleep window)
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-03T10:00:00Z"));

    const req = new Request("http://localhost:3000/api/props/nba");
    const res = await GET(req);
    expect(res.status).toBe(200);
    const payload = (await res.json()) as NbaPropsApiPayload;

    expect(payload.sleepWindow.active).toBe(true);
    expect(payload.sleepWindow.neonTouched).toBe(false);
    expect(payload.rows.length).toBeGreaterThan(0);

    const routeSrc = readOwnedWebFile("app/api/props/nba/route.ts");
    expect(routeSrc).not.toMatch(/@sports\/db/);
    expect(routeSrc).not.toMatch(/from\s+["']pg["']/);
    expect(routeSrc).not.toMatch(/neondatabase/);
  });

  it("renders NbaPropCheatsheet with Shadow Calibration Research badge, filters, and <= 78/100 conviction", () => {
    const payload = buildNbaPropsPayload();
    render(React.createElement(NbaPropCheatsheet, { initialData: payload }));

    expect(screen.getAllByText("Shadow Calibration Research").length).toBeGreaterThan(0);
    expect(screen.getByText("TIER_B")).toBeTruthy();

    for (const m of ["All", "PTS", "REB", "AST", "3PM", "PRA", "STL", "BLK"]) {
      expect(
        screen.getByRole("button", { name: new RegExp(`^${m}\\b`) }),
      ).toBeTruthy();
    }

    // Filter by PTS
    fireEvent.click(screen.getByRole("button", { name: /^PTS\b/ }));
    const searchInput = screen.getByLabelText("Search NBA player or team");
    fireEvent.change(searchInput, { target: { value: "Herro" } });
    expect(screen.getByText("Tyler Herro")).toBeTruthy();
    expect(screen.getAllByText("78/100").length).toBeGreaterThan(0);
  });

  it("switches cleanly between NFL and NBA tabs while preserving NFL content", () => {
    const payload = buildNbaPropsPayload();
    const nflNode = React.createElement(
      "div",
      null,
      React.createElement("h1", null, "Sealed props"),
      React.createElement("p", null, "360-degree watchlist"),
    );

    render(
      React.createElement(PropsSportTabs, {
        nflContent: nflNode,
        nbaInitialData: payload,
      }),
    );

    expect(screen.getByText("Sealed props")).toBeTruthy();
    expect(screen.getByText("360-degree watchlist")).toBeTruthy();

    fireEvent.click(screen.getByRole("tab", { name: "NBA" }));
    expect(screen.getByLabelText("NBA Player Prop Cheatsheet")).toBeTruthy();
    expect(screen.queryByText("Sealed props")).not.toBeTruthy();

    fireEvent.click(screen.getByRole("tab", { name: "NFL" }));
    expect(screen.getByText("Sealed props")).toBeTruthy();
  });

  it("enforces pure 7-bit ASCII and zero jargon/hype across all owned files", () => {
    for (const relPath of OWNED_FILES) {
      const content = readOwnedWebFile(relPath);
      for (let i = 0; i < content.length; i++) {
        const code = content.charCodeAt(i);
        expect(code, `${relPath} has non-ASCII char at index ${i}`).toBeLessThanOrEqual(127);
      }

      if (!relPath.endsWith(".test.ts")) {
        expect(content, `${relPath} must not contain banned hype`).not.toMatch(
          BANNED_HYPE_PATTERN,
        );
      }
      if (relPath === "components/props/NbaPropCheatsheet.tsx" || relPath === "app/props/page.tsx") {
        expect(content, `${relPath} must not contain internal jargon`).not.toMatch(
          JARGON_PATTERN,
        );
      }
    }
  });
});
