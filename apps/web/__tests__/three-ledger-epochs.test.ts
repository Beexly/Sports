import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { renderToStaticMarkup } from "react-dom/server";
import {
  OTS_HEADER_MAGIC_HEX,
  computeDeterministicMerkleRoot,
  loadThreeLedgerEpochs,
} from "@/lib/proof/three-ledger-epochs";
import { ThreeLedgerEpochPanel } from "@/components/proof/three-ledger-epoch-panel";
import RecordPage from "@/app/record/page";
import { GET } from "@/app/api/proof/epochs/route";
import { verifyApiKey } from "@/lib/proof/epochs-auth";
import { resetRateLimits } from "@/lib/api/rate-limit";

describe("Three-Ledger Versioned Epoch Architecture & OpenTimestamps Proof", () => {
  beforeEach(() => {
    resetRateLimits();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("separates Ledger 1 archive, Ledger 2 non-live walk-forward audit, and Ledger 3 Merkle + .ots commitment with serverless fallback parity", () => {
    const epochs = loadThreeLedgerEpochs();
    expect(epochs.schema).toBe("gse.three_ledger_epochs.v1");
    expect(epochs.epochCutDate).toBe("2026-11-28");

    // Verify serverless-safe bundled JSON parity + next.config.mjs outputFileTracingIncludes
    const webRoot = resolve(__dirname, "..");
    const repoAuditBytes = readFileSync(
      resolve(webRoot, "../../data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"),
    );
    const bundledAuditBytes = readFileSync(
      resolve(webRoot, "lib/proof/epoch1-counterfactual-vs-v6-audit.json"),
    );
    expect(createHash("sha256").update(bundledAuditBytes).digest("hex")).toBe(
      createHash("sha256").update(repoAuditBytes).digest("hex"),
    );

    const nextCfg = readFileSync(resolve(webRoot, "next.config.mjs"), "utf8");
    expect(nextCfg).toContain('"/record": ["../../data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"]');
    expect(nextCfg).toContain(
      '"/api/proof/epochs": ["../../data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"]',
    );

    // Also verify serverless fallback when cwd has no data/audits directory
    const fallbackEpochs = loadThreeLedgerEpochs("/nonexistent-serverless-var-task");
    expect(fallbackEpochs.ledger1PreTurnaroundArchive.settledCount).toBe(1255);
    expect(fallbackEpochs.ledger3Sniper5Epoch2Active.merkleRootSha256).toBe(
      epochs.ledger3Sniper5Epoch2Active.merkleRootSha256,
    );

    // Ledger 1: frozen pre-turnaround paired holdout archive
    expect(epochs.ledger1PreTurnaroundArchive.settledCount).toBe(1255);
    expect(epochs.ledger1PreTurnaroundArchive.wlpDisplay).toBe("557-698-0");
    expect(epochs.ledger1PreTurnaroundArchive.countsTowardActiveRelease).toBe(false);
    expect(epochs.ledger1PreTurnaroundArchive.voidedBatchExcluded).toBe(true);
    expect(JSON.stringify(epochs)).not.toContain("62-23-1");

    // Ledger 2: strictly labeled non-live walk-forward counterfactual
    expect(epochs.ledger2WalkForwardCounterfactual.disclosureLabel).toBe(
      "HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE",
    );
    expect(epochs.ledger2WalkForwardCounterfactual.mergedIntoLiveRecord).toBe(false);
    expect(epochs.ledger2WalkForwardCounterfactual.evaluatedCandidates).toBe(1255);
    expect(epochs.ledger2WalkForwardCounterfactual.approvedCandidates).toBe(67);
    expect(epochs.ledger2WalkForwardCounterfactual.filteredOutTotal).toBe(1188);
    expect(epochs.ledger2WalkForwardCounterfactual.filteredOutLosses).toBe(664);

    // Ledger 3: deterministic Merkle root + binary OpenTimestamps header
    const l3 = epochs.ledger3Sniper5Epoch2Active;
    expect(l3.merkleLeafCount).toBeGreaterThanOrEqual(2);
    expect(l3.merkleRootSha256).toMatch(/^[0-9a-f]{64}$/);
    expect(computeDeterministicMerkleRoot(l3.merkleLeafHashesHex)).toBe(l3.merkleRootSha256);
    expect(l3.openTimestamps.otsHeaderMagicHex).toBe(OTS_HEADER_MAGIC_HEX);
    expect(l3.openTimestamps.otsHex.startsWith(OTS_HEADER_MAGIC_HEX)).toBe(true);
    expect(Buffer.from(l3.openTimestamps.otsBase64, "base64").toString("hex")).toBe(
      l3.openTimestamps.otsHex,
    );
  });

  it("enforces verifyApiKey, cache-poisoning isolation (private no-store vs public + Vary), and per-IP rate limiting on GET /api/proof/epochs", async () => {
    vi.stubEnv("GSE_B2B_API_KEYS", "partner-secret-token");

    const anonReq = new NextRequest("https://www.galaxysportsedge.com/api/proof/epochs", {
      headers: { "x-real-ip": "198.51.100.24" },
    });
    const anonRes = await GET(anonReq);
    expect(anonRes.status).toBe(200);
    expect(anonRes.headers.get("cache-control")).toContain("public");
    expect(anonRes.headers.get("vary")).toBe("Authorization, x-api-key");
    const body = await anonRes.json();
    expect(body.authenticatedPartner).toBe(false);
    expect(body.ledger3Sniper5Epoch2Active.openTimestamps.otsHeaderMagicHex).toBe(
      OTS_HEADER_MAGIC_HEX,
    );

    const authReq = new NextRequest("https://www.galaxysportsedge.com/api/proof/epochs", {
      headers: { "x-api-key": "partner-secret-token" },
    });
    const authRes = await GET(authReq);
    expect(authRes.status).toBe(200);
    expect(authRes.headers.get("cache-control")).toBe("private, no-store");
    expect(authRes.headers.get("vary")).toBe("Authorization, x-api-key");
    const authBody = await authRes.json();
    expect(authBody.authenticatedPartner).toBe(true);

    const badKeyReq = new NextRequest("https://www.galaxysportsedge.com/api/proof/epochs", {
      headers: { "x-api-key": "forged-invalid-key" },
    });
    const badRes = await GET(badKeyReq);
    expect(badRes.status).toBe(401);

    const requiredMissing = verifyApiKey(
      new Request("https://www.galaxysportsedge.com/api/proof/epochs"),
      { GSE_PROOF_EPOCHS_REQUIRE_API_KEY: "true" },
    );
    expect(requiredMissing.authorized).toBe(false);

    // Exhaust 30/min anonymous per-IP rate limit (1 already consumed above)
    for (let i = 0; i < 29; i += 1) {
      const okRes = await GET(
        new NextRequest("https://www.galaxysportsedge.com/api/proof/epochs", {
          headers: { "x-real-ip": "198.51.100.24" },
        }),
      );
      expect(okRes.status).toBe(200);
    }
    const throttledRes = await GET(
      new NextRequest("https://www.galaxysportsedge.com/api/proof/epochs", {
        headers: { "x-real-ip": "198.51.100.24" },
      }),
    );
    expect(throttledRes.status).toBe(429);
  });

  it("renders ThreeLedgerEpochPanel AND the full /record RecordPage with plain-English cards, collapsed technical proof, and zero percentage signs in the epoch panel", () => {
    const epochs = loadThreeLedgerEpochs();
    const panelHtml = renderToStaticMarkup(createElement(ThreeLedgerEpochPanel, { epochs }));
    expect(panelHtml).toContain("Three Separate Ledgers: Live Picks Never Mix With Research");
    expect(panelHtml).toContain("557-698-0");
    expect(panelHtml).toContain(
      "Every official pick is digitally time-stamped and locked before kickoff - so nothing can ever be edited, deleted, or faked after a game starts.",
    );
    expect(panelHtml).not.toContain("%");

    // Technical labels live strictly inside the collapsed <details> container
    const detailsStart = panelHtml.indexOf('<details');
    expect(detailsStart).toBeGreaterThan(-1);
    const visibleMainCards = panelHtml.slice(0, detailsStart);
    const collapsedTechnical = panelHtml.slice(detailsStart);
    expect(collapsedTechnical).not.toContain("<details open");
    expect(collapsedTechnical).toContain("HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE");
    expect(collapsedTechnical).toContain(
      epochs.ledger3Sniper5Epoch2Active.merkleRootSha256.slice(0, 20),
    );
    for (const technicalTerm of [
      "HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE",
      "OpenTimestamps",
      "Brier",
      "ECE",
      "Sniper 5",
    ]) {
      expect(visibleMainCards).not.toContain(technicalTerm);
    }

    const recordPageHtml = renderToStaticMarkup(createElement(RecordPage));
    expect(recordPageHtml).toContain('data-testid="three-ledger-epoch-architecture"');
    expect(recordPageHtml).toContain("HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE");
    expect(recordPageHtml).toContain(epochs.ledger3Sniper5Epoch2Active.merkleRootSha256.slice(0, 20));

    for (const banned of [
      "Sinkhorn",
      "Cholesky",
      "HMNN",
      "DropConnect",
      "Romano CQR",
      "10,000 worlds",
      "JEV",
    ]) {
      expect(panelHtml).not.toContain(banned);
      expect(recordPageHtml).not.toContain(banned);
    }
  });
});
