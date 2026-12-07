/**
 * @vitest-environment jsdom
 */
import { afterEach, beforeEach, describe, it, expect, vi } from "vitest";
import React from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

vi.mock("next/navigation", () => ({
  usePathname: () => "/fantasy/touchdowns",
}));

import { NflAnalyticsTabs, NFL_ANALYTICS_TABS } from "@/components/nfl/nfl-analytics-tabs";
import { TdBoard } from "@/components/fantasy/td-board";
import { PropsHitRateBoard } from "@/components/ev/props-hit-rate-board";
import rawPropsSnapshot from "@/lib/nfl-analytics/props-hit-rates-snapshot.json";
import type { PropsHitRatesSnapshot } from "@/lib/nfl-analytics/types";
import { OwnershipBoard } from "@/components/nfl/ownership-board";
import { NetDvpBoard } from "@/components/nfl/net-dvp-board";
import { SnapCountsBoard } from "@/components/nfl/snap-counts-board";
import { StartingLineupsBoard } from "@/components/nfl/starting-lineups-board";

describe("Wave 3 NFL Analytics 6-Tab Ecosystem", () => {
  beforeEach(() => {
    vi.useFakeTimers({ now: new Date("2026-12-06T15:00:00Z"), toFake: ["Date"] });
    cleanup();
  });

  afterEach(() => {
    vi.useRealTimers();
    cleanup();
  });
  it("renders all 7 horizontal hub tabs and marks the active route", () => {
    render(<NflAnalyticsTabs activeHref="/fantasy/dvp" />);
    const nav = screen.getByTestId("nfl-analytics-tabs");
    const links = Array.from(nav.querySelectorAll("a"));
    expect(links.length).toBe(NFL_ANALYTICS_TABS.length);
    expect(links.map((l) => l.getAttribute("href"))).toEqual([
      "/fantasy/touchdowns",
      "/ev",
      "/fantasy/ownership",
      "/fantasy/dvp",
      "/fantasy/snaps",
      "/fantasy/lineups",
      "/fantasy/dfs",
    ]);
    const active = links.find((l) => l.getAttribute("href") === "/fantasy/dvp");
    expect(active?.getAttribute("aria-current")).toBe("page");
    expect(active?.className).toContain("bg-signal");
  });

  it("renders real TD Report with dual SVG donuts, filters, and zero fictional sample", () => {
    render(<TdBoard />);
    expect(screen.getByTestId("td-board")).toBeTruthy();
    expect(screen.getByTestId("td-board-source").textContent).toContain("2026 W1-W13 Live Feed");
    expect(screen.getByTestId("td-board-source").textContent).not.toContain("fictional");
    expect(screen.getByTestId("td-vegas-donut").querySelector("svg")).not.toBeNull();
    expect(screen.getByTestId("td-model-donut").querySelector("svg")).not.toBeNull();

    const initialRows = screen.getAllByTestId("td-board-row").length;
    expect(initialRows).toBeGreaterThan(20);

    fireEvent.click(screen.getByRole("button", { name: "TE" }));
    const teRows = screen.getAllByTestId("td-board-row").length;
    expect(teRows).toBeLessThan(initialRows);
    expect(teRows).toBeGreaterThan(0);
  });

  it("renders Props +EV hit-rate analyzer with SVG ring, L5/L10 bars, and side filter", () => {
    render(<PropsHitRateBoard snapshot={rawPropsSnapshot as PropsHitRatesSnapshot} isPaidMember />);
    const board = screen.getByTestId("props-hit-rate-board");
    expect(board).toBeTruthy();
    expect(board.querySelectorAll("svg").length).toBeGreaterThan(0);
    const propSlots = board.querySelectorAll('[data-affiliate-slot="prop-odds-pill"]');
    expect(propSlots.length).toBeGreaterThan(10);
    expect(board.querySelectorAll('a[href^="/go/"]').length).toBe(0);
    expect(board.querySelectorAll('[data-testid="props-situational-badge"]').length).toBeGreaterThan(0);
    const rows = screen.getAllByTestId("props-hit-rate-row");
    expect(rows.length).toBeGreaterThan(10);

    fireEvent.change(screen.getByLabelText("Side filter"), { target: { value: "UNDER" } });
    const underRows = screen.getAllByTestId("props-hit-rate-row");
    expect(underRows.length).toBeGreaterThan(0);
    for (const r of underRows.slice(0, 5)) {
      expect(r.textContent).toContain("UNDER");
    }
  });

  it("renders Projected Ownership with chalk SVG chart and Before kickoff seam", () => {
    render(<OwnershipBoard />);
    expect(screen.getByTestId("ownership-board")).toBeTruthy();
    expect(screen.getByTestId("ownership-chalk-chart").querySelector("svg")).not.toBeNull();
    expect(screen.getByTestId("ownership-board").textContent).toContain("Before kickoff");
  });

  it("renders Net DvP with Net/Raw toggle, depth role tabs, and 32-team SVG chart", () => {
    render(<NetDvpBoard />);
    const board = screen.getByTestId("net-dvp-board");
    expect(board).toBeTruthy();
    expect(screen.getByTestId("net-dvp-chart").querySelector("svg")).not.toBeNull();
    expect(board.querySelectorAll("tbody tr").length).toBe(32);

    fireEvent.click(screen.getByRole("tab", { name: "RB2" }));
    expect(board.textContent).toContain("RB2");
    fireEvent.click(screen.getByRole("button", { name: "Raw DvP" }));
    expect(board.textContent).toContain("Raw DvP (FP/G Allowed)");
  });

  it("renders Snap Counts with Season/L4/Last Week switcher and depth filter", () => {
    render(<SnapCountsBoard />);
    const board = screen.getByTestId("snap-counts-board");
    expect(board).toBeTruthy();
    const initialCount = Number.parseInt(
      screen.getByTestId("snap-counts-total").textContent ?? "0",
      10,
    );
    expect(initialCount).toBeGreaterThan(100);

    fireEvent.change(screen.getByLabelText("Minimum depth rank"), { target: { value: "1" } });
    const depth1Count = Number.parseInt(
      screen.getByTestId("snap-counts-total").textContent ?? "0",
      10,
    );
    expect(depth1Count).toBeLessThan(initialCount);
    expect(depth1Count).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: "Last Week" }));
    expect(board.textContent).toContain("Offensive Snap Counts (Last Week)");
  });

  it("renders Starting Lineups for all 14 Week 13 matchups with Spread and Moneyline", () => {
    render(<StartingLineupsBoard />);
    const cards = screen.getAllByTestId("starting-lineup-card");
    expect(cards.length).toBe(14);
    expect(cards[0]?.textContent).toContain("Spread:");
    expect(cards[0]?.textContent).toContain("Moneyline");
    expect(cards[0]?.textContent).toContain("CONFIRMED");
    const jaxOut = screen.getByTestId("out-players-JAX");
    expect(jaxOut.textContent).toContain("Parker Washington");
    expect(jaxOut.textContent).toContain("Brenton Strange");
    expect(jaxOut.textContent).toContain("Bhayshul Tuten");
    expect(screen.getByTestId("x-intel-notes-JAX").textContent).toContain("Chicago");
    expect(screen.getByTestId("x-intel-notes-SF").textContent).toContain("Purdy");
  });
});
