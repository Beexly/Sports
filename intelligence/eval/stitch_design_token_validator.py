"""Google Labs Stitch Component & React Native Design Token Static Validator.

Extracted directly from `google-labs-code/stitch-skills` (Apache-2.0):
- `plugins/stitch-build/skills/react-components/scripts/validate.js`
- `plugins/stitch-build/skills/react-components/resources/style-guide.json`
- `plugins/stitch-build/skills/react-native/scripts/validate.js`

Checks:
1. `*Props` TypeScript interface presence (and `export interface *Props` for React Native).
2. Zero hardcoded raw hex (`#RGB`..`#RRGGBBAA`) or `rgba(...)` literals inside component styles/classNames.
3. Zero HTML/SVG DOM tags (`div`, `span`, `p`, `table`, `svg`, etc.) inside React Native components.
4. Zero public-surface AI/pipeline math-dump leaks (`Sinkhorn`, `Cholesky`, `Romano CQR`, `tau_hat`).
"""
from __future__ import annotations

from pathlib import Path
import re
from typing import Any

HEX_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
RGBA_COLOR_RE = re.compile(r"\brgba?\(\s*\d")
PROPS_IFACE_RE = re.compile(r"(export\s+)?interface\s+[A-Za-z0-9_]*Props\b")
EXPORTED_PROPS_RE = re.compile(r"\bexport\s+interface\s+[A-Za-z0-9_]*Props\b")
JSX_TAG_RE = re.compile(r"<([a-z][a-zA-Z0-9]*)\b")
MATH_DUMP_RE = re.compile(r"(Sinkhorn|Cholesky|Romano CQR|Optimal Transport|10,000 worlds|tau_hat)", re.I)

WEB_ELEMENTS: set[str] = {
    "a", "abbr", "address", "article", "aside", "audio", "b", "blockquote", "body", "br",
    "button", "canvas", "caption", "code", "div", "dl", "dt", "em", "fieldset", "figcaption",
    "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "head", "header", "hr",
    "html", "i", "iframe", "img", "input", "label", "legend", "li", "main", "nav", "ol",
    "option", "p", "pre", "progress", "section", "select", "small", "span", "strong", "style",
    "sub", "sup", "table", "tbody", "td", "textarea", "tfoot", "th", "thead", "tr", "u", "ul",
    "video", "svg", "path", "rect", "circle", "line", "polygon",
}

STITCH_STYLE_GUIDE_TOKENS: dict[str, Any] = {
    "colors": {
        "primary": "#19e66f",
        "background_light": "#f6f8f7",
        "background_dark": "#112118",
        "elevated": "#1A1A1A",
        "accent_purple": "#8A2BE2",
        "accent_lavender": "#D0A9F5",
    },
    "typography": {"display": ["Space Grotesk", "sans-serif"], "icons": "Material Symbols Outlined"},
    "spacing": {"header_h": "72px", "container_max": "960px"},
}


def validate_stitch_component_source(tsx_source: str, platform: str = "web") -> dict[str, Any]:
    """Validate TSX component source against `google-labs-code/stitch-skills` AST/token rules."""
    src = str(tsx_source or "")
    plat = str(platform or "web").strip().lower()
    has_props = bool(PROPS_IFACE_RE.search(src))
    has_exported_props = bool(EXPORTED_PROPS_RE.search(src))
    hex_hits = HEX_COLOR_RE.findall(src)
    rgba_hits = RGBA_COLOR_RE.findall(src)
    html_hits = sorted({m.group(1) for m in JSX_TAG_RE.finditer(src) if m.group(1) in WEB_ELEMENTS}) if plat == "native" else []
    math_dump_hits = MATH_DUMP_RE.findall(src)

    issues: list[str] = []
    if plat == "native":
        if not has_exported_props:
            issues.append("missing_exported_Props_interface")
        if html_hits:
            issues.append(f"web_html_elements_in_rn:{','.join(html_hits[:5])}")
    else:
        if not has_props:
            issues.append("missing_Props_interface")
    if hex_hits or rgba_hits:
        issues.append(f"hardcoded_colors:{len(hex_hits) + len(rgba_hits)}")
    if math_dump_hits:
        issues.append(f"banned_internal_math_copy:{len(math_dump_hits)}")

    return {
        "valid": len(issues) == 0,
        "platform": plat,
        "has_props_interface": has_props,
        "has_exported_props_interface": has_exported_props,
        "hardcoded_color_count": len(hex_hits) + len(rgba_hits),
        "web_html_elements": html_hits,
        "math_dump_hits": len(math_dump_hits),
        "issues": issues,
    }


def audit_repo_ui_components_with_stitch(repo_root: Path, max_files: int = 20) -> dict[str, Any]:
    """Read-only Stitch token & primitive audit across sample `apps/web/components` and `apps/mobile/src` files."""
    web_dir = Path(repo_root) / "apps" / "web" / "components"
    mob_dir = Path(repo_root) / "apps" / "mobile" / "src"
    web_res, mob_res = [], []
    if web_dir.is_dir():
        for p in sorted(web_dir.rglob("*.tsx"))[:max_files]:
            res = validate_stitch_component_source(p.read_text(encoding="utf-8", errors="replace"), platform="web")
            res["file"] = p.name
            web_res.append(res)
    if mob_dir.is_dir():
        for p in sorted(mob_dir.rglob("*.tsx"))[:max_files]:
            res = validate_stitch_component_source(p.read_text(encoding="utf-8", errors="replace"), platform="native")
            res["file"] = p.name
            mob_res.append(res)
    return {
        "web_scanned": len(web_res),
        "web_zero_math_dump": sum(1 for r in web_res if r["math_dump_hits"] == 0),
        "web_with_props": sum(1 for r in web_res if r["has_props_interface"]),
        "mobile_scanned": len(mob_res),
        "mobile_zero_html_tags": sum(1 for r in mob_res if not r["web_html_elements"]),
        "mobile_zero_hardcoded_colors": sum(1 for r in mob_res if r["hardcoded_color_count"] == 0),
    }
