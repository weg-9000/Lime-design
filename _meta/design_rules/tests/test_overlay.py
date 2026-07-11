# -*- coding: utf-8 -*-
"""Brand override (tenant instantiation) tests — merge_tokens + a11y gate.

A tenant overrides only the primitive (brand color) on top of the shared base
(docs/DESIGN), while inheriting the semantic structure and a11y discipline.
Swapping out just the primitive rebrands the whole theme via semantic
references, and the a11y audit is re-evaluated against the merged effective
tokens.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules.base import load_tokens, merge_tokens, semantic_hex, TokenContext, Severity  # noqa: E402
from _meta.design_rules import a11y_audit as a11y  # noqa: E402
from _meta.design_rules.profile import DEFAULT_PROFILE  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
BASE = FIXTURES / "weg.tokens.json"


def test_merge_overrides_only_named_primitive():
    base = load_tokens(BASE)
    override = load_tokens(FIXTURES / "tenant_override_good.tokens.json")
    eff = merge_tokens(base, override)
    # only the overridden primitive changes; the rest is inherited from base
    assert eff["primitive"]["pure_orange"]["$value"] == "#114488"
    assert eff["primitive"]["olive_green"]["$value"] == base["primitive"]["olive_green"]["$value"]
    # semantic structure is unchanged (reference preserved) — primary is still {pure_orange}
    assert eff["semantic"]["light"]["primary"] == "{pure_orange}"


def test_rebrand_propagates_through_semantic_ref():
    eff = merge_tokens(load_tokens(BASE),
                       load_tokens(FIXTURES / "tenant_override_good.tokens.json"))
    # primary resolves to the new brand color (semantic->primitive reference auto-reflects it)
    assert semantic_hex(eff, "light", "primary", DEFAULT_PROFILE) == "#114488"


def test_good_override_passes_a11y():
    eff = merge_tokens(load_tokens(BASE),
                       load_tokens(FIXTURES / "tenant_override_good.tokens.json"))
    findings = a11y.run(TokenContext.from_dict(eff))
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"a good brand override should pass a11y: {[(b.id, b.found) for b in blocks]}"


def test_bad_override_fails_a11y_gate():
    eff = merge_tokens(load_tokens(BASE),
                       load_tokens(FIXTURES / "tenant_override_bad.tokens.json"))
    findings = a11y.run(TokenContext.from_dict(eff))
    a01 = [f for f in findings if f.id == "D-A01"]
    assert a01, "a pale brand color should fail text contrast -> D-A01 BLOCK should stop the provisioning gate"


def test_base_unchanged_after_merge():
    base = load_tokens(BASE)
    before = base["primitive"]["pure_orange"]["$value"]
    merge_tokens(base, load_tokens(FIXTURES / "tenant_override_good.tokens.json"))
    assert base["primitive"]["pure_orange"]["$value"] == before, "merge must not mutate base (deepcopy)"
