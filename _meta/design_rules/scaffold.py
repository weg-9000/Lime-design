# -*- coding: utf-8 -*-
"""DESIGN.md 스캐폴딩 — 방법론 §5 표준 섹션 골격 생성.

방법론 §5(DESIGN.md 작성 방법론)의 7섹션 표준 구조(Principles·Tokens·Components·
Patterns·Accessibility·Do/Don't·Voice&Tone, +Governance)를 빈 골격으로 생성한다.
토큰 JSON 이 주어지면 §Tokens·§Accessibility 표를 데이터에서 자동 채운다.

근거: METHODOLOGY §5 (DESIGN.md 표준 섹션·작성 원칙·템플릿)
"""
from __future__ import annotations

from .base import TokenContext, contrast_ratio, semantic_hex
from .profile import get_profile

STANDARD_SECTIONS = (
    ("Principles", "디자인 원칙 3~5개 — 의사결정 기준."),
    ("Tokens", "색·타이포·간격 토큰 표 — 값의 정의(명시적 값·이유)."),
    ("Components", "컴포넌트 목록·용법 — 무엇을 언제 쓰나(Variant·Size·State·접근성)."),
    ("Patterns", "조합 패턴·레이아웃 — 화면 구성 규칙."),
    ("Accessibility", "명암비·키보드·aria 규칙 — WCAG 2.2 AA 준수 기준."),
    ("Do / Don't", "권장·금지 사례 — 오용 방지(토큰 사용 vs 하드코딩)."),
    ("Voice & Tone", "UX 라이팅 규칙 — 텍스트 일관성."),
    ("Governance", "semver·기여·채택 지표 — 운영 모델."),
)


def _tokens_table(ctx: TokenContext) -> list[str]:
    p = get_profile()
    sem = ctx.tokens.get(p.semantic_layer, {}).get("light", {})
    if not sem:
        return ["| Token | Value | Usage |", "|---|---|---|",
                "| color-... | #... | ... |"]
    L = ["| Token | Value(primitive) | Usage |", "|---|---|---|"]
    for name, value in sem.items():
        hexv = semantic_hex(ctx.tokens, "light", name, p) or "?"
        L.append(f"| `--{name}` | {value} ({hexv}) | _용도 서술_ |")
    return L


def _a11y_table(ctx: TokenContext) -> list[str]:
    p = get_profile()
    L = ["| 텍스트 토큰 | 명암비(on bg) | 판정 |", "|---|---|---|"]
    for pair in p.a11y_pairs:
        fg_name, bg_name, role = pair[0], pair[1], pair[2]
        fg = semantic_hex(ctx.tokens, "light", fg_name, p)
        bg = semantic_hex(ctx.tokens, "light", bg_name, p)
        if fg is None or bg is None:
            continue
        ratio = round(contrast_ratio(fg, bg), p.a11y_round)
        thr = {"text": p.a11y_text_min, "large": p.a11y_large_min,
               "nontext": p.a11y_nontext_min}.get(role, p.a11y_text_min)
        verdict = "✓" if ratio >= thr else f"✗ ({role} 전용)"
        L.append(f"| {fg_name} on {bg_name} | {ratio} | {verdict} |")
    return L


def scaffold(ctx: TokenContext | None = None, title: str = "Design System") -> str:
    """DESIGN.md 골격 문자열 생성. ctx 제공 시 Tokens·Accessibility 표 자동 채움."""
    L: list[str] = [f"# {title} (DESIGN.md)", ""]
    L.append("> 사람과 AI(LLM)가 함께 읽는 디자인 SSoT. 방법론 §5 표준 섹션 구조.")
    L.append("> 토큰 정본은 `design-tokens.json`, `tokens.css` 는 생성물(`gen_tokens.py`).")
    L.append("")
    for i, (name, hint) in enumerate(STANDARD_SECTIONS, 1):
        L.append(f"## {i}. {name}")
        L.append("")
        L.append(f"<!-- {hint} -->")
        L.append("")
        if name == "Tokens" and ctx is not None:
            L += _tokens_table(ctx)
            L.append("")
        elif name == "Accessibility" and ctx is not None:
            L += _a11y_table(ctx)
            L.append("")
            L.append("- 본문 ≥4.5:1, large(≥18.66px bold/24px) ≥3:1. 포커스 표시 필수.")
            L.append("- 상태는 색만으로 전달 금지(아이콘/텍스트 병행).")
            L.append("")
        elif name == "Principles":
            L += ["1. 명료함 우선 — 장식보다 정보 전달.",
                  "2. 일관성 — 같은 문제엔 같은 해법(토큰만, 하드코딩 금지).",
                  "3. 접근성 기본값 — WCAG 2.2 AA.", ""]
        elif name == "Do / Don't":
            L += ["- ✅ 토큰 사용: `hsl(var(--primary))` / `var(--space-4)`",
                  "- ❌ 하드코딩: `#BA3D04` / `16px`", ""]
    return "\n".join(L).rstrip() + "\n"
