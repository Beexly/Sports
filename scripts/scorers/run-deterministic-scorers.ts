import { LIVE_SLATE_COACH_WRITEUPS, type CoachGameWriteup } from "../../apps/web/lib/writeups/coach-writeup-engine";
import { scoreCalibrationAndRecordIntegrity } from "../../apps/web/lib/scorers/calibration-record-scorer";
import { scoreDfsAndLineupSchemas } from "../../apps/web/lib/scorers/dfs-lineup-schema-scorer";
import { scorePartnerCodeAndCtaRouting } from "../../apps/web/lib/scorers/partner-routing-scorer";
import {
  scoreWriteupAndSocialCandidate,
  type WriteupJudgeCandidate,
} from "../../apps/web/lib/scorers/writeup-judge-scorer";

function writeupToCandidate(w: CoachGameWriteup): WriteupJudgeCandidate {
  const parts: string[] = [
    w.matchup,
    w.paceOfPlay.notes,
    w.schemeMatchup.coverageShell,
    w.schemeMatchup.blitzRateVsPressureToSack,
    w.schemeMatchup.personnelTendencies,
    w.schemeMatchup.coachingEdge,
    w.schemeMatchup.notes,
    w.sideTotalCall.sideSelection,
    w.sideTotalCall.sideConfidence,
    w.sideTotalCall.totalSelection,
    w.sideTotalCall.totalConfidence,
    w.sideTotalCall.rationale,
    ...w.topProps.flatMap((p) => [
      p.playerName,
      p.propType,
      String(p.line),
      p.confidence,
      p.nEffTargetNotes,
    ]),
    w.correlatedSgpTicket.title,
    w.correlatedSgpTicket.correlationRationale,
    ...w.correlatedSgpTicket.legs.flatMap((l) => [l.description, l.confidence]),
    ...w.dfsStacks.gppStacks.map((g) => g.correlationTheme),
  ].filter((s): s is string => typeof s === "string" && s.length > 0);

  return {
    id: w.id,
    matchup: w.matchup,
    title: `${w.matchup} (${w.windowSlot})`,
    body: parts.join("\n"),
    surface: "writeup",
  };
}

async function main(): Promise<void> {
  const args = new Set(process.argv.slice(2));
  const verifyDb = args.has("--verify-db");
  const jsonOutput = args.has("--json");

  const [calibration, dfsSchema, partnerRouting] = await Promise.all([
    scoreCalibrationAndRecordIntegrity({ verifyDb }),
    Promise.resolve(scoreDfsAndLineupSchemas()),
    scorePartnerCodeAndCtaRouting({ includeSimulatedActiveEnv: true }),
  ]);

  const writeupResults = await Promise.all(
    LIVE_SLATE_COACH_WRITEUPS.map(async (w) => {
      const candidate = writeupToCandidate(w);
      const result = await scoreWriteupAndSocialCandidate(candidate, {
        allowConvictionNumbers: true,
      });
      return {
        id: w.id,
        matchup: w.matchup,
        ok: result.ok,
        verdict: result.verdict,
        mode: result.mode,
        violations: result.violations,
        hallucinations: result.hallucinations,
      };
    }),
  );

  const writeupViolations = writeupResults.flatMap((r) =>
    r.ok ? [] : r.violations.map((v) => `${r.id}:${v}`),
  );
  const writeupAuditOk = writeupResults.every((r) => r.ok);

  const overallOk =
    calibration.ok &&
    dfsSchema.ok &&
    partnerRouting.ok &&
    writeupAuditOk;

  const report = {
    ok: overallOk,
    verifyDb,
    scorers: {
      calibration_record_integrity: calibration,
      dfs_lineup_schema: dfsSchema,
      partner_code_and_cta_routing: partnerRouting,
      writeup_judge_live_slate: {
        ok: writeupAuditOk,
        scorer: "writeup_judge_live_slate",
        auditedCount: writeupResults.length,
        passedCount: writeupResults.filter((r) => r.ok).length,
        failedCount: writeupResults.filter((r) => !r.ok).length,
        violations: writeupViolations,
      },
    },
  };

  if (jsonOutput) {
    console.log(JSON.stringify(report, null, 2));
  } else {
    console.log("GSE Deterministic & Judge Scorers Summary");
    console.log(
      `[1] calibration_record_integrity: ${calibration.ok ? "PASS" : "FAIL"} | official=${calibration.summary.officialWlp} | clv=${calibration.summary.clvBackedSettled}/${calibration.summary.gateTarget} | baseline=${calibration.summary.sealedBaselineVerified ? "OK" : "FAIL"} | violations=${calibration.violations.length}`,
    );
    if (calibration.warnings.length > 0) {
      console.log(`    warnings: ${calibration.warnings.join(", ")}`);
    }
    if (calibration.violations.length > 0) {
      console.log(`    violations: ${calibration.violations.join(", ")}`);
    }

    console.log(
      `[2] dfs_lineup_schema: ${dfsSchema.ok ? "PASS" : "FAIL"} | classicSlates=${dfsSchema.summary.classicSlatesChecked} | min9Slot=$${dfsSchema.summary.minClassic9SlotSalary ?? "n/a"} | qb1Teams=${dfsSchema.summary.qb1TeamsChecked} | snaps=${dfsSchema.summary.snapRowsChecked} | lineups=${dfsSchema.summary.lineupGamesChecked} | tdRows=${dfsSchema.summary.tdRowsChecked}`,
    );
    if (dfsSchema.violations.length > 0) {
      console.log(`    violations: ${dfsSchema.violations.join(", ")}`);
    }

    console.log(
      `[3] partner_code_and_cta_routing: ${partnerRouting.ok ? "PASS" : "FAIL"} | operators=${partnerRouting.summary.totalOperatorsAudited} | darkLaunchFailClosed=${partnerRouting.summary.darkLaunchDefaultFailClosed} | simUrls=${partnerRouting.summary.simulatedActiveUrlsVerified} | routeChecks=${partnerRouting.summary.routeRedirectsVerified} | missingLiveEnv=${partnerRouting.missingLiveEnvVars.length}`,
    );
    if (partnerRouting.violations.length > 0) {
      console.log(`    violations: ${partnerRouting.violations.join(", ")}`);
    }

    console.log(
      `[4] writeup_judge_live_slate: ${writeupAuditOk ? "PASS" : "FAIL"} | audited=${writeupResults.length} | passed=${writeupResults.filter((r) => r.ok).length} | failed=${writeupResults.filter((r) => !r.ok).length}`,
    );
    if (writeupViolations.length > 0) {
      console.log(`    violations: ${writeupViolations.join(", ")}`);
    }

    console.log(`OVERALL: ${overallOk ? "PASS" : "FAIL"}`);
  }

  if (!overallOk) {
    process.exit(1);
  }
}

main().catch((err) => {
  console.error(
    "run-deterministic-scorers FAILED:",
    err instanceof Error ? err.message : String(err),
  );
  process.exit(1);
});
