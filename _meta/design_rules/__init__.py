# -*- coding: utf-8 -*-
"""weg-9000-design 엔진 — 룰 패키지 진입점.

16개 룰: DTCG(D-T01~T06)·접근성(D-A01~A04)·거버넌스(D-G01)·D계층 참조게이트(D-R01~R04)·표면 채택(D-S01).
정식 목록은 `catalog.RULE_CATALOG`(단일 출처) 및 자동 생성본 `RULES.md` 참조.
이 docstring 의 수치는 catalog 와 어긋나면 `tests/test_catalog_sync.py` 가 FAIL.

대상이 토큰 JSON 인 룰(TOKEN_RULE_MODULES)과 D계층 마크다운인 룰(DOC_RULE_MODULES)을
구분해 실행한다. 각 룰 모듈은 `run(ctx) -> list[Finding]` 을 노출한다.
"""
from __future__ import annotations

from .base import Finding, Severity, TokenContext, DocContext
from . import dtcg_validate as _dtcg
from . import a11y_audit as _a11y
from . import governance as _gov
from . import ref_gate as _refgate

__all__ = [
    "Finding", "Severity", "TokenContext", "DocContext",
    "TOKEN_RULE_MODULES", "DOC_RULE_MODULES",
    "run_token_rules", "run_doc_rules",
]

TOKEN_RULE_MODULES = [_dtcg, _a11y, _gov]
DOC_RULE_MODULES = [_refgate]


def _run(modules, ctx) -> list[Finding]:
    results: list[Finding] = []
    for mod in modules:
        try:
            results.extend(mod.run(ctx))
        except Exception as e:  # 룰 모듈 자체 오류 시 INFO 로 보고
            results.append(Finding(
                id=f"D-INTERNAL-{mod.__name__.split('.')[-1].upper()}",
                severity=Severity.INFO.value, line=None,
                found=f"룰 모듈 실행 오류: {type(e).__name__}: {e}",
                rule_ref="internal", fix_hint="룰 모듈 디버깅 필요"))
    return results


def run_token_rules(ctx: TokenContext) -> list[Finding]:
    """토큰 JSON 대상 전 룰(DTCG·a11y·governance) 실행."""
    return _run(TOKEN_RULE_MODULES, ctx)


def run_doc_rules(ctx: DocContext) -> list[Finding]:
    """D계층 마크다운 대상 전 룰(ref_gate) 실행."""
    return _run(DOC_RULE_MODULES, ctx)
