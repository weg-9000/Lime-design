# -*- coding: utf-8 -*-
"""D계층 참조 게이트 룰 테스트 (D-R01~D-R04)."""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import ref_gate as rg  # noqa: E402
from _meta.design_rules.base import DocContext, Severity  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def _ids(findings):
    return {f.id for f in findings}


def test_pass_doc_no_block():
    ctx = DocContext.from_path(FIXTURES / "d_doc_pass.md")
    findings = rg.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"unexpected BLOCK: {[(b.id, b.found) for b in blocks]}"


def test_pass_doc_counts_token_refs():
    ctx = DocContext.from_path(FIXTURES / "d_doc_pass.md")
    findings = rg.run(ctx)
    r04 = next(f for f in findings if f.id == "D-R04")
    assert "참조" in r04.found
    # var(--primary), var(--muted-foreground), var(--space-4), `EmptyState` 등
    assert "0건" not in r04.found


def test_fail_doc_blocks_hex_and_size():
    ctx = DocContext.from_path(FIXTURES / "d_doc_fail.md")
    findings = rg.run(ctx)
    ids = _ids(findings)
    assert "D-R01" in ids, "hex 직기재"
    assert "D-R02" in ids, "px 직기재"
    assert "D-R03" in ids, "색 이름(빨간색)"


def test_dont_example_whitelisted():
    """❌/하드코딩 키워드가 있는 Don't 예시 줄은 직기재로 잡지 않는다."""
    ctx = DocContext.from_path(FIXTURES / "d_doc_dont_example.md")
    findings = rg.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"Don't 예시는 화이트리스트: {[(b.id, b.found) for b in blocks]}"


def test_codefence_skipped():
    text = """---
doc_id: weg.d.x
---
# 화면

본문은 토큰만 참조.

```css
.btn { color: #BA3D04; padding: 16px; }
```
"""
    ctx = DocContext.from_text("weg.d.x", text)
    findings = rg.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], "코드펜스 내부는 스킵해야"
