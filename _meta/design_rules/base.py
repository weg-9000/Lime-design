# -*- coding: utf-8 -*-
"""weg-9000-design 엔진 — 공통 기반.

Finding 데이터클래스, Severity enum, 색 변환·명암비 산식, 토큰 로더/참조 해소,
TokenContext·DocContext. 모든 룰 모듈(dtcg_validate/a11y_audit/ref_gate/
governance)과 생성기(token_gen)는 이 모듈을 임포트한다.

근거 문서:
- METHODOLOGY.md §2 (P1 토큰 3계층·DTCG) · §5 (DESIGN.md) · §1(P0 감사)
- weg-9000-docs/DESIGN/DESIGN.md §2 토큰 · §5 접근성(WCAG 2.2 AA)
- WCAG 2.x relative luminance / contrast ratio
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict, field
from enum import Enum
from pathlib import Path
from typing import Any


# ──────────────────────────────────────────────────────────────────────────
# Severity
# ──────────────────────────────────────────────────────────────────────────

class Severity(str, Enum):
    """결정론 게이트 심각도 — exit code 매핑."""
    BLOCK = "BLOCK"   # 진행 차단 (exit 2)
    FIX = "FIX"       # 수정 권고 (exit 1)
    INFO = "INFO"     # 정보성 (exit 0)


# ──────────────────────────────────────────────────────────────────────────
# Finding 결과 스키마 (revamp 의 Check 와 동형)
# ──────────────────────────────────────────────────────────────────────────

@dataclass
class Finding:
    """단일 룰 검출 결과."""
    id: str                      # "D-T01" 등 (catalog 참조)
    severity: str                # Severity.value
    line: int | None             # 0-indexed 라인 번호. None=파일 전체/비라인
    found: str                   # 위반 내용 발췌(최대 200자)
    rule_ref: str                # "DESIGN.md §5" / "METHODOLOGY §2" 등
    fix_hint: str = ""           # 권장 수정안

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def excerpt(text: str, limit: int = 200) -> str:
    s = (text or "").strip().replace("\n", " ⏎ ")
    return s[:limit] + "…" if len(s) > limit else s


# ──────────────────────────────────────────────────────────────────────────
# 색 변환 — hex ↔ HSL (생성기와 바이트 동일을 위해 gen_tokens.py 산식 보존)
# ──────────────────────────────────────────────────────────────────────────

def hex_to_rgb(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def hex_to_hsl(value: str) -> str:
    """hex → 'H S% L%' CSS HSL 채널 문자열. (docs/gen_tokens.py 와 동일 산식)"""
    h = value.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    mx, mn = max(r, g, b), min(r, g, b)
    light = (mx + mn) / 2
    delta = mx - mn
    if delta == 0:
        hue = sat = 0.0
    else:
        sat = delta / (1 - abs(2 * light - 1))
        if mx == r:
            hue = ((g - b) / delta) % 6
        elif mx == g:
            hue = (b - r) / delta + 2
        else:
            hue = (r - g) / delta + 4
        hue *= 60
    return f"{round(hue)} {round(sat * 100)}% {round(light * 100)}%"


# ──────────────────────────────────────────────────────────────────────────
# 명암비 — WCAG 2.x relative luminance / contrast ratio
# ──────────────────────────────────────────────────────────────────────────

def _linearize(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * _linearize(r) + 0.7152 * _linearize(g) + 0.0722 * _linearize(b)


def contrast_ratio(fg: str, bg: str) -> float:
    """두 hex 색의 WCAG 명암비 (1.0~21.0). 순서 무관."""
    l1, l2 = relative_luminance(fg), relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


# ──────────────────────────────────────────────────────────────────────────
# 토큰 로딩 / 참조 해소
# ──────────────────────────────────────────────────────────────────────────

REF_RE = re.compile(r"^\{([^}]+)\}$")


def load_tokens(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def merge_tokens(base: dict, override: dict) -> dict:
    """base 토큰 위에 override 를 깊은 병합 — 브랜드 오버라이드(테넌트 인스턴스화).

    테넌트는 보통 primitive(브랜드 색·폰트·radius)만 일부 덮어쓰고, semantic 구조·
    스케일·a11y 규율은 공유 base 를 상속한다. override 의 리프 값이 우선하며, 명시하지
    않은 키는 base 그대로다(deep-merge). semantic 이 primitive 를 이름으로 참조하므로
    primitive 만 갈아끼워도 테마 전체가 리브랜딩된다.

    예) base.primitive.pure_orange 를 테넌트 브랜드색으로 override → semantic
        primary={pure_orange} 가 자동으로 새 색을 가리킨다.
    """
    import copy

    out = copy.deepcopy(base)

    def _merge(dst: dict, src: dict) -> None:
        for k, v in src.items():
            if isinstance(v, dict) and isinstance(dst.get(k), dict):
                _merge(dst[k], v)
            else:
                dst[k] = copy.deepcopy(v)

    if isinstance(override, dict):
        _merge(out, override)
    return out


def is_ref(value: Any) -> bool:
    return isinstance(value, str) and bool(REF_RE.match(value))


def ref_name(value: str) -> str | None:
    m = REF_RE.match(value)
    return m.group(1) if m else None


def resolve_primitive_hex(value: str, primitive: dict) -> str | None:
    """semantic 값('{off_white}' 또는 직접 hex) → primitive hex 로 해소.

    primitive 미존재/순환 시 None.
    """
    seen: set[str] = set()
    cur = value
    while is_ref(cur):
        name = ref_name(cur)  # type: ignore[arg-type]
        if name is None or name in seen:
            return None
        seen.add(name)
        node = primitive.get(name)
        if node is None:
            return None
        cur = node["$value"] if isinstance(node, dict) else node
    return cur if isinstance(cur, str) and cur.startswith("#") else (cur if isinstance(cur, str) else None)


def semantic_hex(tokens: dict, theme: str, name: str, profile) -> str | None:
    """semantic[theme][name] 또는 primitive[name] 을 hex 로 해소."""
    prim = tokens.get(profile.primitive_layer, {})
    sem = tokens.get(profile.semantic_layer, {}).get(theme, {})
    if name in sem:
        return resolve_primitive_hex(sem[name], prim)
    if name in prim:
        node = prim[name]
        v = node["$value"] if isinstance(node, dict) else node
        return v if isinstance(v, str) else None
    return None


# ──────────────────────────────────────────────────────────────────────────
# Frontmatter (D계층 문서용 — 간이 파서)
# ──────────────────────────────────────────────────────────────────────────

FM_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)


def parse_frontmatter(text: str) -> tuple[dict, int, str]:
    """(frontmatter dict, body_offset_lines, body_text). YAML 부재 시 빈 dict."""
    m = FM_RE.match(text)
    if not m:
        return {}, 0, text
    fm: dict = {}
    try:
        import yaml  # type: ignore
        loaded = yaml.safe_load(m.group(1))
        if isinstance(loaded, dict):
            fm = loaded
    except Exception:
        for raw in m.group(1).splitlines():
            if ":" in raw and not raw.lstrip().startswith("#"):
                k, _, v = raw.partition(":")
                fm[k.strip()] = v.strip()
    body_offset = text[:m.end()].count("\n")
    return fm, body_offset, text[m.end():]


# ──────────────────────────────────────────────────────────────────────────
# 룰 실행 컨텍스트
# ──────────────────────────────────────────────────────────────────────────

@dataclass
class TokenContext:
    """토큰 JSON 대상 룰(DTCG·a11y·governance) 실행 컨텍스트."""
    tokens: dict
    path: Path | None = None

    @classmethod
    def from_path(cls, path: str | Path) -> "TokenContext":
        path = Path(path)
        return cls(tokens=load_tokens(path), path=path)

    @classmethod
    def from_dict(cls, tokens: dict) -> "TokenContext":
        return cls(tokens=tokens, path=None)

    @property
    def primitive(self) -> dict:
        from .profile import get_profile
        return self.tokens.get(get_profile().primitive_layer, {})

    @property
    def meta(self) -> dict:
        return self.tokens.get("$meta", {})


@dataclass
class DocContext:
    """D계층 마크다운(화면설계서) 대상 룰(ref_gate) 실행 컨텍스트."""
    doc_id: str
    text: str
    path: Path | None = None
    frontmatter: dict = field(default_factory=dict)
    body: str = ""
    body_offset: int = 0

    @classmethod
    def from_path(cls, path: str | Path, doc_id: str | None = None) -> "DocContext":
        path = Path(path)
        text = path.read_text(encoding="utf-8")
        fm, off, body = parse_frontmatter(text)
        did = doc_id or (fm.get("doc_id") if isinstance(fm.get("doc_id"), str) else None) or path.stem
        return cls(doc_id=did, text=text, path=path, frontmatter=fm, body=body, body_offset=off)

    @classmethod
    def from_text(cls, doc_id: str, text: str) -> "DocContext":
        fm, off, body = parse_frontmatter(text)
        return cls(doc_id=doc_id, text=text, path=None, frontmatter=fm, body=body, body_offset=off)
