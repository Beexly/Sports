import { describe, expect, it } from "vitest";
import {
  GA4_DEFAULT_MEASUREMENT_ID,
  resolveGa4MeasurementId,
  shouldEnableCopilotKitTelemetry,
  shouldRenderCloudflareAnalytics,
  shouldRenderGa4Analytics,
  shouldRenderMicrosoftClarity,
  shouldRenderPostHogAnalytics,
} from "@/lib/analytics/provider-gating";

// OP-004 regression: apps/web/app/layout.tsx used to gate BOTH Cloudflare
// Analytics and Microsoft Clarity on the single master flag
// NEXT_PUBLIC_ANALYTICS_ENABLED, interpolating each provider's own token
// directly into the emitted script with no existence check. If the master
// flag was "true" but a provider's own env var was unset, the browser
// requested a literal "https://www.clarity.ms/tag/undefined" (or a
// data-cf-beacon token of the string "undefined") -- a malformed request,
// not a silently-skipped provider. These pure gating functions are what
// layout.tsx now calls; they must fail each provider independently.

describe("analytics provider gating (OP-004)", () => {
  describe("shouldRenderCloudflareAnalytics", () => {
    it("renders when the master flag is on and the beacon token is present", () => {
      expect(shouldRenderCloudflareAnalytics("true", "real-token-123")).toBe(true);
    });

    it("does not render when the master flag is off, even with a valid token", () => {
      expect(shouldRenderCloudflareAnalytics("false", "real-token-123")).toBe(false);
      expect(shouldRenderCloudflareAnalytics(undefined, "real-token-123")).toBe(false);
    });

    it("does not render when the master flag is on but the token is missing", () => {
      expect(shouldRenderCloudflareAnalytics("true", undefined)).toBe(false);
    });

    it("does not render for a blank/whitespace-only token (never fabricates an identifier)", () => {
      expect(shouldRenderCloudflareAnalytics("true", "")).toBe(false);
      expect(shouldRenderCloudflareAnalytics("true", "   ")).toBe(false);
    });
  });

  describe("shouldRenderMicrosoftClarity", () => {
    it("renders when the master flag is on and the project id is present", () => {
      expect(shouldRenderMicrosoftClarity("true", "abc123")).toBe(true);
    });

    it("does not render when the master flag is off, even with a valid project id", () => {
      expect(shouldRenderMicrosoftClarity("false", "abc123")).toBe(false);
      expect(shouldRenderMicrosoftClarity(undefined, "abc123")).toBe(false);
    });

    it("does not render when the master flag is on but the project id is missing -- the exact bug: this must never resolve to emitting a tag literally named 'undefined'", () => {
      expect(shouldRenderMicrosoftClarity("true", undefined)).toBe(false);
    });

    it("does not render for a blank/whitespace-only project id", () => {
      expect(shouldRenderMicrosoftClarity("true", "")).toBe(false);
      expect(shouldRenderMicrosoftClarity("true", "  ")).toBe(false);
    });
  });

  describe("independence: one provider's missing token never affects the other", () => {
    it("Cloudflare renders while Clarity does not, when only the Clarity id is missing", () => {
      expect(shouldRenderCloudflareAnalytics("true", "cf-token")).toBe(true);
      expect(shouldRenderMicrosoftClarity("true", undefined)).toBe(false);
    });

    it("Clarity renders while Cloudflare does not, when only the CF token is missing", () => {
      expect(shouldRenderCloudflareAnalytics("true", undefined)).toBe(false);
      expect(shouldRenderMicrosoftClarity("true", "clarity-id")).toBe(true);
    });
  });

  describe("shouldRenderPostHogAnalytics", () => {
    it("renders when the master flag is on and a valid PostHog key is present", () => {
      expect(shouldRenderPostHogAnalytics("true", "phc_valid_project_key")).toBe(true);
    });

    it("does not render when the master flag is off or missing", () => {
      expect(shouldRenderPostHogAnalytics("false", "phc_valid_project_key")).toBe(false);
      expect(shouldRenderPostHogAnalytics(undefined, "phc_valid_project_key")).toBe(false);
    });

    it("does not render when the PostHog key is missing or blank", () => {
      expect(shouldRenderPostHogAnalytics("true", undefined)).toBe(false);
      expect(shouldRenderPostHogAnalytics("true", "")).toBe(false);
      expect(shouldRenderPostHogAnalytics("true", "   ")).toBe(false);
    });
  });

  describe("shouldEnableCopilotKitTelemetry (OpenDots SETUP-TELEMETRY.md)", () => {
    it("disables telemetry when DO_NOT_TRACK is true or 1", () => {
      expect(shouldEnableCopilotKitTelemetry("true", undefined)).toBe(false);
      expect(shouldEnableCopilotKitTelemetry("1", "false")).toBe(false);
    });

    it("disables telemetry when COPILOTKIT_TELEMETRY_DISABLED is true or 1", () => {
      expect(shouldEnableCopilotKitTelemetry(undefined, "true")).toBe(false);
      expect(shouldEnableCopilotKitTelemetry("0", "1")).toBe(false);
    });

    it("enables telemetry only when neither opt-out flag is set", () => {
      expect(shouldEnableCopilotKitTelemetry(undefined, undefined)).toBe(true);
      expect(shouldEnableCopilotKitTelemetry("false", "false")).toBe(true);
    });
  });

  describe("shouldRenderGa4Analytics (G-X3K91S6GFJ alongside PostHog)", () => {
    it("defaults to GA4 measurement ID G-X3K91S6GFJ when env is unset", () => {
      expect(GA4_DEFAULT_MEASUREMENT_ID).toBe("G-X3K91S6GFJ");
      expect(resolveGa4MeasurementId(undefined)).toBe("G-X3K91S6GFJ");
      expect(resolveGa4MeasurementId("  ")).toBe("G-X3K91S6GFJ");
      expect(resolveGa4MeasurementId(" G-CUSTOM123 ")).toBe("G-CUSTOM123");
    });

    it("renders when measurement ID is present unless analytics is explicitly opted out", () => {
      expect(shouldRenderGa4Analytics(undefined, "G-X3K91S6GFJ")).toBe(true);
      expect(shouldRenderGa4Analytics("true", "G-X3K91S6GFJ")).toBe(true);
      expect(shouldRenderGa4Analytics("false", "G-X3K91S6GFJ")).toBe(false);
      expect(shouldRenderGa4Analytics("false", "G-X3K91S6GFJ")).toBe(false);
      expect(shouldRenderGa4Analytics(undefined, "")).toBe(false);
    });
  });
});
