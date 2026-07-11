# -*- coding: utf-8 -*-
"""DTCG validation rules (D-T01~D-T06) — target: token JSON.

Enforces methodology P1 (foundation design) §2-3 DTCG standard + §2-2 token
layers (reference type).

D-T01 (BLOCK): every token (DTCG node, excluding primitive/radius/space/… scalars) has $value
D-T02 (BLOCK): $type is within the allowed set (profile.dtcg_valid_types)
D-T03 (FIX):   primitive $description recommended (for collaboration/AI context)
D-T04 (BLOCK): semantic reference {x} resolves to a primitive (integrity)
D-T05 (BLOCK): layer discipline — semantic values must be primitive references (no direct hex)
D-T06 (INFO):  primitives that are defined but not referenced by any semantic (unused)
D-T07 (INFO):  $deprecated token present (emitted by the loader — base.normalize_tokens)
D-T08 (FIX):   DTCG 2025.10 color value has no supported conversion (emitted by the loader)

D-T07/D-T08 are raised at token-load time (base.normalize_tokens, DTCG 2025.10
read-compatibility) rather than by a check function here; run() surfaces them
via ctx.load_findings so callers only need to call dtcg_validate.run(ctx).

References: METHODOLOGY §2-2/§2-3 · DESIGN §2 (2-layer DTCG)
"""
from __future__ import annotations

from .base import Finding, Severity, TokenContext, is_ref, ref_name, excerpt
from .profile import get_profile


def _is_dtcg_node(v) -> bool:
    return isinstance(v, dict) and "$value" in v


def _check_primitive(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    prim = ctx.tokens.get(p.primitive_layer, {})
    for name, node in prim.items():
        if not isinstance(node, dict):
            out.append(Finding(
                id="D-T01", severity=Severity.BLOCK.value, line=None,
                found=f"primitive '{name}' is not a DTCG node: {excerpt(str(node), 60)}",
                rule_ref="METHODOLOGY §2-3 DTCG",
                fix_hint='Use the format { "$value": "#RRGGBB", "$type": "color", "$description": "…" }',
            ))
            continue
        if "$value" not in node:
            out.append(Finding(
                id="D-T01", severity=Severity.BLOCK.value, line=None,
                found=f"primitive '{name}' is missing $value",
                rule_ref="METHODOLOGY §2-3 DTCG", fix_hint="Add $value"))
        t = node.get("$type")
        if t is None or t not in p.dtcg_valid_types:
            out.append(Finding(
                id="D-T02", severity=Severity.BLOCK.value, line=None,
                found=f"primitive '{name}' has invalid $type: {t!r}",
                rule_ref="METHODOLOGY §2-3 DTCG",
                fix_hint=f"Use one of the allowed types: {', '.join(p.dtcg_valid_types)}"))
        if "$description" not in node or not str(node.get("$description", "")).strip():
            out.append(Finding(
                id="D-T03", severity=Severity.FIX.value, line=None,
                found=f"primitive '{name}' is missing $description",
                rule_ref="METHODOLOGY §2-3 / DESIGN §2",
                fix_hint="Add purpose/rationale to $description (for collaboration/AI context)"))
    return out


def _check_semantic(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    prim = ctx.tokens.get(p.primitive_layer, {})
    sem = ctx.tokens.get(p.semantic_layer, {})
    for theme, mapping in sem.items():
        if not isinstance(mapping, dict):
            continue
        for name, value in mapping.items():
            if is_ref(value):
                # D-T04: reference integrity
                rn = ref_name(value)
                if rn not in prim:
                    out.append(Finding(
                        id="D-T04", severity=Severity.BLOCK.value, line=None,
                        found=f"semantic[{theme}].{name} → {{{rn}}} unresolved (primitive missing)",
                        rule_ref="METHODOLOGY §2-2 reference type",
                        fix_hint=f"Define '{rn}' in primitive or fix the reference"))
            elif isinstance(value, str) and value.startswith("#"):
                # D-T05: layer discipline violation (direct hex)
                out.append(Finding(
                    id="D-T05", severity=Severity.BLOCK.value, line=None,
                    found=f"semantic[{theme}].{name} direct hex: {value}",
                    rule_ref="METHODOLOGY §2-2 3-layer model",
                    fix_hint="semantic must reference primitive: promote the value to primitive and use {ref}"))
            # anything else (nested dicts etc.) is out of scope for this stage
    return out


def _check_unused_primitive(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    prim = ctx.tokens.get(p.primitive_layer, {})
    sem = ctx.tokens.get(p.semantic_layer, {})
    referenced: set[str] = set()
    for mapping in sem.values():
        if isinstance(mapping, dict):
            for value in mapping.values():
                if is_ref(value):
                    referenced.add(ref_name(value))  # type: ignore[arg-type]
    unused = [n for n in prim if n not in referenced]
    if unused:
        return [Finding(
            id="D-T06", severity=Severity.INFO.value, line=None,
            found=f"{len(unused)} unused primitive(s): {', '.join(sorted(unused))}",
            rule_ref="DESIGN §2 single source of truth",
            fix_hint="Ignore if intentional palette reserve, otherwise review for cleanup")]
    return []


def run(ctx: TokenContext) -> list[Finding]:
    out: list[Finding] = list(ctx.load_findings)  # D-T07/D-T08 from the loader (base.normalize_tokens)
    out += _check_primitive(ctx)
    out += _check_semantic(ctx)
    out += _check_unused_primitive(ctx)
    return out
