/**
 * @vitest-environment jsdom
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("@/components/ui/nav", () => ({
  Nav: () => <nav data-testid="mock-nav" />,
}));

vi.mock("@/components/ui/footer", () => ({
  Footer: () => <footer data-testid="mock-footer" />,
}));

import CalibrationPage from "@/app/calibration/page";
import { formatUnits, formatWlp, verifiedLedger } from "@/lib/ledger/verified-ledger-view";

const WEB_ROOT = resolve(__dirname, "..");

const FORBIDDEN_LEGACY_CALIBRATION_JARGON = [
  "Calibration progress",
  "CALIBRATION PROGRESS",
  "Calibration Proof Room",
  "Status: LOCKED",
  "recomputed from the database",
  "recomputed from the settlement database",
  "commitment hashes",
  "verification script",
  "50-59 filler bucket",
  "reliability curve",
  "Brier score benchmark",
  "Brier Bluff Tax Lab",
] as const;

describe("Simplified plain-English copy on /picks, /calibration, /record, and /props", () => {
  it("renders /calibration with plain-English Confidence & Grading copy and official record", () => {
    const { container } = render(<CalibrationPage />);
    const text = container.textContent ?? "";

    expect(text).toContain("Confidence & Grading");
    expect(text).toContain("Our 3 Grading Rules");
    expect(text).toContain(formatWlp(verifiedLedger.official.wlp));
    expect(text).toContain(formatUnits(verifiedLedger.official.units.total));

    for (const phrase of FORBIDDEN_LEGACY_CALIBRATION_JARGON) {
      expect(text, `/calibration must not contain "${phrase}"`).not.toContain(phrase);
    }
  });

  it("removes legacy calibration/database jargon from /picks, /record, and /props sources", () => {
    const files = [
      "app/picks/page.tsx",
      "app/calibration/page.tsx",
      "app/record/page.tsx",
      "app/props/page.tsx",
    ];
    for (const rel of files) {
      const src = readFileSync(resolve(WEB_ROOT, rel), "utf8");
      for (const phrase of FORBIDDEN_LEGACY_CALIBRATION_JARGON) {
        expect(src, `${rel} must not contain "${phrase}"`).not.toContain(phrase);
      }
    }
  });
});
