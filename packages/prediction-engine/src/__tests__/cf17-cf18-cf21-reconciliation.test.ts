import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  OFFICIAL_SEASON_LEDGER_OF_RECORD,
  STANDING_ROSTER_RULINGS_2026,
  evaluateGsiBiomechanicsAndTraumaOverlay,
  evaluateUnifiedCorpusAndBiomechanicsBridge,
} from "../nfl/unified-corpus-and-gsi-wiring-bridge.js";

const REPO_ROOT = resolve(__dirname, "../../../..");

describe("CF-17, CF-18 & CF-21 reconciliation and ring-fence invariants", () => {
  it("CF-18: tags historical archive as PRE_TURNAROUND_ARCHIVE_ONLY without voided Nov 5 62-23-1 citations and enforces non-clinical sports kinematics", () => {
    expect(OFFICIAL_SEASON_LEDGER_OF_RECORD.epochStatus).toBe("PRE_TURNAROUND_ARCHIVE_ONLY");
    expect(OFFICIAL_SEASON_LEDGER_OF_RECORD.liveStorefrontCitationAllowed).toBe(false);
    expect(OFFICIAL_SEASON_LEDGER_OF_RECORD.voidedHistoricalBatchPolicy).not.toContain("62-23-1");
    expect(OFFICIAL_SEASON_LEDGER_OF_RECORD.voidedHistoricalBatchPolicy).not.toContain("47-19-1");

    const overlay = evaluateGsiBiomechanicsAndTraumaOverlay({
      highAnkleSprainWeeksPostReturn: 1,
      hamstringGrade: 1,
      hoursSinceLastGame: 96,
    });
    expect(overlay.domainScope).toBe("NON_CLINICAL_SPORTS_KINEMATICS_ONLY");
    expect(overlay.clinicalDiagnosticClearancePermitted).toBe(false);
    expect("cteUnconditionedCohortLowerBoundRate" in overlay).toBe(false);
    expect("dynamicKickoffConcussionReductionPct" in overlay).toBe(false);
    expect(overlay.artificialTurfLowerExtremityLoadMultiplier).toBe(1.16);
    expect(overlay.circadianTravelRecoveryIndex).toBeGreaterThan(0.6);

    const bridgeOut = evaluateUnifiedCorpusAndBiomechanicsBridge({ marketAnchorProb: 0.53 });
    expect(bridgeOut.corpusCoverage.bookClassesWired).toContain(
      "SPORTS_WORKLOAD_KINEMATICS_BIOMECHANICS",
    );
    expect(STANDING_ROSTER_RULINGS_2026["Geno Smith"].team).toBe("NYJ");
    expect(STANDING_ROSTER_RULINGS_2026["Mike Evans"].team).toBe("SF");
  });

  it("CF-17 & CF-21: enforces pure GSE .opencodereview rules and hardened zero-secret cloud-stack compose", () => {
    const rule1 = readFileSync(resolve(REPO_ROOT, ".opencodereview/rule.json"), "utf8");
    const rule2 = readFileSync(resolve(REPO_ROOT, "config/opencodereview_rule.json"), "utf8");
    expect(rule1).toBe(rule2);
    const parsedRule = JSON.parse(rule1) as {
      rules: Array<{ path: string; rule: string; merge_system_rule: boolean }>;
    };
    expect(parsedRule.rules.length).toBeGreaterThanOrEqual(2);
    expect(parsedRule.rules.every((r) => typeof r.path === "string" && r.merge_system_rule === true)).toBe(true);
    expect(rule1).toContain("gse-gsi-clinical-ringfence-forbid");
    for (const banned of ["866.5830", "mmp13", "upte_clinical", "WolfPrimeV7"]) {
      expect(rule1.toLowerCase()).not.toContain(banned.toLowerCase());
    }

    const compose = readFileSync(resolve(REPO_ROOT, "infra/cloud-stack/docker-compose.yml"), "utf8");
    const envEx = readFileSync(resolve(REPO_ROOT, "infra/cloud-stack/.env.example"), "utf8");
    const nginxConf = readFileSync(resolve(REPO_ROOT, "infra/cloud-stack/nginx/gse-edge.conf"), "utf8");
    expect(compose).not.toContain("--token");
    expect(compose).not.toContain("redis-cli -a");
    expect(compose).toContain("TUNNEL_TOKEN: ${TUNNEL_TOKEN:?set TUNNEL_TOKEN}");
    expect(compose).toContain("TZ: UTC");
    expect(compose).toContain("GITEA__database__SCHEMA: ${GITEA_POSTGRES_SCHEMA:-gitea}");
    expect(compose).toContain("cloudflared\", \"tunnel\", \"--metrics\", \"127.0.0.1:2000\", \"ready");
    expect(envEx).toContain("TUNNEL_TOKEN=CHANGE_ME_CLOUDFLARE_TUNNEL_TOKEN");
    expect(nginxConf).toContain("map $time_iso8601 $gse_neon_sleep_active");
    expect(nginxConf).toContain("return 503");
  });
});
