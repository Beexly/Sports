import React from "react";
import { describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import propsSnapshot from "@/lib/nfl-analytics/props-hit-rates-snapshot.json";
import tdSnapshot from "@/lib/nfl-analytics/td-report-snapshot.json";
import { isUpcomingNflMatchup } from "@/lib/nfl-analytics/live-game-filter";
import { PropsHitRateBoard } from "@/components/ev/props-hit-rate-board";
import { TdBoard } from "@/components/fantasy/td-board";
import { DfsPoolGrid, type DfsCommandPlayer } from "@/components/fantasy/dfs-pool-grid";
import type { PropsHitRatesSnapshot, TdReportSnapshot } from "@/lib/nfl-analytics/types";

describe("Finished games (TNF KC @ LAR / Matthew Stafford) are permanently excluded from prop & TD boards", () => {
  it("strips all KC @ LAR / Stafford rows from props and TD snapshots on disk", () => {
    const propsJson = propsSnapshot as PropsHitRatesSnapshot;
    const tdJson = tdSnapshot as TdReportSnapshot;

    expect(
      propsJson.rows.some(
        (r) =>
          r.matchup === "KC @ LAR" ||
          r.team === "KC" ||
          r.team === "LAR" ||
          r.name.toLowerCase().includes("stafford"),
      ),
    ).toBe(false);

    expect(
      tdJson.rows.some(
        (r) =>
          r.matchup === "KC @ LAR" ||
          r.team === "KC" ||
          r.team === "LAR" ||
          r.name.toLowerCase().includes("stafford"),
      ),
    ).toBe(false);
  });

  it("blocks STATUS_FINAL and already-kicked-off matchups at runtime while preserving upcoming games", () => {
    // Friday before Sunday Week 13 kickoffs: KC @ LAR is STATUS_FINAL, DAL @ SEA is scheduled Mon night
    const preSundayMs = Date.parse("2026-12-05T12:00:00Z");
    expect(isUpcomingNflMatchup("KC @ LAR", "LAR", preSundayMs)).toBe(false);
    expect(isUpcomingNflMatchup("DAL @ SEA", "DAL", preSundayMs)).toBe(true);

    // Sunday 19:00Z: SF @ NYG kicked off at 18:00Z while DAL @ SEA is still future -> SF @ NYG is hidden
    const duringEarlyWindowMs = Date.parse("2026-12-06T19:00:00Z");
    expect(isUpcomingNflMatchup("SF @ NYG", "SF", duringEarlyWindowMs)).toBe(false);
    expect(isUpcomingNflMatchup("DAL @ SEA", "DAL", duringEarlyWindowMs)).toBe(true);
  });

  it("filters out synthetic finished KC @ LAR Matthew Stafford rows if injected into PropsHitRateBoard or TdBoard", () => {
    const baseProps = propsSnapshot as PropsHitRatesSnapshot;
    const injectedProps: PropsHitRatesSnapshot = {
      ...baseProps,
      rows: [
        {
          ...baseProps.rows[0]!,
          id: "00-0026498-rush-yds-synthetic",
          name: "Matthew Stafford",
          team: "LAR",
          opp: "KC",
          matchup: "KC @ LAR",
          pos: "QB",
          propType: "Rush Yds",
          line: 0.5,
          recommendedSide: "UNDER",
          evPct: 99.9,
        },
        baseProps.rows[0]!,
      ],
    };

    const propsDom = render(<PropsHitRateBoard snapshot={injectedProps} isPaidMember />);
    const propsText = propsDom.container.textContent ?? "";
    expect(propsText).not.toContain("Matthew Stafford");
    expect(propsText).not.toContain("KC @ LAR");

    const baseTd = tdSnapshot as TdReportSnapshot;
    const injectedTd: TdReportSnapshot = {
      ...baseTd,
      rows: [
        {
          ...baseTd.rows[0]!,
          playerId: "00-0026498-td-synthetic",
          name: "Matthew Stafford",
          team: "LAR",
          opp: "KC",
          matchup: "KC @ LAR",
          pos: "QB",
          anytimeTdProb: 0.99,
        },
        baseTd.rows[0]!,
      ],
    };

    const tdDom = render(<TdBoard snapshot={injectedTd} />);
    const tdText = tdDom.container.textContent ?? "";
    expect(tdText).not.toContain("Matthew Stafford");
    expect(tdText).not.toContain("KC @ LAR");
  });

  it("renders DfsPoolGrid in Simple (compact) view by default and provides plain-English hover tooltips on all 15 headers", () => {
    const samplePlayer: DfsCommandPlayer = {
      id: "test-rb-1",
      playerId: 1001,
      playerDkId: 1001,
      draftableId: 2001,
      draftableByDg: { "157298": { draftableId: 2001, salary: 7200 } },
      name: "Jahmyr Gibbs",
      pos: "RB",
      team: "DET",
      opp: "@ATL",
      salary: 7200,
      showdownSalary: 10800,
      cptSalary: 16200,
      slateIds: [157298],
      status: "S",
      isStarter: true,
      depthRole: "RB1",
      kickoffUtc: "2026-12-06T18:00:00Z",
      impliedPts: 27.5,
      oppImpliedPts: 21.5,
      gameTotal: 49.0,
      vsPosRank: 26,
      matchupTags: ["High Total"],
      fppg: 19.4,
      formL4: 20.1,
      formSzn: 19.4,
      snapPct: 72,
      proj: 20.5,
      floor: 11.2,
      median: 19.8,
      p85: 27.4,
      p95: 33.1,
      ceiling: 34.0,
      projOwn: 0.18,
      leverage: 0.05,
    };

    const { container } = render(
      <DfsPoolGrid
        players={[samplePlayer]}
        activeDgId={157298}
        mode="classic"
        activeSlotFilter={null}
        onClearSlotFilter={() => {}}
        selectedGameTeam={null}
        selectedIds={new Set()}
        pinnedIds={new Set()}
        excludedIds={new Set()}
        likedIds={new Set()}
        adjustments={{}}
        onToggleLineupPlayer={() => {}}
        onTogglePin={() => {}}
        onToggleExclude={() => {}}
        onToggleLike={() => {}}
        onUpdateAdjustment={() => {}}
      />,
    );

    const viewSelect = screen.getByLabelText("Columns preset") as HTMLSelectElement;
    expect(viewSelect.value).toBe("compact");
    expect(container.querySelectorAll("thead th")).toHaveLength(9);
    expect(container.textContent).not.toContain("Min%");

    fireEvent.change(viewSelect, { target: { value: "full" } });

    const allHeaders = Array.from(container.querySelectorAll("thead th"));
    expect(allHeaders).toHaveLength(15);
    for (const th of allHeaders) {
      expect(th.getAttribute("title")?.trim().length).toBeGreaterThan(15);
      expect(th.querySelector('[role="tooltip"]')?.textContent?.trim().length).toBeGreaterThan(15);
    }
    expect(container.textContent).not.toContain("QRE band calibration");
    expect(container.innerHTML).not.toContain("QRE band calibration");
  });
});
