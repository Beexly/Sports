import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { auditFileRules, groupBatches, parseBatchStrategy } from "./hybrid_code_review_gate.mjs";

describe("Hybrid Deterministic Code Review & Modern Web Guidance Gate", () => {
  it("partitions files deterministically by directory and language", () => {
    assert.equal(parseBatchStrategy("BY-LANGUAGE"), "by-language");
    assert.equal(parseBatchStrategy("unknown"), "none");

    const files = ["scripts/b.py", "apps/web/a.ts", "scripts/a.mjs", "README.md"];
    const byDir = groupBatches(files, "by-directory", 2);
    assert.equal(byDir[0].key, "<root>");
    assert.equal(byDir[1].key, "apps");
    assert.equal(byDir[2].key, "scripts");
    assert.deepEqual(byDir[2].items, ["scripts/b.py", "scripts/a.mjs"]);

    const byLang = groupBatches(files, "by-language", 1);
    assert.equal(byLang.length, 4);
  });

  it("flags path-scoped doc, web, mobile, clean-room, and blocked-provider violations", () => {
    const dashHits = auditFileRules("docs/engine/research/2026-12-02/test.md", "Title \u2014 bad");
    assert.equal(dashHits.some((v) => v.rule === "docs-no-unicode-dash"), true);

    const webHits = auditFileRules("apps/web/card.css", ".card { transition: all 200ms ease; }");
    assert.equal(webHits.some((v) => v.rule === "modern-web-no-transition-all"), true);

    const rscHits = auditFileRules("apps/web/components/Bad.tsx", "'use client';\nimport { db } from '@sports/db';\n");
    assert.equal(rscHits.some((v) => v.rule === "rsc-client-secret-boundary"), true);

    const bedrockHits = auditFileRules("packages/prediction-engine/src/x.ts", "import { x } from '@aws-sdk/client-bedrock';");
    assert.equal(bedrockHits.some((v) => v.rule === "zero-blocked-providers"), true);

    const feedHits = auditFileRules("brain/feeds/2026-12-02/feed.jsonl", '{"note":"hospital study"}\n');
    assert.equal(feedHits.some((v) => v.rule === "feed-clean-room"), true);

    const cleanHits = auditFileRules("docs/engine/research/2026-12-02/ok.md", "# Clean Pure ASCII\nAll clear.\n");
    assert.equal(cleanHits.length, 0);
  });
});
