import { describe, expect, it } from "vitest";
import { loadCreditStackPosture } from "@/lib/ops/credit-stack-posture";

describe("loadCreditStackPosture", () => {
  it("reports lanes off when env empty", () => {
    const p = loadCreditStackPosture({});
    expect(p.freeLaneConfigured).toBe(false);
    expect(p.bedrockConfigured).toBe(false);
    expect(p.vertexConfigured).toBe(false);
    expect(p.azureFoundryConfigured).toBe(false);
    expect(p.claudeProvider).toBe("anthropic");
    expect(p.jynx).toBeDefined();
    expect(p.jynx.mode).toBe("anthropic");
  });

  it("detects free-lane", () => {
    const p = loadCreditStackPosture({
      CONTENT_FREE_LANE_ENABLED: "true",
      CEREBRAS_API_KEY: "cb-x",
    });
    expect(p.freeLaneConfigured).toBe(true);
    expect(p.anyCreditLaneReady).toBe(true);
  });

  it("detects azure foundry configured", () => {
    const p = loadCreditStackPosture({
      CLAUDE_PROVIDER: "azure",
      AZURE_FOUNDRY_RESOURCE: "gse",
      AZURE_FOUNDRY_API_KEY: "k",
      AZURE_FOUNDRY_MODEL_MAP: '{"claude-sonnet-4-6":"claude-sonnet-4-6"}',
    });
    expect(p.claudeProvider).toBe("azure");
    expect(p.azureFoundryConfigured).toBe(true);
    expect(p.anyCreditLaneReady).toBe(true);
    expect(p.operatorHint).toMatch(/Azure Foundry/i);
  });

  it("detects bedrock configured + selected", () => {
    const p = loadCreditStackPosture({
      CLAUDE_PROVIDER: "bedrock",
      AWS_ACCESS_KEY_ID: "AKIA",
      AWS_SECRET_ACCESS_KEY: "secret",
      AWS_BEDROCK_REGION: "us-east-1",
      BEDROCK_MODEL_MAP: '{"claude-sonnet-4-6":"anthropic.claude-x"}',
    });
    expect(p.claudeProvider).toBe("bedrock");
    expect(p.bedrockConfigured).toBe(true);
  });

  it("reports auto as auto (not unknown) when CLAUDE_PROVIDER=auto", () => {
    const p = loadCreditStackPosture({ CLAUDE_PROVIDER: "auto" });
    expect(p.claudeProvider).toBe("auto");
    expect(p.jynx.mode).toBe("auto");
    expect(p.jynx.auto).toBe(true);
  });

  it("reports auto when JYNX_MODE=auto with CLAUDE_PROVIDER unset", () => {
    const p = loadCreditStackPosture({ JYNX_MODE: "auto" });
    expect(p.claudeProvider).toBe("auto");
    expect(p.jynx.auto).toBe(true);
  });

  it("auto + configured cloud routes credits and says so", () => {
    const p = loadCreditStackPosture({
      CLAUDE_PROVIDER: "auto",
      AWS_ACCESS_KEY_ID: "AKIA",
      AWS_SECRET_ACCESS_KEY: "secret",
      AWS_BEDROCK_REGION: "us-east-1",
      BEDROCK_MODEL_MAP: '{"claude-sonnet-4-6":"anthropic.claude-x"}',
    });
    expect(p.claudeProvider).toBe("auto");
    expect(p.bedrockConfigured).toBe(true);
    expect(p.anyCreditLaneReady).toBe(true);
    expect(p.jynx.attemptOrder).toEqual(["bedrock"]);
    // Must NOT claim the provider is unselected — auto IS a selection.
    expect(p.operatorHint).not.toMatch(/not selected/i);
    expect(p.operatorHint).toMatch(/bedrock/i);
  });

  it("auto with no cloud configured is honest that cash is still the path", () => {
    const p = loadCreditStackPosture({ CLAUDE_PROVIDER: "auto" });
    expect(p.claudeProvider).toBe("auto");
    expect(p.jynx.attemptOrder).toEqual([]);
    expect(p.jynx.contentPlanPrimary).toBe("anthropic_direct");
    expect(p.operatorHint).toMatch(/no cloud/i);
  });

  it("free-lane + auto + cloud reports the full $0 posture", () => {
    const p = loadCreditStackPosture({
      CONTENT_FREE_LANE_ENABLED: "true",
      CEREBRAS_API_KEY: "cb-x",
      CLAUDE_PROVIDER: "auto",
      AZURE_FOUNDRY_RESOURCE: "gse",
      AZURE_FOUNDRY_API_KEY: "k",
      AZURE_FOUNDRY_MODEL_MAP: '{"claude-sonnet-4-6":"claude-sonnet-4-6"}',
    });
    expect(p.freeLaneConfigured).toBe(true);
    expect(p.claudeProvider).toBe("auto");
    expect(p.anyCreditLaneReady).toBe(true);
    expect(p.jynx.attemptOrder).toEqual(["azure"]);
    expect(p.jynx.contentPlanPrimary).toBe("free_lane");
    expect(p.operatorHint).toMatch(/free-lane/i);
  });

  it("secondary free-lane host counts as configured without Cerebras", () => {
    const p = loadCreditStackPosture({
      CONTENT_FREE_LANE_ENABLED: "true",
      FREE_LANE_SECONDARY_BASE_URL: "https://api.groq.com/openai/v1",
      FREE_LANE_SECONDARY_MODEL: "llama-3.3-70b-versatile",
    });
    expect(p.freeLaneConfigured).toBe(true);
    expect(p.anyCreditLaneReady).toBe(true);
  });

  it("never embeds secrets", () => {
    const p = loadCreditStackPosture({
      AZURE_FOUNDRY_API_KEY: "super-secret-az",
      CEREBRAS_API_KEY: "super-secret-cb",
      TELEGRAM_BOT_TOKEN: "super-secret-tg",
      ELEVENLABS_API_KEY: "super-secret-el",
      CONTENT_FREE_LANE_ENABLED: "true",
      AZURE_FOUNDRY_RESOURCE: "r",
      AZURE_FOUNDRY_MODEL_MAP: "{}",
    });
    const json = JSON.stringify(p);
    expect(json).not.toContain("super-secret");
  });

  it("tracks Alibaba DashScope, MongoDB Atlas, GCP ML, Audio TTS/STT, Scaleway, and Telegram posture booleans", () => {
    const p = loadCreditStackPosture({
      CONTENT_FREE_LANE_ENABLED: "true",
      DASHSCOPE_API_KEY: "dash-key",
      MONGODB_URI: "mongodb+srv://cluster.mongodb.net/galaxy_sports_edge",
      GCP_ML_ACCESS_TOKEN: "gcp-tok",
      ELEVENLABS_API_KEY: "el-key",
      ELEVENLABS_GRANT_APPROVED: "true",
      FISH_AUDIO_API_KEY: "fish-key",
      DEEPGRAM_API_KEY: "dg-key",
      SCALEWAY_API_KEY: "scw-key",
      LATITUDE_API_KEY: "lat-key",
      TELEGRAM_BOT_TOKEN: "tg-tok",
    });
    expect(p.freeLaneConfigured).toBe(true);
    expect(p.alibabaCloudConfigured).toBe(true);
    expect(p.mongodbAtlasConfigured).toBe(true);
    expect(p.gcpMlConfigured).toBe(true);
    expect(p.elevenlabsConfigured).toBe(true);
    expect(p.elevenlabsGrantApproved).toBe(true);
    expect(p.fishAudioConfigured).toBe(true);
    expect(p.deepgramConfigured).toBe(true);
    expect(p.scalewayConfigured).toBe(true);
    expect(p.latitudeConfigured).toBe(true);
    expect(p.telegramBotConfigured).toBe(true);

    const stubMongo = loadCreditStackPosture({ MONGODB_URI: "stub" });
    expect(stubMongo.mongodbAtlasConfigured).toBe(false);
    expect(stubMongo.kiroStartupCreditsApproved).toBe(true);
    expect(stubMongo.weathernextDatasetAccessApproved).toBe(true);
    expect(stubMongo.bedrockDeprecatedSonnet45GuardActive).toBe(true);

    const optOut = loadCreditStackPosture({
      KIRO_STARTUP_CREDITS_APPROVED: "false",
      WEATHERNEXT_DATASET_ACCESS_APPROVED: "false",
    });
    expect(optOut.kiroStartupCreditsApproved).toBe(false);
    expect(optOut.weathernextDatasetAccessApproved).toBe(false);
    expect(optOut.bedrockDeprecatedSonnet45GuardActive).toBe(true);
  });
});
