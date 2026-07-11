# -*- coding: utf-8 -*-
"""lime-design engine — shared foundation.

The Finding dataclass, Severity enum, color conversion/contrast-ratio formulas,
token loader/reference resolution, TokenContext, and DocContext. Every rule
module (dtcg_validate/a11y_audit/ref_gate/governance) and the generator
(token_gen) import this module.

References:
- METHODOLOGY.md §2 (P1 token 3-layer model · DTCG) · §5 (DESIGN.md) · §1 (P0 audit)
- DESIGN/DESIGN.md §2 Tokens · §5 Accessibility (WCAG 2.2 AA)
- WCAG 2.x relative luminance / contrast ratio
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict, field
from enum import Enum
from pathlib import Path
from typing import Any


# ──────────────────────────────────────────────────────────────────────────
# Severity
# ──────────────────────────────────────────────────────────────────────────

class Severity(str, Enum):
    """Deterministic gate severity — maps to exit code."""
    BLOCK = "BLOCK"   # blocks progress (exit 2)
    FIX = "FIX"       # recommended fix (exit 1)
    INFO = "INFO"     # informational (exit 0)


# ──────────────────────────────────────────────────────────────────────────
# Finding result schema (isomorphic with revamp's Check)
# ──────────────────────────────────────────────────────────────────────────

@dataclass
class Finding:
    """A single rule violation result."""
    id: str                      # e.g. "D-T01" (references the catalog)
    severity: str                # Severity.value
    line: int | None             # 0-indexed line number. None = whole file / no line
    found: str                   # excerpt of the violation (max 200 chars)
    rule_ref: str                # e.g. "DESIGN.md §5" / "METHODOLOGY §2"
    fix_hint: str = ""           # recommended fix

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def excerpt(text: str, limit: int = 200) -> str:
    s = (text or "").strip().replace("\n", " ⏎ ")
    return s[:limit] + "…" if len(s) > limit else s


# ──────────────────────────────────────────────────────────────────────────
# Color conversion — hex <-> HSL (preserves the gen_tokens.py formula for byte-identity with the generator)
# ──────────────────────────────────────────────────────────────────────────

def hex_to_rgb(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def hex_to_hsl(value: str) -> str:
    """hex -> 'H S% L%' CSS HSL channel string. (same formula as docs/gen_tokens.py)"""
    h = value.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    mx, mn = max(r, g, b), min(r, g, b)
    light = (mx + mn) / 2
    delta = mx - mn
    if delta == 0:
        hue = sat = 0.0
    else:
        sat = delta / (1 - abs(2 * light - 1))
        if mx == r:
            hue = ((g - b) / delta) % 6
        elif mx == g:
            hue = (b - r) / delta + 2
        else:
            hue = (r - g) / delta + 4
        hue *= 60
    return f"{round(hue)} {round(sat * 100)}% {round(light * 100)}%"


# ──────────────────────────────────────────────────────────────────────────
# Contrast ratio — WCAG 2.x relative luminance / contrast ratio
# ──────────────────────────────────────────────────────────────────────────

def _linearize(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * _linearize(r) + 0.7152 * _linearize(g) + 0.0722 * _linearize(b)


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG contrast ratio (1.0~21.0) between two hex colors. Order-independent."""
    l1, l2 = relative_luminance(fg), relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


# ──────────────────────────────────────────────────────────────────────────
# Token loading / reference resolution
# ──────────────────────────────────────────────────────────────────────────

REF_RE = re.compile(r"^\{([^}]+)\}$")


def load_tokens(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def merge_tokens(base: dict, override: dict) -> dict:
    """Deep-merge override onto base tokens — brand override (tenant instantiation).

    A tenant usually overrides only a subset of primitives (brand color/font/radius),
    while inheriting the semantic structure, scale, and a11y discipline from the shared
    base. Override's leaf values take precedence; keys not specified stay as base
    (deep-merge). Because semantic references primitive by name, swapping out just the
    primitive rebrands the whole theme.

    Example: overriding base.primitive.pure_orange with a tenant brand color makes
    semantic primary={pure_orange} automatically resolve to the new color.
    """
    import copy

    out = copy.deepcopy(base)

    def _merge(dst: dict, src: dict) -> None:
        for k, v in src.items():
            if isinstance(v, dict) and isinstance(dst.get(k), dict):
                _merge(dst[k], v)
            else:
                dst[k] = copy.deepcopy(v)

    if isinstance(override, dict):
        _merge(out, override)
    return out


def is_ref(value: Any) -> bool:
    return isinstance(value, str) and bool(REF_RE.match(value))


def ref_name(value: str) -> str | None:
    m = REF_RE.match(value)
    return m.group(1) if m else None


def resolve_primitive_hex(value: str, primitive: dict) -> str | None:
    """Resolve a semantic value ('{off_white}' or a direct hex) to a primitive hex.

    Returns None if the primitive is missing or there's a reference cycle.
    """
    seen: set[str] = set()
    cur = value
    while is_ref(cur):
        name = ref_name(cur)  # type: ignore[arg-type]
        if name is None or name in seen:
            return None
        seen.add(name)
        node = primitive.get(name)
        if node is None:
            return None
        cur = node["$value"] if isinstance(node, dict) else node
    return cur if isinstance(cur, str) and cur.startswith("#") else (cur if isinstance(cur, str) else None)


def semantic_hex(tokens: dict, theme: str, name: str, profile) -> str | None:
    """Resolve semantic[theme][name] or primitive[name] to hex."""
    prim = tokens.get(profile.primitive_layer, {})
    sem = tokens.get(profile.semantic_layer, {}).get(theme, {})
    if name in sem:
        return resolve_primitive_hex(sem[name], prim)
    if name in prim:
        node = prim[name]
        v = node["$value"] if isinstance(node, dict) else node
        return v if isinstance(v, str) else None
    return None


# ──────────────────────────────────────────────────────────────────────────
# Frontmatter (lightweight parser for D-layer documents)
# ──────────────────────────────────────────────────────────────────────────

FM_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)


def parse_frontmatter(text: str) -> tuple[dict, int, str]:
    """(frontmatter dict, body_offset_lines, body_text). Empty dict if YAML is unavailable."""
    m = FM_RE.match(text)
    if not m:
        return {}, 0, text
    fm: dict = {}
    try:
        import yaml  # type: ignore
        loaded = yaml.safe_load(m.group(1))
        if isinstance(loaded, dict):
            fm = loaded
    except Exception:
        for raw in m.group(1).splitlines():
            if ":" in raw and not raw.lstrip().startswith("#"):
                k, _, v = raw.partition(":")
                fm[k.strip()] = v.strip()
    body_offset = text[:m.end()].count("\n")
    return fm, body_offset, text[m.end():]


# ──────────────────────────────────────────────────────────────────────────
# Rule execution contexts
# ──────────────────────────────────────────────────────────────────────────

@dataclass
class TokenContext:
    """Execution context for token-JSON-targeted rules (DTCG · a11y · governance)."""
    tokens: dict
    path: Path | None = None

    @classmethod
    def from_path(cls, path: str | Path) -> "TokenContext":
        path = Path(path)
        return cls(tokens=load_tokens(path), path=path)

    @classmethod
    def from_dict(cls, tokens: dict) -> "TokenContext":
        return cls(tokens=tokens, path=None)

    @property
    def primitive(self) -> dict:
        from .profile import get_profile
        return self.tokens.get(get_profile().primitive_layer, {})

    @property
    def meta(self) -> dict:
        return self.tokens.get("$meta", {})


@dataclass
class DocContext:
    """Execution context for D-layer markdown (screen design doc) rules (ref_gate)."""
    doc_id: str
    text: str
    path: Path | None = None
    frontmatter: dict = field(default_factory=dict)
    body: str = ""
    body_offset: int = 0

    @classmethod
    def from_path(cls, path: str | Path, doc_id: str | None = None) -> "DocContext":
        path = Path(path)
        text = path.read_text(encoding="utf-8")
        fm, off, body = parse_frontmatter(text)
        did = doc_id or (fm.get("doc_id") if isinstance(fm.get("doc_id"), str) else None) or path.stem
        return cls(doc_id=did, text=text, path=path, frontmatter=fm, body=body, body_offset=off)

    @classmethod
    def from_text(cls, doc_id: str, text: str) -> "DocContext":
        fm, off, body = parse_frontmatter(text)
        return cls(doc_id=doc_id, text=text, path=None, frontmatter=fm, body=body, body_offset=off)
