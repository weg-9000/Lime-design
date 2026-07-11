# -*- coding: utf-8 -*-
"""Accessibility audit rule tests (D-A01~D-A04) — includes frozen-value regression checks."""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import a11y_audit as a11y  # noqa: E402
from _meta.design_rules.base import TokenContext, Severity, contrast_ratio  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def _ids(findings):
    return {f.id for f in findings}


def test_contrast_formula_matches_baked_values():
    """Frozen hand-verified values: muted #706A56=5.1 · info-strong #4F668D=5.5 · caramel 2.3."""
    assert round(contrast_ratio("#706A56", "#FBF9F5"), 1) == 5.1
    assert round(contrast_ratio("#4F668D", "#FBF9F5"), 1) == 5.5
    assert round(contrast_ratio("#DD9645", "#FBF9F5"), 1) == 2.3
    assert round(contrast_ratio("#120F05", "#FBF9F5"), 1) == 18.2


def test_weg_tokens_pass_a11y():
    """DoD: a11y audit passes — the weg tokens meet AA on every text pair."""
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    findings = a11y.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"unexpected a11y BLOCK: {[(b.id, b.found) for b in blocks]}"


def test_anchors_pass_on_weg():
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    findings = a11y.run(ctx)
    a04 = [f for f in findings if f.id == "D-A04"]
    assert a04 == [], f"anchor regression: {[f.found for f in a04]}"


def test_low_contrast_text_blocks():
    ctx = TokenContext.from_path(FIXTURES / "fail_a11y.tokens.json")
    findings = a11y.run(ctx)
    assert "D-A01" in _ids(findings), "insufficient-contrast text should be D-A01 BLOCK"


def test_forbidden_caramel_as_foreground_blocks():
    ctx = TokenContext.from_path(FIXTURES / "fail_a11y.tokens.json")
    findings = a11y.run(ctx)
    a03 = [f for f in findings if f.id == "D-A03"]
    assert a03, "using a text-forbidden color (caramel) as -foreground should be D-A03 BLOCK"
    assert all(f.severity == Severity.BLOCK.value for f in a03)


def test_audit_table_shape():
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    rows = a11y.audit_table(ctx)
    assert rows and all({"fg", "bg", "ratio", "role", "pass"} <= set(r) for r in rows)
    # foreground on background = 18.2, pass
    fg_row = next(r for r in rows if r["fg"] == "foreground")
    assert fg_row["pass"] is True and fg_row["ratio"] == 18.2
