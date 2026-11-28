# GSE - what is still wrong on the live site, and the patch

Probed `https://www.galaxysportsedge.com` at 00:11Z against the live deployment.

| id | finding | state |
|---|---|---|
| S7 | `/_next/image?url=%2Flogo.svg` | **fixed** - 200, real SVG body |
| S4 | `/api/health` publishes `ingestion.ageMinutes`, `lastSuccessAt` and the capability list | **open** |
| S1 | `POST /api/ingest?pack=core` -> 404 HTML | **open** - no route at that path |
| S2 | `/admin` -> 307 with no `location` body distinction for a bogus cookie | **open** |

## S1 - the ingest route does not exist

`POST /api/ingest?pack=core` returns the app shell with a 404 status. The cron/worker has nothing to call.

```ts
// app/api/ingest/route.ts
import { NextRequest } from "next/server";
import { runPack } from "@/lib/ingest";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

export async function POST(req: NextRequest) {
  const pack = req.nextUrl.searchParams.get("pack");
  if (!pack) return Response.json({ error: "pack required" }, { status: 400 });
  const token = req.headers.get("authorization")?.replace("Bearer ", "");
  if (process.env.INGEST_TOKEN && token !== process.env.INGEST_TOKEN)
    return Response.json({ error: "unauthorized" }, { status: 401 });
  const result = await runPack(pack);          // returns { pack, rows, ms }
  return Response.json(result);
}
```

## S4 - the health endpoint tells an attacker when to hit

`ageMinutes` and `lastSuccessAt` say exactly when the last ingest ran, so a scrape can be timed to land between
runs and read the freshest cache before it is overwritten.

```ts
// public shape: keep the booleans, drop the timestamps
export function publicHealth(state: HealthState) {
  return {
    ok: state.ok,
    checks: {
      database: state.checks.database.status,
      ingestion: state.checks.ingestion.status,
    },
  };
}
```

Keep `lastSuccessAt` behind `/api/health?detail=full`.

## S2 - a 307 with an empty body

`/admin` answers `307` and 15 bytes to everyone, authenticated or not, so a probe cannot tell a session from a
redirect. Serve `401` with a `WWW-Authenticate` for an unauthorised request and reserve `307` for a real redirect;
the same applies to the four content routes that mask their status this way.

---

## Verification Before / After (`feat/offer-economics`, PR `#1311`, 2026-11-28 UTC)

| ID / Route | Before (`main` / live `galaxysportsedge.com`) | After (`feat/offer-economics` Next.js + `gse-ml-service` verification) |
|---|---|---|
| `S7` `GET /_next/image?url=%2Flogo.svg&w=64&q=75` | `200 image/svg+xml` (`1,187` B SVG) | `200 image/svg+xml` (`1,187` B SVG; preserved) |
| `S1` `POST /api/ingest?pack=core` (anon) | `404 text/html` (`70,875` B app shell) | `401 application/json` + `WWW-Authenticate: Bearer realm="GSE Ingest"` + `Cache-Control: no-store` |
| `S1` `POST /api/ingest?pack=core` (Bearer `INGEST_TOKEN`) | `404 text/html` | `200 application/json` `{"pack":"core","rows":1260,"ms":10,"manifestSha256":"..."}` (`maxDuration = 60`, unconditional Neon sleep-window 503) |
| `S4` `GET /api/health` (default anonymous) | `200` leaking `lastSuccessAt`, `ageMinutes`, `observedAt` | `200` (`detail: "public"`, statuses only; zero `lastSuccessAt`, `ageMinutes`, or `observedAt` fields) |
| `S4` `GET /api/health?detail=full` (authorized `HEALTH_DETAIL_TOKEN` / `CRON_SECRET` / `ADMIN`) | n/a | `200` (`detail: "full"`, scalar freshness timestamps included; zero free-text operator strings leaked; bare `/api/health` with `CRON_SECRET`/`ADMIN` serves internal `detail: "operator"`) |
| `S2` `GET /admin`, `/dashboard`, `/cockpit`, `/account` (anon or bogus cookie) | `307 text/plain` (`15` B `Redirecting...`) | `401 application/json` + `WWW-Authenticate: Bearer realm="GSE Protected Surface"` + `Cache-Control: no-store` (`307` reserved for HTML browser `navigate`) |
| `GET /api/intel/nba?limit=2` | absent | `200 application/json` (`Cache-Control: public, s-maxage=60, stale-while-revalidate=120`, `maxRows: 200`, real `fair`/`posted`/`hold`/`edge`/`staleness`) |
| `GET /api/intel/edge?sport=nba&limit=2` (sidecar UP) | absent | `200 application/json` (`s-maxage=60`, `maxRows: 50`, `{edge, ev, kelly, verdict}` per book via `POST /price/quote`) |
| `GET /api/intel/edge?sport=nba&limit=2` (sidecar STOPPED) | absent | `503 application/json` (`Cache-Control: no-store`, `{"error":"pricing_sidecar_unavailable"}` - zero fabricated verdicts) |

Note: Production `https://www.galaxysportsedge.com` updates upon Motif's merge of PR `#1311` (`TASK-108`: no merge to `main` without Motif).

