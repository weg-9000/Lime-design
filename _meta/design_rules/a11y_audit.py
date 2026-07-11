# -*- coding: utf-8 -*-
"""Accessibility audit rules (D-A01~D-A04) — target: token JSON / WCAG 2.2 AA.

Automates the methodology's P0 audit checklist (accessibility) · P1 Foundation ·
DESIGN §5 contrast audit. **Freezes** hand-verified values (e.g. muted
#706A56=5.1 · info-strong #4F668D=5.5 · caramel background-only) to watch for
regressions (D-A04).

D-A01 (BLOCK): text pair contrast ratio < AA (4.5:1)
D-A02 (FIX):   large/non-text pair contrast ratio < 3:1
D-A03 (BLOCK): a text-forbidden color (e.g. caramel) used as `*-foreground` (foreground)
D-A04 (BLOCK): contrast regression anchor (frozen verified value) mismatch — formula regression watch

References: DESIGN §5 (WCAG 2.2 AA audit table) · METHODOLOGY §1 (P0) · §2 (P1)
"""
from __future__ import annotations

from .base import (
    Finding, Severity, TokenContext, contrast_ratio, semantic_hex,
    resolve_primitive_hex, is_ref, ref_name,
)
from .profile import get_profile


def _role_min(role: str, p) -> float:
    return {"text": p.a11y_text_min, "large": p.a11y_large_min,
            "nontext": p.a11y_nontext_min}.get(role, p.a11y_text_min)


def _check_pairs(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    theme = "light"  # default audit theme (light-first); dark is a future extension
    for pair in p.a11y_pairs:
        fg_name, bg_name, role = pair[0], pair[1], pair[2]
        thr = float(pair[3]) if len(pair) > 3 else _role_min(role, p)
        fg = semantic_hex(ctx.tokens, theme, fg_name, p)
        bg = semantic_hex(ctx.tokens, theme, bg_name, p)
        if fg is None or bg is None:
            continue  # token missing — reported separately by the DTCG rules
        ratio = round(contrast_ratio(fg, bg), p.a11y_round)
        if ratio < thr:
            found = f"{fg_name}({fg}) on {bg_name}({bg}) = {ratio}:1 < {thr}:1 ({role})"
            if role == "text":
                out.append(Finding(
                    id="D-A01", severity=Severity.BLOCK.value, line=None, found=found,
                    rule_ref="DESIGN §5 / WCAG 2.2 AA",
                    fix_hint="Use a darker variant for text (e.g. info→info-strong) or adjust the color"))
            else:
                out.append(Finding(
                    id="D-A02", severity=Severity.FIX.value, line=None, found=found,
                    rule_ref="DESIGN §5 / WCAG 2.2 AA",
                    fix_hint="Use only for large/non-text purposes, or increase contrast"))
    return out


def _check_forbidden_text_color(ctx: TokenContext) -> list[Finding]:
    """Check whether a text-forbidden primitive (background-only) leaks into `*-foreground`."""
    p = get_profile()
    out: list[Finding] = []
    prim = ctx.tokens.get(p.primitive_layer, {})
    # profile-declared + $description-marker-based auto candidates
    forbidden = set(p.text_forbidden_primitives)
    for name, node in prim.items():
        if isinstance(node, dict):
            desc = str(node.get("$description", ""))
            if any(m in desc for m in p.text_forbidden_desc_markers):
                forbidden.add(name)
    sem = ctx.tokens.get(p.semantic_layer, {})
    for theme, mapping in sem.items():
        if not isinstance(mapping, dict):
            continue
        for key, value in mapping.items():
            if key.endswith("-foreground") and is_ref(value) and ref_name(value) in forbidden:
                out.append(Finding(
                    id="D-A03", severity=Severity.BLOCK.value, line=None,
                    found=f"semantic[{theme}].{key} = {value} — text-forbidden color used as foreground",
                    rule_ref="DESIGN §5 / §6 Don't",
                    fix_hint=f"'{ref_name(value)}' is background/chip only (insufficient contrast). Use a contrast-verified color for foreground"))
    return out


def _check_anchors(ctx: TokenContext) -> list[Finding]:
    """Contrast regression anchors — verify frozen values still match the engine's formula (data-independent)."""
    p = get_profile()
    out: list[Finding] = []
    for label, fg_hex, bg_hex, expected in p.contrast_anchors:
        got = round(contrast_ratio(fg_hex, bg_hex), p.a11y_round)
        if abs(got - float(expected)) > p.contrast_anchor_tol:
            out.append(Finding(
                id="D-A04", severity=Severity.BLOCK.value, line=None,
                found=f"anchor '{label}': {fg_hex} on {bg_hex} = {got}:1 ≠ frozen {expected}:1",
                rule_ref="DESIGN §5 audit table",
                fix_hint="Contrast formula regression, or the frozen value needs updating (profile contrast_anchors)"))
    return out


def run(ctx: TokenContext) -> list[Finding]:
    out: list[Finding] = []
    out += _check_pairs(ctx)
    out += _check_forbidden_text_color(ctx)
    out += _check_anchors(ctx)
    return out


# ──────────────────────────────────────────────────────────────────────────
# Audit report helper (for humans — regenerates the DESIGN §5 table)
# ──────────────────────────────────────────────────────────────────────────

def audit_table(ctx: TokenContext) -> list[dict]:
    """Produce a (fg, bg, ratio, role, threshold, pass) table across every a11y pair."""
    p = get_profile()
    rows: list[dict] = []
    for pair in p.a11y_pairs:
        fg_name, bg_name, role = pair[0], pair[1], pair[2]
        thr = float(pair[3]) if len(pair) > 3 else _role_min(role, p)
        fg = semantic_hex(ctx.tokens, "light", fg_name, p)
        bg = semantic_hex(ctx.tokens, "light", bg_name, p)
        if fg is None or bg is None:
            continue
        ratio = round(contrast_ratio(fg, bg), p.a11y_round)
        rows.append({
            "fg": fg_name, "fg_hex": fg, "bg": bg_name, "bg_hex": bg,
            "ratio": ratio, "role": role, "min": thr, "pass": ratio >= thr,
        })
    return rows
