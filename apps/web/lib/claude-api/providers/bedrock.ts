/**
 * AWS Bedrock provider for Claude — the credits play.
 *
 * Claude on Bedrock is the SAME model family at pricing identical to the direct
 * Anthropic API, but the spend is billable to AWS Activate GenAI credits. This
 * adapter lets our biggest variable cost (LLM inference) be paid with credits
 * instead of cash, extending runway, WITHOUT changing the output contract: it
 * returns the exact `ClaudeMessagesResult` shape `callClaudeMessages` returns, so
 * every downstream governance step (claim/brand scanners, cost + usage recording)
 * runs unchanged. AI output stays Tier-6 / content-only regardless of provider.
 *
 * Inert by default — mirrors cerebras.ts / internal-llm.ts. With no AWS creds and
 * no `CLAUDE_PROVIDER=bedrock`, nothing here runs and behavior is byte-identical.
 * Only the provider-dispatch layer decides when to use it, and it falls back to
 * Anthropic on any error, so reliability never regresses.
 *
 * NO FABRICATED MODEL IDS: Bedrock model ids are account- and region-specific and
 * must be confirmed in the Bedrock console once model access is granted. We do not
 * ship guessed defaults — the operator supplies a verified `BEDROCK_MODEL_MAP`
 * (anthropic id → bedrock id). An unmapped model throws rather than guesses.
 */
import { signRequest, awsUriEncode } from "./aws-sigv4";
import type { ClaudeMessagesResult } from "../messages";

// Error classes live outside `providers/` so consumers can classify
// failures without importing a raw provider client. Re-exported here so
// this module's public API is unchanged. See ../provider-errors.ts.
import { BedrockConfigError, BedrockMessagesError } from "../provider-errors";
export { BedrockConfigError, BedrockMessagesError };

type Env = Record<string, string | undefined>;

/** Bedrock request/response uses this fixed anthropic version string for InvokeModel. */
const BEDROCK_ANTHROPIC_VERSION = "bedrock-2023-05-31";
const BEDROCK_RETRYABLE_STATUSES = new Set([429, 500, 502, 503, 504]);

export type BedrockApiMode = "converse" | "invoke";

// Config resolution lives outside `providers/` so routing code can read
// "is this provider configured?" without importing a raw provider client.
// Re-exported here so this module's public API is unchanged. See ../provider-config.ts.
import {
  bedrockConfig,
  isBedrockConfigured,
  type BedrockConfig,
} from "../provider-config";
export { bedrockConfig, isBedrockConfigured };
export type { BedrockConfig };

export const GSE_STARTUP_AWS_ACCOUNT_ID = "034220092205";
export const GSE_STARTUP_AWS_OWNER = "hq@galaxysportsedge.com";

/**
 * Enforce strict startup-credit AWS account isolation (hq@galaxysportsedge.com).
 * Rejects any personal AWS account ID or non-034220092205 role ARN if configured in env.
 */
export function assertStartupAwsAccountIsolation(env: Env = process.env): void {
  const candidates = [
    env["AWS_ACCOUNT_ID"],
    env["BEDROCK_AWS_ACCOUNT_ID"],
    env["AWS_ROLE_ARN"],
    env["AWS_PROFILE_ARN"],
  ]
    .map((v) => v?.trim() ?? "")
    .filter(Boolean);

  for (const val of candidates) {
    const match = val.match(/\b(\d{12})\b/);
    if (match && match[1] !== GSE_STARTUP_AWS_ACCOUNT_ID) {
      throw new BedrockConfigError(
        `AWS account isolation violation: account "${match[1]}" is blocked; Bedrock must use GSE startup-credit account ${GSE_STARTUP_AWS_ACCOUNT_ID} (${GSE_STARTUP_AWS_OWNER}).`,
      );
    }
  }
}

/**
 * Explicit opt-in: Bedrock is used ONLY when the operator sets
 * `CLAUDE_PROVIDER=bedrock`, startup-credit account isolation passes, AND full
 * AWS credentials are present. Absent either, we stay on the direct Anthropic API.
 */
export function isBedrockProviderSelected(env: Env = process.env): boolean {
  if (env["CLAUDE_PROVIDER"]?.trim().toLowerCase() !== "bedrock") return false;
  assertStartupAwsAccountIsolation(env);
  return isBedrockConfigured(env);
}

/**
 * AWS Health deprecation replacements (Legacy since 2026-10-08 / flagged 2026-12-07; EOL 2027-04-08):
 * automatically upgrade any configured Sonnet 4.5 ID to verified Sonnet 4.6 on Account 034220092205.
 */
export const DEPRECATED_BEDROCK_MODEL_REPLACEMENTS: Readonly<Record<string, string>> = {
  "anthropic.claude-sonnet-4-5-20250929-v1:0": "us.anthropic.claude-sonnet-4-6",
  "us.anthropic.claude-sonnet-4-5-20250929-v1:0": "us.anthropic.claude-sonnet-4-6",
  "global.anthropic.claude-sonnet-4-5-20250929-v1:0": "global.anthropic.claude-sonnet-4-6",
};

/**
 * Map an Anthropic model id (what our call sites use) to the Bedrock model id for
 * this account/region. Sourced only from `BEDROCK_MODEL_MAP` (JSON) — no guessed
 * built-in defaults, because Bedrock ids vary by account and must be verified in
 * the console. Throws if unmapped so a misconfiguration is loud, not silent.
 */
export function resolveBedrockModelId(anthropicModelId: string, env: Env = process.env): string {
  const raw = env["BEDROCK_MODEL_MAP"]?.trim();
  if (raw) {
    let map: Record<string, unknown>;
    try {
      map = JSON.parse(raw) as Record<string, unknown>;
    } catch {
      throw new BedrockConfigError("BEDROCK_MODEL_MAP is not valid JSON.");
    }
    const mapped = map[anthropicModelId];
    if (typeof mapped === "string") {
      const trimmed = mapped.trim();
      if (trimmed) {
        return DEPRECATED_BEDROCK_MODEL_REPLACEMENTS[trimmed] ?? trimmed;
      }
    }
  }
  throw new BedrockConfigError(
    `No Bedrock model id mapped for "${anthropicModelId}". Set BEDROCK_MODEL_MAP ` +
      `(e.g. {"claude-sonnet-4-6":"<verified-bedrock-id>"}) with ids confirmed in the Bedrock console.`,
  );
}

interface AnthropicTextBlock {
  readonly type: string;
  readonly text?: string;
}
interface BedrockInvokeResponse {
  readonly content?: readonly AnthropicTextBlock[];
  readonly usage?: {
    readonly input_tokens?: number;
    readonly output_tokens?: number;
    readonly cache_read_input_tokens?: number;
    readonly cache_creation_input_tokens?: number;
  };
}
interface BedrockConverseContentBlock {
  readonly text?: string;
}
interface BedrockConverseResponse {
  readonly output?: {
    readonly message?: {
      readonly role?: string;
      readonly content?: readonly BedrockConverseContentBlock[];
    };
  };
  readonly usage?: {
    readonly inputTokens?: number;
    readonly outputTokens?: number;
    readonly totalTokens?: number;
    readonly cacheReadInputTokens?: number;
    readonly cacheWriteInputTokens?: number;
  };
  readonly stopReason?: string;
}

export interface BedrockMessagesRequest {
  /** Anthropic model id (e.g. claude-sonnet-4-6); mapped to the Bedrock id internally. */
  readonly anthropicModelId: string;
  readonly system: string;
  readonly user: string;
  readonly maxTokens: number;
  readonly temperature?: number;
  readonly fetchImpl?: typeof fetch;
  /** Opt-in prompt caching on the system prompt (5m default or 1h TTL on supported models). */
  readonly cache?: { readonly system?: boolean; readonly ttl?: "5m" | "1h" };
  /** Bedrock transport surface: "invoke" (default for legacy parity) or "converse" (recommended). */
  readonly apiMode?: BedrockApiMode;
  /** Bounded retries for transient 429/5xx responses (never retries 400/403). Defaults to 0 (or BEDROCK_MAX_RETRIES). */
  readonly maxRetries?: number;
  /** Injectable sleep helper for deterministic retry tests. */
  readonly sleepImpl?: (ms: number) => Promise<void>;
  /** Injected clock for deterministic signing in tests. Defaults to now. */
  readonly now?: Date;
}

export function resolveBedrockApiMode(
  env: Env = process.env,
  override?: BedrockApiMode,
): BedrockApiMode {
  if (override === "converse" || override === "invoke") return override;
  const raw = env["BEDROCK_API_MODE"]?.trim().toLowerCase();
  if (raw === "converse") return "converse";
  return "invoke";
}

export function assertValidMaxTokens(maxTokens: number): void {
  if (!Number.isFinite(maxTokens) || !Number.isInteger(maxTokens) || maxTokens < 1) {
    throw new BedrockConfigError(
      `Invalid Bedrock maxTokens (${String(maxTokens)}). Always pass a positive integer maxTokens to prevent silent 64K TPM quota over-reservation.`,
    );
  }
}

function resolveMaxRetries(requestMaxRetries: number | undefined, env: Env): number {
  const raw =
    requestMaxRetries !== undefined
      ? requestMaxRetries
      : env["BEDROCK_MAX_RETRIES"] !== undefined
        ? Number(env["BEDROCK_MAX_RETRIES"])
        : 0;
  if (!Number.isFinite(raw) || raw <= 0) return 0;
  return Math.min(5, Math.floor(raw));
}

function retryDelayMs(response: Response, attempt: number): number {
  const rawHeader = typeof response.headers?.get === "function" ? response.headers.get("retry-after") : null;
  if (rawHeader) {
    const secs = Number(rawHeader.trim());
    if (Number.isFinite(secs) && secs >= 0) {
      return Math.min(secs * 1000, 10_000);
    }
  }
  return Math.min(250 * 2 ** attempt, 4000);
}

async function defaultSleep(ms: number): Promise<void> {
  if (ms <= 0) return;
  await new Promise<void>((resolve) => setTimeout(resolve, ms));
}

/**
 * Invoke Claude on Bedrock via Converse or InvokeModel API, SigV4-signed. Returns
 * the same result shape as callClaudeMessages. `modelName` on the result is the
 * Bedrock id or inference profile id, so the cost/usage ledger records credit burn.
 */
export async function callBedrockClaudeMessages(
  request: BedrockMessagesRequest,
  env: Env = process.env,
): Promise<ClaudeMessagesResult> {
  assertStartupAwsAccountIsolation(env);
  assertValidMaxTokens(request.maxTokens);
  const config = bedrockConfig(env);
  if (!config) throw new BedrockConfigError("AWS credentials/region not configured for Bedrock.");

  const bedrockModelId = resolveBedrockModelId(request.anthropicModelId, env);
  const apiMode = resolveBedrockApiMode(env, request.apiMode);
  const maxRetries = resolveMaxRetries(request.maxRetries, env);
  const fetchImpl = request.fetchImpl ?? fetch;
  const sleepImpl = request.sleepImpl ?? defaultSleep;
  const now = request.now ?? new Date();

  const host = `bedrock-runtime.${config.region}.amazonaws.com`;
  // Model id contains ':' which must be percent-encoded in the path — both on the
  // wire and in the signature — so we encode once and use the same string for both.
  const actionPath = apiMode === "converse" ? "converse" : "invoke";
  const canonicalUri = `/model/${awsUriEncode(bedrockModelId, true)}/${actionPath}`;
  const endpoint = `https://${host}${canonicalUri}`;

  const body =
    apiMode === "converse"
      ? JSON.stringify({
          messages: [{ role: "user", content: [{ text: request.user }] }],
          ...(request.system.trim()
            ? {
                system: request.cache?.system
                  ? [
                      { text: request.system },
                      {
                        cachePoint: {
                          type: "default",
                          ...(request.cache.ttl === "1h" ? { ttl: "1h" } : {}),
                        },
                      },
                    ]
                  : [{ text: request.system }],
              }
            : {}),
          inferenceConfig: {
            maxTokens: request.maxTokens,
            ...(request.temperature !== undefined ? { temperature: request.temperature } : {}),
          },
        })
      : JSON.stringify({
          anthropic_version: BEDROCK_ANTHROPIC_VERSION,
          max_tokens: request.maxTokens,
          temperature: request.temperature,
          system: request.cache?.system
            ? [
                {
                  type: "text" as const,
                  text: request.system,
                  cache_control: {
                    type: "ephemeral" as const,
                    ...(request.cache.ttl === "1h" ? { ttl: "1h" as const } : {}),
                  },
                },
              ]
            : request.system,
          messages: [{ role: "user", content: request.user }],
        });

  const signed = signRequest({
    method: "POST",
    url: endpoint,
    canonicalUri,
    region: config.region,
    service: "bedrock",
    accessKeyId: config.accessKeyId,
    secretAccessKey: config.secretAccessKey,
    ...(config.sessionToken ? { sessionToken: config.sessionToken } : {}),
    headers: { "content-type": "application/json" },
    body,
    now,
  });

  const startedAt = Date.now();
  let response: Response | null = null;
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    response = await fetchImpl(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...signed },
      body,
    });
    if (response.ok || !BEDROCK_RETRYABLE_STATUSES.has(response.status) || attempt === maxRetries) {
      break;
    }
    await sleepImpl(retryDelayMs(response, attempt));
  }
  const durationMs = Date.now() - startedAt;

  if (!response || !response.ok) {
    const status = response?.status ?? 500;
    const errorText = response ? await response.text() : "No HTTP response";
    throw new BedrockMessagesError(`Bedrock API error: ${status} - ${errorText}`, {
      status,
      durationMs,
      modelName: bedrockModelId,
    });
  }

  if (apiMode === "converse") {
    const payload = (await response.json()) as BedrockConverseResponse;
    const text = payload.output?.message?.content?.find(
      (b) => typeof b.text === "string" && b.text.trim().length > 0,
    )?.text;
    if (!text?.trim()) {
      throw new BedrockMessagesError("Bedrock Converse response did not include text content.", {
        status: response.status,
        durationMs,
        modelName: bedrockModelId,
      });
    }
    return {
      text: text.trim(),
      modelName: bedrockModelId,
      inputTokens: payload.usage?.inputTokens ?? 0,
      outputTokens: payload.usage?.outputTokens ?? 0,
      durationMs,
      ...(payload.usage?.cacheReadInputTokens !== undefined
        ? { cacheReadInputTokens: payload.usage.cacheReadInputTokens }
        : {}),
      ...(payload.usage?.cacheWriteInputTokens !== undefined
        ? { cacheWriteInputTokens: payload.usage.cacheWriteInputTokens }
        : {}),
    };
  }

  const payload = (await response.json()) as BedrockInvokeResponse;
  const text = payload.content?.find((b) => b.type === "text" && typeof b.text === "string")?.text;
  if (!text?.trim()) {
    throw new BedrockMessagesError("Bedrock response did not include text content.", {
      status: response.status,
      durationMs,
      modelName: bedrockModelId,
    });
  }

  return {
    text: text.trim(),
    modelName: bedrockModelId,
    inputTokens: payload.usage?.input_tokens ?? 0,
    outputTokens: payload.usage?.output_tokens ?? 0,
    durationMs,
    ...(payload.usage?.cache_read_input_tokens !== undefined
      ? { cacheReadInputTokens: payload.usage.cache_read_input_tokens }
      : {}),
    ...(payload.usage?.cache_creation_input_tokens !== undefined
      ? { cacheWriteInputTokens: payload.usage.cache_creation_input_tokens }
      : {}),
  };
}

/** Explicit Converse API entrypoint on Bedrock (`bedrock-runtime` `/converse`). */
export async function callBedrockConverse(
  request: Omit<BedrockMessagesRequest, "apiMode">,
  env: Env = process.env,
): Promise<ClaudeMessagesResult> {
  return callBedrockClaudeMessages({ ...request, apiMode: "converse" }, env);
}
