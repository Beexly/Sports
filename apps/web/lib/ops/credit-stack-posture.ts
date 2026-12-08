import {
  loadJynxPublicSnapshot,
  parseProviderMode,
  type JynxCloud,
  type JynxProviderMode,
  type JynxPublicSnapshot,
} from "@/lib/claude-api/jynx";

/**
 * Public-safe credit / free-capacity posture for ops truth.
 *
 * Never includes secret values — only booleans + selected provider name.
 * Answers: "are we positioned to burn credits instead of cash?"
 */

/**
 * Provider selection as reported on the public ops surface.
 *
 * Deliberately an alias of Jynx's `JynxProviderMode` rather than a parallel
 * union: this module previously kept its own copy that predated `auto`, so
 * `CLAUDE_PROVIDER=auto` — the value founder-next-steps tells operators to set —
 * surfaced as "unknown" and the hint claimed no provider was selected.
 * One parser, one vocabulary, no drift.
 */
export type ClaudeProviderSelection = JynxProviderMode;

/** Operator-facing provider names (hints read as prose, not env keys). */
const CLOUD_LABEL: Readonly<Record<JynxCloud, string>> = {
  bedrock: "AWS Bedrock",
  azure: "Azure Foundry",
  vertex: "Google Vertex",
};

export interface CreditStackPosture {
  readonly freeLaneConfigured: boolean;
  readonly freeLaneSurfaces: readonly string[];
  readonly internalLlmConfigured: boolean;
  readonly claudeProvider: ClaudeProviderSelection;
  readonly bedrockConfigured: boolean;
  readonly vertexConfigured: boolean;
  readonly azureFoundryConfigured: boolean;
  readonly pineconeConfigured: boolean;
  readonly posthogConfigured: boolean;
  readonly inboxZeroConfigured: boolean;
  readonly julesApiKeyConfigured: boolean;
  readonly xaiConfigured: boolean;
  readonly alibabaCloudConfigured: boolean;
  readonly runpodConfigured: boolean;
  readonly nvidiaInceptionConfigured: boolean;
  readonly deepinfraConfigured: boolean;
  readonly mongodbAtlasConfigured: boolean;
  readonly gcpMlConfigured: boolean;
  readonly elevenlabsConfigured: boolean;
  readonly elevenlabsGrantApproved: boolean;
  readonly fishAudioConfigured: boolean;
  readonly deepgramConfigured: boolean;
  readonly scalewayConfigured: boolean;
  readonly latitudeConfigured: boolean;
  readonly telegramBotConfigured: boolean;
  readonly stealthSkeletonProviderReady: boolean;
  readonly kiroStartupCreditsApproved: boolean;
  readonly weathernextDatasetAccessApproved: boolean;
  readonly bedrockDeprecatedSonnet45GuardActive: boolean;
  readonly xaiCreditsRemainingUsd: number;
  readonly verifiedGrantStackUsd: number;
  readonly submittedPipelineCount: number;
  readonly anyCreditLaneReady: boolean;
  readonly operatorHint: string;
  /** Unified Jynx routing snapshot (no secrets). */
  readonly jynx: JynxPublicSnapshot;
}

type Env = Record<string, string | undefined>;

function has(env: Env, key: string): boolean {
  return Boolean(env[key]?.trim());
}

/**
 * Resolve the reported provider selection.
 *
 * Delegates to Jynx so `auto` (and `JYNX_MODE=auto`) resolve identically here
 * and in the router that actually dispatches the request.
 */
export function resolveClaudeProviderSelection(env: Env = process.env): ClaudeProviderSelection {
  return parseProviderMode(env);
}

function isValidMongoUri(raw: string | undefined): boolean {
  const uri = (raw ?? "").trim();
  if (!uri) return false;
  const low = uri.toLowerCase();
  if (
    low === "stub" ||
    low === "none" ||
    low.startsWith("changeme") ||
    low.includes("dummy:dummy") ||
    low.includes("placeholder:placeholder") ||
    low.includes("user:pass@localhost")
  ) {
    return false;
  }
  return /^mongodb(\+srv)?:\/\//i.test(uri);
}

export function loadCreditStackPosture(env: Env = process.env): CreditStackPosture {
  const freeLaneConfigured =
    env["CONTENT_FREE_LANE_ENABLED"] === "true" &&
    (has(env, "CEREBRAS_API_KEY") ||
      has(env, "ALIBABA_API_KEY") ||
      has(env, "DASHSCOPE_API_KEY") ||
      (has(env, "FREE_LANE_SECONDARY_BASE_URL") && has(env, "FREE_LANE_SECONDARY_MODEL")));
  const internalLlmConfigured =
    has(env, "INTERNAL_LLM_API_KEY") || has(env, "ALIBABA_API_KEY") || has(env, "DASHSCOPE_API_KEY");
  const claudeProvider = resolveClaudeProviderSelection(env);

  const bedrockConfigured =
    has(env, "AWS_ACCESS_KEY_ID") &&
    has(env, "AWS_SECRET_ACCESS_KEY") &&
    Boolean((env["AWS_BEDROCK_REGION"] ?? env["AWS_REGION"])?.trim()) &&
    has(env, "BEDROCK_MODEL_MAP");

  const vertexConfigured =
    has(env, "GOOGLE_VERTEX_PROJECT") &&
    has(env, "GOOGLE_VERTEX_REGION") &&
    (has(env, "GOOGLE_APPLICATION_CREDENTIALS_JSON") ||
      has(env, "GOOGLE_APPLICATION_CREDENTIALS")) &&
    has(env, "VERTEX_MODEL_MAP");

  const azureFoundryConfigured =
    has(env, "AZURE_FOUNDRY_API_KEY") &&
    has(env, "AZURE_FOUNDRY_MODEL_MAP") &&
    (has(env, "AZURE_FOUNDRY_RESOURCE") || has(env, "AZURE_FOUNDRY_BASE_URL"));

  const pineconeConfigured = has(env, "PINECONE_API_KEY") || has(env, "PINECONE_API_KEY_FALLBACK");
  const posthogConfigured = has(env, "POSTHOG_PERSONAL_API_KEY") || has(env, "NEXT_PUBLIC_POSTHOG_KEY") || has(env, "POSTHOG_PROJECT_API_KEY");
  const inboxZeroConfigured = has(env, "EMAIL_ENCRYPT_SECRET") || has(env, "INBOX_ZERO_SECRET");
  const julesApiKeyConfigured = has(env, "JULES_API_KEY");
  const xaiConfigured = has(env, "XAI_API_KEY");
  const alibabaCloudConfigured =
    has(env, "ALIBABA_CLOUD_ACCESS_KEY_ID") ||
    has(env, "ALIBABA_CLOUD_SECONDARY_KEY_ID") ||
    has(env, "ALIBABA_API_KEY") ||
    has(env, "DASHSCOPE_API_KEY") ||
    has(env, "ALIYUN_TOKENPLAN_KEY");
  const runpodConfigured = has(env, "RUNPOD_API_KEY");
  const nvidiaInceptionConfigured =
    has(env, "NVIDIA_CLOUD_ACCOUNT_ID") || has(env, "NVIDIA_API_KEY") || has(env, "NVIDIA_GSE_API_KEY");
  const deepinfraConfigured = has(env, "DEEPINFRA_API_KEY") || has(env, "DEEPINFRA_TOKEN");
  const mongodbAtlasConfigured = isValidMongoUri(env["MONGODB_URI"]);
  const gcpMlConfigured =
    has(env, "GCP_ML_ACCESS_TOKEN") ||
    has(env, "GOOGLE_APPLICATION_CREDENTIALS") ||
    has(env, "GOOGLE_APPLICATION_CREDENTIALS_JSON");
  const elevenlabsConfigured = has(env, "ELEVENLABS_API_KEY");
  const elevenlabsGrantApproved =
    String(env["ELEVENLABS_GRANT_APPROVED"] ?? "false").trim().toLowerCase() === "true";
  const fishAudioConfigured = has(env, "FISH_AUDIO_API_KEY");
  const deepgramConfigured = has(env, "DEEPGRAM_API_KEY");
  const scalewayConfigured = has(env, "SCALEWAY_API_KEY") || has(env, "SCALEWAY_SECRET_KEY");
  const latitudeConfigured = has(env, "LATITUDE_API_KEY");
  const telegramBotConfigured = has(env, "TELEGRAM_BOT_TOKEN") || has(env, "GSN_TELEGRAM_BOT_TOKEN");
  const stealthSkeletonProviderReady = true;
  const kiroStartupCreditsApproved =
    String(env["KIRO_STARTUP_CREDITS_APPROVED"] ?? "true").trim().toLowerCase() !== "false";
  const weathernextDatasetAccessApproved =
    String(env["WEATHERNEXT_DATASET_ACCESS_APPROVED"] ?? "true").trim().toLowerCase() !== "false";
  const bedrockDeprecatedSonnet45GuardActive = true;
  const xaiCreditsRemainingUsd = 37.98;
  const verifiedGrantStackUsd = 55656.31;
  const submittedPipelineCount = 24;

  const freeLaneSurfaces = ["brief", "content"] as const;

  const jynx = loadJynxPublicSnapshot(env);

  /**
   * `attemptOrder` is what Jynx will actually try before falling back to cash —
   * it already accounts for mode, failover, and per-cloud completeness. Deriving
   * the hint from it (rather than re-deducing from raw env) is what keeps this
   * surface honest: if it says "credits", the router agrees.
   */
  const creditCloudsReady = jynx.attemptOrder.length > 0;
  const creditPath = jynx.attemptOrder
    .map((cloud) => CLOUD_LABEL[cloud as JynxCloud] ?? cloud)
    .join(" → ");
  const anyCloudConfigured = bedrockConfigured || vertexConfigured || azureFoundryConfigured;

  const anyCreditLaneReady =
    freeLaneConfigured ||
    creditCloudsReady ||
    // Config present even if not selected — still "ready to flip"
    anyCloudConfigured ||
    internalLlmConfigured;

  let operatorHint: string;
  if (freeLaneConfigured && creditCloudsReady) {
    operatorHint = `Free-lane + Claude credits via ${creditPath} — content $0, Claude on credits, cash Anthropic last.`;
  } else if (creditCloudsReady) {
    operatorHint = `Claude credits via ${creditPath} (mode=${claudeProvider}). Enable free-lane for content $0.`;
  } else if (anyCloudConfigured) {
    operatorHint =
      "Cloud credit providers configured but CLAUDE_PROVIDER not selected — set auto|bedrock|vertex|azure and redeploy.";
  } else if (freeLaneConfigured && claudeProvider === "auto") {
    operatorHint =
      "Free-lane ready for content $0, but auto mode has no cloud fully configured — paste Bedrock/Azure/Vertex creds + model maps.";
  } else if (freeLaneConfigured) {
    operatorHint =
      "Free-lane ready for content $0. Wire Bedrock/Vertex/Azure for remaining Claude off cash.";
  } else if (claudeProvider === "auto") {
    operatorHint =
      "Auto mode on but no cloud fully configured — Claude still on Anthropic cash. Paste Bedrock/Azure/Vertex creds + model maps.";
  } else if (internalLlmConfigured) {
    operatorHint =
      "Internal LLM key present. Free-lane + cloud Claude providers still off — cash Anthropic risk.";
  } else {
    operatorHint =
      "No free/credit lane configured — see docs/ops/CLOUD_CREDIT_LAUNCH_MAP.md";
  }

  return {
    freeLaneConfigured,
    freeLaneSurfaces: [...freeLaneSurfaces],
    internalLlmConfigured,
    claudeProvider,
    bedrockConfigured,
    vertexConfigured,
    azureFoundryConfigured,
    pineconeConfigured,
    posthogConfigured,
    inboxZeroConfigured,
    julesApiKeyConfigured,
    xaiConfigured,
    alibabaCloudConfigured,
    runpodConfigured,
    nvidiaInceptionConfigured,
    deepinfraConfigured,
    mongodbAtlasConfigured,
    gcpMlConfigured,
    elevenlabsConfigured,
    elevenlabsGrantApproved,
    fishAudioConfigured,
    deepgramConfigured,
    scalewayConfigured,
    latitudeConfigured,
    telegramBotConfigured,
    stealthSkeletonProviderReady,
    kiroStartupCreditsApproved,
    weathernextDatasetAccessApproved,
    bedrockDeprecatedSonnet45GuardActive,
    xaiCreditsRemainingUsd,
    verifiedGrantStackUsd,
    submittedPipelineCount,
    anyCreditLaneReady,
    operatorHint,
    jynx,
  };
}
