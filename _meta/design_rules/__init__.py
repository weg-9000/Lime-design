# -*- coding: utf-8 -*-
"""lime-design engine — rule package entry point.

16 rules: DTCG (D-T01~T06) · accessibility (D-A01~A04) · governance (D-G01) ·
D-layer reference gate (D-R01~R04) · surface adoption (D-S01).
The authoritative list lives in `catalog.RULE_CATALOG` (single source of
truth) and its auto-generated companion `RULES.md`. If the counts in this
docstring drift from the catalog, `tests/test_catalog_sync.py` FAILs.

Runs rules targeting token JSON (TOKEN_RULE_MODULES) separately from rules
targeting D-layer markdown (DOC_RULE_MODULES). Each rule module exposes
`run(ctx) -> list[Finding]`.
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
        except Exception as e:  # report rule-module errors as INFO
            results.append(Finding(
                id=f"D-INTERNAL-{mod.__name__.split('.')[-1].upper()}",
                severity=Severity.INFO.value, line=None,
                found=f"rule module execution error: {type(e).__name__}: {e}",
                rule_ref="internal", fix_hint="rule module needs debugging"))
    return results


def run_token_rules(ctx: TokenContext) -> list[Finding]:
    """Run every token-JSON-targeted rule (DTCG · a11y · governance)."""
    return _run(TOKEN_RULE_MODULES, ctx)


def run_doc_rules(ctx: DocContext) -> list[Finding]:
    """Run every D-layer-markdown-targeted rule (ref_gate)."""
    return _run(DOC_RULE_MODULES, ctx)
