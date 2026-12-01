// /parlay-mri bet-slip re-pricer (/ev analytical lane only, F-6 affiliate-free).
import { deVigTwoWay } from '../../../../packages/data-ingestion/src/propline-intake';

export interface ParlayLegInput {
  marketId: string;
  side: 'over' | 'under';
  slipOdds: number;
  sharpOverOdds: number;
  sharpUnderOdds: number;
}

export interface ParlayMriSummary {
  legFairProbs: number[];
  independentFairProb: number;
  fairDecimalOdds: number;
  slipDecimalOdds: number;
  expectedValuePct: number;
}

function americanToDecimal(odds: number): number {
  return odds > 0 ? 1 + odds / 100 : 1 + 100 / Math.abs(odds);
}

export function analyzeParlayMri(legs: ParlayLegInput[]): ParlayMriSummary {
  if (legs.length === 0) {
    throw new Error('At least one parlay leg is required.');
  }
  const legFairProbs = legs.map((leg) => {
    const fair = deVigTwoWay(leg.sharpOverOdds, leg.sharpUnderOdds);
    return leg.side === 'over' ? fair.over : fair.under;
  });
  const independentFairProb = legFairProbs.reduce((acc, p) => acc * p, 1);
  const fairDecimalOdds = 1 / independentFairProb;
  const slipDecimalOdds = legs.reduce((acc, l) => acc * americanToDecimal(l.slipOdds), 1);
  const expectedValuePct = (independentFairProb * slipDecimalOdds - 1) * 100;
  return {
    legFairProbs,
    independentFairProb,
    fairDecimalOdds,
    slipDecimalOdds,
    expectedValuePct: Math.round(expectedValuePct * 100) / 100,
  };
}
