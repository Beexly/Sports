/**
 * Progressive Speculation Rules (GoogleChrome/modern-web-guidance-src).
 *
 * Emits a standards-compliant `<script type="speculationrules">` block that
 * prefetches high-intent public storefront, proof, and calculator pages at
 * `eagerness: "moderate"` (hover / pointerdown intent) while strictly excluding
 * protected operator surfaces, stateful checkout/logout/redirect routes, auth
 * endpoints, and API routes. Uses exact `/account` and `/account/*` patterns
 * (never `/account*`) so public `/accountability` remains eligible for prefetch.
 */

export const SPECULATION_PREFETCH_URLS = [
  "/ev",
  "/record",
  "/calibration",
  "/packages",
  "/tools",
  "/tools/promo-ev",
  "/rewards",
] as const;

export const SPECULATION_DISALLOWED_HREF_PATTERNS = [
  "/api/*",
  "/admin",
  "/admin/*",
  "/dashboard",
  "/dashboard/*",
  "/cockpit",
  "/cockpit/*",
  "/account",
  "/account/*",
  "/auth*",
  "/waitlist*",
  "/checkout*",
  "/logout*",
  "/go/*",
] as const;

function matchesHrefPattern(pathname: string, pattern: string): boolean {
  if (pattern.endsWith("/*")) {
    const prefix = pattern.slice(0, -1); // keeps trailing "/"
    return pathname.startsWith(prefix);
  }
  if (pattern.endsWith("*")) {
    const prefix = pattern.slice(0, -1);
    return pathname.startsWith(prefix);
  }
  return pathname === pattern;
}

/**
 * Mirrors the URLPattern semantics of the document-level `where` clause so
 * tests can deterministically verify allowed vs excluded routes (e.g.
 * `/accountability` allowed while `/account`, `/checkout`, `/logout`, `/go/*`
 * are excluded).
 */
export function isUrlAllowedBySpeculationDocumentRule(pathname: string): boolean {
  if (!pathname.startsWith("/")) return false;
  return !SPECULATION_DISALLOWED_HREF_PATTERNS.some((pattern) =>
    matchesHrefPattern(pathname, pattern),
  );
}

export function buildSpeculationRulesJson(): string {
  const payload = {
    prefetch: [
      {
        source: "list",
        urls: [...SPECULATION_PREFETCH_URLS],
        eagerness: "moderate",
      },
      {
        source: "document",
        where: {
          and: [
            { href_matches: "/*" },
            ...SPECULATION_DISALLOWED_HREF_PATTERNS.map((pattern) => ({
              not: { href_matches: pattern },
            })),
            { not: { selector_matches: "[rel~=nofollow]" } },
            { not: { selector_matches: "[download]" } },
          ],
        },
        eagerness: "moderate",
      },
    ],
  };
  return JSON.stringify(payload);
}

export function SpeculationRules(): JSX.Element {
  return (
    <script
      id="gse-speculation-rules"
      type="speculationrules"
      dangerouslySetInnerHTML={{ __html: buildSpeculationRulesJson() }}
    />
  );
}
