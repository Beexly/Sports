import { LIVE_SLATE_COACH_WRITEUPS } from "../../apps/web/lib/writeups/coach-writeup-engine";
import {
  fromCoachGameWriteup,
  fromMatchupHubItem,
  loadMatchupHubSnapshot,
  runBrandLockedContentStudio,
  type ContentStudioGameCardInput,
  type ContentStudioPipelineOutput,
} from "../../apps/web/lib/content-studio/pipeline";

function parseArgs(argv: readonly string[]): { maxCards: number; source: "all" | "coach" | "matchups" } {
  let maxCards = 5;
  let source: "all" | "coach" | "matchups" = "all";

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--max-cards" && argv[i + 1]) {
      const parsed = Number(argv[i + 1]);
      if (Number.isFinite(parsed) && parsed > 0) {
        maxCards = Math.min(50, Math.round(parsed));
      }
      i += 1;
    } else if (arg === "--source" && argv[i + 1]) {
      const raw = argv[i + 1];
      if (raw === "coach" || raw === "matchups" || raw === "all") {
        source = raw;
      }
      i += 1;
    }
  }

  return { maxCards, source };
}

async function main(): Promise<void> {
  const { maxCards, source } = parseArgs(process.argv.slice(2));
  const inputs: ContentStudioGameCardInput[] = [];

  if (source === "all" || source === "coach") {
    for (const writeup of LIVE_SLATE_COACH_WRITEUPS) {
      inputs.push(fromCoachGameWriteup(writeup));
    }
  }

  if (source === "all" || source === "matchups") {
    const snapshot = loadMatchupHubSnapshot();
    for (const game of snapshot.games) {
      inputs.push(fromMatchupHubItem(game));
    }
  }

  const selected = inputs.slice(0, maxCards);
  const results: ContentStudioPipelineOutput[] = [];
  for (const card of selected) {
    results.push(await runBrandLockedContentStudio(card));
  }

  const stagedVerified = results.filter((r) => r.stageStatus === "STAGED_VERIFIED").length;
  const blockedByScorer = results.filter((r) => r.stageStatus === "BLOCKED_BY_SCORER").length;

  const summary = {
    ok: true,
    source,
    maxCards,
    totalCards: results.length,
    stagedVerified,
    blockedByScorer,
    draftOnly: true,
    autoPostEnabled: false,
    cards: results.map((r) => ({
      id: r.id,
      matchup: r.matchup,
      stageStatus: r.stageStatus,
      convictionScore: r.narrative.convictionScore,
      doubleDashFree: r.narrative.doubleDashFree,
      hexHashFree: r.narrative.hexHashFree,
      violations: r.gateReport.violations,
      hallucinations: r.gateReport.hallucinations,
      headline: r.narrative.headline,
      paletteTokens: {
        canvasBg: r.visualSpec.canvasBg,
        accentEmber: r.visualSpec.accentEmber,
        verifyMint: r.visualSpec.verifyMint,
        allowGoldCasinoAccents: r.visualSpec.allowGoldCasinoAccents,
      },
    })),
  };

  process.stdout.write(`${JSON.stringify(summary, null, 2)}\n`);
}

main().catch((err) => {
  process.stderr.write(`run-content-studio-pipeline failed: ${String(err)}\n`);
  process.exit(1);
});
