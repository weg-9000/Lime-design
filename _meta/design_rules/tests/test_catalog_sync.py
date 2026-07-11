# -*- coding: utf-8 -*-
"""룰 카탈로그 ↔ 코드 동기화 강제 (revamp 의 드리프트 교훈 계승).

코드가 실제로 방출하는 모든 D-* 룰 ID 가 catalog.RULE_CATALOG 에 등재돼 있는지,
카탈로그에 유령 ID(코드에 없는데 문서에만 있는 것)가 없는지 검증한다.
→ 룰을 추가/삭제하고 카탈로그를 안 고치면 이 테스트가 FAIL.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import run_token_rules, run_doc_rules  # noqa: E402
from _meta.design_rules.base import TokenContext, DocContext  # noqa: E402
from _meta.design_rules.catalog import RULE_CATALOG  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
_META = _ENGINE / "_meta"


def _emitted_ids() -> set[str]:
    ids: set[str] = set()
    for tj in FIXTURES.glob("*.tokens.json"):
        for f in run_token_rules(TokenContext.from_path(tj)):
            if f.id.startswith("D-") and not f.id.startswith("D-INTERNAL"):
                ids.add(f.id)
    for md in FIXTURES.glob("*.md"):
        for f in run_doc_rules(DocContext.from_path(md)):
            if f.id.startswith("D-") and not f.id.startswith("D-INTERNAL"):
                ids.add(f.id)
    return ids


def test_every_emitted_rule_is_cataloged():
    emitted = _emitted_ids()
    missing = emitted - set(RULE_CATALOG)
    assert not missing, f"카탈로그 누락(코드는 방출, catalog.py 미등재): {sorted(missing)}"


def test_no_phantom_catalog_entries():
    src = "\n".join(p.read_text(encoding="utf-8")
                    for p in (_META / "design_rules").glob("*.py"))
    phantom = [rid for rid in RULE_CATALOG if f'id="{rid}"' not in src]
    assert not phantom, f"유령 카탈로그 항목(코드에 없음): {phantom}"


def test_catalog_count_is_16():
    assert len(RULE_CATALOG) == 16, f"룰 수 변경됨: {len(RULE_CATALOG)} (의도적이면 본 수치 갱신)"


def test_rules_md_in_sync():
    """RULES.md 가 catalog 에서 자동 생성된 최신본인지(드리프트 차단)."""
    sys.path.insert(0, str(_ENGINE / "scripts"))
    import build_rule_catalog as brc  # noqa: E402
    out = _META / "design_rules" / "RULES.md"
    assert out.exists(), "RULES.md 미생성 — build_rule_catalog.py 실행 필요"
    assert out.read_text(encoding="utf-8") == brc.render(), \
        "RULES.md 가 catalog.py 와 불일치 — build_rule_catalog.py 재실행"
