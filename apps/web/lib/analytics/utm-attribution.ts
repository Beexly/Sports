/**
 * Zero-PII first-touch UTM & external referrer attribution helper.
 *
 * Captures URL `utm_*` / `ref` / `src` tags or infers platform source from
 * external social/search referrers (t.co -> x, l.instagram.com -> instagram,
 * vm.tiktok.com -> tiktok, etc.) while ignoring self-referrals, and persists
 * first-touch properties across session navigation for PostHog + sendBeacon.
 */

export const UTM_STORAGE_KEY = "gse_first_touch_attribution_v1";

export type AttributionRecord = {
  readonly utm_source?: string;
  readonly utm_medium?: string;
  readonly utm_campaign?: string;
  readonly utm_content?: string;
  readonly utm_term?: string;
  readonly ref?: string;
  readonly src?: string;
  readonly referrer_host?: string;
  readonly landing_path?: string;
  readonly initial_utm_source?: string;
  readonly initial_utm_medium?: string;
  readonly initial_utm_campaign?: string;
  readonly initial_referrer_host?: string;
  readonly attributed_via_referrer?: boolean;
};

function sanitizeTag(raw: string | null | undefined, maxLen = 80): string | undefined {
  if (typeof raw !== "string") return undefined;
  const cleaned = raw.trim().toLowerCase().slice(0, maxLen);
  return cleaned.length > 0 ? cleaned : undefined;
}

function normalizeHost(rawHost: string | undefined): string | undefined {
  if (!rawHost) return undefined;
  return rawHost.trim().toLowerCase().replace(/^www\./, "");
}

function isSelfOrLocalHost(host: string, currentHost?: string): boolean {
  const norm = normalizeHost(host);
  if (!norm) return true;
  if (norm === "galaxysportsedge.com" || norm.endsWith(".galaxysportsedge.com")) return true;
  if (norm === "localhost" || norm === "127.0.0.1") return true;
  const cur = normalizeHost(currentHost);
  if (cur && norm === cur) return true;
  return false;
}

function mapExternalReferrerHost(host: string): { source: string; medium: string } {
  if (host === "t.co" || host === "x.com" || host === "twitter.com" || host.endsWith(".x.com") || host.endsWith(".twitter.com")) {
    return { source: "x", medium: "social" };
  }
  if (host === "instagram.com" || host.endsWith(".instagram.com")) {
    return { source: "instagram", medium: "social" };
  }
  if (host === "tiktok.com" || host.endsWith(".tiktok.com")) {
    return { source: "tiktok", medium: "social" };
  }
  if (host === "facebook.com" || host === "fb.com" || host.endsWith(".facebook.com") || host.endsWith(".fb.com")) {
    return { source: "facebook", medium: "social" };
  }
  if (host === "youtube.com" || host === "youtu.be" || host.endsWith(".youtube.com")) {
    return { source: "youtube", medium: "social" };
  }
  if (host === "reddit.com" || host.endsWith(".reddit.com")) {
    return { source: "reddit", medium: "social" };
  }
  if (host === "whop.com" || host.endsWith(".whop.com")) {
    return { source: "whop", medium: "referral" };
  }
  if (host.startsWith("google.") || host.includes(".google.")) {
    return { source: "google", medium: "organic" };
  }
  if (host === "bing.com" || host.endsWith(".bing.com")) {
    return { source: "bing", medium: "organic" };
  }
  if (host === "duckduckgo.com" || host.endsWith(".duckduckgo.com")) {
    return { source: "duckduckgo", medium: "organic" };
  }
  if (host === "perplexity.ai" || host.endsWith(".perplexity.ai")) {
    return { source: "perplexity", medium: "organic" };
  }
  if (host === "chatgpt.com" || host.endsWith(".chatgpt.com") || host === "chat.openai.com") {
    return { source: "chatgpt", medium: "organic" };
  }
  return { source: host.slice(0, 80), medium: "referral" };
}

export function extractAttributionFromVisit(
  search: string,
  referrer: string,
  pathname = "/",
  currentHost?: string,
): AttributionRecord | null {
  const params = new URLSearchParams(search.startsWith("?") ? search.slice(1) : search);
  const explicitSource = sanitizeTag(params.get("utm_source"));
  const explicitMedium = sanitizeTag(params.get("utm_medium"));
  const explicitCampaign = sanitizeTag(params.get("utm_campaign"));
  const explicitContent = sanitizeTag(params.get("utm_content"));
  const explicitTerm = sanitizeTag(params.get("utm_term"));
  const refTag = sanitizeTag(params.get("ref"));
  const srcTag = sanitizeTag(params.get("src"));

  let referrerHost: string | undefined;
  let inferredFromReferrer: { source: string; medium: string } | undefined;
  if (referrer && referrer.trim().length > 0) {
    try {
      const parsed = new URL(referrer.trim());
      const norm = normalizeHost(parsed.hostname);
      if (norm && !isSelfOrLocalHost(norm, currentHost)) {
        referrerHost = norm.slice(0, 80);
        inferredFromReferrer = mapExternalReferrerHost(norm);
      }
    } catch {
      // Ignore malformed referrer URLs.
    }
  }

  const resolvedSource = explicitSource ?? srcTag ?? refTag ?? inferredFromReferrer?.source;
  const resolvedMedium = explicitMedium ?? (explicitSource || srcTag || refTag ? undefined : inferredFromReferrer?.medium);
  const attributedViaReferrer = Boolean(!explicitSource && !srcTag && !refTag && inferredFromReferrer);

  if (!resolvedSource && !explicitCampaign && !referrerHost) {
    return null;
  }

  const cleanPath = (pathname || "/").split("?")[0]?.slice(0, 120) || "/";

  return {
    ...(resolvedSource ? { utm_source: resolvedSource } : {}),
    ...(resolvedMedium ? { utm_medium: resolvedMedium } : {}),
    ...(explicitCampaign ? { utm_campaign: explicitCampaign } : {}),
    ...(explicitContent ? { utm_content: explicitContent } : {}),
    ...(explicitTerm ? { utm_term: explicitTerm } : {}),
    ...(refTag ? { ref: refTag } : {}),
    ...(srcTag ? { src: srcTag } : {}),
    ...(referrerHost ? { referrer_host: referrerHost } : {}),
    landing_path: cleanPath,
    ...(resolvedSource ? { initial_utm_source: resolvedSource } : {}),
    ...(resolvedMedium ? { initial_utm_medium: resolvedMedium } : {}),
    ...(explicitCampaign ? { initial_utm_campaign: explicitCampaign } : {}),
    ...(referrerHost ? { initial_referrer_host: referrerHost } : {}),
    attributed_via_referrer: attributedViaReferrer,
  };
}

export function readStoredAttribution(): AttributionRecord | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage?.getItem(UTM_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as unknown;
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    return parsed as AttributionRecord;
  } catch {
    return null;
  }
}

export function captureAndPersistAttribution(): AttributionRecord | null {
  if (typeof window === "undefined") return null;
  const existing = readStoredAttribution();
  const current = extractAttributionFromVisit(
    window.location.search || "",
    typeof document !== "undefined" ? document.referrer || "" : "",
    window.location.pathname || "/",
    window.location.hostname || undefined,
  );

  if (!existing && !current) return null;
  if (!existing && current) {
    try {
      window.sessionStorage?.setItem(UTM_STORAGE_KEY, JSON.stringify(current));
    } catch {
      // Storage unavailable (private mode / blocked): still return attribution.
    }
    return current;
  }

  if (existing && current) {
    const hasExplicitNewUtm = Boolean(
      current.utm_source && !current.attributed_via_referrer && current.utm_source !== existing.utm_source,
    );
    const merged: AttributionRecord = {
      ...existing,
      ...(hasExplicitNewUtm
        ? {
            utm_source: current.utm_source,
            ...(current.utm_medium ? { utm_medium: current.utm_medium } : {}),
            ...(current.utm_campaign ? { utm_campaign: current.utm_campaign } : {}),
            ...(current.utm_content ? { utm_content: current.utm_content } : {}),
            ...(current.utm_term ? { utm_term: current.utm_term } : {}),
            attributed_via_referrer: false,
          }
        : {}),
      initial_utm_source: existing.initial_utm_source ?? existing.utm_source ?? current.utm_source,
      initial_utm_medium: existing.initial_utm_medium ?? existing.utm_medium ?? current.utm_medium,
      initial_utm_campaign:
        existing.initial_utm_campaign ?? existing.utm_campaign ?? current.utm_campaign,
      initial_referrer_host:
        existing.initial_referrer_host ?? existing.referrer_host ?? current.referrer_host,
      landing_path: existing.landing_path ?? current.landing_path,
    };
    try {
      window.sessionStorage?.setItem(UTM_STORAGE_KEY, JSON.stringify(merged));
    } catch {
      // Non-blocking.
    }
    return merged;
  }

  return existing;
}

export function buildUtmUrl(
  path: string,
  params: {
    readonly source: string;
    readonly medium: string;
    readonly campaign: string;
    readonly content?: string;
  },
): string {
  const [baseWithQuery, hash] = path.split("#", 2);
  const [basePath, existingQuery] = (baseWithQuery || "/").split("?", 2);
  const search = new URLSearchParams(existingQuery ?? "");
  search.set("utm_source", params.source.trim().toLowerCase());
  search.set("utm_medium", params.medium.trim().toLowerCase());
  search.set("utm_campaign", params.campaign.trim().toLowerCase());
  if (params.content && params.content.trim().length > 0) {
    search.set("utm_content", params.content.trim().toLowerCase());
  }
  const qs = search.toString();
  const suffix = hash ? `#${hash}` : "";
  return `${basePath || "/"}${qs ? `?${qs}` : ""}${suffix}`;
}
