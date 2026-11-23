/**
 * Server-gated member slate & downloadable DFS CSV delivery plus PostHog conversion telemetry.
 *
 * Unauthenticated or unverified sessions ALWAYS receive empty `sniperCard: []` and `dfsCsvExports: null`
 * regardless of what underlying member data exists on the server.
 */

export interface MemberEntitlementVerification {
  readonly paid?: boolean;
  readonly entitlementStatus?: string;
}

export interface MemberSlateAccessInput {
  readonly unlocked: boolean;
  readonly publicSlate: Record<string, unknown>;
  readonly memberData?: {
    readonly season?: number;
    readonly week?: number;
    readonly sniperCard?: readonly Record<string, unknown>[];
    readonly dfsCsvExports?: Record<string, string>;
  } | null;
}

export interface MemberSlateAccessPayload {
  readonly unlocked: boolean;
  readonly publicSlate: Record<string, unknown>;
  readonly sniperCard: readonly Record<string, unknown>[];
  readonly dfsCsvExports: Record<string, string> | null;
}

export function isMemberUnlockedForSlate(
  verification: MemberEntitlementVerification | null | undefined,
): boolean {
  if (!verification) return false;
  if (verification.paid === true) return true;
  const st = (verification.entitlementStatus ?? "").toLowerCase();
  return st === "active" || st === "unlocked" || st === "paid";
}

export function buildMemberSlateAccessPayload(
  input: MemberSlateAccessInput,
): MemberSlateAccessPayload {
  if (!input.unlocked || !input.memberData) {
    return {
      unlocked: false,
      publicSlate: input.publicSlate,
      sniperCard: [],
      dfsCsvExports: null,
    };
  }
  return {
    unlocked: true,
    publicSlate: input.publicSlate,
    sniperCard: input.memberData.sniperCard ?? [],
    dfsCsvExports: input.memberData.dfsCsvExports ?? null,
  };
}

export type FunnelEventName =
  | "pricing_view"
  | "checkout_started"
  | "unlock_verified"
  | "csv_downloaded";

export async function trackConversionFunnelEvent(
  eventName: FunnelEventName,
  props: Record<string, unknown> = {},
): Promise<{ readonly captured: boolean; readonly eventName: FunnelEventName }> {
  const apiKey = (
    process.env["POSTHOG_API_KEY"] ??
    process.env["NEXT_PUBLIC_POSTHOG_KEY"] ??
    ""
  ).trim();
  if (!apiKey) {
    return { captured: false, eventName };
  }
  const host = (process.env["POSTHOG_HOST"] ?? "https://us.i.posthog.com").replace(/\/+$/, "");
  try {
    const resp = await fetch(`${host}/capture/`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        api_key: apiKey,
        event: eventName,
        distinct_id: String(props["email"] ?? props["sessionId"] ?? "anon_gse"),
        properties: props,
      }),
      signal: AbortSignal.timeout(2500),
    });
    return { captured: resp.ok, eventName };
  } catch {
    return { captured: false, eventName };
  }
}
