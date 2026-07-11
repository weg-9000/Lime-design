#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DESIGN.md 스캐폴딩 CLI — 방법론 §5 표준 7섹션 골격 생성.

토큰 JSON 을 주면 §Tokens·§Accessibility 표를 데이터에서 자동 채운다.

    python scripts/scaffold_design_md.py --tokens design-tokens.json --out DESIGN.md
    python scripts/scaffold_design_md.py --title "My DS"        # 빈 골격(stdout)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.scaffold import scaffold  # noqa: E402
from _meta.design_rules.base import TokenContext  # noqa: E402
from _meta.design_rules.profile import set_profile_from_file  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="DESIGN.md 스캐폴딩 (방법론 §5)")
    ap.add_argument("--tokens", help="토큰 JSON (Tokens·Accessibility 표 자동 채움)")
    ap.add_argument("--out", help="출력 경로 (미지정 시 stdout)")
    ap.add_argument("--title", default="Design System", help="문서 제목")
    ap.add_argument("--profile", help="도메인 프로파일 YAML")
    ap.add_argument("--check", action="store_true", help="--out 과 일치만 확인(쓰기 없음)")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)
    ctx = None
    if args.tokens:
        tp = Path(args.tokens).resolve()
        if not tp.exists():
            print(f"[scaffold] 토큰 JSON 없음: {tp}", file=sys.stderr)
            return 2
        ctx = TokenContext.from_path(tp)

    content = scaffold(ctx, title=args.title)
    if args.out:
        out = Path(args.out).resolve()
        if args.check:
            cur = out.read_text(encoding="utf-8") if out.exists() else ""
            if cur != content:
                print(f"{out.name} 가 스캐폴드와 불일치", file=sys.stderr)
                return 1
            print(f"{out.name} OK")
            return 0
        out.write_text(content, encoding="utf-8")
        print(f"생성: {out}")
    else:
        sys.stdout.write(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
