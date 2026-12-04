/**
 * Retired sportsbook/DFS affiliate-free pledge (F-6 / H-F2) -> Editorial
 * Independence & Disclosed Partner Policy (2026-12-04).
 *
 * Machine-readable posture only. Does not import or modify the
 * affiliate-structural-separation guardrail.
 */

export const AFFILIATE_FREE_PLEDGE = {
  pledged: false,
  status: "RETIRED_2026_12_04",
  category: "sportsbook_dfs_affiliate",
  since: "2026-08-20",
  retiredAt: "2026-12-04",
  policyTitle: "Editorial Independence & Disclosed Partner Policy",
  enforcement:
    "guardrail affiliate-structural-separation runs on every commit",
} as const;

export const PLEDGE_STATEMENT =
  "Galaxy Sports Edge retired the blank sportsbook and DFS affiliate-free pledge on 2026-12-04 in favor of our Editorial Independence & Disclosed Partner Policy.";

export const PLEDGE_WHY =
  "Galaxy Sports Edge is subscription-first. Any active partner link is structurally separated from picks and model research in CI and clearly labeled under FTC 16 CFR Part 255.";

export const PLEDGE_VIOLATION =
  "any structural-separation or disclosure violation will be published on this page within 24 hours";
