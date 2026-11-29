/**
 * Replay the twin matcher over REAL production rows (read-only export) to prove
 * the deployed matcher pairs the LAFC duplicate and changes nothing else.
 *
 * Run: node node_modules/tsx/dist/cli.mjs scripts/ops/verify-twin-replay.ts <tsv>
 */
import { readFileSync } from "node:fs";
import { findTwinCandidate, type GameTwinCandidate } from "../../packages/ingestion-pipeline/src/game-identity.js";

type Row = {
  id: string;
  externalId: string;
  sportKey: string;
  homeTeamName: string;
  awayTeamName: string;
  commenceTime: Date;
};

const file = process.argv[2];
if (!file) throw new Error("usage: verify-twin-replay.ts <tsv export>");
const rows: Row[] = readFileSync(file, "utf-8")
  .split(/\r?\n/)
  .map((line) => line.split("|"))
  .filter((f) => f.length >= 6 && /^\d{4}-\d{2}-\d{2}T/.test(f[5] ?? ""))
  .map((f) => ({
    id: f[0]!,
    externalId: f[1]!,
    sportKey: f[2]!,
    awayTeamName: f[3]!,
    homeTeamName: f[4]!,
    commenceTime: new Date(`${f[5]}Z`),
  }));

const pairs: string[] = [];
for (let i = 0; i < rows.length; i++) {
  for (let j = i + 1; j < rows.length; j++) {
    const a = rows[i]!;
    const b = rows[j]!;
    if (a.sportKey !== b.sportKey) continue;
    const delta = Math.abs(a.commenceTime.getTime() - b.commenceTime.getTime());
    if (delta > 18 * 60 * 60 * 1000) continue;
    const span = delta;
    const candidate: GameTwinCandidate = {
      id: a.id,
      externalId: a.externalId,
      sportId: a.sportKey,
      homeTeamName: a.homeTeamName,
      awayTeamName: a.awayTeamName,
      commenceTime: a.commenceTime,
      mergedIntoGameId: null,
    };
    const match = findTwinCandidate([candidate], {
      sportId: b.sportKey,
      sportKey: b.sportKey,
      externalId: b.externalId,
      homeTeamName: b.homeTeamName,
      awayTeamName: b.awayTeamName,
      commenceTime: b.commenceTime,
    });
    if (match) {
      pairs.push(
        `${a.sportKey} | ${a.awayTeamName} @ ${a.homeTeamName} || ${b.awayTeamName} @ ${b.homeTeamName} | deltaMin=${Math.round(span / 60000)} | exact=${match.exact}`,
      );
    }
  }
}

console.log(`rows=${rows.length} twinPairs=${pairs.length}`);
for (const p of pairs) console.log(p);