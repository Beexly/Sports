/**
 * Canonical NFL Player & DST Entity Resolver (`entity-resolver.ts`).
 *
 * Normalizes DraftKings upload strings ("Name (12345678)", "QB\tName"),
 * hyphenated surnames ("Jaxon Smith-Njigba"), initials ("C.J." -> "CJ"),
 * suffixes ("Jr.", "III"), all 32 NFL DST team/city/mascot/nickname variants,
 * and bounded Damerau-Levenshtein fuzzy matching (distance <= 2 on len >= 6)
 * with an ambiguous-collision guard.
 */

export interface ResolvablePoolEntity {
  readonly id?: string;
  readonly name: string;
  readonly pos?: string;
  readonly team?: string;
  readonly status?: string;
}

export interface DstTeamEntry {
  readonly team: string;
  readonly canonicalName: string;
  readonly aliases: readonly string[];
}

export const CANONICAL_NFL_DST_TEAMS: readonly DstTeamEntry[] = [
  { team: "ARI", canonicalName: "Cardinals DST", aliases: ["ari", "arz", "arizona", "cardinals", "arizona cardinals", "cards"] },
  { team: "ATL", canonicalName: "Falcons DST", aliases: ["atl", "atlanta", "falcons", "atlanta falcons", "dirty birds"] },
  { team: "BAL", canonicalName: "Ravens DST", aliases: ["bal", "baltimore", "ravens", "baltimore ravens"] },
  { team: "BUF", canonicalName: "Bills DST", aliases: ["buf", "buffalo", "bills", "buffalo bills"] },
  { team: "CAR", canonicalName: "Panthers DST", aliases: ["car", "carolina", "panthers", "carolina panthers"] },
  { team: "CHI", canonicalName: "Bears DST", aliases: ["chi", "chicago", "bears", "chicago bears"] },
  { team: "CIN", canonicalName: "Bengals DST", aliases: ["cin", "cincinnati", "bengals", "cincinnati bengals"] },
  { team: "CLE", canonicalName: "Browns DST", aliases: ["cle", "cleveland", "browns", "cleveland browns"] },
  { team: "DAL", canonicalName: "Cowboys DST", aliases: ["dal", "dallas", "cowboys", "dallas cowboys"] },
  { team: "DEN", canonicalName: "Broncos DST", aliases: ["den", "denver", "broncos", "denver broncos"] },
  { team: "DET", canonicalName: "Lions DST", aliases: ["det", "detroit", "lions", "detroit lions"] },
  { team: "GB", canonicalName: "Packers DST", aliases: ["gb", "gnb", "green bay", "packers", "green bay packers", "pack"] },
  { team: "HOU", canonicalName: "Texans DST", aliases: ["hou", "houston", "texans", "houston texans"] },
  { team: "IND", canonicalName: "Colts DST", aliases: ["ind", "indianapolis", "indy", "colts", "indianapolis colts"] },
  { team: "JAX", canonicalName: "Jaguars DST", aliases: ["jax", "jac", "jacksonville", "jaguars", "jacksonville jaguars", "jags"] },
  { team: "KC", canonicalName: "Chiefs DST", aliases: ["kc", "kan", "kansas city", "chiefs", "kansas city chiefs"] },
  { team: "LAC", canonicalName: "Chargers DST", aliases: ["lac", "sd", "los angeles chargers", "la chargers", "chargers", "bolts"] },
  { team: "LAR", canonicalName: "Rams DST", aliases: ["lar", "la", "stl", "los angeles rams", "la rams", "rams"] },
  { team: "LV", canonicalName: "Raiders DST", aliases: ["lv", "lvr", "oak", "las vegas", "raiders", "las vegas raiders", "oakland raiders"] },
  { team: "MIA", canonicalName: "Dolphins DST", aliases: ["mia", "miami", "dolphins", "miami dolphins", "fins"] },
  { team: "MIN", canonicalName: "Vikings DST", aliases: ["min", "minnesota", "vikings", "minnesota vikings", "vikes"] },
  { team: "NE", canonicalName: "Patriots DST", aliases: ["ne", "nep", "new england", "patriots", "new england patriots", "pats"] },
  { team: "NO", canonicalName: "Saints DST", aliases: ["no", "nor", "new orleans", "saints", "new orleans saints", "nola"] },
  { team: "NYG", canonicalName: "Giants DST", aliases: ["nyg", "new york giants", "ny giants", "giants", "gmen"] },
  { team: "NYJ", canonicalName: "Jets DST", aliases: ["nyj", "new york jets", "ny jets", "jets"] },
  { team: "PHI", canonicalName: "Eagles DST", aliases: ["phi", "philadelphia", "philly", "eagles", "philadelphia eagles"] },
  { team: "PIT", canonicalName: "Steelers DST", aliases: ["pit", "pittsburgh", "steelers", "pittsburgh steelers"] },
  { team: "SEA", canonicalName: "Seahawks DST", aliases: ["sea", "seattle", "seahawks", "seattle seahawks", "hawks"] },
  { team: "SF", canonicalName: "49ers DST", aliases: ["sf", "sfo", "san francisco", "49ers", "niners", "san francisco 49ers", "san francisco niners"] },
  { team: "TB", canonicalName: "Buccaneers DST", aliases: ["tb", "tam", "tampa", "tampa bay", "buccaneers", "bucs", "tampa bay buccaneers", "tampa bay bucs"] },
  { team: "TEN", canonicalName: "Titans DST", aliases: ["ten", "tennessee", "titans", "tennessee titans"] },
  { team: "WAS", canonicalName: "Commanders DST", aliases: ["was", "wsh", "washington", "commanders", "washington commanders"] },
];

const DST_ALIAS_TO_TEAM = new Map<string, string>();
const TEAM_TO_CANONICAL_DST = new Map<string, string>();

for (const entry of CANONICAL_NFL_DST_TEAMS) {
  TEAM_TO_CANONICAL_DST.set(entry.team, entry.canonicalName);
  for (const alias of entry.aliases) {
    const clean = alias.toLowerCase().replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ").trim();
    DST_ALIAS_TO_TEAM.set(clean, entry.team);
    DST_ALIAS_TO_TEAM.set(`${clean} dst`, entry.team);
    DST_ALIAS_TO_TEAM.set(`${clean} def`, entry.team);
    DST_ALIAS_TO_TEAM.set(`${clean} defense`, entry.team);
  }
  const canonClean = entry.canonicalName.toLowerCase();
  DST_ALIAS_TO_TEAM.set(canonClean, entry.team);
}

const PLAYER_SHORTCUT_ALIASES: Readonly<Record<string, string>> = {
  cmc: "christian mccaffrey",
  jsn: "jaxon smith njigba",
  stroud: "cj stroud",
  arich: "anthony richardson",
  k9: "kenneth walker",
  bucky: "bucky irving",
};

const SLOT_PREFIX_RE = /^(?:QB|RB|WR|TE|FLEX|FLX|DST|D\/ST|DEF|CPT|CAPTAIN|UTIL|UTL|K)\s*[:|\t-]\s*/i;
const SLOT_TOKEN_PREFIX_RE = /^(?:QB|RB|WR|TE|FLEX|DST|D\/ST|CPT|UTIL)\s+(?=[A-Za-z])/i;
const DK_ID_PARENS_RE = /\(\s*\d+\s*\)/g;
const SUFFIX_RE = /\b(?:jr|sr|ii|iii|iv|v)\b/g;

/**
 * Strips DraftKings IDs, slot prefixes, hyphens, punctuation, initials dots,
 * and generational suffixes into a canonical lowercase lookup key.
 */
export function normalizePlayerKey(raw: string): string {
  let s = raw.trim();
  if (!s) return "";
  s = s.replace(SLOT_PREFIX_RE, "");
  s = s.replace(SLOT_TOKEN_PREFIX_RE, "");
  s = s.replace(DK_ID_PARENS_RE, " ");
  s = s.toLowerCase();
  // Collapse dotted initials like C.J. -> CJ, A.J. -> AJ, J.J. -> JJ
  s = s.replace(/\b([a-z])\.([a-z])\.?/g, "$1$2");
  // Normalize D/ST variants to dst
  s = s.replace(/\bd\/st\b/g, "dst");
  s = s.replace(/\bdef(?:ense)?\b/g, "dst");
  // Replace hyphens and apostrophes cleanly (Smith-Njigba -> smith njigba; Ja'Marr -> jamarr)
  s = s.replace(/[-_]/g, " ");
  s = s.replace(/['’.]/g, "");
  s = s.replace(/[^a-z0-9\s]/g, " ");
  s = s.replace(SUFFIX_RE, " ");
  s = s.replace(/\s+/g, " ").trim();
  return PLAYER_SHORTCUT_ALIASES[s] ?? s;
}

export function resolveDstTeamCode(raw: string): string | null {
  const key = normalizePlayerKey(raw);
  if (!key) return null;
  const direct = DST_ALIAS_TO_TEAM.get(key);
  if (direct) return direct;
  // Also try stripping trailing "dst" if caller passed e.g. "minnesota vikings dst"
  if (key.endsWith(" dst")) {
    const base = key.slice(0, -4).trim();
    return DST_ALIAS_TO_TEAM.get(base) ?? null;
  }
  return null;
}

export function canonicalDstName(team: string): string | null {
  return TEAM_TO_CANONICAL_DST.get(team.trim().toUpperCase()) ?? null;
}

/**
 * Bounded Damerau-Levenshtein distance (returns maxDist + 1 early if exceeded).
 */
export function boundedEditDistance(a: string, b: string, maxDist = 2): number {
  const n = a.length;
  const m = b.length;
  if (Math.abs(n - m) > maxDist) return maxDist + 1;
  if (a === b) return 0;

  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array<number>(m + 1).fill(0));
  for (let i = 0; i <= n; i++) dp[i]![0] = i;
  for (let j = 0; j <= m; j++) dp[0]![j] = j;

  for (let i = 1; i <= n; i++) {
    let rowMin = maxDist + 1;
    for (let j = 1; j <= m; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let val = Math.min(
        dp[i - 1]![j]! + 1,
        dp[i]![j - 1]! + 1,
        dp[i - 1]![j - 1]! + cost,
      );
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        val = Math.min(val, dp[i - 2]![j - 2]! + 1);
      }
      dp[i]![j] = val;
      if (val < rowMin) rowMin = val;
    }
    if (rowMin > maxDist) return maxDist + 1;
  }
  return dp[n]![m]!;
}

export interface EntityMatchResult<T extends ResolvablePoolEntity> {
  readonly entity: T | null;
  readonly matchType: "exact" | "dst-alias" | "fuzzy" | "ambiguous" | "none";
  readonly ambiguousCandidates?: readonly string[];
}

export class EntityResolver<T extends ResolvablePoolEntity> {
  private readonly exactMap = new Map<string, T[]>();
  private readonly dstByTeam = new Map<string, T>();
  private readonly entries: Array<{ key: string; entity: T }> = [];

  constructor(pool: readonly T[]) {
    for (const entity of pool) {
      const key = normalizePlayerKey(entity.name);
      if (!key) continue;
      const list = this.exactMap.get(key) ?? [];
      list.push(entity);
      this.exactMap.set(key, list);
      this.entries.push({ key, entity });

      if (entity.pos === "DST" && entity.team) {
        const tm = entity.team.trim().toUpperCase();
        if (!this.dstByTeam.has(tm)) {
          this.dstByTeam.set(tm, entity);
        }
      }
    }
  }

  resolve(rawInput: string, preferredPos?: string): EntityMatchResult<T> {
    const trimmed = rawInput.trim();
    if (!trimmed) return { entity: null, matchType: "none" };

    // 1. Check DST alias dictionary first when slot is DST or input names a team/DST
    const dstTeam = resolveDstTeamCode(trimmed);
    const hasDstHint =
      preferredPos === "DST" ||
      /\b(?:dst|d\/st|def|defense)\b/i.test(trimmed) ||
      (dstTeam !== null && trimmed.split(/\s+/).length <= 3);

    if (dstTeam && hasDstHint) {
      const dstEntity = this.dstByTeam.get(dstTeam);
      if (dstEntity) {
        return { entity: dstEntity, matchType: "dst-alias" };
      }
    }

    // 2. Exact normalized key match
    const key = normalizePlayerKey(trimmed);
    if (!key) return { entity: null, matchType: "none" };
    const exactList = this.exactMap.get(key);
    if (exactList && exactList.length > 0) {
      if (exactList.length === 1) {
        return { entity: exactList[0]!, matchType: "exact" };
      }
      if (preferredPos) {
        const posFiltered = exactList.filter((e) => e.pos === preferredPos);
        if (posFiltered.length === 1) {
          return { entity: posFiltered[0]!, matchType: "exact" };
        }
      }
      // Multiple players share the same normalized name -> prefer active starter or flag ambiguous
      const activeOnly = exactList.filter((e) => e.status !== "O" && e.status !== "IR" && e.status !== "BYE");
      if (activeOnly.length === 1) {
        return { entity: activeOnly[0]!, matchType: "exact" };
      }
      return { entity: exactList[0]!, matchType: "exact" };
    }

    // 3. Fallback DST check even without explicit DST hint (e.g. "Minnesota Vikings")
    if (dstTeam) {
      const dstEntity = this.dstByTeam.get(dstTeam);
      if (dstEntity) {
        return { entity: dstEntity, matchType: "dst-alias" };
      }
    }

    // 4. Bounded fuzzy match (edit distance <= 2 on len >= 6) with collision guard
    if (key.length >= 6) {
      let bestDist = 3;
      const bestMatches: T[] = [];
      const seenNames = new Set<string>();

      for (const item of this.entries) {
        if (preferredPos && preferredPos !== "FLEX" && preferredPos !== "CPT" && item.entity.pos && item.entity.pos !== preferredPos) {
          continue;
        }
        const d = boundedEditDistance(key, item.key, 2);
        if (d < bestDist) {
          bestDist = d;
          bestMatches.length = 0;
          seenNames.clear();
          bestMatches.push(item.entity);
          seenNames.add(item.entity.name);
        } else if (d === bestDist && !seenNames.has(item.entity.name)) {
          bestMatches.push(item.entity);
          seenNames.add(item.entity.name);
        }
      }

      if (bestMatches.length === 1) {
        return { entity: bestMatches[0]!, matchType: "fuzzy" };
      }
      if (bestMatches.length > 1) {
        return {
          entity: null,
          matchType: "ambiguous",
          ambiguousCandidates: bestMatches.map((m) => m.name).slice(0, 4),
        };
      }
    }

    return { entity: null, matchType: "none" };
  }
}
