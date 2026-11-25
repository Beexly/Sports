/**
 * qb_epa_cpoe - trailing QB decomposed EPA (clean-pass + rush - sack drag) + CPOE
 * composite differential with Empirical-Bayes dropback shrinkage (`k = 180`),
 * `0.972` weekly recency decay, and `0.58x` backup-QB transition damping.
 *
 * NULL-NOT-NEUTRAL: requires >= 25 dropbacks per starter; returns `null` when
 * disabled (`QB_EPA_CPOE_ENABLED` default false) or under-sampled. MODEL_VERSION
 * untouched. Pure TypeScript, zero I/O.
 */

export const QB_EPA_CPOE_FLAG = "QB_EPA_CPOE_ENABLED";
export const MIN_QB_DROPBACKS = 25;
const EB_QB_PSEUDODROPBACKS = 180;
const WEEKLY_DECAY = 0.972;
const BACKUP_LOSS_DAMPING = 0.58;

export interface TrailingQbProfile {
  readonly teamId: string;
  readonly qbName: string;
  readonly dropbacks: number;
  readonly passEpaPerPlay: number;
  /** Completion percentage over expected in percentage points (e.g. +3.2 for +3.2%). */
  readonly cpoePctPoints: number;
  readonly rushEpaPerDropback?: number;
  readonly sackRate?: number;
  readonly weeksSinceAnchor?: number;
  readonly isShortSampleBackupSwitch?: boolean;
}

export interface QbEpaCpoeOptions {
  /** QB_EPA_CPOE_ENABLED. Default false. */
  readonly enabled?: boolean;
}

export interface QbCompositeBreakdown {
  readonly shrunkPassEpa: number;
  readonly shrunkCpoePts: number;
  readonly dakotaStyleCompositeEpa: number;
  readonly effectiveCompositePerDropback: number;
}

export interface QbEpaCpoeMatchupResult {
  readonly enabled: boolean;
  /** homeCompositePerDropback - awayCompositePerDropback. */
  readonly qbCompositeDiffPerDropback: number | null;
  readonly homeExpectedPointsDelta: number | null;
  readonly homeQb: QbCompositeBreakdown | null;
  readonly awayQb: QbCompositeBreakdown | null;
  readonly gaps: readonly string[];
}

function scoreSingleQb(qb: TrailingQbProfile): QbCompositeBreakdown {
  const wDecay = Math.pow(WEEKLY_DECAY, Math.max(0, qb.weeksSinceAnchor ?? 0));
  const effN = qb.dropbacks * wDecay;
  const shrunkEpa = (effN * qb.passEpaPerPlay) / (effN + EB_QB_PSEUDODROPBACKS);
  const shrunkCpoe = (effN * qb.cpoePctPoints) / (effN + 140);

  const rushBoost = Math.max(-0.06, Math.min(0.08, qb.rushEpaPerDropback ?? 0));
  const sackDrag = Math.max(0, (qb.sackRate ?? 0.068) - 0.068) * 0.85;
  // Canonical DAKOTA-style blend: EPA/play + 0.009 * CPOE_pct_pts + rush - excess sack drag
  const rawComposite = shrunkEpa + 0.009 * shrunkCpoe + 0.65 * rushBoost - sackDrag;
  const damp = qb.isShortSampleBackupSwitch && rawComposite < 0 ? BACKUP_LOSS_DAMPING : 1.0;

  return {
    shrunkPassEpa: Number(shrunkEpa.toFixed(4)),
    shrunkCpoePts: Number(shrunkCpoe.toFixed(3)),
    dakotaStyleCompositeEpa: Number(rawComposite.toFixed(4)),
    effectiveCompositePerDropback: Number((rawComposite * damp).toFixed(4)),
  };
}

export function computeQbEpaCpoeMatchup(
  homeQb: TrailingQbProfile,
  awayQb: TrailingQbProfile,
  options: QbEpaCpoeOptions = {},
): QbEpaCpoeMatchupResult {
  if (options.enabled !== true) {
    return {
      enabled: false,
      qbCompositeDiffPerDropback: null,
      homeExpectedPointsDelta: null,
      homeQb: null,
      awayQb: null,
      gaps: [`${QB_EPA_CPOE_FLAG} is off`],
    };
  }

  const gaps: string[] = [];
  if (homeQb.dropbacks < MIN_QB_DROPBACKS) {
    gaps.push(`home QB ${homeQb.qbName} (${homeQb.teamId}): dropbacks (${homeQb.dropbacks}) < ${MIN_QB_DROPBACKS}`);
  }
  if (awayQb.dropbacks < MIN_QB_DROPBACKS) {
    gaps.push(`away QB ${awayQb.qbName} (${awayQb.teamId}): dropbacks (${awayQb.dropbacks}) < ${MIN_QB_DROPBACKS}`);
  }
  if (gaps.length > 0) {
    return {
      enabled: true,
      qbCompositeDiffPerDropback: null,
      homeExpectedPointsDelta: null,
      homeQb: null,
      awayQb: null,
      gaps,
    };
  }

  const h = scoreSingleQb(homeQb);
  const a = scoreSingleQb(awayQb);
  const diff = Number((h.effectiveCompositePerDropback - a.effectiveCompositePerDropback).toFixed(4));
  const ptsDelta = Number((diff * 35).toFixed(3));

  return {
    enabled: true,
    qbCompositeDiffPerDropback: diff,
    homeExpectedPointsDelta: ptsDelta,
    homeQb: h,
    awayQb: a,
    gaps: [],
  };
}
