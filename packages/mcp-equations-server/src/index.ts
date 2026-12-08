/**
 * @file index.ts
 * MCP Equations Server: Cognitive Router & Unified Quad-Engine Crosswalk
 */

import {
  buildQuadEngineCrosswalk,
  queryQuadEngineByContext,
  loadLiveQuadEngineCrosswalk,
  QuadEngineCrosswalkNode,
  QuadEngineSource,
} from "./quad-engine-crosswalk.js";

export * from "./mcp-cognitive-router.js";
export * from "./quad-engine-crosswalk.js";
export * from "./foreman-warden-caveman-watcher.js";
export * from "./gse-content-os-engine.js";
export * from "./rea-evidence-investigation-tools.js";
export * from "./foundry-sovereign-corpus-bridge.js";
export * from "./code-mode-gateway.js";
export * from "./bib35-verified-bibliography.js";
export * from "./bib87-corpus-expansion.js";

import {
  queryBib35Bibliography,
  type QueryBib35Input,
} from "./bib35-verified-bibliography.js";
import {
  queryBib122Bibliography,
  type QueryBib87Input,
} from "./bib87-corpus-expansion.js";

import {
  codeModeExecuteBatch,
  codeModeSearchTools,
  type McpToolLike,
  type PrismRole,
} from "./code-mode-gateway.js";

import {
  inspectEquationSession,
  inspectQuadEngineEvidence,
  inspectCognitiveRouterEvidence,
  inspectAnalysisView,
  recordUnknown,
  updateUnknown,
  type InspectQuadEngineEvidenceInput,
  type InspectAnalysisViewInput,
} from "./rea-evidence-investigation-tools.js";
import type { Signal } from "./mcp-cognitive-router.js";

export interface QueryQuadEngineInput {
  domain?: QuadEngineCrosswalkNode["domain"];
  engine?: QuadEngineSource;
  search?: string;
  limit?: number;
}

/**
 * Direct execution hook for querying the Quad-Engine crosswalk.
 */
export function query_quad_engine_crosswalk(
  query: QueryQuadEngineInput = {}
): QuadEngineCrosswalkNode[] {
  const crosswalk = loadLiveQuadEngineCrosswalk();
  return queryQuadEngineByContext(crosswalk, query);
}

/**
 * Standard MCP Tool definition for query_quad_engine_crosswalk.
 */
export const queryQuadEngineCrosswalkTool = {
  name: "query_quad_engine_crosswalk",
  description:
    "Query the unified Quad-Engine (arXiv, OpenAlex, Kaggle, HuggingFace, DOCX_OMML) crosswalk by context domain, source engine, or text search.",
  inputSchema: {
    type: "object",
    properties: {
      domain: {
        type: "string",
        enum: [
          "COACH_SCHEME",
          "CAUSAL_FCI",
          "MARKET_MICROSTRUCTURE",
          "BIOMECHANICS_NGS",
          "BAYESIAN_SHRINKAGE",
          "OPTIMAL_TRANSPORT",
          "DEEP_RL_MDP",
          "CONFORMAL_CALIBRATION",
        ],
        description: "Target domain filter",
      },
      engine: {
        type: "string",
        enum: ["ARXIV", "OPENALEX", "KAGGLE", "HUGGINGFACE", "DOCX_OMML"],
        description: "Source engine filter",
      },
      search: {
        type: "string",
        description: "Substring search query in title, canonicalId, or equationLatex",
      },
      limit: {
        type: "number",
        description: "Maximum number of records to return",
      },
    },
  },
  handler: query_quad_engine_crosswalk,
  execute: async (args: QueryQuadEngineInput) => query_quad_engine_crosswalk(args),
};

export const inspectEquationSessionTool = {
  name: "inspect_equation_session",
  description:
    "Inspect the active MCP equation investigation session, provider binding, retained Evidence count, open unknowns, and group-expanded tool_availability.",
  inputSchema: { type: "object", properties: {} },
  handler: inspectEquationSession,
  execute: async () => inspectEquationSession(),
};

export const inspectQuadEngineEvidenceTool = {
  name: "inspect_quad_engine_evidence",
  description:
    "Query the Quad-Engine crosswalk with summary-first REA Evidence semantics (evidence_id, normalized_result, source_complete, page_exhausted, retention: complete-record, and transport resource_constraint recovery).",
  inputSchema: {
    type: "object",
    properties: {
      domain: { type: "string" },
      engine: { type: "string" },
      search: { type: "string" },
      detail: { type: "string", enum: ["summary", "full"] },
      offset: { type: "number" },
      limit: { type: "number" },
      maxTransportBytes: { type: "number" },
    },
  },
  handler: inspectQuadEngineEvidence,
  execute: async (args: InspectQuadEngineEvidenceInput) => inspectQuadEngineEvidence(args),
};

export const inspectAnalysisViewTool = {
  name: "inspect_analysis_view",
  description:
    "Project a summary, inventory occurrence page, or cluster page from a retained parent_evidence_id without repeating the underlying producer.",
  inputSchema: {
    type: "object",
    properties: {
      parent_evidence_id: { type: "string" },
      view: { type: "object" },
    },
    required: ["parent_evidence_id", "view"],
  },
  handler: inspectAnalysisView,
  execute: async (args: InspectAnalysisViewInput) => inspectAnalysisView(args),
};

export const inspectCognitiveRouterEvidenceTool = {
  name: "inspect_cognitive_router_evidence",
  description:
    "Execute the 4-Stage Cognitive Router (288-bit mask -> Spectral Cluster Orthogonalization -> Stage D Jacobian Coupling & James-Stein Shrinkage) and retain a canonical REA Evidence record.",
  inputSchema: {
    type: "object",
    properties: {
      signals: { type: "array" },
      detail: { type: "string", enum: ["summary", "full"] },
      tauHatCoach: { type: "number" },
    },
    required: ["signals"],
  },
  handler: (args: { signals: readonly Signal[]; detail?: "summary" | "full"; tauHatCoach?: number }) =>
    inspectCognitiveRouterEvidence(args.signals, { detail: args.detail, tauHatCoach: args.tauHatCoach }),
  execute: async (args: { signals: readonly Signal[]; detail?: "summary" | "full"; tauHatCoach?: number }) =>
    inspectCognitiveRouterEvidence(args.signals, { detail: args.detail, tauHatCoach: args.tauHatCoach }),
};

export const recordUnknownTool = {
  name: "record_unknown",
  description:
    "Record an unresolved investigation question with its required authority or environment and supporting/contradicting Evidence IDs.",
  inputSchema: {
    type: "object",
    properties: {
      question: { type: "string" },
      required_authority_or_environment: { type: "string" },
      supporting_evidence_ids: { type: "array", items: { type: "string" } },
      contradicting_evidence_ids: { type: "array", items: { type: "string" } },
    },
    required: ["question", "required_authority_or_environment"],
  },
  handler: recordUnknown,
  execute: async (args: Parameters<typeof recordUnknown>[0]) => recordUnknown(args),
};

export const updateUnknownTool = {
  name: "update_unknown",
  description:
    "Update an existing UnknownRecord with optimistic concurrency control (expected_revision) and qualifying observed Evidence verification.",
  inputSchema: {
    type: "object",
    properties: {
      unknown_id: { type: "string" },
      expected_revision: { type: "number" },
      status: { type: "string", enum: ["open", "partially_answered", "verified_resolved"] },
      supporting_evidence_ids: { type: "array", items: { type: "string" } },
      contradicting_evidence_ids: { type: "array", items: { type: "string" } },
      resolution_summary: { type: "string" },
    },
    required: ["unknown_id", "expected_revision", "status"],
  },
  handler: updateUnknown,
  execute: async (args: Parameters<typeof updateUnknown>[0]) => updateUnknown(args),
};

const baseTools: readonly McpToolLike[] = [
  inspectEquationSessionTool,
  queryQuadEngineCrosswalkTool,
  {
    name: "query_bib35_bibliography",
    description:
      "Query the 35-entry verified arXiv + Master Data Compendium catalog by arXiv ID, lane, or keyword.",
    inputSchema: {
      type: "object",
      properties: {
        lane: { type: "string" },
        arxivId: { type: "string" },
        bibtexKey: { type: "string" },
        search: { type: "string" },
        limit: { type: "number" },
      },
    },
    handler: (args: QueryBib35Input = {}) => queryBib35Bibliography(args),
    execute: async (args: QueryBib35Input = {}) => queryBib35Bibliography(args),
  } as unknown as McpToolLike,
  {
    name: "query_bib122_bibliography",
    description:
      "Query the unified 122-entry verified literature catalog (35 core + 87 expansion) by pillar, lane, status, arxivId, or search keyword.",
    inputSchema: {
      type: "object",
      properties: {
        pillar: { type: "string" },
        lane: { type: "string" },
        status: { type: "string" },
        arxivId: { type: "string" },
        bibtexKey: { type: "string" },
        excludeRingFenced: { type: "boolean" },
        search: { type: "string" },
        limit: { type: "number" },
      },
    },
    handler: (args: QueryBib87Input = {}) => queryBib122Bibliography(args),
    execute: async (args: QueryBib87Input = {}) => queryBib122Bibliography(args),
  } as unknown as McpToolLike,
  inspectQuadEngineEvidenceTool,
  inspectCognitiveRouterEvidenceTool,
  inspectAnalysisViewTool,
  recordUnknownTool,
  updateUnknownTool,
];

export const codeModeSearchToolsTool = {
  name: "code_mode_search_tools",
  description:
    "Semantic Code Mode discovery returning typed TypeScript stubs with return-shape hints and bounded fallback under PRISM role isolation.",
  inputSchema: {
    type: "object",
    properties: {
      query: { type: "string" },
      role: { type: "string" },
      topK: { type: "number" },
    },
    required: ["query"],
  },
  handler: (args: { query: string; role?: PrismRole; topK?: number }) =>
    codeModeSearchTools(tools, args.query, { role: args.role, topK: args.topK }),
  execute: async (args: { query: string; role?: PrismRole; topK?: number }) =>
    codeModeSearchTools(tools, args.query, { role: args.role, topK: args.topK }),
};

export const codeModeExecuteBatchTool = {
  name: "code_mode_execute_batch",
  description:
    "Execute a bounded sequence of MCP calls under PRISM role checks and SHA-256 schema pins, returning signed execution receipts.",
  inputSchema: {
    type: "object",
    properties: {
      steps: { type: "array" },
      role: { type: "string" },
      pinnedHashes: { type: "object" },
    },
    required: ["steps"],
  },
  handler: async (args: {
    steps: ReadonlyArray<{ tool: string; arguments?: Record<string, unknown> }>;
    role?: PrismRole;
    pinnedHashes?: Record<string, string>;
  }) =>
    codeModeExecuteBatch(tools, args.steps, {
      role: args.role,
      pinnedHashes: args.pinnedHashes,
    }),
  execute: async (args: {
    steps: ReadonlyArray<{ tool: string; arguments?: Record<string, unknown> }>;
    role?: PrismRole;
    pinnedHashes?: Record<string, string>;
  }) =>
    codeModeExecuteBatch(tools, args.steps, {
      role: args.role,
      pinnedHashes: args.pinnedHashes,
    }),
};

export const tools = [
  ...baseTools,
  codeModeSearchToolsTool,
  codeModeExecuteBatchTool,
];
