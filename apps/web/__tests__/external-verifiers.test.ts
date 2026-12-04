import { describe, expect, it } from "vitest";
import {
  EXTERNAL_VERIFIER_CATALOG,
  buildLeaderboardFunnelUrl,
  getActiveExternalVerifiers,
  getExternalVerifiers,
  sanitizeExternalVerifierUrl,
} from "../lib/ledger/external-verifiers";
import { ExternalVerifiersPanel } from "../components/proof/external-verifiers-panel";

describe("external-verifiers registry and Honest-0 guard", () => {
  it("stays empty and renders null when no env URLs are configured", () => {
    const active = getActiveExternalVerifiers({});
    expect(active).toEqual([]);
    expect(ExternalVerifiersPanel({ verifiers: active })).toBeNull();
  });

  it("activates allowlisted https URLs and rejects insecure or spoofed hosts", () => {
    expect(
      sanitizeExternalVerifierUrl("http://www.betstamp.com/u/GalaxySportsEdge", [
        "betstamp.com",
        "www.betstamp.com",
      ]),
    ).toBeNull();
    expect(
      sanitizeExternalVerifierUrl("javascript:alert(1)", [
        "betstamp.com",
        "www.betstamp.com",
      ]),
    ).toBeNull();
    expect(
      sanitizeExternalVerifierUrl("https://betstamp.com.evil.com/profile", [
        "betstamp.com",
        "www.betstamp.com",
      ]),
    ).toBeNull();
    expect(
      sanitizeExternalVerifierUrl("https://user:pass@www.betstamp.com/profile", [
        "betstamp.com",
        "www.betstamp.com",
      ]),
    ).toBeNull();

    const env = {
      NEXT_PUBLIC_VERIFIER_PREDICTION_TRACKER_URL:
        "https://www.thepredictiontracker.com/prednfl.html",
      NEXT_PUBLIC_VERIFIER_BETSTAMP_URL:
        "https://www.betstamp.com/u/GalaxySportsEdge",
      NEXT_PUBLIC_VERIFIER_COVERS_URL: "https://evil.com/fake-covers",
      NEXT_PUBLIC_VERIFIER_PICKWATCH_URL: "http://nflpickwatch.com/bad-http",
    };

    const all = getExternalVerifiers(env);
    expect(all).toHaveLength(EXTERNAL_VERIFIER_CATALOG.length);

    const active = getActiveExternalVerifiers(env);
    expect(active.map((v) => v.id)).toEqual(["prediction-tracker", "betstamp"]);
    expect(active[0]?.profileUrl).toBe(
      "https://www.thepredictiontracker.com/prednfl.html",
    );
    expect(ExternalVerifiersPanel({ verifiers: active })).not.toBeNull();
  });

  it("enforces free_showcase_only lane on open social trackers", () => {
    const byId = Object.fromEntries(
      EXTERNAL_VERIFIER_CATALOG.map((entry) => [entry.id, entry]),
    );
    expect(byId["betstamp"]?.lane).toBe("free_showcase_only");
    expect(byId["betstamp"]?.hidesPicksUntilKickoff).toBe(false);
    expect(byId["action-network"]?.lane).toBe("free_showcase_only");
    expect(byId["action-network"]?.hidesPicksUntilKickoff).toBe(false);

    expect(byId["prediction-tracker"]?.hidesPicksUntilKickoff).toBe(true);
    expect(byId["cappers-monitor"]?.hidesPicksUntilKickoff).toBe(true);
    expect(byId["covers-king"]?.hidesPicksUntilKickoff).toBe(true);
  });

  it("builds valid UTM-tagged funnel URLs on www.galaxysportsedge.com", () => {
    const url = buildLeaderboardFunnelUrl("prediction_tracker");
    expect(url).toBe(
      "https://www.galaxysportsedge.com/record?utm_source=prediction_tracker&utm_medium=leaderboard&utm_campaign=verified_record",
    );
  });
});
