#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RULES.md auto-generation — rendered from the catalog.RULE_CATALOG single
source of truth.

Never hand-write the rule list (a lesson learned from the sibling revamp
engine's catalog drift). When adding or changing a rule, edit only
catalog.py and regenerate RULES.md with this script.

    python scripts/build_rule_catalog.py            # refresh _meta/design_rules/RULES.md
    python scripts/build_rule_catalog.py --check     # verify it's current (CI; exit 1 on mismatch)
"""
from __future__ import annotations

import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN / "_meta"))

from design_rules.catalog import RULE_CATALOG  # noqa: E402

OUT = DESIGN / "_meta" / "design_rules" / "RULES.md"

_GROUPS = (
    ("DTCG validation (token JSON)", "D-T"),
    ("Accessibility — WCAG 2.2 AA (token JSON)", "D-A"),
    ("Governance (token JSON $meta)", "D-G"),
    ("D-layer reference gate (screen-spec markdown)", "D-R"),
    ("Surface adoption gate (consumer-surface CSS/TSX)", "D-S"),
)


def render() -> str:
    lines = [
        "# lime-design rule catalog (auto-generated — do not edit)",
        "",
        "> This file is generated from `catalog.py` by `build_rule_catalog.py`.",
        "> Do not edit it directly. Change rules in `catalog.py`, then re-run this script.",
        "",
        f"**{len(RULE_CATALOG)} rules total.** Severity -> exit: BLOCK=2, FIX=1, INFO=0.",
        "",
    ]
    for title, prefix in _GROUPS:
        rows = [(rid, v) for rid, v in RULE_CATALOG.items() if rid.startswith(prefix)]
        if not rows:
            continue
        lines += [f"## {title}", "", "| ID | Severity | Rule | Reference |", "|---|---|---|---|"]
        for rid, (sev, t, ref) in rows:
            lines.append(f"| **{rid}** | {sev} | {t} | {ref} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    content = render()
    if "--check" in sys.argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != content:
            print("RULES.md does not match catalog.py — rerun build_rule_catalog.py", file=sys.stderr)
            return 1
        print("RULES.md is up to date")
        return 0
    OUT.write_text(content, encoding="utf-8")
    print(f"Generated: {OUT.relative_to(DESIGN)} ({len(RULE_CATALOG)} rules)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
