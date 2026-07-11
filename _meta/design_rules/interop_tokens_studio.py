# -*- coding: utf-8 -*-
"""Tokens Studio (legacy plugin export) -> engine SSoT import.

Tokens Studio for Figma exports token *sets* (e.g. `global`, `light`, `dark`)
as a flat top-level JSON object, each set holding (possibly nested) leaf
tokens shaped `{"value": ..., "type": ..., "description"?: ...}` — the
pre-DTCG shape (`value`/`type`, no `$` prefix). This module detects that
shape and converts it into the engine's SSoT shape (`$meta` / `primitive` /
`semantic.light`+`dark` / `radius` / `space` / `fs` / `lh` / `font` / `shadow`),
the same shape `base.load_tokens()` / `dtcg_validate` / `token_gen` expect.

Conversion rules:
- `value` -> `$value`, `type` -> `$type`, `description` -> `$description`.
- Set named `global` (or the sole non-theme set) is the primitive source.
  Sets named `light`/`dark` become semantic themes; a semantic leaf is only
  convertible when its value is a `{set.path.to.leaf}` reference — the
  reference's leading `<primitive-set-name>.` segment is stripped and the
  remainder's `.` separators become `_`, matching the primitive flatten below.
- Nested groups flatten to snake_case names joined by `_` (e.g.
  `color.brand.ink` -> `color_brand_ink`).
- `borderRadius`/`spacing`/`sizing` route into `radius`/`space` by type;
  generic `dimension` routes there too when the flattened path itself names
  the group ("...radius...", "...spac.../...siz..."), else it stays under
  `primitive` with the mapped `$type` (ambiguous placement is not guessed at).
- `$themes` / `$metadata` (Tokens Studio's own bookkeeping arrays/objects)
  carry no primitive/semantic data and are ignored, with an INFO finding.
- Anything not cleanly convertible (unmapped `type`, a non-reference semantic
  leaf, …) is never silently dropped: the token is still emitted where
  possible and a FIX finding names the exact path.

References: METHODOLOGY §2-2/§2-3 (DTCG reference type) — Tokens Studio is an
external legacy format, not part of the DTCG spec itself.
"""
from __future__ import annotations

import re
from typing import Any

from .base import Finding, Severity, excerpt

_REF_RE = re.compile(r"^\{([^}]+)\}$")

# Tokens Studio `type` -> engine DTCG `$type`.
_TYPE_MAP: dict[str, str] = {
    "color": "color",
    "borderRadius": "dimension",
    "spacing": "dimension",
    "sizing": "dimension",
    "dimension": "dimension",
    "borderWidth": "dimension",
    "fontSizes": "dimension",
    "fontFamilies": "fontFamily",
    "fontWeights": "fontWeight",
    "lineHeights": "number",
    "opacity": "number",
    "boxShadow": "shadow",
    "other": "number",
}
_RADIUS_TYPES = {"borderRadius"}
_SPACE_TYPES = {"spacing", "sizing"}
_IGNORED_TOP_KEYS = ("$themes", "$metadata")


# ──────────────────────────────────────────────────────────────────────────
# detect
# ──────────────────────────────────────────────────────────────────────────

def _is_ts_leaf(node: Any) -> bool:
    """A Tokens Studio leaf token: has `value`, lacks `$value`, and `value`
    itself isn't a nested group (a dict)."""
    return (
        isinstance(node, dict)
        and "value" in node
        and "$value" not in node
        and not isinstance(node.get("value"), dict)
    )


def _scan_for_ts_leaf(node: dict) -> bool:
    if _is_ts_leaf(node):
        return True
    for k, v in node.items():
        if k == "$value":
            continue  # a DTCG node's own value container, not a nested group
        if isinstance(v, dict) and _scan_for_ts_leaf(v):
            return True
    return False


def detect(data: dict) -> bool:
    """True if `data` looks like a Tokens Studio legacy export: some leaf
    dict has `value` but not `$value` (the DTCG-native key)."""
    if not isinstance(data, dict):
        return False
    for k, v in data.items():
        if k in _IGNORED_TOP_KEYS:
            continue
        if isinstance(v, dict) and _scan_for_ts_leaf(v):
            return True
    return False


# ──────────────────────────────────────────────────────────────────────────
# convert
# ──────────────────────────────────────────────────────────────────────────

def _flatten(group: dict, prefix: str = "") -> dict[str, dict]:
    """Flatten nested Tokens Studio groups to {snake_case_path: leaf_node}."""
    out: dict[str, dict] = {}
    for k, v in group.items():
        name = f"{prefix}_{k}" if prefix else str(k)
        if _is_ts_leaf(v):
            out[name] = v
        elif isinstance(v, dict):
            out.update(_flatten(v, name))
        # anything else (list, scalar) at group level isn't a Tokens Studio
        # leaf or group shape — silently skipping here is fine; it wasn't a
        # token to begin with (e.g. Tokens Studio's stray non-dict noise).
    return out


def _route_group(ts_type: str, path: str) -> str | None:
    if ts_type in _RADIUS_TYPES:
        return "radius"
    if ts_type in _SPACE_TYPES:
        return "space"
    if ts_type == "dimension":
        low = path.lower()
        if "radius" in low:
            return "radius"
        if "spac" in low or "siz" in low:
            return "space"
    return None


def _pick_primitive_set_name(sets: dict[str, dict], theme_set_names: list[str]) -> str | None:
    if "global" in sets:
        return "global"
    non_theme = [k for k in sets if k not in theme_set_names]
    return non_theme[0] if len(non_theme) == 1 else None


def convert(data: dict) -> tuple[dict, list[Finding]]:
    """Convert a Tokens Studio legacy export into the engine SSoT shape.

    Returns (tokens, findings). Never raises on odd/partial input — every gap
    is reported as a Finding instead (FIX for unconvertible/unmapped items,
    INFO for intentionally-ignored Tokens Studio bookkeeping).
    """
    findings: list[Finding] = []
    if not isinstance(data, dict):
        return {}, [Finding(
            id="TS01", severity=Severity.FIX.value, line=None,
            found="input is not a Tokens Studio JSON object",
            rule_ref="Tokens Studio import",
            fix_hint="Provide a Tokens Studio export object (top-level token sets)")]

    if any(k in data for k in _IGNORED_TOP_KEYS):
        present = [k for k in _IGNORED_TOP_KEYS if k in data]
        findings.append(Finding(
            id="TS02", severity=Severity.INFO.value, line=None,
            found=f"{', '.join(present)} present — ignored (Tokens Studio bookkeeping, "
                  f"no primitive/semantic token data)",
            rule_ref="Tokens Studio import",
            fix_hint="Review manually only if custom theme wiring beyond light/dark is required"))

    sets = {k: v for k, v in data.items() if k not in _IGNORED_TOP_KEYS and isinstance(v, dict)}
    theme_set_names = [k for k in sets if k in ("light", "dark")]
    primitive_set_name = _pick_primitive_set_name(sets, theme_set_names)

    out: dict[str, Any] = {
        "$meta": {"name": "tokens-studio-import",
                  "note": "Converted from a Tokens Studio legacy export by scripts/import_tokens.py"},
        "primitive": {}, "semantic": {"light": {}, "dark": {}},
        "radius": {}, "space": {}, "fs": {}, "lh": {}, "font": {}, "shadow": {},
    }

    # ── primitive source ────────────────────────────────────────────────
    prim_leaves: dict[str, dict] = {}
    if primitive_set_name:
        prim_leaves = _flatten(sets[primitive_set_name])
    else:
        # No single obvious primitive set (no 'global', multiple non-theme
        # sets) — best-effort: flatten every non-theme set, prefixed by its
        # set name so paths stay unambiguous. Still honest: nothing is lost.
        for name, s in sets.items():
            if name in theme_set_names:
                continue
            prim_leaves.update(_flatten(s, name))

    for path, leaf in prim_leaves.items():
        ts_type = leaf.get("type")
        engine_type = _TYPE_MAP.get(ts_type)
        if engine_type is None:
            findings.append(Finding(
                id="TS03", severity=Severity.FIX.value, line=None,
                found=f"primitive.{path}: unmapped Tokens Studio type {ts_type!r}",
                rule_ref="Tokens Studio import",
                fix_hint="Map this type manually, or extend interop_tokens_studio._TYPE_MAP"))
        group = _route_group(ts_type, path)
        if group:
            out[group][path] = leaf.get("value")
            continue
        node: dict[str, Any] = {"$value": leaf.get("value"), "$type": engine_type or ts_type}
        if "description" in leaf:
            node["$description"] = leaf["description"]
        out["primitive"][path] = node

    # ── theme sets -> semantic ───────────────────────────────────────────
    for theme in theme_set_names:
        for path, leaf in _flatten(sets[theme]).items():
            v = leaf.get("value")
            ref_body = ref_name_from_ts_value(v, primitive_set_name)
            if ref_body is not None:
                out["semantic"][theme][path] = "{" + ref_body + "}"
            else:
                findings.append(Finding(
                    id="TS04", severity=Severity.FIX.value, line=None,
                    found=f"semantic.{theme}.{path}: value is not a set reference "
                          f"({excerpt(str(v), 60)})",
                    rule_ref="Tokens Studio import",
                    fix_hint="Tokens Studio semantic leaves must reference the primitive set, "
                             f"e.g. {{{primitive_set_name or 'global'}.color.x}}"))

    return out, findings


def ref_name_from_ts_value(value: Any, primitive_set_name: str | None) -> str | None:
    """`{global.color.paper}` -> `color_paper` (strip the primitive-set prefix,
    flatten remaining dots to underscores, matching `_flatten`'s naming). None
    if `value` isn't a `{...}` reference at all."""
    if not isinstance(value, str):
        return None
    m = _REF_RE.match(value)
    if not m:
        return None
    body = m.group(1)
    if primitive_set_name and body.startswith(f"{primitive_set_name}."):
        body = body[len(primitive_set_name) + 1:]
    return body.replace(".", "_")
