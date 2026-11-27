import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import * as ts from "typescript";

/**
 * Satori (@vercel/og) hard-requires that any element with more than one child
 * declare an explicit display. A single multi-child <div>/<span> without
 * `display: flex` makes the whole /api/og/receipt route throw at render time
 * ("Expected <div> to have explicit ... display"), returning a 500 for every
 * valid receipt — and the route's response-level test cannot catch it because
 * ImageResponse only renders when the image body is consumed.
 *
 * This test parses the route's JSX and asserts the invariant statically, so the
 * regression can never ship again.
 */

const webRoot = resolve(__dirname, "..");
const routeSource = readFileSync(resolve(webRoot, "app/api/og/receipt/route.tsx"), "utf8");
const sourceFile = ts.createSourceFile(
  "route.tsx",
  routeSource,
  ts.ScriptTarget.Latest,
  true,
  ts.ScriptKind.TSX,
);

function hasExplicitDisplay(attrs: ts.JsxAttributes): boolean {
  for (const a of attrs.properties) {
    if (
      ts.isJsxAttribute(a) &&
      a.name.getText() === "style" &&
      a.initializer &&
      ts.isJsxExpression(a.initializer) &&
      a.initializer.expression
    ) {
      const styleText = a.initializer.expression.getText();
      if (/display\s*:\s*["'](flex|none)["']/.test(styleText)) return true;
    }
  }
  return false;
}

/** Children React would hand Satori: non-empty JSXText, expressions, elements. */
function childCount(node: ts.JsxElement): number {
  let n = 0;
  for (const c of node.children) {
    if (ts.isJsxText(c)) {
      if (c.getText().trim() !== "") n++;
    } else if (ts.isJsxExpression(c)) {
      if (c.expression) n++;
    } else if (ts.isJsxElement(c) || ts.isJsxSelfClosingElement(c) || ts.isJsxFragment(c)) {
      n++;
    }
  }
  return n;
}

describe("GET /api/og/receipt — Satori child/display invariant", () => {
  it("never renders a multi-child element without an explicit display", () => {
    const violations: string[] = [];
    const visit = (node: ts.Node): void => {
      if (ts.isJsxElement(node)) {
        const n = childCount(node);
        if (n > 1 && !hasExplicitDisplay(node.openingElement.attributes)) {
          const { line } = sourceFile.getLineAndCharacterOfPosition(node.getStart());
          violations.push(
            `line ${line + 1}: <${node.openingElement.tagName.getText()}> has ${n} children without display`,
          );
        }
      }
      ts.forEachChild(node, visit);
    };
    visit(sourceFile);
    expect(violations, violations.join("\n")).toEqual([]);
  });
});
