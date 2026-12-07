import { NextResponse } from "next/server";
import { auth, isAdminEmail } from "@/lib/auth";
import { getUserEntitlements, getEntitlements } from "@/lib/entitlements";

export const dynamic = "force-dynamic";

const NO_STORE_HEADERS = {
  "Cache-Control": "no-store, private",
} as const;

export async function GET() {
  try {
    const session = await auth().catch(() => null);
    const user = session?.user ?? null;

    if (!user) {
      return NextResponse.json(
        {
          authenticated: false,
          isFounder: false,
          role: "ANON",
          tier: "FREE",
          user: null,
        },
        { headers: NO_STORE_HEADERS },
      );
    }

    const sessionRole = (user as { role?: string } | undefined)?.role;
    const isFounder = sessionRole === "ADMIN" || isAdminEmail(user.email);
    const entitlements = isFounder
      ? getEntitlements("ELITE")
      : await getUserEntitlements(user.id ?? "", user.email).catch(() =>
          getEntitlements("FREE"),
        );

    return NextResponse.json(
      {
        authenticated: true,
        isFounder,
        role: isFounder ? "ADMIN" : "USER",
        tier: entitlements.tier,
        user: {
          name: user.name ?? null,
          email: user.email ?? null,
          image: user.image ?? null,
        },
      },
      { headers: NO_STORE_HEADERS },
    );
  } catch {
    return NextResponse.json(
      {
        authenticated: false,
        isFounder: false,
        role: "ANON",
        tier: "FREE",
        user: null,
      },
      { headers: NO_STORE_HEADERS },
    );
  }
}
