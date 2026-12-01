// SportSQL read-only query guardrail over certified GSE stats views.

const FORBIDDEN_SQL = /\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|execute|pg_sleep)\b/i;

export const CERTIFIED_SPORTSQL_VIEWS = [
  'certified_nfl_games',
  'certified_nfl_player_stats',
  'certified_cfb_aq_scores',
] as const;

export function validateSportSqlQuery(sql: string): { ok: boolean; reason?: string } {
  const trimmed = sql.trim();
  if (!/^select\b/i.test(trimmed)) {
    return { ok: false, reason: 'Only SELECT queries are permitted in SportSQL.' };
  }
  if (trimmed.includes(';')) {
    return { ok: false, reason: 'Multi-statement SQL is prohibited.' };
  }
  if (FORBIDDEN_SQL.test(trimmed)) {
    return { ok: false, reason: 'Disallowed SQL keyword detected.' };
  }
  if (!/\blimit\s+\d+\b/i.test(trimmed)) {
    return { ok: false, reason: 'SportSQL queries must specify an explicit LIMIT <= 200.' };
  }
  return { ok: true };
}
