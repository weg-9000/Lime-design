# -*- coding: utf-8 -*-
"""토큰 생성기 — design-tokens.json(SSoT) → tokens.css.

방법론 P3(연동·자동화) 토큰 파이프라인의 변환 단계. docs/DESIGN/gen_tokens.py 의
로직을 엔진으로 **이전·일반화**한 정본이다. 데이터(JSON·CSS)는 docs 에 잔류하고,
엔진은 변환 *툴링*만 보유한다(METHODOLOGY §아키텍처: 엔진≠데이터).

- 2계층(primitive→semantic, DTCG 참조형), 라이트 우선(다크 `[data-theme]` 옵트인)
- 색은 HSL 채널 출력(`H S% L%`) — Tailwind/shadcn `hsl(var(--x))` 소비 호환
- 도메인 라벨(생성기명·SSoT 표기)은 프로파일에서 — 기본값은 weg 인스턴스로
  **docs/DESIGN/tokens.css 와 바이트 동일**을 보장한다.
- 멀티 출력 대비(**Abstract Factory**): `RENDERERS` 레지스트리가 플랫폼별 concrete
  렌더러(현재 CSS; 향후 iOS Swift·Android XML·RN JS)를 생성한다 — 방법론 P3 §4-2
  (멀티플랫폼 출력)의 정식 패턴. 새 플랫폼은 렌더러 함수 1개 등록으로 추가.

근거: METHODOLOGY §4 (P3 파이프라인) / DESIGN §2·§9 (토큰 SSoT)
"""
from __future__ import annotations

from .base import hex_to_hsl, is_ref, ref_name
from .profile import DesignProfile, get_profile


def _resolve(value, prim: dict) -> str:
    """semantic 값(참조 또는 직접 hex) → hex (1단계 해소; docs 생성기와 동일)."""
    if is_ref(value):
        node = prim[ref_name(value)]
        return node["$value"] if isinstance(node, dict) else node
    return value


def _color_block(mapping: dict, prim: dict, indent: str) -> list[str]:
    out = []
    for name, raw in mapping.items():
        hexv = _resolve(raw, prim)
        ref = f"  ← {raw}" if is_ref(raw) else ""
        out.append(f"{indent}--{name}: {hex_to_hsl(hexv)}; /* {hexv}{ref} */")
    return out


def render_css(tokens: dict, profile: DesignProfile | None = None) -> str:
    """design-tokens.json dict → tokens.css 문자열.

    프로파일 기본값(weg 인스턴스)에서 docs/DESIGN/tokens.css 와 **바이트 동일**.
    """
    p = profile or get_profile()
    meta = tokens.get("$meta", {})
    prim = tokens[p.primitive_layer]
    ind = p.css_indent
    L: list[str] = []
    L.append(f"/* AUTO-GENERATED — design-tokens.json → {p.generator_label}. 수기 수정 금지.")
    L.append(f"   SSoT: {p.ssot_label} · mode: {meta.get('theme_mode', p.theme_mode_default)} · 색: HSL 채널. */")
    L.append(":root {")
    L.append(f"{ind}/* 색 (시맨틱, 라이트) — primitive 참조 해소 */")
    L += _color_block(tokens[p.semantic_layer]["light"], prim, ind)
    L.append("")
    rad = tokens["radius"]
    L.append(f"{ind}/* 형태 */")
    L.append(f"{ind}--radius: {rad['DEFAULT']};")
    for k, v in rad.items():
        if k != "DEFAULT":
            L.append(f"{ind}--radius-{k}: {v};")
    L.append("")
    L.append(f"{ind}/* 간격 (고객 포털 기준 — 여유) */")
    for k, v in tokens["space"].items():
        L.append(f"{ind}--space-{k}: {v};")
    L.append("")
    L.append(f"{ind}/* 타이포 */")
    for k, v in tokens["fs"].items():
        L.append(f"{ind}--fs-{k}: {v};")
    for k, v in tokens["lh"].items():
        L.append(f"{ind}--lh-{k}: {v};")
    for k in ("heading", "ui", "mono"):
        L.append(f"{ind}--font-{k}: {tokens['font'][k]};")
    L.append("")
    L.append(f"{ind}/* 깊이 */")
    for k, v in tokens["shadow"].items():
        L.append(f"{ind}--shadow-{k}: {v};")
    L.append("}")
    L.append("")
    L.append(f'/* 다크 — 옵트인(라이트 우선). <html data-theme="dark"> 로 활성화. */')
    L.append(f'{p.dark_selector} {{')
    L += _color_block(tokens[p.semantic_layer]["dark"], prim, ind)
    L.append("}")
    return "\n".join(L) + "\n"


# 멀티 출력 레지스트리 (Abstract Factory) — 향후 iOS(Swift)·Android(XML)·RN(JS) 추가 지점.
# 형식 키 → concrete 렌더러. render() 가 팩토리 진입점이며, 새 플랫폼은 여기 1줄 등록.
RENDERERS = {
    "css": render_css,
}


def render(tokens: dict, fmt: str = "css", profile: DesignProfile | None = None) -> str:
    if fmt not in RENDERERS:
        raise ValueError(f"미지원 출력 형식: {fmt} (지원: {sorted(RENDERERS)})")
    return RENDERERS[fmt](tokens, profile)
