/**
 * @file code-mode-gateway.ts
 * MCP-V70 Typed Code Mode Gateway & SHA-256 Execution Receipts for packages/mcp-equations-server.
 *
 * Implements:
 * - Provider-bound tool identifiers (`<sha12>::<tool_name>`) preventing multi-server misbinding
 * - Canonical SHA-256 schema pinning catching silent description mutations (rug pulls)
 * - Typed TypeScript return-shape stubs + bounded fallback (`arXiv:2611.19123v1`)
 * - PRISM least-privilege role enforcement (`research_readonly`, `pregame_sim`, `postgame_grader`, `storefront_audit`, `operator_full`)
 * - Bounded batch execution with per-step SHA-256 execution receipts separating pre-exec denial (`executed: false`) from runtime execution
 */

import { createHash } from "node:crypto";

export const TS_MCP_PROVIDER_ID = "gse.mcp.equations.server.v70";
export const TS_MAX_BATCH_STEPS = 10;

export type PrismRole =
  | "research_readonly"
  | "pregame_sim"
  | "postgame_grader"
  | "storefront_audit"
  | "operator_full";

export interface McpToolLike {
  readonly name: string;
  readonly description: string;
  readonly inputSchema: Record<string, unknown>;
  readonly execute?: (args: Record<string, unknown>) => Promise<unknown>;
}

export interface ExecutionReceiptTs {
  readonly receipt_id: string;
  readonly provider_id: string;
  readonly provider_tool_id: string;
  readonly schema_pin_sha256: string;
  readonly role: PrismRole;
  readonly tool_name: string;
  readonly executed: boolean;
  readonly ok: boolean;
  readonly args_sha256: string;
  readonly result_sha256: string;
  readonly error: string | null;
}

const ROLE_ALLOWLIST: Record<PrismRole, ReadonlySet<string> | null> = {
  research_readonly: new Set([
    "inspect_equation_session",
    "query_quad_engine_crosswalk",
    "query_bib35_bibliography",
    "query_bib122_bibliography",
    "inspect_quad_engine_evidence",
    "inspect_analysis_view",
    "code_mode_search_tools",
    "code_mode_execute_batch",
  ]),
  pregame_sim: new Set([
    "inspect_equation_session",
    "query_quad_engine_crosswalk",
    "query_bib35_bibliography",
    "query_bib122_bibliography",
    "inspect_quad_engine_evidence",
    "inspect_cognitive_router_evidence",
    "inspect_analysis_view",
    "code_mode_search_tools",
    "code_mode_execute_batch",
  ]),
  postgame_grader: new Set([
    "inspect_equation_session",
    "inspect_quad_engine_evidence",
    "inspect_analysis_view",
    "record_unknown",
    "update_unknown",
    "code_mode_search_tools",
    "code_mode_execute_batch",
  ]),
  storefront_audit: new Set([
    "inspect_equation_session",
    "code_mode_search_tools",
  ]),
  operator_full: null,
};

function stableJson(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((v) => stableJson(v)).join(",")}]`;
  }
  const rec = value as Record<string, unknown>;
  const keys = Object.keys(rec).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${stableJson(rec[k])}`).join(",")}}`;
}

function sha256Hex(input: string): string {
  return createHash("sha256").update(input, "utf8").digest("hex");
}

export function providerToolId(toolName: string, providerId: string = TS_MCP_PROVIDER_ID): string {
  const prefix = sha256Hex(providerId).slice(0, 12);
  return `${prefix}::${toolName}`;
}

export function inferTsReturnShape(toolName: string): Record<string, string> {
  if (toolName.includes("query")) {
    return { count: "number", nodes: "Array<QuadEngineCrosswalkNode>" };
  }
  if (toolName.includes("session")) {
    return { provider_id: "string", retained_evidence_count: "number", tool_availability: "string[]" };
  }
  if (toolName.includes("evidence")) {
    return { evidence_id: "string", parent_evidence_id: "string|null", source_complete: "boolean", normalized_result: "unknown" };
  }
  if (toolName.includes("unknown")) {
    return { unknown_id: "string", revision: "number", status: "'open'|'partially_answered'|'verified_resolved'" };
  }
  if (toolName.includes("search_tools")) {
    return { ok: "boolean", token_reduction_pct: "number", stubs: "Array<{tool_name:string, stub:string}>" };
  }
  if (toolName.includes("execute_batch")) {
    return { ok: "boolean", results: "Array<{tool:string, executed:boolean, ok:boolean}>", receipts: "ExecutionReceiptTs[]" };
  }
  return { ok: "boolean", result: "unknown" };
}

export function computeToolSchemaPin(tool: McpToolLike): string {
  return sha256Hex(
    stableJson({
      name: tool.name,
      description: tool.description,
      inputSchema: tool.inputSchema,
      returnShape: inferTsReturnShape(tool.name),
    })
  );
}

export function renderTsCodeModeStub(tool: McpToolLike): string {
  const props = ((tool.inputSchema?.properties as Record<string, { type?: string }>) ?? {});
  const required = new Set<string>(Array.isArray(tool.inputSchema?.required) ? (tool.inputSchema.required as string[]) : []);
  const params = Object.entries(props).map(([k, spec]) => {
    const t = spec?.type === "array" ? "unknown[]" : spec?.type ?? "unknown";
    const opt = required.has(k) ? "" : "?";
    return `${k}${opt}: ${t}`;
  });
  const ret = JSON.stringify(inferTsReturnShape(tool.name));
  return `// ${providerToolId(tool.name)} | ${tool.description}\nasync function ${tool.name}(args: {${params.join(", ")}}): Promise<${ret}>;`;
}

export function authorizeTsToolForRole(role: PrismRole, toolName: string): { allowed: boolean; reason: string } {
  const allow = ROLE_ALLOWLIST[role];
  if (allow === undefined) {
    return { allowed: false, reason: `unknown_role:${String(role)}` };
  }
  if (allow === null || allow.has(toolName)) {
    return { allowed: true, reason: "ok" };
  }
  return { allowed: false, reason: `denied_by_prism_role:${role}:${toolName}` };
}

export function codeModeSearchTools(
  registry: readonly McpToolLike[],
  query: string,
  options: { readonly role?: PrismRole; readonly topK?: number } = {}
): {
  readonly ok: boolean;
  readonly role: PrismRole;
  readonly full_catalog_est_tokens: number;
  readonly code_mode_est_tokens: number;
  readonly token_reduction_pct: number;
  readonly selected_tools: ReadonlyArray<{
    readonly tool_name: string;
    readonly provider_tool_id: string;
    readonly schema_pin_sha256: string;
    readonly score: number;
    readonly return_shape: Record<string, string>;
    readonly stub: string;
  }>;
  readonly bounded_fallback: readonly string[];
} {
  const role: PrismRole = options.role ?? "research_readonly";
  const topK = Math.max(1, options.topK ?? 3);
  const qTokens = new Set(query.toLowerCase().split(/[^a-z0-9_]+/).filter(Boolean));
  const fullChars = registry.reduce((acc, t) => acc + JSON.stringify({ name: t.name, description: t.description, inputSchema: t.inputSchema }).length, 0);
  const fullTokens = Math.max(1, Math.floor(fullChars / 4));

  const scored = registry
    .filter((t) => authorizeTsToolForRole(role, t.name).allowed)
    .map((t) => {
      const hay = `${t.name} ${t.description}`.toLowerCase();
      let matches = 0;
      for (const tok of qTokens) {
        if (hay.includes(tok)) matches += 1;
      }
      const score = qTokens.size > 0 ? matches / qTokens.size : 0;
      return {
        tool_name: t.name,
        provider_tool_id: providerToolId(t.name),
        schema_pin_sha256: computeToolSchemaPin(t),
        score: Number(score.toFixed(4)),
        return_shape: inferTsReturnShape(t.name),
        stub: renderTsCodeModeStub(t),
      };
    })
    .sort((a, b) => b.score - a.score || a.tool_name.localeCompare(b.tool_name));

  const selected = scored.slice(0, topK);
  const codeChars = selected.reduce((acc, item) => acc + item.stub.length, 0);
  const codeTokens = Math.max(1, Math.floor(codeChars / 4));
  const reductionPct = Number((100 * (1 - codeTokens / fullTokens)).toFixed(2));
  const fallback = scored.slice(topK, topK + 2).map((s) => s.tool_name);

  return {
    ok: true,
    role,
    full_catalog_est_tokens: fullTokens,
    code_mode_est_tokens: codeTokens,
    token_reduction_pct: reductionPct,
    selected_tools: selected,
    bounded_fallback: fallback,
  };
}

export async function codeModeExecuteBatch(
  registry: readonly McpToolLike[],
  steps: ReadonlyArray<{ readonly tool: string; readonly arguments?: Record<string, unknown> }>,
  options: { readonly role?: PrismRole; readonly pinnedHashes?: Readonly<Record<string, string>> } = {}
): Promise<{
  readonly ok: boolean;
  readonly role: PrismRole;
  readonly results: ReadonlyArray<{ readonly step: number; readonly tool: string; readonly executed: boolean; readonly ok: boolean; readonly output?: unknown; readonly error?: string }>;
  readonly receipts: readonly ExecutionReceiptTs[];
}> {
  const role: PrismRole = options.role ?? "research_readonly";
  if (steps.length > TS_MAX_BATCH_STEPS) {
    return {
      ok: false,
      role,
      results: [{ step: 0, tool: "", executed: false, ok: false, error: `step_budget_exceeded:${steps.length}` }],
      receipts: [],
    };
  }

  const byName = new Map(registry.map((t) => [t.name, t]));
  const results: Array<{ step: number; tool: string; executed: boolean; ok: boolean; output?: unknown; error?: string }> = [];
  const receipts: ExecutionReceiptTs[] = [];

  for (let i = 0; i < steps.length; i += 1) {
    const step = steps[i];
    const tool = byName.get(step.tool);
    const args = step.arguments ?? {};
    const actualPin = tool ? computeToolSchemaPin(tool) : "";
    const auth = authorizeTsToolForRole(role, step.tool);
    const receiptBase = {
      receipt_id: `tsrcpt_${sha256Hex(`${i}:${step.tool}:${stableJson(args)}`).slice(0, 12)}`,
      provider_id: TS_MCP_PROVIDER_ID,
      provider_tool_id: providerToolId(step.tool),
      schema_pin_sha256: actualPin,
      role,
      tool_name: step.tool,
      args_sha256: sha256Hex(stableJson(args)),
    };

    if (!auth.allowed) {
      receipts.push({ ...receiptBase, executed: false, ok: false, result_sha256: sha256Hex("denied"), error: auth.reason });
      results.push({ step: i, tool: step.tool, executed: false, ok: false, error: auth.reason });
      continue;
    }
    if (options.pinnedHashes && options.pinnedHashes[step.tool] && options.pinnedHashes[step.tool] !== actualPin) {
      const err = `schema_pin_mismatch:${step.tool}`;
      receipts.push({ ...receiptBase, executed: false, ok: false, result_sha256: sha256Hex(err), error: err });
      results.push({ step: i, tool: step.tool, executed: false, ok: false, error: err });
      continue;
    }
    if (!tool?.execute) {
      const err = `missing_tool_executor:${step.tool}`;
      receipts.push({ ...receiptBase, executed: false, ok: false, result_sha256: sha256Hex(err), error: err });
      results.push({ step: i, tool: step.tool, executed: false, ok: false, error: err });
      continue;
    }

    try {
      const output = await tool.execute(args);
      receipts.push({ ...receiptBase, executed: true, ok: true, result_sha256: sha256Hex(stableJson(output)), error: null });
      results.push({ step: i, tool: step.tool, executed: true, ok: true, output });
    } catch (exc) {
      const err = exc instanceof Error ? exc.message : String(exc);
      receipts.push({ ...receiptBase, executed: true, ok: false, result_sha256: sha256Hex(err), error: err });
      results.push({ step: i, tool: step.tool, executed: true, ok: false, error: err });
    }
  }

  return {
    ok: results.every((r) => r.ok),
    role,
    results,
    receipts,
  };
}
