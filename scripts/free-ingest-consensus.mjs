/**
 * Pure ESM helpers for free-first NCAA cross-source consensus with safe
 * prior-completed-date fallback.
 *
 * Fail-closed guarantee:
 * - Any disagreement (`conflicts > 0`) ALWAYS returns `ok: false` immediately
 *   and NEVER triggers prior-date fallback.
 * - Falls back to up to `maxFallbackDays` prior dates ONLY when an early-day
 *   slate has `confirmed === 0 && conflicts === 0 && pending > 0`.
 */

export function shiftIsoDate(isoDate, daysBack) {
  const m = String(isoDate ?? "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) {
    throw new Error(`Invalid ISO date: ${isoDate}`);
  }
  const ts = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]) - daysBack);
  return new Date(ts).toISOString().slice(0, 10);
}

export async function resolveNcaaConsensusWithFallback(
  label,
  espnSport,
  henrygdPath,
  deps,
  { maxFallbackDays = 3 } = {},
) {
  const henryRaw = await deps.fetchHenrygd(henrygdPath);
  const henry = henryRaw.map(deps.toComparableFromHenrygd);
  const completed = henry.filter((g) => g.completed && g.date);

  if (completed.length === 0) {
    return {
      ok: true,
      skipped: true,
      label,
      modalDate: null,
      usedFallbackDate: null,
      espnCount: 0,
      henryCount: henry.length,
      agreements: [],
      summary: { confirmed: 0, conflicts: 0, pending: 0 },
    };
  }

  const counts = {};
  for (const g of completed) {
    counts[g.date] = (counts[g.date] ?? 0) + 1;
  }
  const modalDate = Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0];

  const espnRaw = await deps.fetchEspn(espnSport, { dates: modalDate.replaceAll("-", "") });
  const espn = espnRaw.map(deps.toComparableFromEspn).filter(Boolean);
  const report = deps.crossCheck(espn, henry);

  if (report.summary.conflicts > 0) {
    return {
      ok: false,
      skipped: false,
      label,
      modalDate,
      usedFallbackDate: null,
      espnCount: espn.length,
      henryCount: henry.length,
      agreements: report.agreements ?? [],
      summary: report.summary,
    };
  }

  if (report.summary.confirmed > 0) {
    return {
      ok: true,
      skipped: false,
      label,
      modalDate,
      usedFallbackDate: null,
      espnCount: espn.length,
      henryCount: henry.length,
      agreements: report.agreements ?? [],
      summary: report.summary,
    };
  }

  if (report.summary.pending > 0) {
    for (let offset = 1; offset <= maxFallbackDays; offset += 1) {
      const prevDate = shiftIsoDate(modalDate, offset);
      let prevHenryRaw;
      try {
        prevHenryRaw = await deps.fetchHenrygd(deps.datedPath(henrygdPath, prevDate));
      } catch {
        continue;
      }
      const prevHenry = prevHenryRaw.map(deps.toComparableFromHenrygd);
      if (prevHenry.filter((g) => g.completed).length === 0) {
        continue;
      }
      const prevEspnRaw = await deps.fetchEspn(espnSport, {
        dates: prevDate.replaceAll("-", ""),
      });
      const prevEspn = prevEspnRaw.map(deps.toComparableFromEspn).filter(Boolean);
      const prevReport = deps.crossCheck(prevEspn, prevHenry);
      if (prevReport.summary.conflicts > 0) {
        return {
          ok: false,
          skipped: false,
          label,
          modalDate,
          usedFallbackDate: prevDate,
          espnCount: prevEspn.length,
          henryCount: prevHenry.length,
          agreements: prevReport.agreements ?? [],
          summary: prevReport.summary,
        };
      }
      if (prevReport.summary.confirmed > 0) {
        return {
          ok: true,
          skipped: false,
          label,
          modalDate,
          usedFallbackDate: prevDate,
          espnCount: prevEspn.length,
          henryCount: prevHenry.length,
          agreements: prevReport.agreements ?? [],
          summary: prevReport.summary,
        };
      }
    }
  }

  return {
    ok: false,
    skipped: false,
    label,
    modalDate,
    usedFallbackDate: null,
    espnCount: espn.length,
    henryCount: henry.length,
    agreements: report.agreements ?? [],
    summary: report.summary,
  };
}
