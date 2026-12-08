import { createRequire } from "node:module";
import path from "node:path";
import { describe, expect, it } from "vitest";

const require = createRequire(import.meta.url);

const {
  inferFontExtensionFromFormat,
  normalizeGoogleFontsCss,
  installNextFontGoogleExtensionPatch,
} = require(path.resolve(__dirname, "../scripts/patch-next-font-google.cjs"));

const { findFontFilesInCss } = require(
  "next/dist/compiled/@next/font/dist/google/find-font-files-in-css",
);

const NEXT_FONT_EXT_RE = /\.(woff|woff2|eot|ttf|otf)$/;

describe("next/font/google extensionless URL guard", () => {
  it("maps format tokens accurately with woff2 fallback", () => {
    expect(inferFontExtensionFromFormat("format('woff2');")).toBe("woff2");
    expect(inferFontExtensionFromFormat('format("woff");')).toBe("woff");
    expect(inferFontExtensionFromFormat("format('truetype');")).toBe("ttf");
    expect(inferFontExtensionFromFormat("format('opentype');")).toBe("otf");
    expect(inferFontExtensionFromFormat("format('embedded-opentype');")).toBe(
      "eot",
    );
    expect(inferFontExtensionFromFormat(";")).toBe("woff2");
  });

  it("leaves standard .woff2 Google Fonts CSS byte-for-byte unchanged", () => {
    const standardCss = [
      "/* latin */",
      "@font-face {",
      "  font-family: 'IBM Plex Sans';",
      "  font-style: normal;",
      "  font-weight: 400;",
      "  font-display: swap;",
      "  src: url(https://fonts.gstatic.com/s/ibmplexsans/v23/zYXzKVElMYYaJe8bpLHnCwDKr932-G7dytD-Dmu1syxeKYbSB4Zh.woff2) format('woff2');",
      "}",
    ].join("\n");

    expect(normalizeGoogleFontsCss(standardCss)).toBe(standardCss);
  });

  it("normalizes extensionless /l/font?kit= URLs so Next findFontFilesInCss and ext regex never throw", () => {
    const extensionlessCss = [
      "/* latin-ext */",
      "@font-face {",
      "  font-family: 'IBM Plex Sans';",
      "  font-style: normal;",
      "  font-weight: 400;",
      "  font-display: swap;",
      "  src: url(https://fonts.gstatic.com/l/font?kit=zYXZKVElMYYaJe8bpLHnCwDKr932-G7dytD-Dmu1swZSAXcomDVmadSD6lkRC4DJThoV7PXfFXrZ_qkuvUH78nk&skey=db4d85f0f9937532&v=v23) format('woff2');",
      "}",
      "/* latin */",
      "@font-face {",
      "  font-family: 'Big Shoulders Display';",
      "  font-style: normal;",
      "  font-weight: 700;",
      "  font-display: swap;",
      "  src: url(https://fonts.gstatic.com/l/font?kit=abc123&skey=deadbeef&v=v24) format('truetype');",
      "}",
    ].join("\n");

    const normalized = normalizeGoogleFontsCss(extensionlessCss);
    expect(normalized).toContain("skey=db4d85f0f9937532&v=v23#.woff2)");
    expect(normalized).toContain("skey=deadbeef&v=v24#.ttf)");

    const extracted = findFontFilesInCss(normalized, ["latin"]);
    expect(extracted).toHaveLength(2);
    for (const entry of extracted) {
      const match = NEXT_FONT_EXT_RE.exec(entry.googleFontFileUrl);
      expect(match).not.toBeNull();
      expect(["woff2", "ttf"]).toContain(match?.[1]);
    }
  });

  it("installNextFontGoogleExtensionPatch wraps async fetcher idempotently", async () => {
    const rawCss = [
      "/* latin */",
      "@font-face {",
      "  font-family: 'IBM Plex Sans';",
      "  src: url(https://fonts.gstatic.com/l/font?kit=test123&skey=db4d85f0f9937532&v=v23) format('woff2');",
      "}",
    ].join("\n");

    const mockModule = {
      fetchCSSFromGoogleFonts: async () => rawCss,
    };

    expect(installNextFontGoogleExtensionPatch(mockModule)).toBe(true);
    expect(installNextFontGoogleExtensionPatch(mockModule)).toBe(false);

    const out = await mockModule.fetchCSSFromGoogleFonts(
      "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans",
      "IBM Plex Sans",
      false,
    );
    expect(out).toContain("v=v23#.woff2)");
  });
});
