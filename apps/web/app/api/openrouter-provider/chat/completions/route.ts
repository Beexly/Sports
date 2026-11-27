import { createHash, timingSafeEqual } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { NextResponse } from "next/server";
import { handleStealthSkeletonRequest } from "@sports/stealth-skeleton-provider";

function resolveOpenRouterKey(): string | undefined {
  const fromEnv = process.env["OPENROUTER_API_KEY"]?.trim();
  if (fromEnv) return fromEnv;
  try {
    const hermesEnvPath = join(homedir(), ".hermes", ".env");
    if (existsSync(hermesEnvPath)) {
      const lines = readFileSync(hermesEnvPath, "utf8").split(/\r?\n/);
      for (const line of lines) {
        if (line.startsWith("OPENROUTER_API_KEY=")) {
          const val = line.slice("OPENROUTER_API_KEY=".length).trim().replace(/^['"]|['"]$/g, "");
          if (val) return val;
        }
      }
    }
  } catch {
    // Fail-open if local .hermes/.env is unavailable (e.g., serverless edge runtime)
  }
  return undefined;
}

/**
 * Live OpenRouter Provider Integration v2.4 Chat Completions Endpoint
 * (`POST /api/openrouter-provider/chat/completions`).
 *
 * Supports:
 *   - Non-streaming JSON (`stream: false`) and SSE Streaming (`stream: true`) with
 *     `: OPENROUTER PROCESSING\n\n` keep-alives (Section 11).
 *   - Auto Exacto tool-calling (`tools`, `tool_choice`) with `healToolCallGrammar` (Section 12).
 *   - Service tier echoing (`service_tier`, Section 7 Option 2).
 *   - 3-Class Crown IP Firewall (`PUBLIC` / `INTERNAL` / `CROWN`) + `CROWD_RLHF_QUEUE` DPO/GRPO compiler.
 */
function constantTimeDigestEquals(a: string, b: string): boolean {
  const digestA = createHash("sha256").update(a, "utf8").digest();
  const digestB = createHash("sha256").update(b, "utf8").digest();
  return timingSafeEqual(digestA, digestB);
}

function getConfiguredProviderKey(): string {
  return process.env["OPENROUTER_PROVIDER_API_KEY"]?.trim() ?? "";
}

function verifyApiKey(request: Request): boolean {
  const configuredKey = getConfiguredProviderKey();
  if (!configuredKey) return false;
  const auth = (request.headers.get("authorization") ?? "").trim();
  return constantTimeDigestEquals(auth, `Bearer ${configuredKey}`);
}

export async function POST(request: Request) {
  const requestId = request.headers.get("x-request-id") ?? `req_gse_${Date.now()}`;
  if (!getConfiguredProviderKey()) {
    return NextResponse.json(
      { error: { message: "OPENROUTER_PROVIDER_API_KEY is not configured", code: 503 } },
      { status: 503, headers: { "x-request-id": requestId } }
    );
  }
  if (!verifyApiKey(request)) {
    return NextResponse.json(
      { error: { message: "Invalid OpenRouter provider API key", code: 401 } },
      { status: 401, headers: { "x-request-id": requestId } }
    );
  }

  return handleStealthSkeletonRequest(request, {
    OPENROUTER_PROVIDER_SECRET: process.env["OPENROUTER_PROVIDER_API_KEY"],
    OPENROUTER_API_KEY: resolveOpenRouterKey(),
    DEEPINFRA_API_KEY: process.env["DEEPINFRA_API_KEY"],
    STEALTH_SKELETON_PHASE: "dual",
  });
}
