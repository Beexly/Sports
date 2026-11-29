/**
 * apps/web/app/api/engine/connected-workflow/route.ts
 *
 * Next.js App Router GET endpoint exposing the cryptographically verified
 * 6-Stage Connected Game Workflow, Live Books & PDFs Executable Engine,
 * 87-Domain TypeScript Engine telemetry, and 39-Subpackage Python Intelligence telemetry.
 */

import { NextResponse } from "next/server";
import { loadVerifiedConnectedWorkflowBundle } from "../../../../lib/engine/connected-workflow-loader";
import { loadVerifiedWeek12SovereignSlate } from "../../../../lib/slate/sovereign-week12-loader";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const payload = loadVerifiedConnectedWorkflowBundle();
    const week12Sovereign = loadVerifiedWeek12SovereignSlate();
    const publicReceipt = week12Sovereign?.execution_receipt
      ? {
          schema: week12Sovereign.execution_receipt.schema,
          engine_version: week12Sovereign.execution_receipt.engine_version,
          season: week12Sovereign.execution_receipt.season,
          week: week12Sovereign.execution_receipt.week,
          primary_matchup: payload.matchup || week12Sovereign.execution_receipt.primary_matchup,
          gates_1_to_5_pass: week12Sovereign.execution_receipt.gates_1_to_5_pass,
          kernels_invoked_count: week12Sovereign.execution_receipt.kernels_invoked_count,
          equations_verified_count: week12Sovereign.execution_receipt.equations_verified_count,
          stage0_exclusions_count: week12Sovereign.execution_receipt.stage0_exclusions_count,
          receipt_sha256: week12Sovereign.execution_receipt.receipt_sha256,
        }
      : null;
    return NextResponse.json(
      {
        ...payload,
        week12SovereignExecutionReceipt: publicReceipt,
      },
      { status: 200 },
    );
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    return NextResponse.json(
      {
        status: "CONNECTED_WORKFLOW_ERROR",
        error: message,
      },
      { status: 500 },
    );
  }
}
