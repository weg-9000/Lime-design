# -*- coding: utf-8 -*-
"""D-layer reference gate rules (D-R01~D-R04) — target: screen design doc markdown.

**Isomorphic** with revamp's S1-C02 (no literal values). Checks that D-layer
screen design docs reference DS tokens/components *by name* rather than
hardcoding colors/sizes directly (DESIGN §4·§10). Specs live in D, looks live
in DS — D documents reference tokens/components rather than re-specifying
visual detail.

D-R01 (BLOCK): direct hex color literal (#RRGGBB)
D-R02 (BLOCK): direct size literal (px/rem/em)
D-R03 (FIX):   reference tokens instead of direct color-name literals (e.g. "red")
D-R04 (INFO):  DS token/component reference count (adoption signal)

Skips code fences (```) and lines containing whitelisted keywords
(❌ · Don't · forbidden · example, etc.) — so "forbidden hardcoding" examples
and Don't cases aren't flagged themselves.

References: DESIGN §4 Patterns · §6 Do/Don't · §10 PM integration / METHODOLOGY §3
"""
from __future__ import annotations

import re

from .base import Finding, Severity, DocContext, excerpt
from .profile import get_profile


def _whitelisted(line: str, keywords) -> bool:
    return any(kw in line for kw in keywords)


def run(ctx: DocContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    hex_re = re.compile(p.refgate_hex_pattern)
    size_re = re.compile(p.refgate_size_pattern)
    token_ref_re = re.compile(p.refgate_token_ref_pattern)
    color_word_res = [(label, re.compile(rx)) for label, rx in p.refgate_color_words]

    ref_count = 0
    in_codeblock = False
    for idx, raw in enumerate(ctx.body.splitlines()):
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_codeblock = not in_codeblock
            continue
        if in_codeblock:
            continue
        line_no = ctx.body_offset + idx

        # adoption signal (D-R04) — counted regardless of whitelist
        ref_count += len(token_ref_re.findall(raw))

        if _whitelisted(raw, p.refgate_whitelist_keywords):
            continue

        m = hex_re.search(raw)
        if m:
            out.append(Finding(
                id="D-R01", severity=Severity.BLOCK.value, line=line_no,
                found=excerpt(raw), rule_ref="DESIGN §4 / §10 PM integration",
                fix_hint=f"Direct color literal ({m.group(0)}) forbidden — reference a DS token (e.g. `var(--primary)` / `--danger`)"))
        m = size_re.search(raw)
        if m:
            out.append(Finding(
                id="D-R02", severity=Severity.BLOCK.value, line=line_no,
                found=excerpt(raw), rule_ref="DESIGN §4 / §10 PM integration",
                fix_hint=f"Direct size literal ({m.group(0)}) forbidden — reference a spacing/shape token (e.g. `var(--space-4)`)"))
        for label, cre in color_word_res:
            if cre.search(raw):
                out.append(Finding(
                    id="D-R03", severity=Severity.FIX.value, line=line_no,
                    found=excerpt(raw), rule_ref="DESIGN §6 Do/Don't",
                    fix_hint=f"Reference a semantic token instead of the color name ('{label}')"))
                break

    out.append(Finding(
        id="D-R04", severity=Severity.INFO.value, line=None,
        found=f"{ref_count} DS token/component reference(s)",
        rule_ref="DESIGN §4 / §8 adoption metrics",
        fix_hint="" if ref_count else "Have the screen design doc reference DS tokens/components by name"))
    return out
