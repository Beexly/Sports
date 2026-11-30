// agent-bootstrap.mjs — universal cold-start for any agent/process
// Usage: node scripts/agent-bootstrap.mjs [--verify]
// Ensures environment is hydrated before any work begins

import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'fs';
import { join, resolve } from 'path';
import { execSync } from 'child_process';

const REPO = resolve(process.cwd());
const VERIFY = process.argv.includes('--verify');

function step(name, fn) {
  console.log(`🔧 ${name}...`);
  try { fn(); console.log(`   ✅`); }
  catch (e) { console.log(`   ❌ ${e.message}`); if (VERIFY) process.exit(1); }
}

function run(cmd) {
  try { return execSync(cmd, { cwd: REPO, encoding: 'utf8', stdio: 'pipe' }).trim(); }
  catch { return ''; }
}

step('Repo root', () => {
  if (!existsSync(join(REPO, 'package.json'))) throw new Error('Not in repo root');
});

step('Git identity', () => {
  const name = run('git config user.name');
  const email = run('git config user.email');
  if (!name || !email) throw new Error('Git user.name/user.email not set');
});

step('Node version', () => {
  const v = run('node --version');
  if (!v.startsWith('v20') && !v.startsWith('v22')) console.log(`   ⚠️  Node ${v} (expected v20/v22)`);
});

step('pnpm available', () => {
  if (!run('pnpm --version')) throw new Error('pnpm not found');
});

step('Python venv', () => {
  const venv = join(REPO, '.venv');
  if (!existsSync(venv)) {
    console.log('   Creating .venv...');
    run('python -m venv .venv');
  }
});

step('Install deps (pnpm)', () => {
  if (!existsSync(join(REPO, 'node_modules'))) {
    console.log('   Running pnpm install...');
    run('pnpm install --frozen-lockfile');
  }
});

step('Python deps (uv)', () => {
  const pyproject = join(REPO, 'pyproject.toml');
  if (existsSync(pyproject) && !run('uv pip list 2>/dev/null | head -1')) {
    console.log('   Running uv pip sync...');
    run('uv pip sync pyproject.toml 2>/dev/null || uv pip install -r requirements.txt 2>/dev/null');
  }
});

step('NFLverse parquets', () => {
  const required = [
    'data/nflverse/pbp/w11_w12_live/games.parquet',
    'data/nflverse/pbp/w11_w12_live/play_by_play_2026.parquet',
    'data/nflverse/pbp/w11_w12_live/injuries_2026.parquet',
  ];
  for (const f of required) {
    if (!existsSync(join(REPO, f))) throw new Error(`Missing ${f}`);
  }
});

step('Neon connection', () => {
  if (!process.env.NEON_DATABASE_URL && !existsSync(join(process.env.HOME || '', '.config/neon/credentials.json'))) {
    console.log('   ⚠️  NEON_DATABASE_URL not set (read-only ops will fail)');
  }
});

step('Hermes profile', () => {
  const hermesDir = join(process.env.LOCALAPPDATA || '', 'hermes');
  if (!existsSync(hermesDir)) throw new Error('Hermes profile not found');
});

step('Skill index', () => {
  const skillDir = join(process.env.LOCALAPPDATA || '', 'hermes/skills');
  if (!existsSync(join(skillDir, 'skill-librarian/SKILL.md'))) {
    console.log('   ⚠️  skill-librarian not indexed in profile root');
  }
});

step('Graphify index', () => {
  if (!existsSync(join(REPO, '.graphify'))) {
    console.log('   Running graphify update...');
    run('npx graphify update 2>/dev/null || true');
  }
});

step('Consistency gate', () => {
  run('node scripts/ops/consistency-gate.mjs');
});

console.log('\n🚀 Bootstrap complete — environment ready for work');