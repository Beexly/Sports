import { timingSafeEqual } from "node:crypto";
import { revalidatePath, revalidateTag } from "next/cache";
import type { NextRequest } from "next/server";
import { jsonNoStore } from "@/lib/api/no-store";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const DEFAULT_TAGS = ["nfl-stats", "nfl-standings", "nfl-active-slate"] as const;
const REVALIDATE_PATHS = ["/", "/ev", "/codex", "/codex/01", "/codex/02", "/codex/03", "/codex/04", "/codex/05", "/codex/06", "/calibration", "/pricing", "/fantasy/dfs", "/stats", "/standings", "/matchups", "/record", "/packages"] as const;
const SAFE_TAG_RE = /^[a-zA-Z0-9][a-zA-Z0-9:_-]{0,63}$/;

function extractBearer(header: string | null): string | null {
  if (!header) return null;
  const match = header.match(/^Bearer\s+(.+)$/i);
  const token = match?.[1]?.trim();
  return token && token.length > 0 ? token : null;
}

function constantTimeMatch(provided: string, expected: string): boolean {
  const a = Buffer.from(provided, "utf8");
  const b = Buffer.from(expected, "utf8");
  return a.length === b.length && timingSafeEqual(a, b);
}

export async function POST(req: NextRequest): Promise<Response> {
  const expectedSecret = process.env["GSE_REVALIDATE_SECRET"]?.trim() ?? "";
  if (!expectedSecret) {
    return jsonNoStore(
      { ok: false, error: "GSE_REVALIDATE_SECRET is not configured." },
      { status: 503 },
    );
  }

  const provided = extractBearer(req.headers.get("authorization"));
  if (!provided || !constantTimeMatch(provided, expectedSecret)) {
    return jsonNoStore({ ok: false, error: "Unauthorized." }, { status: 401 });
  }

  const extraTags: string[] = [];
  const rawBody = await req.text();
  if (rawBody.trim().length > 0) {
    let parsed: unknown;
    try {
      parsed = JSON.parse(rawBody);
    } catch {
      return jsonNoStore({ ok: false, error: "Invalid JSON body." }, { status: 400 });
    }

    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return jsonNoStore({ ok: false, error: "Request body must be a JSON object." }, { status: 400 });
    }

    const maybeTags = (parsed as { tags?: unknown }).tags;
    if (maybeTags !== undefined) {
      if (!Array.isArray(maybeTags) || maybeTags.length > 20) {
        return jsonNoStore(
          { ok: false, error: "Field `tags` must be an array of up to 20 tag strings." },
          { status: 400 },
        );
      }
      for (const item of maybeTags) {
        if (typeof item !== "string" || !SAFE_TAG_RE.test(item)) {
          return jsonNoStore(
            { ok: false, error: "Each entry in `tags` must be a valid cache tag string." },
            { status: 400 },
          );
        }
        extraTags.push(item);
      }
    }
  }

  const tags = [...new Set<string>([...DEFAULT_TAGS, ...extraTags])];
  for (const tag of tags) {
    revalidateTag(tag);
  }
  for (const path of REVALIDATE_PATHS) {
    revalidatePath(path);
  }

  return jsonNoStore(
    {
      ok: true,
      revalidated: true,
      tags,
      paths: [...REVALIDATE_PATHS],
      revalidatedAtUtc: new Date().toISOString(),
    },
    { status: 200 },
  );
}
