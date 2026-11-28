export type TruthCacheBucket = "public" | "operator";
export type TruthCacheEntry = {
  readonly payload: Record<string, unknown>;
  readonly expiresAt: number;
};

/** Bounded server-side snapshot cache TTL to prevent DB stampedes on L10 polls. */
export const PUBLIC_SURFACE_TRUTH_CACHE_TTL_MS = 45_000;
/** Hard per-read timeout bound so one slow DB/RPC query never stalls the surface past 10s. */
export const PUBLIC_SURFACE_TRUTH_READ_TIMEOUT_MS = 3_500;

export const truthResponseCache = new Map<TruthCacheBucket, TruthCacheEntry>();
let testCacheOverride: boolean | null = null;

/** Test-only helper: clear cached truth snapshots and restore default test cache behavior. */
export function __resetPublicSurfaceTruthCacheForTests(): void {
  truthResponseCache.clear();
  testCacheOverride = null;
}

/** Test-only helper: explicitly enable or disable the 45s cache inside Vitest. */
export function __setPublicSurfaceTruthCacheEnabledForTests(enabled: boolean | null): void {
  testCacheOverride = enabled;
  if (!enabled) {
    truthResponseCache.clear();
  }
}

export function shouldUseCache(request: Request): { enabled: boolean; bypassRead: boolean } {
  let fresh = false;
  try {
    const parsed = new URL(request.url);
    const param = parsed.searchParams.get("fresh");
    fresh = param === "1" || param === "true";
  } catch {
    fresh = false;
  }

  const headerOptIn = request.headers.get("x-ops-truth-cache") === "1";
  const isTestEnv = process.env.NODE_ENV === "test";
  const enabled =
    testCacheOverride !== null
      ? testCacheOverride
      : headerOptIn || !isTestEnv;

  return { enabled, bypassRead: fresh };
}
