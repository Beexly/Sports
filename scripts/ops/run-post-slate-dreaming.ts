import { runPostSlateDreamingConsolidation } from "../../apps/web/lib/dreaming/post-slate-consolidation";

function parseCliArgs(argv: readonly string[]): {
  sport: string;
  season: number;
  week?: number;
  window?: string;
  skipSleepGuard: boolean;
  dryRun: boolean;
  json: boolean;
} {
  let sport = "NFL";
  let season = 2026;
  let week: number | undefined;
  let window: string | undefined;
  let skipSleepGuard = false;
  let dryRun = false;
  let json = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]!;
    if (arg === "--sport" && argv[i + 1]) {
      sport = argv[i + 1]!;
      i += 1;
    } else if (arg === "--season" && argv[i + 1]) {
      const n = Number(argv[i + 1]);
      if (Number.isFinite(n)) season = n;
      i += 1;
    } else if (arg === "--week" && argv[i + 1]) {
      const n = Number(argv[i + 1]);
      if (Number.isFinite(n)) week = n;
      i += 1;
    } else if (arg === "--window" && argv[i + 1]) {
      window = argv[i + 1]!;
      i += 1;
    } else if (arg === "--skip-sleep-guard") {
      skipSleepGuard = true;
    } else if (arg === "--dry-run") {
      dryRun = true;
    } else if (arg === "--json") {
      json = true;
    }
  }

  return { sport, season, week, window, skipSleepGuard, dryRun, json };
}

async function main(): Promise<void> {
  const parsed = parseCliArgs(process.argv.slice(2));
  const result = await runPostSlateDreamingConsolidation({
    sport: parsed.sport,
    season: parsed.season,
    week: parsed.week,
    window: parsed.window,
    skipSleepGuard: parsed.skipSleepGuard,
    dryRun: parsed.dryRun,
  });

  if (parsed.json) {
    console.log(JSON.stringify(result, null, 2));
  } else {
    console.log("GSE Post-Slate Dreaming Consolidation");
    console.log(
      `Window: ${result.sport} ${result.season} week=${result.week ?? "all"} (${result.slateWindowKey})`,
    );
    console.log(
      `Settled: ${result.wins}-${result.losses}-${result.pushes} (${result.settledCount} total) | Brier=${result.brierScore ?? "n/a"} | ECE=${result.eceScore ?? "n/a"} | persistedToDb=${result.persistedToDb}`,
    );
    console.log(
      `Sealed baseline unchanged: ${result.sealedBaselineUnchanged} | artifacts=${result.artifactsConsumed.length}`,
    );
    console.log("--- Digest ---");
    console.log(result.compactDigestText);
  }
}

main().catch((err) => {
  console.error(
    "run-post-slate-dreaming FAILED:",
    err instanceof Error ? err.message : String(err),
  );
  process.exit(1);
});
