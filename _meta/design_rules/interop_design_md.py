# -*- coding: utf-8 -*-
"""Bidirectional converter — engine token SSoT JSON <-> Google's open-source
DESIGN.md format (github.com/google-labs-code/design.md, Apache-2.0).

DESIGN.md is a markdown file whose YAML front matter carries design tokens
under keys like `colors`, `typography` (fontFamily/fontSize/fontWeight/
lineHeight/letterSpacing), `rounded`, `spacing`, `components`, with a
`{path.to.token}` reference syntax; the body is prose in a canonical 8-section
order: Overview, Colors, Typography, Layout, Elevation & Depth, Shapes,
Components, Do's and Don'ts.

This module is intentionally standalone (not wired into catalog.RULE_CATALOG
/ TOKEN_RULE_MODULES / DOC_RULE_MODULES) — it emits its own `IMD-*` Finding
ids for interop-specific diagnostics (unsupported color formats, unresolved
references, fallback-parser depth limits, missing dark theme), reusing the
engine's `Finding`/`Severity` schema so callers (skills, CLI) can surface
them the same way as any other rule output.

**ingest(text) -> (tokens_dict, findings)**: parse a DESIGN.md file into the
engine's 2-layer (primitive/semantic) token shape.

**render(tokens, profile=None) -> str**: render engine tokens into a valid
DESIGN.md file (front matter + canonical body skeleton). Deterministic —
same input, same bytes.

References: METHODOLOGY §2 (P1 token 3-layer model) · DESIGN §2 Tokens
"""
from __future__ import annotations

import re
from typing import Any

from .base import Finding, Severity, excerpt, is_ref, ref_name
from .profile import get_profile

# ──────────────────────────────────────────────────────────────────────────
# name casing
# ──────────────────────────────────────────────────────────────────────────

_CAMEL_BOUNDARY_RE = re.compile(r"(?<!^)(?=[A-Z])")


def to_snake(name: str) -> str:
    """camelCase / kebab-case / space-separated -> snake_case (lowercase)."""
    s = (name or "").strip()
    s = re.sub(r"[\s\-]+", "_", s)
    s = _CAMEL_BOUNDARY_RE.sub("_", s)
    s = re.sub(r"_+", "_", s)
    return s.strip("_").lower()


def to_kebab(name: str) -> str:
    return to_snake(name).replace("_", "-")


# ──────────────────────────────────────────────────────────────────────────
# color normalization
# ──────────────────────────────────────────────────────────────────────────

_HEX3_RE = re.compile(r"^#([0-9a-fA-F]{3})$")
_HEX6_RE = re.compile(r"^#([0-9a-fA-F]{6})$")
_RGB_RE = re.compile(
    r"^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*[\d.]+\s*)?\)$",
    re.IGNORECASE,
)


def normalize_hex(value: str) -> str | None:
    """Normalize a CSS color literal to '#RRGGBB' (uppercase hex digits).

    Supports #RGB expansion and rgb()/rgba() conversion. Returns None for
    unsupported color spaces (oklch, hsl(), lab(), named colors, ...) — the
    caller must not guess and should report a FIX finding instead.
    """
    v = (value or "").strip()
    m = _HEX3_RE.match(v)
    if m:
        h = m.group(1)
        return "#" + "".join(c * 2 for c in h).upper()
    m = _HEX6_RE.match(v)
    if m:
        return "#" + m.group(1).upper()
    m = _RGB_RE.match(v)
    if m:
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        if all(0 <= c <= 255 for c in (r, g, b)):
            return "#{:02X}{:02X}{:02X}".format(r, g, b)
    return None


# ──────────────────────────────────────────────────────────────────────────
# front matter parsing (PyYAML, with a stdlib fallback for the flat /
# one-level-nested mapping subset)
# ──────────────────────────────────────────────────────────────────────────

FM_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)


def _strip_inline_comment(s: str) -> str:
    """Strip a trailing ' # comment' from a YAML scalar line, respecting quotes.

    A '#' is only treated as a comment start when it is not inside a quoted
    string and is preceded by whitespace (or is the first character) — this
    keeps hex colors like "#BA3D04" intact.
    """
    in_quote: str | None = None
    for i, c in enumerate(s):
        if in_quote:
            if c == in_quote:
                in_quote = None
        elif c in ("\"", "'"):
            in_quote = c
        elif c == "#" and (i == 0 or s[i - 1].isspace()):
            return s[:i].rstrip()
    return s


def _scalar(raw: str) -> str:
    s = _strip_inline_comment(raw).strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("\"", "'"):
        return s[1:-1]
    return s


def _fallback_parse_frontmatter(raw: str) -> tuple[dict, list[Finding]]:
    """Minimal YAML-subset parser: flat keys + one level of nested mapping.

    `key: value` and `key:\\n  nested: value` are supported. A section nested
    two or more levels below the top (e.g. `typography.fontFamily.heading`)
    exceeds what this fallback can safely interpret — rather than guessing,
    that section is abandoned and a single BLOCK finding is recorded for it.
    """
    findings: list[Finding] = []
    root: dict = {}
    current_key: str | None = None
    current_map: dict | None = None
    skip_current = False

    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()
        if ":" not in content:
            continue
        key, _, rest = content.partition(":")
        key = key.strip().strip("\"'")
        rest = rest.strip()

        if indent == 0:
            if not rest:
                current_key, current_map = key, {}
                root[key] = current_map
                skip_current = False
            else:
                root[key] = _scalar(rest)
                current_key, current_map = None, None
                skip_current = False
            continue

        # nested line — belongs to current_key's one-level mapping
        if current_key is None or skip_current:
            continue
        if not rest:
            findings.append(Finding(
                id="IMD-E01", severity=Severity.BLOCK.value, line=None,
                found=f"front matter section '{current_key}.{key}' is nested deeper than "
                      f"the fallback parser supports (PyYAML unavailable)",
                rule_ref="DESIGN.md interop (fallback parser)",
                fix_hint="install PyYAML for full front matter support, or flatten this "
                          "section to one nesting level"))
            skip_current = True
            continue
        current_map[key] = _scalar(rest)  # type: ignore[index]
    return root, findings


def parse_design_md_frontmatter(text: str) -> tuple[dict, str, list[Finding]]:
    """(frontmatter dict, body text, findings). Empty dict + no findings if there is no front matter."""
    m = FM_RE.match(text)
    if not m:
        return {}, text, []
    raw, body = m.group(1), text[m.end():]
    try:
        import yaml  # type: ignore
    except Exception:
        fm, findings = _fallback_parse_frontmatter(raw)
        return fm, body, findings
    try:
        loaded = yaml.safe_load(raw)
    except Exception:
        fm, findings = _fallback_parse_frontmatter(raw)
        return fm, body, findings
    if isinstance(loaded, dict):
        return loaded, body, []
    return {}, body, [Finding(
        id="IMD-E00", severity=Severity.BLOCK.value, line=None,
        found="front matter did not parse to a mapping",
        rule_ref="DESIGN.md interop",
        fix_hint="ensure the DESIGN.md front matter is a YAML mapping (key: value)")]


def _resolve_ref(value: str, fm: dict) -> Any:
    """Resolve a '{path.to.token}' reference against the (already-parsed) front matter dict."""
    if not is_ref(value):
        return value
    path = ref_name(value).split(".")  # type: ignore[union-attr]
    cur: Any = fm
    for part in path:
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    if isinstance(cur, str) and is_ref(cur):
        return _resolve_ref(cur, fm)
    return cur


# ──────────────────────────────────────────────────────────────────────────
# semantic role detection (role-like color names -> proposed semantic.light)
# ──────────────────────────────────────────────────────────────────────────

ROLE_NAMES = {
    "background", "foreground", "primary", "accent", "muted",
    "border", "success", "danger", "warning", "info",
}

_ON_SEP_RE = re.compile(r"^on[_-](.+)$", re.IGNORECASE)
_ON_CAMEL_RE = re.compile(r"^on(?=[A-Z])(.+)$")
_FOREGROUND_RE = re.compile(r"^(.+?)[_-]?[Ff]oreground$")


def semantic_role(source_name: str) -> str | None:
    """Propose a semantic-layer role name for a role-like color source name, else None."""
    if to_kebab(source_name) in ROLE_NAMES:
        return to_kebab(source_name)
    m = _ON_SEP_RE.match(source_name) or _ON_CAMEL_RE.match(source_name)
    if m and m.group(1):
        return f"{to_kebab(m.group(1))}-foreground"
    m = _FOREGROUND_RE.match(source_name)
    if m and m.group(1):
        return f"{to_kebab(m.group(1))}-foreground"
    return None


# ──────────────────────────────────────────────────────────────────────────
# title extraction
# ──────────────────────────────────────────────────────────────────────────

_H1_RE = re.compile(r"^#\s+(.+?)\s*(?:\(DESIGN\.md\))?\s*$", re.MULTILINE)


def _extract_title(fm: dict, body: str) -> str:
    for key in ("title", "name"):
        v = fm.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    m = _H1_RE.search(body)
    if m:
        return m.group(1).strip()
    return "Untitled"


# ──────────────────────────────────────────────────────────────────────────
# ingest — DESIGN.md text -> engine token dict
# ──────────────────────────────────────────────────────────────────────────

def ingest(text: str) -> tuple[dict, list[Finding]]:
    """Parse a DESIGN.md document into the engine's 2-layer token shape.

    Returns (tokens, findings). `findings` uses the engine's Finding/Severity
    schema: BLOCK for front matter the fallback parser cannot safely
    interpret, FIX for unsupported colors / unresolved references, INFO for
    proposed semantic mappings and the always-missing dark theme (DESIGN.md
    carries no native dark-theme construct — one is never fabricated).
    """
    findings: list[Finding] = []
    fm, body, fm_findings = parse_design_md_frontmatter(text)
    findings.extend(fm_findings)

    tokens: dict = {
        "$meta": {
            "name": _extract_title(fm, body),
            "version": "0.1.0",
            "source": "DESIGN.md import",
        },
        "primitive": {},
        "semantic": {"light": {}, "dark": {}},
    }

    colors = fm.get("colors")
    if isinstance(colors, dict):
        proposed: list[str] = []
        for src_name, raw_val in colors.items():
            if not isinstance(raw_val, str):
                continue
            val = raw_val.strip()
            resolved = _resolve_ref(val, fm) if is_ref(val) else val
            if resolved is None:
                findings.append(Finding(
                    id="IMD-E02", severity=Severity.FIX.value, line=None,
                    found=f"colors.{src_name} reference {excerpt(val, 60)} did not resolve",
                    rule_ref="DESIGN.md interop",
                    fix_hint="fix the {path.to.token} reference or provide a literal color value"))
                continue
            if not isinstance(resolved, str):
                continue
            hexv = normalize_hex(resolved)
            if hexv is None:
                findings.append(Finding(
                    id="IMD-E03", severity=Severity.FIX.value, line=None,
                    found=f"colors.{src_name}: unsupported color format, provide hex "
                          f"({excerpt(resolved, 60)})",
                    rule_ref="DESIGN.md interop",
                    fix_hint="convert to hex (#RRGGBB) — oklch()/lab()/hsl()/named colors "
                              "are not auto-converted"))
                continue
            prim_name = to_snake(src_name)
            tokens["primitive"][prim_name] = {
                "$value": hexv, "$type": "color",
                "$description": f"Imported from DESIGN.md colors.{src_name}",
            }
            role = semantic_role(src_name)
            if role:
                tokens["semantic"]["light"][role] = f"{{{prim_name}}}"
                proposed.append(f"{role} -> {{{prim_name}}}")
        if proposed:
            findings.append(Finding(
                id="IMD-I01", severity=Severity.INFO.value, line=None,
                found="proposed semantic.light mappings (confirm with user): " + "; ".join(proposed),
                rule_ref="DESIGN.md interop",
                fix_hint="review and adjust role names before committing to semantic.light"))

    typography = fm.get("typography")
    if isinstance(typography, dict):
        font_family = typography.get("fontFamily")
        if isinstance(font_family, dict):
            font_out = {to_snake(k): v for k, v in font_family.items() if isinstance(v, str)}
            if font_out:
                tokens["font"] = font_out
        font_size = typography.get("fontSize")
        if isinstance(font_size, dict):
            fs_out = {to_snake(k): v for k, v in font_size.items() if isinstance(v, str)}
            if fs_out:
                tokens["fs"] = fs_out
        line_height = typography.get("lineHeight")
        if isinstance(line_height, dict):
            lh_out = {to_snake(k): (v if isinstance(v, str) else str(v))
                      for k, v in line_height.items()}
            if lh_out:
                tokens["lh"] = lh_out

    rounded = fm.get("rounded")
    if isinstance(rounded, dict):
        radius_out = {k: v for k, v in rounded.items() if isinstance(v, str)}
        if radius_out:
            tokens["radius"] = radius_out

    spacing = fm.get("spacing")
    if isinstance(spacing, dict):
        space_out = {str(k): v for k, v in spacing.items() if isinstance(v, str)}
        if space_out:
            tokens["space"] = space_out

    # DESIGN.md carries no native dark-theme construct — never fabricate one.
    if not tokens["semantic"]["dark"]:
        findings.append(Finding(
            id="IMD-I02", severity=Severity.INFO.value, line=None,
            found="no dark theme present in the DESIGN.md source",
            rule_ref="DESIGN.md interop",
            fix_hint="author semantic.dark by hand — a dark theme is not fabricated automatically"))

    return tokens, findings


# ──────────────────────────────────────────────────────────────────────────
# render — engine token dict -> DESIGN.md text
# ──────────────────────────────────────────────────────────────────────────

BODY_SECTIONS = (
    "Overview", "Colors", "Typography", "Layout",
    "Elevation & Depth", "Shapes", "Components", "Do's and Don'ts",
)


def _frontmatter_lines(tokens: dict, p) -> list[str]:
    meta = tokens.get("$meta", {}) or {}
    prim = tokens.get(p.primitive_layer, {}) or {}
    L: list[str] = ["---", f"title: {meta.get('name', 'Design System')}"]

    if prim:
        L.append("colors:")
        for name, node in prim.items():
            val = node.get("$value") if isinstance(node, dict) else node
            desc = node.get("$description") if isinstance(node, dict) else None
            line = f'  {name}: "{val}"'
            if desc:
                line += f"  # {desc}"
            L.append(line)

    font, fs, lh = tokens.get("font"), tokens.get("fs"), tokens.get("lh")
    if font or fs or lh:
        L.append("typography:")
        if font:
            L.append("  fontFamily:")
            L += [f'    {k}: "{v}"' for k, v in font.items()]
        if fs:
            L.append("  fontSize:")
            L += [f'    {k}: "{v}"' for k, v in fs.items()]
        if lh:
            L.append("  lineHeight:")
            L += [f'    {k}: "{v}"' for k, v in lh.items()]

    radius = tokens.get("radius")
    if radius:
        L.append("rounded:")
        L += [f'  {k}: "{v}"' for k, v in radius.items()]

    space = tokens.get("space")
    if space:
        L.append("spacing:")
        L += [f'  "{k}": "{v}"' for k, v in space.items()]

    L.append("---")
    return L


def _colors_table(prim: dict) -> list[str]:
    L = ["| Token | Value | Description |", "|---|---|---|"]
    for name, node in prim.items():
        val = node.get("$value") if isinstance(node, dict) else node
        desc = (node.get("$description") if isinstance(node, dict) else "") or ""
        L.append(f"| `{name}` | {val} | {desc} |")
    return L


def _typography_table(tokens: dict) -> list[str]:
    L = ["| Token | Value |", "|---|---|"]
    for section_key, label in (("font", "fontFamily"), ("fs", "fontSize"), ("lh", "lineHeight")):
        section = tokens.get(section_key)
        if isinstance(section, dict):
            for k, v in section.items():
                L.append(f"| `{label}.{k}` | {v} |")
    return L


def _values_table(section: dict, label: str) -> list[str]:
    L = ["| Token | Value |", "|---|---|"]
    for k, v in section.items():
        L.append(f"| `{label}.{k}` | {v} |")
    return L


_PLACEHOLDERS = {
    "Overview": "_Describe the product, audience, and design intent this system serves._",
    "Layout": "_Describe grid, breakpoints, and spacing rhythm (see spacing tokens)._",
    "Components": "_List components and usage guidance (variant/size/state/accessibility)._",
    "Do's and Don'ts": "- Do: reference tokens by name.\n- Don't: hardcode raw color/size literals.",
}


def _body_lines(tokens: dict, p) -> list[str]:
    prim = tokens.get(p.primitive_layer, {}) or {}
    L: list[str] = [""]
    for name in BODY_SECTIONS:
        L.append(f"## {name}")
        L.append("")
        if name == "Colors" and prim:
            L += _colors_table(prim)
            L.append("")
        elif name == "Typography" and (tokens.get("font") or tokens.get("fs") or tokens.get("lh")):
            L += _typography_table(tokens)
            L.append("")
        elif name == "Elevation & Depth" and tokens.get("shadow"):
            L += _values_table(tokens["shadow"], "shadow")
            L.append("")
        elif name == "Shapes" and tokens.get("radius"):
            L += _values_table(tokens["radius"], "radius")
            L.append("")
        else:
            L.append(_PLACEHOLDERS.get(name, f"_{name} — add guidance here._"))
            L.append("")
    return L


def render(tokens: dict, profile=None) -> str:
    """Render engine tokens into a valid DESIGN.md string (front matter + 8-section body).

    Deterministic: iterates dicts in their existing (insertion) order, so the
    same input tokens dict always renders to the same bytes.
    """
    p = profile or get_profile()
    L = _frontmatter_lines(tokens, p) + _body_lines(tokens, p)
    return "\n".join(L).rstrip() + "\n"
