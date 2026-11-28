import { timingSafeEqual } from "node:crypto";
import { NextResponse } from "next/server";
import { z } from "zod";
import { guardIapRoute } from "@/lib/auth/iap-route-guard";
import { settlePack } from "@/lib/billing/store-credit-ledger";
import { selectRewardsStore } from "@/lib/rewards/rewards-store";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const playSchema = z.object({
  pickId: z.string().trim().min(1),
  result: z.enum(["WIN", "LOSS", "PUSH", "VOID"]),
  americanPrice: z
    .number()
    .int()
    .refine((n) => n !== 0 && Math.abs(n) >= 100, {
      message: "americanPrice must be an integer with magnitude >= 100",
    }),
});

const creditBackPostSchema = z.object({
  purchaseId: z.string().trim().min(1),
  slateKey: z.string().trim().min(1),
  packPriceCents: z.number().int().min(0),
  tier: z.enum(["standard", "credit-back"]),
  plays: z.array(playSchema).min(1),
  choice: z.enum(["store-credit", "upgrade-credit"]).optional(),
});

function noStoreJson(body: unknown, status: number): NextResponse {
  return NextResponse.json(body, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}

type BearerAuthResult =
  | { readonly ok: true }
  | { readonly ok: false; readonly status: 503 | 401; readonly error: string };

function authorizeCreditBackBearer(request: Request): BearerAuthResult {
  const candidates = [
    process.env["CRON_SECRET"]?.trim() ?? "",
    process.env["GSE_REWARDS_ADMIN_SECRET"]?.trim() ?? "",
  ];
  const configured = candidates.filter((s) => s.length > 0);
  if (configured.length === 0) {
    return {
      ok: false,
      status: 503,
      error: "Credit-back authorization secret is not configured.",
    };
  }

  const header = request.headers.get("authorization") ?? "";
  const providedBuf = Buffer.from(header, "utf8");
  let matched = false;
  for (const secret of candidates) {
    if (!secret) continue;
    const expectedBuf = Buffer.from(`Bearer ${secret}`, "utf8");
    if (
      providedBuf.length === expectedBuf.length &&
      timingSafeEqual(providedBuf, expectedBuf)
    ) {
      matched = true;
    }
  }

  if (!matched) {
    return { ok: false, status: 401, error: "Unauthorized" };
  }
  return { ok: true };
}

export async function POST(request: Request): Promise<NextResponse> {
  const iap = await guardIapRoute(request.headers);
  if (!iap.ok) {
    return iap.response;
  }

  const auth = authorizeCreditBackBearer(request);
  if (!auth.ok) {
    return noStoreJson({ ok: false, error: auth.error }, auth.status);
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return noStoreJson({ ok: false, error: "Invalid JSON body" }, 400);
  }

  const parsed = creditBackPostSchema.safeParse(body);
  if (!parsed.success) {
    return noStoreJson(
      { ok: false, error: "Invalid credit-back payload", issues: parsed.error.issues },
      400,
    );
  }

  const store = selectRewardsStore();
  if (store.backend === "unavailable") {
    return noStoreJson(
      { ok: false, error: "Rewards store is unavailable on this host." },
      503,
    );
  }

  try {
    const result = await settlePack(parsed.data, store);
    return noStoreJson({ ok: true, ...result }, 200);
  } catch (err) {
    const msg = err instanceof Error ? err.message : "";
    if (/unavailable/i.test(msg)) {
      return noStoreJson(
        { ok: false, error: "Rewards store is unavailable on this host." },
        503,
      );
    }
    return noStoreJson({ ok: false, error: "Credit-back settlement failed." }, 500);
  }
}

export async function GET(request: Request): Promise<NextResponse> {
  const iap = await guardIapRoute(request.headers);
  if (!iap.ok) {
    return iap.response;
  }

  const auth = authorizeCreditBackBearer(request);
  if (!auth.ok) {
    return noStoreJson({ ok: false, error: auth.error }, auth.status);
  }

  const { searchParams } = new URL(request.url);
  const purchaseId = searchParams.get("purchaseId")?.trim() ?? "";
  const slateKey = searchParams.get("slateKey")?.trim() ?? "";
  if (!purchaseId || !slateKey) {
    return noStoreJson(
      { ok: false, error: "purchaseId and slateKey are required." },
      400,
    );
  }

  const store = selectRewardsStore();
  if (store.backend === "unavailable") {
    return noStoreJson(
      { ok: false, error: "Rewards store is unavailable on this host." },
      503,
    );
  }

  try {
    const record = await store.getMint(purchaseId, slateKey);
    return noStoreJson({ ok: true, record }, 200);
  } catch {
    return noStoreJson({ ok: false, error: "Could not look up credit-back mint." }, 500);
  }
}
