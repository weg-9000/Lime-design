# -*- coding: utf-8 -*-
"""브랜드 오버라이드(테넌트 인스턴스화) 테스트 — merge_tokens + a11y 게이트.

테넌트는 공유 base(docs/DESIGN) 위에 primitive(브랜드색)만 오버라이드하고, semantic
구조·a11y 규율은 상속한다. primitive 한 곳만 갈아끼워도 semantic 참조를 통해 테마
전체가 리브랜딩되며, a11y 감사는 병합된 effective 토큰에 대해 재평가된다.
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
    # 오버라이드한 primitive 만 바뀌고 나머지 base 상속
    assert eff["primitive"]["pure_orange"]["$value"] == "#114488"
    assert eff["primitive"]["olive_green"]["$value"] == base["primitive"]["olive_green"]["$value"]
    # semantic 구조는 그대로(참조 유지) — primary 는 여전히 {pure_orange}
    assert eff["semantic"]["light"]["primary"] == "{pure_orange}"


def test_rebrand_propagates_through_semantic_ref():
    eff = merge_tokens(load_tokens(BASE),
                       load_tokens(FIXTURES / "tenant_override_good.tokens.json"))
    # primary 가 새 브랜드색으로 해소(semantic→primitive 참조 자동 반영)
    assert semantic_hex(eff, "light", "primary", DEFAULT_PROFILE) == "#114488"


def test_good_override_passes_a11y():
    eff = merge_tokens(load_tokens(BASE),
                       load_tokens(FIXTURES / "tenant_override_good.tokens.json"))
    findings = a11y.run(TokenContext.from_dict(eff))
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"good 브랜드 오버라이드는 a11y 통과해야: {[(b.id, b.found) for b in blocks]}"


def test_bad_override_fails_a11y_gate():
    eff = merge_tokens(load_tokens(BASE),
                       load_tokens(FIXTURES / "tenant_override_bad.tokens.json"))
    findings = a11y.run(TokenContext.from_dict(eff))
    a01 = [f for f in findings if f.id == "D-A01"]
    assert a01, "옅은 브랜드색은 텍스트 명암비 미달 → D-A01 BLOCK 으로 프로비저닝 게이트 차단"


def test_base_unchanged_after_merge():
    base = load_tokens(BASE)
    before = base["primitive"]["pure_orange"]["$value"]
    merge_tokens(base, load_tokens(FIXTURES / "tenant_override_good.tokens.json"))
    assert base["primitive"]["pure_orange"]["$value"] == before, "merge 는 base 를 변형하지 않아야(deepcopy)"
