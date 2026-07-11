# -*- coding: utf-8 -*-
"""lime-design engine — domain profile (single source of truth).

The engine **never hardcodes domain-dependent values in code** — things like
token render labels, DTCG layer names, accessibility contrast thresholds/pairs,
and D-layer reference gate patterns. All domain values live in this one
`DesignProfile`, and can be overridden by `design.profile.yml` at the repo
root (if present). When YAML/the parser is unavailable, `DEFAULT_PROFILE`
(the code default) is used.

**Isomorphic** with the revamp project's `revamp.profile.yml` <-> stage1_rules/profile.py
setup: a new design system (different palette/theme/surfaces) only needs to
edit `design.profile.yml` — the rule code (.py) is never touched.

The default values (DEFAULT_PROFILE) are bound to the first-instance theme,
and the generator output is guaranteed to be **byte-identical** to that
instance's `tokens.css`.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any


@dataclass
class DesignProfile:
    name: str = "lime-design"

    # ── Token generator (token_gen) — header/SSoT labels ───────────────
    # Defaults match the original gen_tokens.py so DESIGN/tokens.css stays byte-identical.
    generator_label: str = "gen_tokens.py"
    ssot_label: str = "DESIGN"
    theme_mode_default: str = "light-first"
    dark_selector: str = '[data-theme="dark"]'
    # Output key prefix (for future multi-output — web=CSS var, other platforms later)
    css_indent: str = "  "

    # ── DTCG validation ──────────────────────────────────────────────────
    dtcg_required_fields: tuple[str, ...] = ("$value", "$type")
    dtcg_recommended_fields: tuple[str, ...] = ("$description",)
    dtcg_valid_types: tuple[str, ...] = (
        "color", "dimension", "fontFamily", "fontFamilies", "fontWeight",
        "duration", "cubicBezier", "number", "shadow", "border", "typography",
    )
    primitive_layer: str = "primitive"
    # semantic carries its own theme branching (light/dark) internally.
    semantic_layer: str = "semantic"
    semantic_themes: tuple[str, ...] = ("light", "dark")

    # ── Accessibility audit (a11y_audit, WCAG 2.2 AA) ──────────────────
    a11y_text_min: float = 4.5     # body text
    a11y_large_min: float = 3.0    # large (>=18.66px bold / 24px)
    a11y_nontext_min: float = 3.0  # non-text (borders, icons, spinners)
    a11y_round: int = 1            # rounding digits for reporting

    # Contrast pairs: [foreground_token, background_token, role, min_override?]
    # role in {text, large, nontext}. When min_override is omitted, the role's
    # default threshold applies. token may be a semantic light key or a
    # primitive key (both are resolved).
    a11y_pairs: tuple[tuple[str, ...], ...] = (
        # §5 — color tokens used as body text (on --background)
        ("foreground", "background", "text"),
        ("muted-foreground", "background", "text"),
        ("primary", "background", "text"),
        ("info-strong", "background", "text"),
        ("success", "background", "text"),
        ("danger", "background", "text"),
        ("info", "background", "nontext"),   # slate 4.4 — non-text only
        # foreground on a colored surface (white/charcoal text on color)
        ("primary-foreground", "primary", "text"),
        ("success-foreground", "success", "text"),
        ("danger-foreground", "danger", "text"),
        ("info-foreground", "info", "text"),
        ("warning-foreground", "warning", "text"),
        ("accent-foreground", "accent", "text"),
        ("card-foreground", "card", "text"),
    )
    # primitives forbidden as text/foreground (background/chip only). BLOCK if used in `*-foreground`.
    text_forbidden_primitives: tuple[str, ...] = ("caramel_orange",)
    # A $description containing "no text"/"background only" markers is treated as an auto-forbidden candidate.
    text_forbidden_desc_markers: tuple[str, ...] = ("no text", "background only", "non-text")

    # Contrast regression anchors (hand-verified, frozen values) — [label, fg_hex, bg_hex, expected]
    # Regression watch for the engine's contrast formula (data-independent, fixed hex). BLOCK on mismatch.
    contrast_anchors: tuple[tuple[Any, ...], ...] = (
        ("foreground/charcoal", "#120F05", "#FBF9F5", 18.2),
        ("muted-foreground", "#706A56", "#FBF9F5", 5.1),
        ("info-strong", "#4F668D", "#FBF9F5", 5.5),
        ("primary/orange", "#BA3D04", "#FBF9F5", 5.3),
        ("success/olive", "#49512C", "#FBF9F5", 8.0),
        ("danger/brick", "#9E2524", "#FBF9F5", 7.3),
        ("info/slate", "#5F769D", "#FBF9F5", 4.4),
        ("warning/caramel", "#DD9645", "#FBF9F5", 2.3),
        ("white-on-orange", "#FFFFFF", "#BA3D04", 5.6),
        ("white-on-olive", "#FFFFFF", "#49512C", 8.4),
        ("white-on-brick", "#FFFFFF", "#9E2524", 7.7),
        ("white-on-slate", "#FFFFFF", "#5F769D", 4.6),
        ("charcoal-on-caramel", "#120F05", "#DD9645", 7.8),
    )
    contrast_anchor_tol: float = 0.1

    # ── D-layer reference gate (ref_gate) ───────────────────────────────
    # Screen design docs (D) must reference DS tokens/components, never colors/sizes directly.
    # (isomorphic with revamp's S1-C02 "no literal values" rule)
    refgate_hex_pattern: str = r"#[0-9a-fA-F]{3,8}\b"
    refgate_size_pattern: str = r"(?<![\w.])\d{1,4}(?:\.\d+)?(px|rem|em)\b"
    # Direct color-name literals (English/Korean) — use tokens instead of color names (FIX).
    # English entries are primary; Korean entries are kept for coverage.
    refgate_color_words: tuple[tuple[str, str], ...] = (
        ("blue", r"\bblue\b"),
        ("red", r"\bred\b"),
        ("green", r"\bgreen\b"),
        ("orange", r"\borange\b"),
        ("yellow", r"\byellow\b"),
        ("gray", r"\bgr[ae]y\b"),
        ("blue (ko)", r"파란\s*색|파랑"),
        ("red (ko)", r"빨간\s*색|빨강"),
        ("green (ko)", r"초록\s*색|녹색"),
        ("orange (ko)", r"주황\s*색"),
        ("yellow (ko)", r"노란\s*색|노랑"),
        ("gray (ko)", r"회색"),
    )
    # Patterns recognized as a token/component reference (adoption signal)
    refgate_token_ref_pattern: str = (
        r"var\(--[a-z][a-z0-9-]*\)|hsl\(var\(--[a-z][a-z0-9-]*\)|"
        r"--[a-z][a-z0-9-]*|`[A-Z][A-Za-z]+`"
    )
    # Whitelist: if any of these keywords appear on the same line, direct literals are allowed
    # (e.g. explicit examples or "don't do this" cases).
    refgate_whitelist_keywords: tuple[str, ...] = (
        "❌", "Don't", "forbidden", "hardcoded", "example", "reference", "token", "$value",
    )

    # ── Governance ───────────────────────────────────────────────────────
    semver_meta_key: str = "version"     # $meta.version
    changelog_filename: str = "CHANGELOG.md"

    # ── Paths (data location — never hardcode in code) ──────────────────
    # The engine holds no data of its own. Data (token JSON, tokens.css, DESIGN.md) lives
    # under DESIGN/. These defaults assume a same-repo DESIGN folder (override with CLI --src
    # if the data lives elsewhere, e.g. a sibling repo).
    data_tokens_relpath: str = "DESIGN/design-tokens.json"
    data_css_relpath: str = "DESIGN/tokens.css"
    data_design_md_relpath: str = "DESIGN/DESIGN.md"


DEFAULT_PROFILE = DesignProfile()


# ──────────────────────────────────────────────────────────────────────────
# YAML override loading (same convention as revamp.profile)
# ──────────────────────────────────────────────────────────────────────────

def _coerce(value: Any) -> Any:
    """YAML list -> tuple (nested lists are coerced recursively too)."""
    if isinstance(value, list):
        return tuple(_coerce(v) for v in value)
    return value


def load_profile(path: str | os.PathLike | None = None) -> DesignProfile:
    """Read `design.profile.yml` and overlay it onto DEFAULT_PROFILE.

    When path is not given: looks up env `DESIGN_PROFILE`, then the engine root's
    `design.profile.yml`, in that order. If YAML/the parser is unavailable, returns
    DEFAULT_PROFILE (the engine always works with the code defaults).
    """
    p = path or os.environ.get("DESIGN_PROFILE") or _default_profile_path()
    if not p:
        return DEFAULT_PROFILE
    fp = Path(p)
    if not fp.exists():
        return DEFAULT_PROFILE
    try:
        import yaml  # type: ignore
    except Exception:
        return DEFAULT_PROFILE
    try:
        data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
    except Exception:
        return DEFAULT_PROFILE
    if not isinstance(data, dict):
        return DEFAULT_PROFILE
    known = {f.name for f in fields(DesignProfile)}
    overrides = {k: _coerce(v) for k, v in data.items() if k in known}
    return DesignProfile(**{**DEFAULT_PROFILE.__dict__, **overrides})


def _default_profile_path() -> str | None:
    """Path to the engine root's design.profile.yml (regardless of existence — path only).

    profile.py: <root>/_meta/design_rules/profile.py -> root = parents[2]
    """
    root = Path(__file__).resolve().parents[2]
    return str(root / "design.profile.yml")


# ──────────────────────────────────────────────────────────────────────────
# Active profile (global) — swappable at runtime
# ──────────────────────────────────────────────────────────────────────────

_ACTIVE: DesignProfile | None = None


def get_profile() -> DesignProfile:
    global _ACTIVE
    if _ACTIVE is None:
        _ACTIVE = load_profile()
    return _ACTIVE


def set_profile(profile: DesignProfile) -> None:
    global _ACTIVE
    _ACTIVE = profile


def set_profile_from_file(path: str | os.PathLike) -> DesignProfile:
    p = load_profile(path)
    set_profile(p)
    return p
