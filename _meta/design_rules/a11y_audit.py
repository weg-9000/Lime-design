# -*- coding: utf-8 -*-
"""접근성 감사 룰 (D-A01~D-A04) — 토큰 JSON 대상 / WCAG 2.2 AA.

방법론 P0 감사 체크리스트(접근성)·P1 Foundation·DESIGN §5 명암비 감사를 자동화한다.
수작업 검증값(예: muted #706A56=5.1·info-strong #4F668D=5.5·caramel 배경전용)을
**박제**해 회귀를 감시한다(D-A04).

D-A01 (BLOCK): 텍스트 페어 명암비 < AA(4.5:1)
D-A02 (FIX):   large/비텍스트 페어 명암비 < 3:1
D-A03 (BLOCK): 텍스트 금지색(예: caramel) 이 `*-foreground`(전경)으로 사용됨
D-A04 (BLOCK): 명암비 회귀 앵커(박제 검증값) 불일치 — 산식 회귀 감시

근거: DESIGN §5 (WCAG 2.2 AA 감사표) · METHODOLOGY §1(P0)·§2(P1)
"""
from __future__ import annotations

from .base import (
    Finding, Severity, TokenContext, contrast_ratio, semantic_hex,
    resolve_primitive_hex, is_ref, ref_name,
)
from .profile import get_profile


def _role_min(role: str, p) -> float:
    return {"text": p.a11y_text_min, "large": p.a11y_large_min,
            "nontext": p.a11y_nontext_min}.get(role, p.a11y_text_min)


def _check_pairs(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    out: list[Finding] = []
    theme = "light"  # 기본 감사 테마(라이트 우선); 다크는 향후 확장
    for pair in p.a11y_pairs:
        fg_name, bg_name, role = pair[0], pair[1], pair[2]
        thr = float(pair[3]) if len(pair) > 3 else _role_min(role, p)
        fg = semantic_hex(ctx.tokens, theme, fg_name, p)
        bg = semantic_hex(ctx.tokens, theme, bg_name, p)
        if fg is None or bg is None:
            continue  # 토큰 부재 — DTCG 룰이 별도로 보고
        ratio = round(contrast_ratio(fg, bg), p.a11y_round)
        if ratio < thr:
            found = f"{fg_name}({fg}) on {bg_name}({bg}) = {ratio}:1 < {thr}:1 ({role})"
            if role == "text":
                out.append(Finding(
                    id="D-A01", severity=Severity.BLOCK.value, line=None, found=found,
                    rule_ref="DESIGN §5 / WCAG 2.2 AA",
                    fix_hint="텍스트엔 더 어두운 변형(예: info→info-strong) 사용 또는 색 조정"))
            else:
                out.append(Finding(
                    id="D-A02", severity=Severity.FIX.value, line=None, found=found,
                    rule_ref="DESIGN §5 / WCAG 2.2 AA",
                    fix_hint="large/비텍스트 용도로만 사용하거나 명암비 상향"))
    return out


def _check_forbidden_text_color(ctx: TokenContext) -> list[Finding]:
    """텍스트 금지 primitive(배경 전용)가 `*-foreground` 전경으로 새는지 검사."""
    p = get_profile()
    out: list[Finding] = []
    prim = ctx.tokens.get(p.primitive_layer, {})
    # 프로파일 명시 + $description 마커 기반 자동 후보
    forbidden = set(p.text_forbidden_primitives)
    for name, node in prim.items():
        if isinstance(node, dict):
            desc = str(node.get("$description", ""))
            if any(m in desc for m in p.text_forbidden_desc_markers):
                forbidden.add(name)
    sem = ctx.tokens.get(p.semantic_layer, {})
    for theme, mapping in sem.items():
        if not isinstance(mapping, dict):
            continue
        for key, value in mapping.items():
            if key.endswith("-foreground") and is_ref(value) and ref_name(value) in forbidden:
                out.append(Finding(
                    id="D-A03", severity=Severity.BLOCK.value, line=None,
                    found=f"semantic[{theme}].{key} = {value} — 텍스트 금지색 전경 사용",
                    rule_ref="DESIGN §5 / §6 Don't",
                    fix_hint=f"'{ref_name(value)}' 는 배경·칩 전용(명암비 미달). 전경엔 명암비 검증색 사용"))
    return out


def _check_anchors(ctx: TokenContext) -> list[Finding]:
    """명암비 회귀 앵커 — 박제 검증값과 엔진 산식 일치 확인(데이터 무관)."""
    p = get_profile()
    out: list[Finding] = []
    for label, fg_hex, bg_hex, expected in p.contrast_anchors:
        got = round(contrast_ratio(fg_hex, bg_hex), p.a11y_round)
        if abs(got - float(expected)) > p.contrast_anchor_tol:
            out.append(Finding(
                id="D-A04", severity=Severity.BLOCK.value, line=None,
                found=f"앵커 '{label}': {fg_hex} on {bg_hex} = {got}:1 ≠ 박제 {expected}:1",
                rule_ref="DESIGN §5 감사표",
                fix_hint="명암비 산식 회귀 또는 박제값 갱신 필요(프로파일 contrast_anchors)"))
    return out


def run(ctx: TokenContext) -> list[Finding]:
    out: list[Finding] = []
    out += _check_pairs(ctx)
    out += _check_forbidden_text_color(ctx)
    out += _check_anchors(ctx)
    return out


# ──────────────────────────────────────────────────────────────────────────
# 감사 리포트 헬퍼 (사람용 — DESIGN §5 표 재생성)
# ──────────────────────────────────────────────────────────────────────────

def audit_table(ctx: TokenContext) -> list[dict]:
    """전 a11y 페어의 (fg, bg, ratio, role, threshold, pass) 표를 산출."""
    p = get_profile()
    rows: list[dict] = []
    for pair in p.a11y_pairs:
        fg_name, bg_name, role = pair[0], pair[1], pair[2]
        thr = float(pair[3]) if len(pair) > 3 else _role_min(role, p)
        fg = semantic_hex(ctx.tokens, "light", fg_name, p)
        bg = semantic_hex(ctx.tokens, "light", bg_name, p)
        if fg is None or bg is None:
            continue
        ratio = round(contrast_ratio(fg, bg), p.a11y_round)
        rows.append({
            "fg": fg_name, "fg_hex": fg, "bg": bg_name, "bg_hex": bg,
            "ratio": ratio, "role": role, "min": thr, "pass": ratio >= thr,
        })
    return rows
