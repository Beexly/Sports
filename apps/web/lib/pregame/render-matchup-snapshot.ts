// apps/web/lib/pregame/render-matchup-snapshot.ts
// HTML card renderer for MatchupSnapshot
// Pure presentation — no logic, no data fetching

import { MatchupSnapshot } from './matchup-snapshot';

export function renderMatchupSnapshot(snapshot: MatchupSnapshot, options: { compact?: boolean } = {}): string {
  const { compact = false } = options;
  const { away, home, week, season, kickoff, stadium, roof, surface, weather, confirmedQb1, keyInjuries, market, teamEpa, projectedPace, model, lineage } = snapshot;

  const kickoffDate = new Date(kickoff);
  const kickoffStr = kickoffDate.toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' });

  const spreadStr = market.spread > 0 ? `+${market.spread}` : `${market.spread}`;
  const awayMlStr = market.awayMl > 0 ? `+${market.awayMl}` : `${market.awayMl}`;
  const homeMlStr = market.homeMl > 0 ? `+${market.homeMl}` : `${market.homeMl}`;

  const injuriesHtml = (side: 'away' | 'home') => {
    const arr = keyInjuries[side];
    if (!arr.length) return '<span class="text-muted">None reported</span>';
    return arr.map(i => `<span class="injury-badge">${i.player} (${i.position}) — ${i.status}</span>`).join(' ');
  };

  const epaRow = (label: string, awayVal: number, homeVal: number, higherBetter = true) => {
    const awayColor = (awayVal > homeVal) === higherBetter ? 'text-success' : 'text-danger';
    const homeColor = (homeVal > awayVal) === higherBetter ? 'text-success' : 'text-danger';
    return `
      <tr>
        <td class="label">${label}</td>
        <td class="${awayColor}">${awayVal.toFixed(3)}</td>
        <td class="${homeColor}">${homeVal.toFixed(3)}</td>
      </tr>
    `;
  };

  return `
<div class="matchup-snapshot ${compact ? 'compact' : ''}" data-matchup="${away}@${home}">
  <header class="snapshot-header">
    <h2>${away} @ ${home} — Week ${week}, ${season}</h2>
    <div class="meta">
      <span class="kickoff">🕐 ${kickoffStr}</span>
      <span class="venue">🏟️ ${stadium} (${roof}, ${surface})</span>
      ${weather ? `<span class="weather">🌤️ ${weather.tempF}°F, ${weather.windMph}mph wind, ${weather.precipPct}% precip</span>` : ''}
    </div>
  </header>

  <section class="snapshot-section qb-section">
    <h3>Confirmed QB1</h3>
    <div class="qb-row">
      <div class="team away">${away}: <strong>${confirmedQb1.away}</strong></div>
      <div class="team home">${home}: <strong>${confirmedQb1.home}</strong></div>
    </div>
  </section>

  <section class="snapshot-section injuries-section">
    <h3>Key Injuries (OUT/DOUBTFUL)</h3>
    <div class="injury-row">
      <div class="team away">${away}: ${injuriesHtml('away')}</div>
      <div class="team home">${home}: ${injuriesHtml('home')}</div>
    </div>
  </section>

  <section class="snapshot-section market-section">
    <h3>Market Consensus (${market.source})</h3>
    <div class="market-grid">
      <div class="market-item"><span class="label">Spread</span><strong>${home} ${spreadStr}</strong></div>
      <div class="market-item"><span class="label">Total</span><strong>${market.total}</strong></div>
      <div class="market-item"><span class="label">ML</span><strong>${away} ${awayMlStr} / ${home} ${homeMlStr}</strong></div>
      <div class="market-item"><span class="label">As of</span>${new Date(market.timestamp).toLocaleTimeString()}</div>
    </div>
  </section>

  <section class="snapshot-section epa-section">
    <h3>Team-Season EPA Baselines (through W${teamEpa.away.throughWeek})</h3>
    <table class="epa-table">
      <thead><tr><th></th><th>${away}</th><th>${home}</th></tr></thead>
      <tbody>
        ${epaRow('Off EPA/Play', teamEpa.away.offEpaPerPlay, teamEpa.home.offEpaPerPlay)}
        ${epaRow('Def EPA/Play Allowed', teamEpa.away.defEpaPerPlayAllowed, teamEpa.home.defEpaPerPlayAllowed, false)}
        ${epaRow('Pass Off EPA', teamEpa.away.passOffEpa, teamEpa.home.passOffEpa)}
        ${epaRow('Rush Off EPA', teamEpa.away.rushOffEpa, teamEpa.home.rushOffEpa)}
        ${epaRow('Pass Def EPA Allowed', teamEpa.away.passDefEpaAllowed, teamEpa.home.passDefEpaAllowed, false)}
        ${epaRow('Rush Def EPA Allowed', teamEpa.away.rushDefEpaAllowed, teamEpa.home.rushDefEpaAllowed, false)}
        ${epaRow('Early-Down Run Rate', teamEpa.away.earlyDownRunRate, teamEpa.home.earlyDownRunRate)}
        ${epaRow('Neutral Pass Rate', teamEpa.away.neutralPassRate, teamEpa.home.neutralPassRate)}
        ${epaRow('RZ TD Rate', teamEpa.away.rzTdRate, teamEpa.home.rzTdRate)}
      </tbody>
    </table>
    <div class="epa-meta">Games: ${away} ${teamEpa.away.games} | ${home} ${teamEpa.home.games}</div>
  </section>

  <section class="snapshot-section pace-section">
    <h3>Pace Projection</h3>
    <div class="pace-grid">
      <div><span class="label">Total Plays</span><strong>${projectedPace.totalPlays}</strong></div>
      <div><span class="label">Sec/Play</span><strong>${projectedPace.secondsPerPlay}</strong></div>
      <div><span class="label">${away} Run%</span><strong>${(projectedPace.awayRunRate * 100).toFixed(1)}%</strong></div>
      <div><span class="label">${home} Run%</span><strong>${(projectedPace.homeRunRate * 100).toFixed(1)}%</strong></div>
    </div>
  </section>

  <section class="snapshot-section model-section">
    <h3>Model Probabilities</h3>
    <div class="model-grid">
      <div class="model-item"><span class="label">${away} Win</span><strong>${(model.awayWinProb * 100).toFixed(1)}%</strong></div>
      <div class="model-item"><span class="label">${home} Win</span><strong>${(model.homeWinProb * 100).toFixed(1)}%</strong></div>
      <div class="model-item"><span class="label">Over ${market.total}</span><strong>${(model.overProb * 100).toFixed(1)}%</strong></div>
      <div class="model-item"><span class="label">${away} Cover</span><strong>${(model.awayCoverProb * 100).toFixed(1)}%</strong></div>
      <div class="model-item"><span class="label">${home} Cover</span><strong>${(model.homeCoverProb * 100).toFixed(1)}%</strong></div>
    </div>
  </section>

  <footer class="snapshot-footer">
    <span class="lineage">Built: ${new Date(lineage.builtAt).toLocaleString()} by ${lineage.builtBy}</span>
    <span class="sources">Sources: ${lineage.sources.join(', ')}</span>
  </footer>
</div>
  `.trim();
}