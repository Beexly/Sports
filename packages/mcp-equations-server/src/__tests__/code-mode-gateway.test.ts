import { describe, expect, it } from "vitest";
import {
  codeModeExecuteBatch,
  codeModeSearchTools,
  computeToolSchemaPin,
  providerToolId,
  TS_MCP_PROVIDER_ID,
} from "../code-mode-gateway.js";
import { tools } from "../index.js";

describe("MCP-V70 TypeScript Code Mode Gateway", () => {
  it("computes deterministic provider IDs, schema pins, and cuts catalog tokens with return-shape stubs", () => {
    const res = codeModeSearchTools(tools, "equation crosswalk domain", {
      role: "research_readonly",
      topK: 2,
    });
    expect(res.ok).toBe(true);
    expect(res.selected_tools.length).toBe(2);
    expect(res.token_reduction_pct).toBeGreaterThan(50);
    expect(res.selected_tools[0].provider_tool_id.endsWith(`::${res.selected_tools[0].tool_name}`)).toBe(true);
    expect(res.selected_tools[0].stub).toContain("Promise<");
    expect(providerToolId("query_quad_engine_crosswalk", TS_MCP_PROVIDER_ID)).toMatch(/^[0-9a-f]{12}::query_quad_engine_crosswalk$/);
  });

  it("enforces PRISM role denial and rug-pull schema pins before execution, and issues receipts on success", async () => {
    const pinned: Record<string, string> = {};
    for (const t of tools) {
      pinned[t.name] = computeToolSchemaPin(t);
    }

    // 1. Read-only role allows inspect_equation_session & query_quad_engine_crosswalk, denies record_unknown
    const batch = await codeModeExecuteBatch(
      tools,
      [
        { tool: "inspect_equation_session", arguments: {} },
        { tool: "query_quad_engine_crosswalk", arguments: { limit: 2 } },
        { tool: "record_unknown", arguments: { question: "blocked", required_authority_or_environment: "none" } },
      ],
      { role: "research_readonly", pinnedHashes: pinned }
    );
    expect(batch.ok).toBe(false);
    expect(batch.results[0].executed).toBe(true);
    expect(batch.results[0].ok).toBe(true);
    expect(batch.results[1].executed).toBe(true);
    expect(batch.results[1].ok).toBe(true);
    expect(batch.results[2].executed).toBe(false);
    expect(batch.results[2].ok).toBe(false);
    expect(batch.results[2].error).toContain("denied_by_prism_role:research_readonly");
    expect(batch.receipts.length).toBe(3);

    // 2. Rug-pull pin mismatch blocks execution fail-closed
    const tamperedBatch = await codeModeExecuteBatch(
      tools,
      [{ tool: "inspect_equation_session", arguments: {} }],
      { role: "research_readonly", pinnedHashes: { inspect_equation_session: "0".repeat(64) } }
    );
    expect(tamperedBatch.ok).toBe(false);
    expect(tamperedBatch.results[0].executed).toBe(false);
    expect(tamperedBatch.results[0].error).toContain("schema_pin_mismatch");
  });
});
