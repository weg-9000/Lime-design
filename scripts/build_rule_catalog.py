#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RULES.md 자동 생성 — catalog.RULE_CATALOG 단일 출처에서 렌더.

수기로 룰 목록을 적지 말 것(revamp 의 카탈로그 드리프트 교훈). 룰 추가/변경 시
catalog.py 만 고치고 본 스크립트로 RULES.md 를 재생성한다.

    python scripts/build_rule_catalog.py            # _meta/design_rules/RULES.md 갱신
    python scripts/build_rule_catalog.py --check     # 최신인지 검사(CI, 불일치 시 exit 1)
"""
from __future__ import annotations

import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN / "_meta"))

from design_rules.catalog import RULE_CATALOG  # noqa: E402

OUT = DESIGN / "_meta" / "design_rules" / "RULES.md"

_GROUPS = (
    ("DTCG 검증 (토큰 JSON)", "D-T"),
    ("접근성 — WCAG 2.2 AA (토큰 JSON)", "D-A"),
    ("거버넌스 (토큰 JSON $meta)", "D-G"),
    ("D계층 참조 게이트 (화면설계서 마크다운)", "D-R"),
    ("표면 채택 게이트 (소비 표면 CSS/TSX)", "D-S"),
)


def render() -> str:
    lines = [
        "# weg-9000-design 룰 카탈로그 (자동 생성 — 수정 금지)",
        "",
        "> 이 파일은 `catalog.py` 에서 `build_rule_catalog.py` 로 생성된다.",
        "> 직접 편집하지 말 것. 룰 변경은 `catalog.py` → 본 스크립트 재실행.",
        "",
        f"**총 {len(RULE_CATALOG)}개 룰.** 심각도→exit: BLOCK=2, FIX=1, INFO=0.",
        "",
    ]
    for title, prefix in _GROUPS:
        rows = [(rid, v) for rid, v in RULE_CATALOG.items() if rid.startswith(prefix)]
        if not rows:
            continue
        lines += [f"## {title}", "", "| ID | 심각도 | 룰 | 근거 |", "|---|---|---|---|"]
        for rid, (sev, t, ref) in rows:
            lines.append(f"| **{rid}** | {sev} | {t} | {ref} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    content = render()
    if "--check" in sys.argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != content:
            print("RULES.md 가 catalog.py 와 불일치 — build_rule_catalog.py 재실행 필요", file=sys.stderr)
            return 1
        print("RULES.md 최신")
        return 0
    OUT.write_text(content, encoding="utf-8")
    print(f"생성: {OUT.relative_to(DESIGN)} ({len(RULE_CATALOG)} 룰)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
