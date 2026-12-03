import type { Metadata } from "next";

const SITE_ORIGIN = "https://www.galaxysportsedge.com";

export type ConversionSocialPageKey =
  | "home"
  | "packages"
  | "pricing"
  | "ev"
  | "picks"
  | "record";

export function buildConversionSocialMetadata(
  pageKey: ConversionSocialPageKey,
  canonicalPath: string,
  title: string,
  description: string,
): Metadata {
  const ogImageUrl = `${SITE_ORIGIN}/api/og?page=${pageKey}&v=20261203-w13`;
  const canonicalUrl = `${SITE_ORIGIN}${canonicalPath}`;
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: canonicalPath === "/" ? canonicalUrl : canonicalPath },
    openGraph: {
      title,
      description,
      url: canonicalUrl,
      siteName: "Galaxy Sports Edge",
      type: "website",
      images: [{ url: ogImageUrl, width: 1200, height: 630, alt: title }],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [ogImageUrl],
    },
  };
}
