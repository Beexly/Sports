import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

/**
 * Public gate-copy provenance contract.
 *
 * The Stage-5 gate counts plays that cleared the check. On 2026-11-25 the live
 * database held ZERO such rows and the count came from the sealed member card
 * on disk, yet /picks said "Live database Stage-5 gate reports 3 pending
 * published play(s)" and /packages said "3 official plays published". Both read
 * as a publication claim the site cannot support: zero rows were published.
 *
 * This file pins the successor contract:
 *   - no surface attributes the whole count to the live database;
 *   - the count is described as cleared/pending, never as published;
 *   - /picks renders the database vs sealed-card breakdown.
 */

const repoRoot = resolve(__dirname, "..");
const picksSrc = readFileSync(resolve(repoRoot, "app/picks/page.tsx"), "utf8");
const packagesSrc = readFileSync(resolve(repoRoot, "app/packages/page.tsx"), "utf8");

describe("/picks - Stage-5 gate provenance copy", () => {
  it("never claims the live database alone reports the gate count", () => {
    expect(picksSrc).not.toMatch(/Live database Stage-5 gate/);
  });

  it("never calls pending gate plays published", () => {
    expect(picksSrc).not.toMatch(/pending published/);
  });

  it("renders the live-database vs sealed-card breakdown from the gate status", () => {
    expect(picksSrc).toContain("databaseOfficialPlayCount");
    expect(picksSrc).toContain("sealedMemberCardOfficialPlayCount");
    expect(picksSrc).toMatch(/cleared for the member slate/);
  });
});

describe("/packages - Stage-5 gate provenance copy", () => {
  it("describes gate plays as cleared, never as published", () => {
    expect(packagesSrc).not.toMatch(/official .*plays? published/);
    expect(packagesSrc).toContain('"plays"} cleared');
  });

  it("keeps the accessible status label aligned with the visible badge", () => {
    expect(packagesSrc).toMatch(/cleared the five-stage check/);
  });
});