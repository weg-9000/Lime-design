#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""토큰 생성기 CLI — design-tokens.json(SSoT) → tokens.css.

방법론 P3 토큰 파이프라인의 변환 단계(엔진 정본). 데이터(JSON·CSS)는 엔진이
보유하지 않으며 weg-9000-docs/DESIGN 에 잔류한다 — 본 CLI 는 `--src`/`--out`
(기본: 프로파일의 sibling docs 경로)로 데이터를 가리킨다.

    python scripts/gen_tokens.py                       # 프로파일 기본 경로로 생성
    python scripts/gen_tokens.py --src a.json --out a.css
    python scripts/gen_tokens.py --check                # SSoT 일치만 확인(쓰기 없음, CI)
    python scripts/gen_tokens.py --profile design.profile.yml

Exit: 0=성공/일치, 1=불일치(--check), 2=입력 오류.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.token_gen import render  # noqa: E402
from _meta.design_rules.base import load_tokens, merge_tokens  # noqa: E402
from _meta.design_rules.profile import get_profile, set_profile_from_file  # noqa: E402


def _default_src() -> Path:
    return (_ENGINE_ROOT / get_profile().data_tokens_relpath).resolve()


def _default_out() -> Path:
    return (_ENGINE_ROOT / get_profile().data_css_relpath).resolve()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="design-tokens.json → tokens.css (엔진 정본)")
    ap.add_argument("--src", help="입력 토큰 JSON (기본: 프로파일 docs 경로)")
    ap.add_argument("--base", help="브랜드 오버라이드 base JSON — --src 를 base 위에 깊은 병합"
                                   "(테넌트 인스턴스화: base=공유 테마, src=테넌트 override)")
    ap.add_argument("--out", help="출력 CSS (기본: 프로파일 docs 경로)")
    ap.add_argument("--format", default="css", help="출력 형식(현재 css)")
    ap.add_argument("--check", action="store_true", help="SSoT 와 일치만 확인(쓰기 없음)")
    ap.add_argument("--profile", help="도메인 프로파일 YAML")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)

    src = Path(args.src).resolve() if args.src else _default_src()
    out = Path(args.out).resolve() if args.out else _default_out()
    if not src.exists():
        print(f"[gen_tokens] 입력 토큰 JSON 없음: {src}\n"
              f"  --src 로 경로 지정(데이터는 weg-9000-docs/DESIGN 에 잔류).", file=sys.stderr)
        return 2

    tokens = load_tokens(src)
    if args.base:
        base_path = Path(args.base).resolve()
        if not base_path.exists():
            print(f"[gen_tokens] base JSON 없음: {base_path}", file=sys.stderr)
            return 2
        tokens = merge_tokens(load_tokens(base_path), tokens)
    css = render(tokens, fmt=args.format)
    if args.check:
        cur = out.read_text(encoding="utf-8") if out.exists() else ""
        if cur != css:
            print(f"{out.name} 가 {src.name} 과 불일치 — 재생성 필요", file=sys.stderr)
            return 1
        print(f"{out.name} OK (SSoT 와 일치)")
        return 0
    out.write_text(css, encoding="utf-8")
    print(f"생성: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
