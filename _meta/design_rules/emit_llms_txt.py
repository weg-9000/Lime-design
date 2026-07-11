# -*- coding: utf-8 -*-
"""llms.txt emitter — expose the design system to AI coding agents (LLMs).

Renders an `llms.txt` file following the convention popularized by Nuxt UI /
Ant Design's own llms.txt: a compact, machine-readable summary an AI coding
agent can read instead of the full DESIGN.md, covering *what tokens exist*
and *how to use them*. Pure transform — reads token JSON (+ optional
DESIGN.md text) and renders deterministic, byte-stable markdown. The engine
holds no data of its own; callers supply the token dict (and, if available,
DESIGN.md's text) via `scripts/gen_llms_txt.py`.

References: METHODOLOGY §2 (P1 token 3-layer model) · §5 (DESIGN.md sections)
"""
from __future__ import annotations

import re

from .base import semantic_hex
from .profile import DesignProfile, get_profile

_HEADING_RE = re.compile(r"^##\s+(.*)$", re.MULTILINE)
_SLUG_STRIP_RE = re.compile(r"[^\w\s-]")
_SLUG_WS_RE = re.compile(r"\s+")


def _slugify(text: str) -> str:
    s = _SLUG_STRIP_RE.sub("", text.strip().lower())
    return _SLUG_WS_RE.sub("-", s)


def _design_name(tokens: dict, profile: DesignProfile) -> str:
    meta = tokens.get("$meta", {})
    name = meta.get("name")
    return name if isinstance(name, str) and name.strip() else profile.name


def _summary_line(tokens: dict) -> str:
    """One-line summary — first sentence of $meta.note if present, else a generic line."""
    meta = tokens.get("$meta", {})
    note = meta.get("note")
    if isinstance(note, str) and note.strip():
        first = note.strip().split(". ")[0].rstrip(".")
        return f"{first}."
    return "Design tokens and usage rules exposed for AI coding agents."


def _token_lines(tokens: dict, profile: DesignProfile) -> list[str]:
    """Compact token list — semantic (light) tokens resolved to hex, plus group counts."""
    prim = tokens.get(profile.primitive_layer, {})
    sem_light = tokens.get(profile.semantic_layer, {}).get("light", {})
    space = tokens.get("space", {})
    fs = tokens.get("fs", {})
    lh = tokens.get("lh", {})
    n_typography = len(fs) + len(lh)
    lines = [f"- {len(prim)} primitive colors · {len(space)} spacing steps · "
             f"{n_typography} typography scales"]
    for name in sem_light:
        hexv = semantic_hex(tokens, "light", name, profile)
        lines.append(f"- `--{name}` → {hexv or '?'}")
    return lines


def _usage_rules() -> list[str]:
    return [
        "- Reference tokens as CSS custom properties, e.g. `hsl(var(--primary))` or "
        "`var(--space-4)` — never hardcode a hex color or a px/rem value.",
        "- Every color, spacing, and typography decision should resolve through a token; "
        "if no token fits, add one instead of inlining a literal.",
        "- Dark theme is opt-in via `[data-theme=\"dark\"]` on a root element — do not "
        "branch styling on `prefers-color-scheme` alone.",
        "- Component variants/sizes/states come from the design system's documented "
        "components, not ad-hoc one-off styles.",
    ]


def _docs_lines(design_md_text: str | None) -> list[str]:
    if not design_md_text:
        return ["- (DESIGN.md not provided — no section links available)"]
    headings = [h.strip() for h in _HEADING_RE.findall(design_md_text)]
    if not headings:
        return ["- (DESIGN.md provided but no `## ` sections were found)"]
    return [f"- [{h}](DESIGN.md#{_slugify(h)})" for h in headings]


def render_llms_txt(tokens: dict, design_md_text: str | None = None,
                     profile: DesignProfile | None = None) -> str:
    """Render an `llms.txt` exposing tokens + usage rules to AI coding agents.

    Deterministic / byte-stable: the same (tokens, design_md_text, profile)
    always produces the same string — token iteration follows the input
    token JSON's own key order, so no sorting/hashing enters the output.

    Sections: H1 (design-system name) + one-line summary, "## Design tokens"
    (semantic light tokens resolved to hex + primitive/spacing/typography
    counts), "## Usage rules" (CSS custom properties, no hardcoding, dark
    theme via `[data-theme="dark"]`), "## Docs" (DESIGN.md section links,
    when `design_md_text` is given).
    """
    p = profile or get_profile()
    name = _design_name(tokens, p)
    lines = [f"# {name}", "", f"> {_summary_line(tokens)}", "",
              "## Design tokens", ""]
    lines += _token_lines(tokens, p)
    lines += ["", "## Usage rules", ""]
    lines += _usage_rules()
    lines += ["", "## Docs", ""]
    lines += _docs_lines(design_md_text)
    return "\n".join(lines).rstrip() + "\n"
