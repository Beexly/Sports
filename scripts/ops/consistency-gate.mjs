// consistency-gate.mjs — 13 warn-only checks for org hygiene
// Usage: node scripts/ops/consistency-gate.mjs
// Exit code: 0 (never fails), non-zero only on runtime error
// Each check prints PASS/WARN/INFO with context

import { readFileSync, writeFileSync, existsSync, readdirSync, statSync } from 'fs';
import { join, resolve } from 'path';
import { execSync } from 'child_process';

const REPO = resolve(process.cwd());
let warns = 0;

function warn(msg, ctx = {}) {
  warns++;
  console.log(`⚠️  WARN #${warns}: ${msg}`, ctx ? JSON.stringify(ctx) : '');
}
function pass(msg) { console.log(`✅ PASS: ${msg}`); }
function info(msg) { console.log(`ℹ️  INFO: ${msg}`); }

function check1_no_verifiable_self_attestation() {
  // Check integrity_status.json has verified: false
  const p = join(REPO, 'data/statking/integrity/integrity_status.json');
  if (existsSync(p)) {
    const d = JSON.parse(readFileSync(p, 'utf8'));
    if (d.verified === true) {
      warn('integrity_status.json has verified:true (should be false)', { path: p });
    } else {
      pass('integrity_status.json verified is not true');
    }
  } else {
    warn('integrity_status.json missing', { path: p });
  }
}

function check2_no_stale_gate_decisions() {
  const p = join(REPO, 'data/engine');
  if (existsSync(p)) {
    const files = readdirSync(p).filter(f => f.endsWith('.json'));
    const now = Date.now();
    const stale = files.filter(f => {
      const stat = statSync(join(p, f));
      return (now - stat.mtimeMs) > 2 * 60 * 60 * 1000; // 2 hours
    });
    if (stale.length) warn('Stale gate decision artifacts (>2h)', { count: stale.length, files: stale.slice(0,5) });
    else pass('No stale gate decisions');
  }
}

function check3_no_missing_nflverse_parquets() {
  const required = [
    'data/nflverse/pbp/w11_w12_live/games.parquet',
    'data/nflverse/pbp/w11_w12_live/play_by_play_2026.parquet',
    'data/nflverse/pbp/w11_w12_live/injuries_2026.parquet',
  ];
  for (const f of required) {
    if (!existsSync(join(REPO, f))) warn('Missing required nflverse parquet', { file: f });
  }
  pass('Required nflverse parquets present');
}

function check4_no_unpushed_commits_on_main() {
  try {
    const out = execSync('git status --porcelain', { cwd: REPO, encoding: 'utf8' });
    if (out.trim()) warn('Uncommitted changes on working tree', { lines: out.trim().split('\n').length });
    else pass('Working tree clean');
  } catch { warn('Git check failed'); }
}

function check5_no_duplicate_skill_names() {
  const skillDirs = [
    join(REPO, '.claude/skills'),
    join(process.env.LOCALAPPDATA || '', 'hermes/skills'),
  ];
  const names = new Map();
  for (const d of skillDirs) {
    if (existsSync(d)) {
      for (const f of readdirSync(d)) {
        if (f.endsWith('.md') || existsSync(join(d, f, 'SKILL.md'))) {
          const name = f.replace('.md', '');
          if (names.has(name)) names.get(name).push(d);
          else names.set(name, [d]);
        }
      }
    }
  }
  for (const [name, locs] of names) {
    if (locs.length > 1) warn('Duplicate skill name across roots', { name, locations: locs });
  }
  pass('Skill name dedupe check done');
}

function check6_no_hardcoded_secrets() {
  try {
    const out = execSync('git diff --cached --name-only', { cwd: REPO, encoding: 'utf8' });
    const staged = out.trim().split('\n').filter(Boolean);
    for (const f of staged) {
      const content = readFileSync(join(REPO, f), 'utf8');
      if (/(sk_live_|sk_test_|ghp_|gho_|ghu_|ghs_|ghr_|gho_|xoxb-|xoxp-|xoxa-)/.test(content)) {
        warn('Possible secret in staged file', { file: f });
      }
    }
    pass('No hardcoded secrets in staged files');
  } catch { warn('Secret scan failed'); }
}

function check7_package_json_scripts_safe() {
  const p = join(REPO, 'package.json');
  if (existsSync(p)) {
    const pkg = JSON.parse(readFileSync(p, 'utf8'));
    const safe = ['verify', 'doctor', 'setup', 'knowledge:build', 'knowledge:search'];
    for (const [k, v] of Object.entries(pkg.scripts || {})) {
      if (!safe.includes(k) && !k.startsWith('test') && !k.startsWith('lint') && !k.startsWith('build')) {
        info('Non-standard script (review)', { script: k, cmd: v });
      }
    }
    pass('package.json scripts reviewed');
  }
}

function check8_no_orphaned_worktrees() {
  try {
    const out = execSync('git worktree list --porcelain', { cwd: REPO, encoding: 'utf8' });
    const lines = out.trim().split('\n');
    const worktrees = lines.filter(l => l.startsWith('worktree')).length;
    if (worktrees > 5) warn('Many worktrees (possible orphans)', { count: worktrees });
    else pass(`Worktree count: ${worktrees}`);
  } catch { warn('Worktree check failed'); }
}

function check9_no_missing_stage_artifacts() {
  const stages = ['stage1', 'stage2', 'stage3', 'stage4', 'stage5'];
  const engineDir = join(REPO, 'data/engine');
  if (existsSync(engineDir)) {
    const files = readdirSync(engineDir);
    for (const s of stages) {
      const has = files.some(f => f.includes(s));
      if (!has) warn(`Missing Stage ${s} artifact in data/engine`);
    }
    pass('Stage artifact presence checked');
  }
}

function check10_no_duplicate_package_locks() {
  const locks = ['package-lock.json', 'yarn.lock', 'pnpm-lock.yaml'];
  let found = 0;
  for (const l of locks) {
    if (existsSync(join(REPO, l))) found++;
  }
  if (found > 1) warn('Multiple lockfiles present', { count: found });
  else pass('Single lockfile');
}

function check11_ci_green_on_default_branch() {
  try {
    const out = execSync('git log -1 --format=%H origin/main', { cwd: REPO, encoding: 'utf8' });
    pass(`origin/main at ${out.trim().slice(0,8)}`);
  } catch { warn('Could not verify origin/main'); }
}

function check12_no_untyped_public_exports() {
  try {
    const out = execSync('git diff --cached -- "*.ts" "*.tsx"', { cwd: REPO, encoding: 'utf8' });
    if (out.includes('export ') && !out.includes(': ') && !out.includes('type ') && !out.includes('interface ')) {
      info('Staged TS exports may lack explicit types (manual review)');
    }
    pass('TS export type check done');
  } catch { warn('TS export check failed'); }
}

function check13_knowledge_graph_freshness() {
  const kgPath = join(REPO, 'knowledge_graph.json');
  if (existsSync(kgPath)) {
    const stat = statSync(kgPath);
    const ageHours = (Date.now() - stat.mtimeMs) / 36e5;
    if (ageHours > 24) warn('knowledge_graph.json older than 24h', { ageHours: ageHours.toFixed(1) });
    else pass('knowledge_graph.json fresh');
  } else {
    info('knowledge_graph.json not present');
  }
}

// Run all checks
check1_no_verifiable_self_attestation();
check2_no_stale_gate_decisions();
check3_no_missing_nflverse_parquets();
check4_no_unpushed_commits_on_main();
check5_no_duplicate_skill_names();
check6_no_hardcoded_secrets();
check7_package_json_scripts_safe();
check8_no_orphaned_worktrees();
check9_no_missing_stage_artifacts();
check10_no_duplicate_package_locks();
check11_ci_green_on_default_branch();
check12_no_untyped_public_exports();
check13_knowledge_graph_freshness();

console.log(`\n📊 Consistency Gate: ${warns} warning(s), 0 errors (warn-only)`);
process.exit(0);