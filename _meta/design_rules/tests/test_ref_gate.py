# -*- coding: utf-8 -*-
"""D-layer reference gate rule tests (D-R01~D-R04)."""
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
    assert "reference" in r04.found
    # var(--primary), var(--muted-foreground), var(--space-4), `EmptyState`, etc.
    assert "0 DS" not in r04.found


def test_fail_doc_blocks_hex_and_size():
    ctx = DocContext.from_path(FIXTURES / "d_doc_fail.md")
    findings = rg.run(ctx)
    ids = _ids(findings)
    assert "D-R01" in ids, "direct hex literal"
    assert "D-R02" in ids, "direct px literal"
    assert "D-R03" in ids, "color name ('red')"


def test_dont_example_whitelisted():
    """A Don't example line containing ❌/"hardcoded" keywords is not flagged as a literal."""
    ctx = DocContext.from_path(FIXTURES / "d_doc_dont_example.md")
    findings = rg.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], f"Don't examples are whitelisted: {[(b.id, b.found) for b in blocks]}"


def test_codefence_skipped():
    text = """---
doc_id: weg.d.x
---
# Screen

The body only references tokens.

```css
.btn { color: #BA3D04; padding: 16px; }
```
"""
    ctx = DocContext.from_text("weg.d.x", text)
    findings = rg.run(ctx)
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert blocks == [], "code fence contents should be skipped"
