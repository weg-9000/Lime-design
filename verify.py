#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""weg-9000-design 도그푸딩 게이트 — stdlib 전용 검증 러너.

revamp/verify.py 와 동형. 이 환경의 네트워크 정책(PyPI 차단) 하에서 pytest 설치가
불가능할 수 있으므로, 표준 라이브러리만으로 다음을 강제한다:

  1) 룰/생성기 단위테스트 전건 (_meta/design_rules/tests/test_*.py)
  2) CLI 스모크 (validate_design --tokens / --doc, gen_tokens --check)
  3) 룰 카탈로그 ↔ 코드 동기화 + RULES.md 최신
  4) (sibling 존재 시) 엔진 생성기가 docs/DESIGN/tokens.css 와 바이트 동일 — DoD

CI/작업 시작 전 `python verify.py` 가 0 을 반환해야 확산 가능.
(pytest 가 있으면 `pytest _meta/design_rules/tests/ -q` 도 동일 동작.)
"""
from __future__ import annotations

import importlib.util
import io
import sys
import traceback
from contextlib import redirect_stdout
from pathlib import Path

DESIGN = Path(__file__).resolve().parent
META = DESIGN / "_meta"
TESTS = META / "design_rules" / "tests"

for p in (str(DESIGN), str(META)):
    if p not in sys.path:
        sys.path.insert(0, p)


def _load_module(path: Path):
    name = f"_dtest_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run_unit_tests() -> tuple[int, int, list[str]]:
    passed = failed = 0
    failures: list[str] = []
    for test_file in sorted(TESTS.glob("test_*.py")):
        try:
            mod = _load_module(test_file)
        except Exception:
            failed += 1
            failures.append(f"{test_file.name}::<import>\n{traceback.format_exc()}")
            continue
        for attr in sorted(dir(mod)):
            if not attr.startswith("test_"):
                continue
            fn = getattr(mod, attr)
            if not callable(fn):
                continue
            try:
                fn()
                passed += 1
            except Exception:
                failed += 1
                failures.append(f"{test_file.name}::{attr}\n{traceback.format_exc()}")
    return passed, failed, failures


def run_cli_smoke() -> tuple[bool, str]:
    """validate_design --tokens 로 frozen weg fixture 검증 — CLI 배선 스모크."""
    fixture = TESTS / "fixtures" / "weg.tokens.json"
    spec = importlib.util.spec_from_file_location(
        "_d_validate_design", DESIGN / "scripts" / "validate_design.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = mod.main(["--tokens", str(fixture)])
        # weg 토큰: BLOCK 0 기대(exit 0 or 1). version 부재 FIX 는 허용.
        return rc in (0, 1), f"validate_design --tokens exit={rc} (0/1 기대)"
    except Exception:
        return False, traceback.format_exc()


def run_catalog_sync() -> tuple[bool, str]:
    spec = importlib.util.spec_from_file_location(
        "_d_brc", DESIGN / "scripts" / "build_rule_catalog.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        out = META / "design_rules" / "RULES.md"
        if not out.exists():
            return False, "RULES.md 미생성"
        ok = out.read_text(encoding="utf-8") == mod.render()
        return ok, "RULES.md 최신" if ok else "RULES.md 가 catalog.py 와 불일치"
    except Exception:
        return False, traceback.format_exc()


def run_byte_identity_dod() -> tuple[bool, str]:
    """DoD: 엔진 생성기 출력이 sibling docs/DESIGN/tokens.css 와 바이트 동일.

    sibling 데이터 레포(weg-9000-docs)가 없으면 SKIP(엔진은 데이터를 보유하지 않음 —
    frozen fixture 바이트 동일은 test_token_gen 이 별도 보장).
    """
    from _meta.design_rules.profile import get_profile
    from _meta.design_rules.token_gen import render
    from _meta.design_rules.base import load_tokens
    prof = get_profile()
    src = (DESIGN / prof.data_tokens_relpath).resolve()
    out = (DESIGN / prof.data_css_relpath).resolve()
    if not (src.exists() and out.exists()):
        return True, f"SKIP (sibling docs 부재: {src.name})"
    got = render(load_tokens(src))
    ok = got == out.read_text(encoding="utf-8")
    return ok, ("docs/DESIGN/tokens.css 와 바이트 동일" if ok
                else "엔진 생성기 ↔ docs tokens.css 바이트 불일치")


def main() -> int:
    print("=" * 64)
    print("weg-9000-design verify — 룰/생성기 단위테스트 + CLI 스모크 (stdlib)")
    print("=" * 64)

    passed, failed, failures = run_unit_tests()
    print(f"\n[unit] {passed} passed, {failed} failed")
    for f in failures:
        print("\n--- FAIL " + "-" * 50 + f"\n{f}")

    smoke_ok, smoke_msg = run_cli_smoke()
    print(f"\n[smoke] {'OK' if smoke_ok else 'FAIL'} — {smoke_msg}")

    cat_ok, cat_msg = run_catalog_sync()
    print(f"[catalog] {'OK' if cat_ok else 'FAIL'} — {cat_msg}")

    dod_ok, dod_msg = run_byte_identity_dod()
    print(f"[dod/byte-identity] {'OK' if dod_ok else 'FAIL'} — {dod_msg}")

    ok = failed == 0 and smoke_ok and cat_ok and dod_ok
    print("\n" + ("✅ weg-9000-design verify PASS" if ok else "❌ weg-9000-design verify FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
