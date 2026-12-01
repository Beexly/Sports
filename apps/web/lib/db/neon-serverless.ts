// Serverless Neon driver wrapper (@neondatabase/serverless + neon-for-agent-platforms pattern).
import { neon } from '@neondatabase/serverless';

export function createNeonQueryClient(databaseUrl = process.env.DATABASE_URL) {
  if (!databaseUrl) {
    throw new Error('DATABASE_URL is required for @neondatabase/serverless query execution.');
  }
  return neon(databaseUrl);
}

export async function fetchRecentGateDecisions(limit = 20) {
  const sql = createNeonQueryClient();
  return sql`
    SELECT "modelVersion", "evaluatedAt"
    FROM public.gate_decisions
    ORDER BY "evaluatedAt" DESC
    LIMIT ${limit}
  `;
}
