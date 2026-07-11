# -*- coding: utf-8 -*-
"""Token generator — design-tokens.json (SSoT) -> tokens.css.

The transform step of methodology P3 (integration/automation)'s token
pipeline. This is the canonical **port and generalization** of docs/DESIGN/
gen_tokens.py's logic into the engine. Data (JSON/CSS) stays in docs; the
engine only owns the transform *tooling* (METHODOLOGY §Architecture: engine != data).

- 2-layer (primitive -> semantic, DTCG reference type), light-first (dark is opt-in via `[data-theme]`)
- Colors are emitted as HSL channels (`H S% L%`) — compatible with Tailwind/shadcn's `hsl(var(--x))` consumption
- Domain labels (generator name, SSoT notation) come from the profile — the
  default value is bound to the first instance and guarantees
  **byte-identity** with DESIGN/tokens.css.
- Ready for multi-output (**Abstract Factory**): the `RENDERERS` registry
  produces platform-specific concrete renderers (currently CSS; iOS Swift ·
  Android XML · RN JS planned) — the canonical pattern from methodology P3
  §4-2 (multi-platform output). Adding a new platform is a single renderer
  function registration.

References: METHODOLOGY §4 (P3 pipeline) / DESIGN §2·§9 (token SSoT)
"""
from __future__ import annotations

from .base import hex_to_hsl, is_ref, ref_name
from .profile import DesignProfile, get_profile


def _resolve(value, prim: dict) -> str:
    """Resolve a semantic value (reference or direct hex) to hex (1-step resolution; matches the docs generator)."""
    if is_ref(value):
        node = prim[ref_name(value)]
        return node["$value"] if isinstance(node, dict) else node
    return value


def _color_block(mapping: dict, prim: dict, indent: str) -> list[str]:
    out = []
    for name, raw in mapping.items():
        hexv = _resolve(raw, prim)
        ref = f"  ← {raw}" if is_ref(raw) else ""
        out.append(f"{indent}--{name}: {hex_to_hsl(hexv)}; /* {hexv}{ref} */")
    return out


def render_css(tokens: dict, profile: DesignProfile | None = None) -> str:
    """Render a design-tokens.json dict into a tokens.css string.

    With the default profile (first-instance), this is **byte-identical** to DESIGN/tokens.css.
    """
    p = profile or get_profile()
    meta = tokens.get("$meta", {})
    prim = tokens[p.primitive_layer]
    ind = p.css_indent
    L: list[str] = []
    L.append(f"/* AUTO-GENERATED — design-tokens.json → {p.generator_label}. Do not hand-edit.")
    L.append(f"   SSoT: {p.ssot_label} · mode: {meta.get('theme_mode', p.theme_mode_default)} · color: HSL channels. */")
    L.append(":root {")
    L.append(f"{ind}/* Colors (semantic, light) — resolved from primitive references */")
    L += _color_block(tokens[p.semantic_layer]["light"], prim, ind)
    L.append("")
    rad = tokens["radius"]
    L.append(f"{ind}/* Shape */")
    L.append(f"{ind}--radius: {rad['DEFAULT']};")
    for k, v in rad.items():
        if k != "DEFAULT":
            L.append(f"{ind}--radius-{k}: {v};")
    L.append("")
    L.append(f"{ind}/* Spacing (customer portal baseline — generous) */")
    for k, v in tokens["space"].items():
        L.append(f"{ind}--space-{k}: {v};")
    L.append("")
    L.append(f"{ind}/* Typography */")
    for k, v in tokens["fs"].items():
        L.append(f"{ind}--fs-{k}: {v};")
    for k, v in tokens["lh"].items():
        L.append(f"{ind}--lh-{k}: {v};")
    for k in ("heading", "ui", "mono"):
        L.append(f"{ind}--font-{k}: {tokens['font'][k]};")
    L.append("")
    L.append(f"{ind}/* Depth */")
    for k, v in tokens["shadow"].items():
        L.append(f"{ind}--shadow-{k}: {v};")
    L.append("}")
    L.append("")
    L.append(f'/* Dark — opt-in (light-first). Enable via <html data-theme="dark">. */')
    L.append(f'{p.dark_selector} {{')
    L += _color_block(tokens[p.semantic_layer]["dark"], prim, ind)
    L.append("}")
    return "\n".join(L) + "\n"


# Multi-output registry (Abstract Factory) — extension point for future iOS(Swift)/Android(XML)/RN(JS) output.
# Format key -> concrete renderer. render() is the factory entry point; a new platform
# is added by registering one line here.
RENDERERS = {
    "css": render_css,
}


def render(tokens: dict, fmt: str = "css", profile: DesignProfile | None = None) -> str:
    if fmt not in RENDERERS:
        raise ValueError(f"unsupported output format: {fmt} (supported: {sorted(RENDERERS)})")
    return RENDERERS[fmt](tokens, profile)
