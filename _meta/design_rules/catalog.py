# -*- coding: utf-8 -*-
"""weg-9000-design 룰 카탈로그 — 단일 출처(SSoT).

revamp 의 catalog.py 교훈 계승: 코드가 방출하는 룰 ID 와 문서(RULES.md)가 어긋나는
드리프트를 영구 차단한다.
  - `scripts/build_rule_catalog.py` 가 RULES.md 를 여기서 생성(수기 작성 금지)
  - `tests/test_catalog_sync.py` 가 '코드가 방출하는 ID' ↔ '카탈로그 ID' 일치를 강제
    → 룰을 추가하고 카탈로그를 안 고치면 verify 게이트가 FAIL.

룰 군:
  D-T* DTCG 검증 (토큰 JSON)
  D-A* 접근성 명암비 감사 (토큰 JSON)
  D-G* 거버넌스 (토큰 JSON $meta)
  D-R* D계층 참조 게이트 (화면설계서 마크다운)
"""
from __future__ import annotations

# id -> (severity, 제목, 근거)
RULE_CATALOG: dict[str, tuple[str, str, str]] = {
    # ── DTCG 검증 ──────────────────────────────────────────────────────
    "D-T01": ("BLOCK", "토큰 $value 필수", "METHODOLOGY §2-3 DTCG"),
    "D-T02": ("BLOCK", "토큰 $type 유효(허용 집합)", "METHODOLOGY §2-3 DTCG"),
    "D-T03": ("FIX",   "primitive $description 권장(협업·AI용)", "METHODOLOGY §2-3 / DESIGN §2"),
    "D-T04": ("BLOCK", "참조 {x} 무결성(primitive 해소)", "METHODOLOGY §2-2 참조형"),
    "D-T05": ("BLOCK", "계층 규율(semantic→primitive, 직 hex 금지)", "METHODOLOGY §2-2 3계층"),
    "D-T06": ("INFO",  "미사용 primitive 카운트", "DESIGN §2 단일 출처"),
    # ── 접근성(WCAG 2.2 AA) ────────────────────────────────────────────
    "D-A01": ("BLOCK", "텍스트 명암비 ≥ AA(4.5:1)", "DESIGN §5 / WCAG 2.2 AA"),
    "D-A02": ("FIX",   "large/비텍스트 명암비 ≥ 3:1", "DESIGN §5 / WCAG 2.2 AA"),
    "D-A03": ("BLOCK", "텍스트 금지색(caramel 등) 전경 사용 금지", "DESIGN §5 / §6 Don't"),
    "D-A04": ("BLOCK", "명암비 회귀 앵커(박제 검증값) 일치", "DESIGN §5 감사표"),
    # ── 거버넌스 ───────────────────────────────────────────────────────
    "D-G01": ("FIX",   "$meta.version semver 표기", "METHODOLOGY §6 거버넌스 / DESIGN §8"),
    "D-S01": ("FIX",   "표면 코드 하드코딩 색 금지(토큰 채택)", "DESIGN §6 / §8 채택지표"),
    # ── D계층 참조 게이트 ──────────────────────────────────────────────
    "D-R01": ("BLOCK", "화면설계서 색 직기재(hex) 금지", "DESIGN §4 / §10 PM 연계"),
    "D-R02": ("BLOCK", "화면설계서 사이즈 직기재(px/rem) 금지", "DESIGN §4 / §10 PM 연계"),
    "D-R03": ("FIX",   "색 이름 직기재 대신 토큰 참조", "DESIGN §6 Do/Don't"),
    "D-R04": ("INFO",  "DS 토큰/컴포넌트 참조 카운트(채택 신호)", "DESIGN §4 / §8 채택지표"),
}


def all_rule_ids() -> set[str]:
    return set(RULE_CATALOG)
