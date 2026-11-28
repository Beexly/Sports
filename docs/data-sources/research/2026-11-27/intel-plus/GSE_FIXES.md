# GSE — what is still wrong on the live site, and the patch

Probed `https://www.galaxysportsedge.com` at 00:11Z against the live deployment.

| id | finding | state |
|---|---|---|
| S7 | `/_next/image?url=%2Flogo.svg` | **fixed** — 200, real SVG body |
| S4 | `/api/health` publishes `ingestion.ageMinutes`, `lastSuccessAt` and the capability list | **open** |
| S1 | `POST /api/ingest?pack=core` → 404 HTML | **open** — no route at that path |
| S2 | `/admin` → 307 with no `location` body distinction for a bogus cookie | **open** |

## S1 — the ingest route does not exist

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

## S4 — the health endpoint tells an attacker when to hit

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

## S2 — a 307 with an empty body

`/admin` answers `307` and 15 bytes to everyone, authenticated or not, so a probe cannot tell a session from a
redirect. Serve `401` with a `WWW-Authenticate` for an unauthorised request and reserve `307` for a real redirect;
the same applies to the four content routes that mask their status this way.
