import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const REPO_ROOT = path.resolve(__dirname, "../../..");

describe("NFL & NBA hands-off automation workflow and runbook contracts", () => {
  it("declares valid awake-hours cron schedules with 1:1 guard matches and Node 20 pin", () => {
    const wfPath = path.join(REPO_ROOT, ".github/workflows/nfl-nba-hands-off-automation.yml");
    const raw = fs.readFileSync(wfPath, "utf8");

    expect(raw).not.toContain("\r\n");
    expect(raw).toContain('node-version: "20"');
    expect(raw).toContain("PUBLIC_PICKS_ENABLED: \"false\"");
    expect(raw).toContain("LIVE_BOARD: \"false\"");
    expect(raw).toContain("PUBLISH_LEDGER: \"false\"");

    const declared = [...raw.matchAll(/-\s*cron:\s*"([^"]+)"/g)].map((m) => m[1]!.trim());
    expect(declared.length).toBe(13);

    for (const expr of declared) {
      const [min, hour] = expr.split(/\s+/);
      const h = Number(hour);
      const m = Number(min);
      const hhmm = h * 100 + m;
      // Outside sacred Neon sleep window 08:30-12:30 UTC
      expect(hhmm >= 830 && hhmm < 1230).toBe(false);
    }

    const guards = [...raw.matchAll(/github\.event\.schedule\s*==\s*'([^']+)'/g)].map((m) =>
      m[1]!.trim(),
    );
    expect(guards.length).toBe(declared.length);
    for (const g of guards) {
      expect(declared).toContain(g);
    }
  });

  it("runbook points to generated CRON_MATRIX without stale raw Vercel cron literals", () => {
    const rbPath = path.join(REPO_ROOT, "docs/ops/NFL_NBA_HANDS_OFF_AUTOMATION_RUNBOOK.md");
    const txt = fs.readFileSync(rbPath, "utf8");
    expect(txt).not.toContain("\r\n");
    expect(txt).toContain("docs/ops/CRON_MATRIX.generated.md");
    expect(txt).toContain("scripts/ops/run_nfl_nba_hands_off_automation.py");
    expect(txt).toContain("scripts/ops/cron-matrix-from-vercel.mjs");
    expect(txt).toContain("scripts/ops/audit_cron_and_ml_service_hygiene.py");
  });
});
