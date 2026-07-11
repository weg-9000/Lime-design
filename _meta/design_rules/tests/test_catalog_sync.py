# -*- coding: utf-8 -*-
"""Enforce rule-catalog <-> code sync (carrying forward revamp's drift lesson).

Verifies that every D-* rule ID actually emitted by the code is registered in
catalog.RULE_CATALOG, and that the catalog has no phantom IDs (present in the
docs but not in the code).
-> Adding/removing a rule without updating the catalog fails this test.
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
    assert not missing, f"missing from catalog (code emits it, catalog.py doesn't register it): {sorted(missing)}"


def test_no_phantom_catalog_entries():
    src = "\n".join(p.read_text(encoding="utf-8")
                    for p in (_META / "design_rules").glob("*.py"))
    phantom = [rid for rid in RULE_CATALOG if f'id="{rid}"' not in src]
    assert not phantom, f"phantom catalog entries (not present in code): {phantom}"


def test_catalog_count_is_18():
    # Bumped 16 -> 18: D-T07 ($deprecated) / D-T08 (2025.10 color w/o hex fallback)
    # added for DTCG 2025.10 read-compatibility (base.normalize_tokens).
    assert len(RULE_CATALOG) == 18, f"rule count changed: {len(RULE_CATALOG)} (update this number if intentional)"


def test_rules_md_in_sync():
    """Whether RULES.md is the latest auto-generated build from the catalog (blocks drift)."""
    sys.path.insert(0, str(_ENGINE / "scripts"))
    import build_rule_catalog as brc  # noqa: E402
    out = _META / "design_rules" / "RULES.md"
    assert out.exists(), "RULES.md not generated — run build_rule_catalog.py"
    assert out.read_text(encoding="utf-8") == brc.render(), \
        "RULES.md does not match catalog.py — rerun build_rule_catalog.py"
