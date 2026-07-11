# -*- coding: utf-8 -*-
"""weg-9000-design 엔진 — 도메인 프로파일 (단일 출처).

엔진은 토큰 렌더 라벨·DTCG 계층 이름·접근성 명암비 임계/페어·D계층 참조 게이트
패턴 등 **도메인 의존 값을 코드에 하드코딩하지 않는다.** 모든 도메인 값은 이
`DesignProfile` 한 곳에 모이고, 리포지토리 루트의 `design.profile.yml`(있으면)로
오버라이드된다. YAML/파서 부재 시 `DEFAULT_PROFILE`(코드 기본값)을 사용한다.

revamp 의 `revamp.profile.yml` ↔ stage1_rules/profile.py 구도와 **동형**:
새 디자인 시스템(다른 팔레트·테마·표면)은 `design.profile.yml` 만 고치면 된다 —
룰 코드(.py)는 건드리지 않는다.

기본값(DEFAULT_PROFILE)은 첫 인스턴스인 **weg 어시 테마**(weg-9000-docs/DESIGN)에
바인딩돼 있으며, 생성기 출력은 그 `tokens.css` 와 **바이트 동일**을 보장한다.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any


@dataclass
class DesignProfile:
    name: str = "weg-9000"

    # ── 토큰 생성기 (token_gen) — 헤더/SSoT 라벨 ───────────────────────
    # docs/DESIGN/tokens.css 와 바이트 동일을 위해 기본값은 기존 gen_tokens.py 와 일치.
    generator_label: str = "gen_tokens.py"
    ssot_label: str = "weg-9000-docs/DESIGN"
    theme_mode_default: str = "light-first"
    dark_selector: str = '[data-theme="dark"]'
    # 출력 키 접두(향후 멀티 출력 — web=CSS var, 추가 플랫폼 대비)
    css_indent: str = "  "

    # ── DTCG 검증 ──────────────────────────────────────────────────────
    dtcg_required_fields: tuple[str, ...] = ("$value", "$type")
    dtcg_recommended_fields: tuple[str, ...] = ("$description",)
    dtcg_valid_types: tuple[str, ...] = (
        "color", "dimension", "fontFamily", "fontFamilies", "fontWeight",
        "duration", "cubicBezier", "number", "shadow", "border", "typography",
    )
    primitive_layer: str = "primitive"
    # semantic 은 테마 분기(light/dark)를 내부에 가진다.
    semantic_layer: str = "semantic"
    semantic_themes: tuple[str, ...] = ("light", "dark")

    # ── 접근성 감사 (a11y_audit, WCAG 2.2 AA) ──────────────────────────
    a11y_text_min: float = 4.5     # 본문 텍스트
    a11y_large_min: float = 3.0    # large(≥18.66px bold / 24px)
    a11y_nontext_min: float = 3.0  # 비텍스트(보더·아이콘·스피너)
    a11y_round: int = 1            # 보고 반올림 자리수

    # 명암비 페어: [foreground_token, background_token, role, min_override?]
    # role ∈ {text, large, nontext}. min_override 생략 시 role 기본 임계 사용.
    # token 은 semantic light 키 또는 primitive 키(둘 다 해소).
    a11y_pairs: tuple[tuple[str, ...], ...] = (
        # §5 — 색 토큰을 본문 텍스트로 쓸 때 (on --background)
        ("foreground", "background", "text"),
        ("muted-foreground", "background", "text"),
        ("primary", "background", "text"),
        ("info-strong", "background", "text"),
        ("success", "background", "text"),
        ("danger", "background", "text"),
        ("info", "background", "nontext"),   # slate 4.4 — 비텍스트만
        # 면 위 전경(흰글자/charcoal on 색)
        ("primary-foreground", "primary", "text"),
        ("success-foreground", "success", "text"),
        ("danger-foreground", "danger", "text"),
        ("info-foreground", "info", "text"),
        ("warning-foreground", "warning", "text"),
        ("accent-foreground", "accent", "text"),
        ("card-foreground", "card", "text"),
    )
    # 텍스트/전경 금지 primitive(배경·칩 전용). `*-foreground` 에 쓰이면 BLOCK.
    text_forbidden_primitives: tuple[str, ...] = ("caramel_orange",)
    # $description 에 '텍스트 금지'/'배경 전용' 표기가 있으면 자동 금지 후보로 본다.
    text_forbidden_desc_markers: tuple[str, ...] = ("텍스트 금지", "배경 전용", "비텍스트")

    # 명암비 회귀 앵커(수작업 검증값 박제) — [라벨, fg_hex, bg_hex, expected]
    # 엔진 명암비 산식의 회귀 감시(데이터 무관, 고정 hex). 불일치 시 BLOCK.
    contrast_anchors: tuple[tuple[Any, ...], ...] = (
        ("foreground/charcoal", "#120F05", "#FBF9F5", 18.2),
        ("muted-foreground", "#706A56", "#FBF9F5", 5.1),
        ("info-strong", "#4F668D", "#FBF9F5", 5.5),
        ("primary/orange", "#BA3D04", "#FBF9F5", 5.3),
        ("success/olive", "#49512C", "#FBF9F5", 8.0),
        ("danger/brick", "#9E2524", "#FBF9F5", 7.3),
        ("info/slate", "#5F769D", "#FBF9F5", 4.4),
        ("warning/caramel", "#DD9645", "#FBF9F5", 2.3),
        ("white-on-orange", "#FFFFFF", "#BA3D04", 5.6),
        ("white-on-olive", "#FFFFFF", "#49512C", 8.4),
        ("white-on-brick", "#FFFFFF", "#9E2524", 7.7),
        ("white-on-slate", "#FFFFFF", "#5F769D", 4.6),
        ("charcoal-on-caramel", "#120F05", "#DD9645", 7.8),
    )
    contrast_anchor_tol: float = 0.1

    # ── D계층 참조 게이트 (ref_gate) ───────────────────────────────────
    # 화면설계서(D)는 색/사이즈 직기재 없이 DS 토큰·컴포넌트만 참조해야 한다.
    # (revamp 의 S1-C02 수치 직기재 금지와 동형)
    refgate_hex_pattern: str = r"#[0-9a-fA-F]{3,8}\b"
    refgate_size_pattern: str = r"(?<![\w.])\d{1,4}(?:\.\d+)?(px|rem|em)\b"
    # 색 이름 직기재(한글/영문) — 토큰 대신 색 이름 사용 금지(FIX)
    refgate_color_words: tuple[tuple[str, str], ...] = (
        ("파란색", r"파란\s*색|파랑"),
        ("빨간색", r"빨간\s*색|빨강"),
        ("초록색", r"초록\s*색|녹색"),
        ("주황색", r"주황\s*색"),
        ("노란색", r"노란\s*색|노랑"),
        ("회색", r"회색"),
    )
    # 토큰/컴포넌트 참조로 인정하는 패턴(adoption 신호)
    refgate_token_ref_pattern: str = (
        r"var\(--[a-z][a-z0-9-]*\)|hsl\(var\(--[a-z][a-z0-9-]*\)|"
        r"--[a-z][a-z0-9-]*|`[A-Z][A-Za-z]+`"
    )
    # 화이트리스트: 해당 키워드가 같은 줄에 있으면 직기재 허용(예시·금지 사례 명시)
    refgate_whitelist_keywords: tuple[str, ...] = (
        "❌", "Don't", "금지", "하드코딩", "예시", "참조", "토큰", "$value",
    )

    # ── 거버넌스 (governance) ──────────────────────────────────────────
    semver_meta_key: str = "version"     # $meta.version
    changelog_filename: str = "CHANGELOG.md"

    # ── 경로 (데이터 위치 — 코드 하드코딩 금지) ────────────────────────
    # 엔진은 데이터를 보유하지 않는다. 데이터(토큰 JSON·tokens.css·DESIGN.md)는
    # weg-9000-docs/DESIGN 에 잔류. 기본 경로는 sibling 레포 가정(없으면 CLI --src).
    data_tokens_relpath: str = "../weg-9000-docs/DESIGN/design-tokens.json"
    data_css_relpath: str = "../weg-9000-docs/DESIGN/tokens.css"
    data_design_md_relpath: str = "../weg-9000-docs/DESIGN/DESIGN.md"


DEFAULT_PROFILE = DesignProfile()


# ──────────────────────────────────────────────────────────────────────────
# YAML 오버라이드 로딩 (revamp.profile 와 동일 관례)
# ──────────────────────────────────────────────────────────────────────────

def _coerce(value: Any) -> Any:
    """YAML 의 list → tuple (내부 list 도 재귀적으로 tuple)."""
    if isinstance(value, list):
        return tuple(_coerce(v) for v in value)
    return value


def load_profile(path: str | os.PathLike | None = None) -> DesignProfile:
    """`design.profile.yml` 을 읽어 DEFAULT_PROFILE 에 오버레이한다.

    path 미지정 시: env `DESIGN_PROFILE` → 엔진 루트 `design.profile.yml` 순 탐색.
    YAML/파서 부재 시 DEFAULT_PROFILE 반환(엔진은 코드 기본값으로 항상 동작).
    """
    p = path or os.environ.get("DESIGN_PROFILE") or _default_profile_path()
    if not p:
        return DEFAULT_PROFILE
    fp = Path(p)
    if not fp.exists():
        return DEFAULT_PROFILE
    try:
        import yaml  # type: ignore
    except Exception:
        return DEFAULT_PROFILE
    try:
        data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
    except Exception:
        return DEFAULT_PROFILE
    if not isinstance(data, dict):
        return DEFAULT_PROFILE
    known = {f.name for f in fields(DesignProfile)}
    overrides = {k: _coerce(v) for k, v in data.items() if k in known}
    return DesignProfile(**{**DEFAULT_PROFILE.__dict__, **overrides})


def _default_profile_path() -> str | None:
    """엔진 루트의 design.profile.yml 경로(존재 여부 무관 — 경로만).

    profile.py: <root>/_meta/design_rules/profile.py → root = parents[2]
    """
    root = Path(__file__).resolve().parents[2]
    return str(root / "design.profile.yml")


# ──────────────────────────────────────────────────────────────────────────
# 활성 프로파일 (전역) — 런타임 교체 가능
# ──────────────────────────────────────────────────────────────────────────

_ACTIVE: DesignProfile | None = None


def get_profile() -> DesignProfile:
    global _ACTIVE
    if _ACTIVE is None:
        _ACTIVE = load_profile()
    return _ACTIVE


def set_profile(profile: DesignProfile) -> None:
    global _ACTIVE
    _ACTIVE = profile


def set_profile_from_file(path: str | os.PathLike) -> DesignProfile:
    p = load_profile(path)
    set_profile(p)
    return p
