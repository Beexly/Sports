import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { DoctrineBoardView } from "@/components/board/doctrine-board";
import type { DoctrineBoard, DoctrinePassRow } from "@/lib/board/staleness-law";

/**
 * C-178: the Zone 2 header prints `board.zone2.length` passes, so the full
 * board must render exactly that many pass rows.
 *
 * Production 2026-11-29T16:44Z: /board and /picks printed "0 plays · 33
 * passes" while the list was hard-capped at 24, so nine reasons (the NFL
 * per-market receipts for NO @ CIN, NYG @ IND, NYJ @ MIA, ATL @ MIN) never
 * reached the page - and the compact homepage teaser's "See all 33 passes"
 * link pointed at that same capped page.
 *
 * The cap was a display artefact, not a data one: /api/board returned 33
 * zone2 rows with 33 unique gameIds.
 */

function passRow(i: number): DoctrinePassRow {
  return {
    gameId: `game-${i}`,
    matchup: `Away ${i} @ Home ${i}`,
    sport: i % 2 === 0 ? "NFL" : "NBA",
    reason: `Reason ${i}`,
  };
}

function boardWith(passes: number): DoctrineBoard {
  return {
    posture: "PASS_ONLY",
    zone1: [],
    zone2: Array.from({ length: passes }, (_, i) => passRow(i)),
    headline: "Pass doctrine holds.",
    subline: "Every game below carries its reason.",
    boardClass: "PASS_DOCTRINE",
    generatedAt: "2026-11-29T16:44:00.000Z",
  };
}

function countPassRows(html: string): number {
  return (html.match(/data-testid="pass-row"/g) ?? []).length;
}

describe("DoctrineBoardView pass-list count parity (C-178)", () => {
  it("renders every pass row the header counts on the full board", () => {
    const html = renderToStaticMarkup(<DoctrineBoardView board={boardWith(33)} />);
    expect(countPassRows(html)).toBe(33);
    expect(html).toContain("33 passes");
  });

  it("renders all rows below the old 24-row cap", () => {
    const html = renderToStaticMarkup(<DoctrineBoardView board={boardWith(25)} />);
    expect(countPassRows(html)).toBe(25);
    expect(html).toContain("Reason 24");
  });

  it("keeps the compact teaser at six rows and links to the full board", () => {
    const html = renderToStaticMarkup(
      <DoctrineBoardView board={boardWith(33)} compact />,
    );
    expect(countPassRows(html)).toBe(6);
    expect(html).toContain("See all 33 passes");
  });

  it("does not change the play row", () => {
    const board = boardWith(2);
    const html = renderToStaticMarkup(
      <DoctrineBoardView
        board={{
          ...board,
          posture: "PLAYS",
          zone1: [
            {
              gameId: "g1",
              matchup: "Kansas City Chiefs @ Buffalo Bills",
              market: "ALL_MARKETS",
              selection: null,
              confidence: 63,
              confidenceLabel: "63/100",
              lane: "PUBLISHED_TODAY",
            },
          ],
        }}
      />,
    );
    expect(html).toContain('data-testid="play-confidence"');
    expect(html).toContain("63/100");
    expect(countPassRows(html)).toBe(2);
  });
});