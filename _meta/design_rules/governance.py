# -*- coding: utf-8 -*-
"""거버넌스 룰 + 헬퍼 (D-G01) — 토큰 JSON $meta / 채택 지표.

방법론 P5(거버넌스·운영) §6: semver·변경로그·채택 측정. 토큰 SSoT 의 버전 규율을
가볍게 강제(D-G01)하고, 표면(web_app·viz) 채택 지표(하드코딩 vs 토큰 사용률)를
산출하는 헬퍼를 제공한다.

D-G01 (FIX): $meta.version 이 semver(X.Y.Z) 표기

근거: METHODOLOGY §6 거버넌스 / DESIGN §8 (경량 거버넌스·채택지표)
"""
from __future__ import annotations

import re
from pathlib import Path

from .base import Finding, Severity, TokenContext, excerpt
from .profile import get_profile

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def is_semver(s: str) -> bool:
    return bool(SEMVER_RE.match(s.strip())) if isinstance(s, str) else False


def bump_semver(version: str, level: str = "patch") -> str:
    """semver 증가. level ∈ {major, minor, patch}."""
    core = version.split("-")[0].split("+")[0]
    try:
        major, minor, patch = (int(x) for x in core.split("."))
    except ValueError:
        raise ValueError(f"semver 아님: {version!r}")
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    if level == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"level 무효: {level!r} (major|minor|patch)")


def run(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    meta = ctx.tokens.get("$meta", {})
    ver = meta.get(p.semver_meta_key)
    if ver is None:
        return [Finding(
            id="D-G01", severity=Severity.FIX.value, line=None,
            found=f"$meta.{p.semver_meta_key} 없음",
            rule_ref="METHODOLOGY §6 / DESIGN §8",
            fix_hint=f'design-tokens.json $meta 에 "{p.semver_meta_key}": "0.1.0" 추가')]
    if not is_semver(str(ver)):
        return [Finding(
            id="D-G01", severity=Severity.FIX.value, line=None,
            found=f"$meta.{p.semver_meta_key} semver 아님: {ver!r}",
            rule_ref="METHODOLOGY §6 / DESIGN §8",
            fix_hint="semver(X.Y.Z) 표기로")]
    return []


# ──────────────────────────────────────────────────────────────────────────
# 채택 지표 (헬퍼 — CLI governance 서브커맨드에서 사용)
# ──────────────────────────────────────────────────────────────────────────

def surface_findings(surface_dir: str | Path,
                     exts: tuple[str, ...] = (".tsx", ".ts", ".jsx", ".js", ".css", ".scss")) -> list[Finding]:
    """표면(CONSUMER) 코드 채택 게이트 (D-S01) — 하드코딩 색(hex) 검출.

    ref_gate(D계층 .md 화면설계서)·a11y_audit(토큰 JSON)의 **소비측 보완**이다. 표면
    코드(web_app 등)가 토큰 대신 색을 직접 박는지(`#RRGGBB`) 검사한다. border `1px`
    같은 사이즈 리터럴은 CSS 에서 정당하므로 보지 않는다(색만 게이트 — ref_gate 의
    CSS 오검출 회피). vendored `tokens.css`·node_modules 제외.
    """
    p = get_profile()
    root = Path(surface_dir)
    hex_re = re.compile(p.refgate_hex_pattern)
    out: list[Finding] = []
    if not root.exists():
        return out
    for fp in sorted(root.rglob("*")):
        if not fp.is_file() or fp.suffix not in exts:
            continue
        if "node_modules" in fp.parts or fp.name == "tokens.css":
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        in_block = False
        for i, line in enumerate(text.splitlines()):
            s = line.strip()
            if s.startswith("/*") or s.startswith("//"):  # 주석 라인 스킵
                continue
            m = hex_re.search(line)
            if m:
                out.append(Finding(
                    id="D-S01", severity=Severity.FIX.value, line=i,
                    found=f"{fp.name}: {excerpt(line)}",
                    rule_ref="DESIGN §6 Do/Don't / §8 채택지표",
                    fix_hint=f"하드코딩 색({m.group(0)}) 대신 토큰 — hsl(var(--primary)) 등"))
    return out


def adoption_metrics(surface_dir: str | Path,
                     exts: tuple[str, ...] = (".tsx", ".ts", ".jsx", ".js", ".css", ".scss")) -> dict:
    """표면 디렉토리를 스캔해 토큰 사용 vs 하드코딩 비율을 산출.

    - token_uses: `var(--x)` / `hsl(var(--x)` 출현
    - hardcoded: hex 색·px/rem 리터럴(코드 외 컨텍스트 근사)
    반환: {files, token_uses, hardcoded_color, hardcoded_size, adoption_ratio}
    """
    p = get_profile()
    root = Path(surface_dir)
    token_re = re.compile(r"var\(--[a-z][a-z0-9-]*\)")
    hex_re = re.compile(p.refgate_hex_pattern)
    size_re = re.compile(p.refgate_size_pattern)
    files = token_uses = hardcoded_color = hardcoded_size = 0
    for fp in root.rglob("*"):
        if not fp.is_file() or fp.suffix not in exts:
            continue
        if "node_modules" in fp.parts or "tokens.css" in fp.name:
            continue
        files += 1
        text = fp.read_text(encoding="utf-8", errors="ignore")
        token_uses += len(token_re.findall(text))
        hardcoded_color += len(hex_re.findall(text))
        hardcoded_size += len(size_re.findall(text))
    total_color_decisions = token_uses + hardcoded_color
    ratio = round(token_uses / total_color_decisions, 3) if total_color_decisions else None
    return {
        "surface": str(root),
        "files": files,
        "token_uses": token_uses,
        "hardcoded_color": hardcoded_color,
        "hardcoded_size": hardcoded_size,
        "adoption_ratio": ratio,
    }
