# -*- coding: utf-8 -*-
"""D계층 참조 게이트 룰 (D-R01~D-R04) — 화면설계서 마크다운 대상.

revamp 의 S1-C02(수치 직기재 금지)와 **동형**. D계층 화면설계서가 색/사이즈를
직접 기재하지 않고 DS 토큰·컴포넌트를 *이름으로* 참조하는지 검사한다(DESIGN §4·§10).
스펙은 D, 룩은 DS — D 문서는 시각 스펙을 재기재하지 않고 토큰/컴포넌트를 참조한다.

D-R01 (BLOCK): hex 색 직기재(#RRGGBB)
D-R02 (BLOCK): 사이즈 직기재(px/rem/em 리터럴)
D-R03 (FIX):   색 이름 직기재("파란색" 등) 대신 토큰 참조
D-R04 (INFO):  DS 토큰/컴포넌트 참조 카운트(채택 신호)

코드펜스(```) 내부와 화이트리스트 키워드(❌·Don't·금지·예시 등) 줄은 스킵 —
"하드코딩 금지" 예시·Don't 사례까지 잡지 않도록.

근거: DESIGN §4 Patterns · §6 Do/Don't · §10 PM 연계 / METHODOLOGY §3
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

        # 채택 신호(D-R04) — 화이트리스트 무관하게 카운트
        ref_count += len(token_ref_re.findall(raw))

        if _whitelisted(raw, p.refgate_whitelist_keywords):
            continue

        m = hex_re.search(raw)
        if m:
            out.append(Finding(
                id="D-R01", severity=Severity.BLOCK.value, line=line_no,
                found=excerpt(raw), rule_ref="DESIGN §4 / §10 PM 연계",
                fix_hint=f"색 직기재({m.group(0)}) 금지 — DS 토큰 참조(예: `var(--primary)` / `--danger`)"))
        m = size_re.search(raw)
        if m:
            out.append(Finding(
                id="D-R02", severity=Severity.BLOCK.value, line=line_no,
                found=excerpt(raw), rule_ref="DESIGN §4 / §10 PM 연계",
                fix_hint=f"사이즈 직기재({m.group(0)}) 금지 — 간격/형태 토큰 참조(예: `var(--space-4)`)"))
        for label, cre in color_word_res:
            if cre.search(raw):
                out.append(Finding(
                    id="D-R03", severity=Severity.FIX.value, line=line_no,
                    found=excerpt(raw), rule_ref="DESIGN §6 Do/Don't",
                    fix_hint=f"색 이름('{label}') 대신 시맨틱 토큰 참조"))
                break

    out.append(Finding(
        id="D-R04", severity=Severity.INFO.value, line=None,
        found=f"DS 토큰/컴포넌트 참조 {ref_count}건",
        rule_ref="DESIGN §4 / §8 채택지표",
        fix_hint="" if ref_count else "화면설계서가 DS 토큰/컴포넌트를 이름으로 참조하도록"))
    return out
