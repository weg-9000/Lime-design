# -*- coding: utf-8 -*-
"""Governance rule/helper tests (D-G01 · semver · adoption metrics)."""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import governance as gov  # noqa: E402
from _meta.design_rules.base import TokenContext, Severity  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def test_is_semver():
    assert gov.is_semver("1.2.3")
    assert gov.is_semver("0.1.0-rc.1")
    assert not gov.is_semver("1.2")
    assert not gov.is_semver("v1.2.3")


def test_bump_semver():
    assert gov.bump_semver("1.2.3", "patch") == "1.2.4"
    assert gov.bump_semver("1.2.3", "minor") == "1.3.0"
    assert gov.bump_semver("1.2.3", "major") == "2.0.0"


def test_g01_missing_version_fix():
    # weg.tokens.json $meta has no version -> D-G01 FIX
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    findings = gov.run(ctx)
    g01 = [f for f in findings if f.id == "D-G01"]
    assert g01 and all(f.severity == Severity.FIX.value for f in g01)


def test_g01_present_version_passes():
    ctx = TokenContext.from_path(FIXTURES / "min_valid.tokens.json")
    findings = gov.run(ctx)
    assert [f for f in findings if f.id == "D-G01"] == []


def test_surface_findings_flags_hardcoded_color():
    import tempfile
    d = Path(tempfile.mkdtemp())
    (d / "styles").mkdir()
    (d / "good.css").write_text(".a{color:hsl(var(--primary));border:1px solid hsl(var(--border));}\n", encoding="utf-8")
    (d / "bad.tsx").write_text("const s={color:'#BA3D04'}\n", encoding="utf-8")
    (d / "styles" / "tokens.css").write_text(":root{--primary:19 96% 37%;}\n", encoding="utf-8")  # vendored -> excluded
    findings = gov.surface_findings(d)
    ds01 = [f for f in findings if f.id == "D-S01"]
    assert len(ds01) == 1, f"should catch exactly 1 hardcoded color (border 1px/token/vendored excluded): {[f.found for f in findings]}"
    assert "#BA3D04" in ds01[0].fix_hint or "bad.tsx" in ds01[0].found


def test_adoption_metrics(tmp_path=None):
    import tempfile
    d = Path(tempfile.mkdtemp())
    (d / "a.tsx").write_text(
        "const s = { color: 'var(--primary)', pad: 'var(--space-4)' };\n"
        "const bad = '#BA3D04'; const px = '16px';\n", encoding="utf-8")
    m = gov.adoption_metrics(d)
    assert m["token_uses"] == 2
    assert m["hardcoded_color"] == 1
    assert m["adoption_ratio"] == round(2 / 3, 3)
