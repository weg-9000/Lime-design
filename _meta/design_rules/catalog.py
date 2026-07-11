# -*- coding: utf-8 -*-
"""lime-design rule catalog — single source of truth (SSoT).

Carries forward the lesson from revamp's catalog.py: permanently blocks drift
between the rule IDs the code emits and the documentation (RULES.md).
  - `scripts/build_rule_catalog.py` generates RULES.md from here (never hand-write it)
  - `tests/test_catalog_sync.py` enforces that "IDs emitted by the code" match
    "catalog IDs" -> adding a rule without updating the catalog fails the verify gate.

Rule families:
  D-T* DTCG validation (token JSON)
  D-A* Accessibility contrast audit (token JSON)
  D-G* Governance (token JSON $meta)
  D-R* D-layer reference gate (screen design doc markdown)
"""
from __future__ import annotations

# id -> (severity, title, rationale)
RULE_CATALOG: dict[str, tuple[str, str, str]] = {
    # ── DTCG validation ──────────────────────────────────────────────────
    "D-T01": ("BLOCK", "Token $value required", "METHODOLOGY §2-3 DTCG"),
    "D-T02": ("BLOCK", "Token $type valid (within allowed set)", "METHODOLOGY §2-3 DTCG"),
    "D-T03": ("FIX",   "primitive $description recommended (for collaboration/AI use)", "METHODOLOGY §2-3 / DESIGN §2"),
    "D-T04": ("BLOCK", "Reference {x} integrity (resolves to primitive)", "METHODOLOGY §2-2 reference type"),
    "D-T05": ("BLOCK", "Layer discipline (semantic→primitive, no direct hex)", "METHODOLOGY §2-2 3-layer model"),
    "D-T06": ("INFO",  "Unused primitive count", "DESIGN §2 single source of truth"),
    "D-T07": ("INFO",  "$deprecated token present", "DTCG 2025.10 $deprecated"),
    "D-T08": ("FIX",   "2025.10 color value has no supported conversion (non-sRGB without hex fallback)", "DTCG 2025.10 color module"),
    # ── Accessibility (WCAG 2.2 AA) ────────────────────────────────────
    "D-A01": ("BLOCK", "Text contrast ratio ≥ AA (4.5:1)", "DESIGN §5 / WCAG 2.2 AA"),
    "D-A02": ("FIX",   "Large/non-text contrast ratio ≥ 3:1", "DESIGN §5 / WCAG 2.2 AA"),
    "D-A03": ("BLOCK", "Text-forbidden colors (e.g. caramel) must not be used as foreground", "DESIGN §5 / §6 Don't"),
    "D-A04": ("BLOCK", "Contrast ratio regression anchors (frozen verified values) match", "DESIGN §5 audit table"),
    # ── Governance ───────────────────────────────────────────────────────
    "D-G01": ("FIX",   "$meta.version semver notation", "METHODOLOGY §6 governance / DESIGN §8"),
    "D-S01": ("FIX",   "No hardcoded colors in surface code (token adoption)", "DESIGN §6 / §8 adoption metrics"),
    # ── D-layer reference gate ──────────────────────────────────────────
    "D-R01": ("BLOCK", "No direct color literals (hex) in screen design docs", "DESIGN §4 / §10 PM integration"),
    "D-R02": ("BLOCK", "No direct size literals (px/rem) in screen design docs", "DESIGN §4 / §10 PM integration"),
    "D-R03": ("FIX",   "Reference tokens instead of direct color-name literals", "DESIGN §6 Do/Don't"),
    "D-R04": ("INFO",  "DS token/component reference count (adoption signal)", "DESIGN §4 / §8 adoption metrics"),
}


def all_rule_ids() -> set[str]:
    return set(RULE_CATALOG)
