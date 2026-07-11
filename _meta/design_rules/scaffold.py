# -*- coding: utf-8 -*-
"""DESIGN.md scaffolding — generates the standard section skeleton per methodology §5.

Generates an empty skeleton of the methodology §5 (DESIGN.md authoring
methodology) standard 7-section structure (Principles · Tokens · Components ·
Patterns · Accessibility · Do/Don't · Voice & Tone, + Governance). When token
JSON is provided, the §Tokens · §Accessibility tables are auto-filled from data.

Reference: METHODOLOGY §5 (DESIGN.md standard sections · authoring principles · templates)
"""
from __future__ import annotations

from .base import TokenContext, contrast_ratio, semantic_hex
from .profile import get_profile

STANDARD_SECTIONS = (
    ("Principles", "3-5 design principles — decision-making criteria."),
    ("Tokens", "Color/typography/spacing token table — definition of values (explicit values and rationale)."),
    ("Components", "Component list and usage — what to use when (variant/size/state/accessibility)."),
    ("Patterns", "Composition patterns and layout — screen composition rules."),
    ("Accessibility", "Contrast/keyboard/aria rules — WCAG 2.2 AA compliance criteria."),
    ("Do / Don't", "Recommended vs. forbidden examples — preventing misuse (tokens vs. hardcoding)."),
    ("Voice & Tone", "UX writing rules — text consistency."),
    ("Governance", "semver/contribution/adoption metrics — the operating model."),
)


def _tokens_table(ctx: TokenContext) -> list[str]:
    p = get_profile()
    sem = ctx.tokens.get(p.semantic_layer, {}).get("light", {})
    if not sem:
        return ["| Token | Value | Usage |", "|---|---|---|",
                "| color-... | #... | ... |"]
    L = ["| Token | Value(primitive) | Usage |", "|---|---|---|"]
    for name, value in sem.items():
        hexv = semantic_hex(ctx.tokens, "light", name, p) or "?"
        L.append(f"| `--{name}` | {value} ({hexv}) | _Describe usage_ |")
    return L


def _a11y_table(ctx: TokenContext) -> list[str]:
    p = get_profile()
    L = ["| Text token | Contrast (on bg) | Verdict |", "|---|---|---|"]
    for pair in p.a11y_pairs:
        fg_name, bg_name, role = pair[0], pair[1], pair[2]
        fg = semantic_hex(ctx.tokens, "light", fg_name, p)
        bg = semantic_hex(ctx.tokens, "light", bg_name, p)
        if fg is None or bg is None:
            continue
        ratio = round(contrast_ratio(fg, bg), p.a11y_round)
        thr = {"text": p.a11y_text_min, "large": p.a11y_large_min,
               "nontext": p.a11y_nontext_min}.get(role, p.a11y_text_min)
        verdict = "✓" if ratio >= thr else f"✗ ({role} only)"
        L.append(f"| {fg_name} on {bg_name} | {ratio} | {verdict} |")
    return L


def scaffold(ctx: TokenContext | None = None, title: str = "Design System") -> str:
    """Generate the DESIGN.md skeleton string. If ctx is given, auto-fill the Tokens/Accessibility tables."""
    L: list[str] = [f"# {title} (DESIGN.md)", ""]
    L.append("> Design SSoT read by both humans and AI (LLMs). Standard section structure per methodology §5.")
    L.append("> The token source of truth is `design-tokens.json`; `tokens.css` is a generated artifact (`gen_tokens.py`).")
    L.append("")
    for i, (name, hint) in enumerate(STANDARD_SECTIONS, 1):
        L.append(f"## {i}. {name}")
        L.append("")
        L.append(f"<!-- {hint} -->")
        L.append("")
        if name == "Tokens" and ctx is not None:
            L += _tokens_table(ctx)
            L.append("")
        elif name == "Accessibility" and ctx is not None:
            L += _a11y_table(ctx)
            L.append("")
            L.append("- Body text ≥4.5:1, large (≥18.66px bold/24px) ≥3:1. Focus indicators required.")
            L.append("- Do not convey state by color alone (pair with icon/text).")
            L.append("")
        elif name == "Principles":
            L += ["1. Clarity first — prioritize conveying information over decoration.",
                  "2. Consistency — the same solution for the same problem (tokens only, no hardcoding).",
                  "3. Accessibility by default — WCAG 2.2 AA.", ""]
        elif name == "Do / Don't":
            L += ["- ✅ Use tokens: `hsl(var(--primary))` / `var(--space-4)`",
                  "- ❌ Hardcoded: `#BA3D04` / `16px`", ""]
    return "\n".join(L).rstrip() + "\n"
