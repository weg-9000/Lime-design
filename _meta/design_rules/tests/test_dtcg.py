# -*- coding: utf-8 -*-
"""DTCG 검증 룰 테스트 (D-T01~D-T06)."""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import dtcg_validate as dt  # noqa: E402
from _meta.design_rules.base import TokenContext, Severity  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def _ids(findings):
    return {f.id for f in findings}


def test_valid_tokens_no_block():
    ctx = TokenContext.from_path(FIXTURES / "weg.tokens.json")
    findings = dt.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"unexpected BLOCK: {[(b.id, b.found) for b in blocks]}"


def test_missing_type_blocks():
    ctx = TokenContext.from_path(FIXTURES / "fail_dtcg_missing_type.tokens.json")
    findings = dt.run(ctx)
    assert "D-T02" in _ids(findings)


def test_bad_ref_and_direct_hex_block():
    ctx = TokenContext.from_path(FIXTURES / "fail_dtcg_bad_ref.tokens.json")
    findings = dt.run(ctx)
    ids = _ids(findings)
    assert "D-T04" in ids, "미해소 참조는 D-T04"
    assert "D-T05" in ids, "직접 hex 는 D-T05"


def test_missing_description_is_fix_only():
    ctx = TokenContext.from_path(FIXTURES / "fail_dtcg_missing_type.tokens.json")
    findings = dt.run(ctx)
    t03 = [f for f in findings if f.id == "D-T03"]
    assert all(f.severity == Severity.FIX.value for f in t03)


def test_unused_primitive_info():
    # min_valid: 모든 primitive 가 참조됨 → D-T06 없음
    ctx = TokenContext.from_path(FIXTURES / "min_valid.tokens.json")
    findings = dt.run(ctx)
    assert "D-T06" not in _ids(findings)
