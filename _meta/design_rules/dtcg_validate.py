# -*- coding: utf-8 -*-
"""DTCG 검증 룰 (D-T01~D-T06) — 토큰 JSON 대상.

방법론 P1(기반 설계) §2-3 DTCG 표준 + §2-2 토큰 계층(참조형)을 강제한다.

D-T01 (BLOCK): 모든 토큰(primitive·radius/space/… 스칼라 제외, DTCG 노드)에 $value
D-T02 (BLOCK): $type 이 허용 집합(profile.dtcg_valid_types) 내
D-T03 (FIX):   primitive 에 $description 권장(협업·AI 컨텍스트)
D-T04 (BLOCK): semantic 참조 {x} 가 primitive 로 해소(무결성)
D-T05 (BLOCK): 계층 규율 — semantic 값은 primitive 참조여야(직접 hex 금지)
D-T06 (INFO):  정의됐으나 어떤 semantic 도 참조 않는 primitive(미사용)

근거: METHODOLOGY §2-2/§2-3 · DESIGN §2 (2계층 DTCG)
"""
from __future__ import annotations

from .base import Finding, Severity, TokenContext, is_ref, ref_name, excerpt
from .profile import get_profile


def _is_dtcg_node(v) -> bool:
    return isinstance(v, dict) and "$value" in v


def _check_primitive(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    prim = ctx.tokens.get(p.primitive_layer, {})
    for name, node in prim.items():
        if not isinstance(node, dict):
            out.append(Finding(
                id="D-T01", severity=Severity.BLOCK.value, line=None,
                found=f"primitive '{name}' 가 DTCG 노드 아님: {excerpt(str(node), 60)}",
                rule_ref="METHODOLOGY §2-3 DTCG",
                fix_hint='{ "$value": "#RRGGBB", "$type": "color", "$description": "…" } 형식으로',
            ))
            continue
        if "$value" not in node:
            out.append(Finding(
                id="D-T01", severity=Severity.BLOCK.value, line=None,
                found=f"primitive '{name}' 에 $value 없음",
                rule_ref="METHODOLOGY §2-3 DTCG", fix_hint="$value 추가"))
        t = node.get("$type")
        if t is None or t not in p.dtcg_valid_types:
            out.append(Finding(
                id="D-T02", severity=Severity.BLOCK.value, line=None,
                found=f"primitive '{name}' $type 무효: {t!r}",
                rule_ref="METHODOLOGY §2-3 DTCG",
                fix_hint=f"허용 타입 중 하나: {', '.join(p.dtcg_valid_types)}"))
        if "$description" not in node or not str(node.get("$description", "")).strip():
            out.append(Finding(
                id="D-T03", severity=Severity.FIX.value, line=None,
                found=f"primitive '{name}' $description 없음",
                rule_ref="METHODOLOGY §2-3 / DESIGN §2",
                fix_hint="용도·근거를 $description 에 (협업·AI 컨텍스트용)"))
    return out


def _check_semantic(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    prim = ctx.tokens.get(p.primitive_layer, {})
    sem = ctx.tokens.get(p.semantic_layer, {})
    for theme, mapping in sem.items():
        if not isinstance(mapping, dict):
            continue
        for name, value in mapping.items():
            if is_ref(value):
                # D-T04: 참조 무결성
                rn = ref_name(value)
                if rn not in prim:
                    out.append(Finding(
                        id="D-T04", severity=Severity.BLOCK.value, line=None,
                        found=f"semantic[{theme}].{name} → {{{rn}}} 미해소(primitive 부재)",
                        rule_ref="METHODOLOGY §2-2 참조형",
                        fix_hint=f"primitive 에 '{rn}' 정의 또는 참조 수정"))
            elif isinstance(value, str) and value.startswith("#"):
                # D-T05: 계층 규율 위반(직접 hex)
                out.append(Finding(
                    id="D-T05", severity=Severity.BLOCK.value, line=None,
                    found=f"semantic[{theme}].{name} 직접 hex: {value}",
                    rule_ref="METHODOLOGY §2-2 3계층",
                    fix_hint="semantic 은 primitive 참조여야: 값을 primitive 로 올리고 {ref} 로"))
            # 그 외(중첩 dict 등)는 본 단계 범위 외
    return out


def _check_unused_primitive(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    prim = ctx.tokens.get(p.primitive_layer, {})
    sem = ctx.tokens.get(p.semantic_layer, {})
    referenced: set[str] = set()
    for mapping in sem.values():
        if isinstance(mapping, dict):
            for value in mapping.values():
                if is_ref(value):
                    referenced.add(ref_name(value))  # type: ignore[arg-type]
    unused = [n for n in prim if n not in referenced]
    if unused:
        return [Finding(
            id="D-T06", severity=Severity.INFO.value, line=None,
            found=f"미사용 primitive {len(unused)}개: {', '.join(sorted(unused))}",
            rule_ref="DESIGN §2 단일 출처",
            fix_hint="의도된 팔레트 예비면 무시, 아니면 정리 검토")]
    return []


def run(ctx: TokenContext) -> list[Finding]:
    out: list[Finding] = []
    out += _check_primitive(ctx)
    out += _check_semantic(ctx)
    out += _check_unused_primitive(ctx)
    return out
