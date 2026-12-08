"use strict";

/**
 * Normalizes Google Fonts `@font-face` declarations returned by Next.js 14.2.x's
 * build-time CSS fetcher when Google serves extensionless `/l/font?kit=...` URLs
 * (valid woff2/ttf bytes without a `.woff2` filename suffix), which otherwise
 * triggers `TypeError: Cannot read properties of null (reading '1')` at
 * `next/dist/compiled/@next/font/dist/google/loader.js`.
 */

const EXTENSION_ALREADY_PRESENT_RE = /\.(woff|woff2|eot|ttf|otf)$/i;
const SRC_URL_LINE_RE = /^(.*src:\s*url\()([^)]+)(\).*)$/;
const FORMAT_TOKEN_RE =
  /format\(\s*['"]?(woff2|woff|truetype|opentype|embedded-opentype)['"]?\s*\)/i;

const FORMAT_TO_EXT = {
  woff2: "woff2",
  woff: "woff",
  truetype: "ttf",
  opentype: "otf",
  "embedded-opentype": "eot",
};

/**
 * @param {string} tail
 * @returns {string}
 */
function inferFontExtensionFromFormat(tail) {
  if (typeof tail !== "string") return "woff2";
  const match = FORMAT_TOKEN_RE.exec(tail);
  if (!match) return "woff2";
  const key = match[1].toLowerCase();
  return FORMAT_TO_EXT[key] || "woff2";
}

/**
 * @param {string} css
 * @returns {string}
 */
function normalizeGoogleFontsCss(css) {
  if (typeof css !== "string") return css;
  const lines = css.split("\n");
  const updated = lines.map((rawLine) => {
    const hasCr = rawLine.endsWith("\r");
    const line = hasCr ? rawLine.slice(0, -1) : rawLine;
    const match = SRC_URL_LINE_RE.exec(line);
    if (!match) return rawLine;

    const prefix = match[1];
    const trimmedUrl = match[2].trim();
    const suffix = match[3];
    if (EXTENSION_ALREADY_PRESENT_RE.test(trimmedUrl)) {
      return rawLine;
    }

    const ext = inferFontExtensionFromFormat(suffix);
    return `${prefix}${trimmedUrl}#.${ext}${suffix}${hasCr ? "\r" : ""}`;
  });
  return updated.join("\n");
}

/**
 * @param {{ fetchCSSFromGoogleFonts?: Function, __gseExtensionlessFontPatchApplied?: boolean }} [targetModule]
 * @returns {boolean}
 */
function installNextFontGoogleExtensionPatch(targetModule) {
  const mod =
    targetModule ||
    require("next/dist/compiled/@next/font/dist/google/fetch-css-from-google-fonts");
  if (
    !mod ||
    typeof mod.fetchCSSFromGoogleFonts !== "function" ||
    mod.__gseExtensionlessFontPatchApplied
  ) {
    return false;
  }

  const originalFetch = mod.fetchCSSFromGoogleFonts;
  mod.fetchCSSFromGoogleFonts = async function patchedFetchCSSFromGoogleFonts(
    ...args
  ) {
    const css = await originalFetch.apply(this, args);
    return typeof css === "string" ? normalizeGoogleFontsCss(css) : css;
  };

  Object.defineProperty(mod, "__gseExtensionlessFontPatchApplied", {
    value: true,
    configurable: false,
    enumerable: false,
  });
  return true;
}

try {
  installNextFontGoogleExtensionPatch();
} catch {
  /* ignore when next is absent */
}

module.exports = {
  inferFontExtensionFromFormat,
  normalizeGoogleFontsCss,
  installNextFontGoogleExtensionPatch,
};
