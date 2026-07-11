# -*- coding: utf-8 -*-
"""DESIGN.md 스캐폴딩 테스트 (방법론 §5 7섹션)."""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules.scaffold import scaffold, STANDARD_SECTIONS  # noqa: E402
from _meta.design_rules.base import TokenContext  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def test_scaffold_has_all_standard_sections():
    md = scaffold(None, title="Test DS")
    for _, (name, _hint) in enumerate(STANDARD_SECTIONS):
        assert f". {name}" in md, f"누락 섹션: {name}"
    assert md.startswith("# Test DS")


def test_scaffold_fills_tokens_table_from_data():
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    md = scaffold(ctx, title="weg")
    # semantic 토큰이 표에 들어가야
    assert "`--primary`" in md
    assert "`--muted-foreground`" in md
    # accessibility 표에 비율 수치
    assert "18.2" in md


def test_scaffold_minimal_without_data():
    md = scaffold(None)
    assert "## 1. Principles" in md
    assert "## 5. Accessibility" in md
