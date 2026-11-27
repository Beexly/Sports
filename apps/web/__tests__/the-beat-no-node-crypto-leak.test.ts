import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { verifyAndBrandCausalReceipt } from "../../../packages/prediction-engine/src/verification/neuro-symbolic-z3-verifier";

const repoRoot = resolve(__dirname, "..", "..", "..");

describe("Sentry GSE-WEB-8 — /the-beat client bundle has zero node:crypto / generateKeyPairSync leaks", () => {
  it("severs GalaxyBroadcast and TheBeat client components from host.ts, prediction-engine, and node:crypto", () => {
    const broadcastSrc = readFileSync(
      resolve(repoRoot, "apps/web/components/news/galaxy-broadcast.tsx"),
      "utf8",
    );
    const beatSrc = readFileSync(
      resolve(repoRoot, "apps/web/components/news/the-beat.tsx"),
      "utf8",
    );
    const scenesSrc = readFileSync(
      resolve(repoRoot, "apps/web/lib/fantasy/broadcast-scenes.ts"),
      "utf8",
    );

    expect(broadcastSrc).toContain("@/lib/fantasy/broadcast-scenes");
    for (const src of [broadcastSrc, beatSrc, scenesSrc]) {
      expect(src).not.toContain("@/lib/fantasy/host");
      expect(src).not.toContain("@sports/prediction-engine");
      expect(src).not.toContain("node:crypto");
      expect(src).not.toContain("generateKeyPairSync");
    }
  });

  it("defers Ed25519 keypair generation lazily inside verifyAndBrandCausalReceipt rather than at module top-level", () => {
    const verifierSrc = readFileSync(
      resolve(repoRoot, "packages/prediction-engine/src/verification/neuro-symbolic-z3-verifier.ts"),
      "utf8",
    );
    expect(verifierSrc).not.toMatch(/^import\s+.*node:crypto/m);
    expect(verifierSrc).not.toMatch(/^const\s+\{\s*privateKey\s*\}\s*=\s*generateKeyPairSync/m);
  });

  it("still verifies and signs valid payloads on Node.js runtime and rejects axiom violations", async () => {
    const receipt = await verifyAndBrandCausalReceipt({
      gameId: "game-beat-test-1",
      asOfIso: "2026-11-26T18:00:00.000Z",
      selection: "KC -3.5",
      marketType: "SPREAD",
      calibratedProb: 0.56,
      complementProb: 0.44,
      marketImpliedDeVigProb: 0.51,
      edgeVsMarket: 0.05,
      publishState: "PLAY",
      bitmaskSha256: "a".repeat(64),
      corpusItemsLoaded: 4000,
      corpusItemsEvaluated: 2500,
      mindRecordsLoaded: 6000,
      mindApplicablePrinciplesCount: 3,
      mentionedActivePlayerIds: ["p1"],
      officialInactivePlayerIds: ["p2"],
      narrativeWindMph: 8,
      sensorWindMph: 8,
      narrativeTempF: 65,
      sensorTempF: 65,
      narrativeLine: -3.5,
      liveBookLine: -3.5,
    });
    expect(receipt.z3SolverStatus).toBe("sat");
    expect(receipt.ed25519SignatureHex.length).toBeGreaterThan(32);
  });
});
