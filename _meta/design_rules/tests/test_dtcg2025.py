# -*- coding: utf-8 -*-
"""DTCG 2025.10 (W3C Design Tokens Format Module, stable) read-compatibility
tests — token-loading-layer normalization (base.normalize_tokens) and the
D-T07/D-T08 findings it raises, surfaced through dtcg_validate.run(ctx).
"""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import dtcg_validate as dt  # noqa: E402
from _meta.design_rules.base import (  # noqa: E402
    TokenContext, Severity, normalize_tokens, load_tokens, resolve_primitive_hex,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _ids(findings):
    return {f.id for f in findings}


def test_old_format_regression_is_byte_identical():
    """An already-legacy-shape token file must normalize to zero load_findings
    and an unchanged dict — old files behave exactly as before normalization
    was introduced."""
    raw = load_tokens(FIXTURES / "weg.tokens.json")
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    assert ctx.load_findings == []
    assert ctx.tokens == raw
    findings = dt.run(ctx)
    assert [f for f in findings if f.severity == Severity.BLOCK.value] == []


def test_min_valid_still_clean_through_normalizer():
    ctx = TokenContext.from_path(FIXTURES / "min_valid.tokens.json")
    assert ctx.load_findings == []
    assert "D-T06" not in _ids(dt.run(ctx))


def test_color_object_with_hex_fallback_used_verbatim():
    ctx = TokenContext.from_path(FIXTURES / "dtcg2025_color_hex.tokens.json")
    assert ctx.tokens["primitive"]["ink"]["$value"] == "#120F05"
    assert ctx.load_findings == []
    findings = dt.run(ctx)
    assert [f for f in findings if f.severity == Severity.BLOCK.value] == []


def test_srgb_components_are_computed_to_hex():
    ctx = TokenContext.from_path(FIXTURES / "dtcg2025_color_srgb.tokens.json")
    assert ctx.tokens["primitive"]["action"]["$value"] == "#BA3D04"
    assert ctx.load_findings == []


def test_nonsrgb_without_hex_reports_dt08_and_is_excluded_from_contrast_math():
    ctx = TokenContext.from_path(FIXTURES / "dtcg2025_color_nonsrgb.tokens.json")
    findings = dt.run(ctx)
    assert "D-T08" in _ids(findings)
    t08 = [f for f in findings if f.id == "D-T08"]
    assert all(f.severity == Severity.FIX.value for f in t08)
    # The token is kept (not dropped) ...
    node = ctx.tokens["primitive"]["mystery"]
    assert isinstance(node["$value"], dict)
    # ... but is inert to hex/contrast resolution rather than guessed at.
    assert resolve_primitive_hex("{mystery}", ctx.tokens["primitive"]) is None


def test_dimension_object_normalized_to_css_string():
    tokens, findings = normalize_tokens(load_tokens(FIXTURES / "dtcg2025_dimension.tokens.json"))
    assert tokens["radius"]["DEFAULT"]["$value"] == "12px"
    assert findings == []


def test_deprecated_flag_reports_dt07_info_only():
    ctx = TokenContext.from_path(FIXTURES / "dtcg2025_deprecated.tokens.json")
    findings = dt.run(ctx)
    t07 = [f for f in findings if f.id == "D-T07"]
    assert t07, "expected a D-T07 finding for a $deprecated token"
    assert all(f.severity == Severity.INFO.value for f in t07)
    assert "white" in t07[0].found


def test_deprecated_boolean_form_also_reports_dt07():
    tokens = load_tokens(FIXTURES / "dtcg2025_deprecated.tokens.json")
    tokens["primitive"]["white"]["$deprecated"] = True
    _, findings = normalize_tokens(tokens)
    t07 = [f for f in findings if f.id == "D-T07"]
    assert len(t07) == 1
    assert "deprecated" in t07[0].found
