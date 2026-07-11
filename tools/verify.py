#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lime-design dogfooding gate — stdlib-only verification runner.

Mirrors the sibling revamp engine's verify.py. Under this environment's
network policy (PyPI blocked), installing pytest may not be possible, so the
standard library alone is used to enforce:

  1) all rule/generator unit tests (_meta/design_rules/tests/test_*.py)
  2) CLI smoke tests (validate_design --tokens / --doc, gen_tokens --check)
  3) rule catalog <-> code sync + RULES.md is current
  4) (if the sibling exists) the engine generator is byte-identical to
     docs/DESIGN/tokens.css — DoD

`python verify.py` must return 0 before CI/work can proceed.
(If pytest is available, `pytest _meta/design_rules/tests/ -q` behaves the same.)
"""
from __future__ import annotations

import importlib.util
import io
import sys
import traceback
from contextlib import redirect_stdout
from pathlib import Path

# Windows consoles using the cp949 codepage crash on the em-dashes and
# checkmarks this script prints. Reconfigure stdout/stderr to UTF-8 with a
# lossy fallback so the gate never dies on encoding rather than on a real
# failure (same pattern as the other engine CLIs; invoke as `python -X utf8
# verify.py` for the same effect without this guard).
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

DESIGN = Path(__file__).resolve().parents[1]  # tools/verify.py -> repo root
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
    """Validate the frozen weg fixture via validate_design --tokens — CLI wiring smoke test."""
    fixture = TESTS / "fixtures" / "weg.tokens.json"
    spec = importlib.util.spec_from_file_location(
        "_d_validate_design", DESIGN / "scripts" / "validate_design.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = mod.main(["--tokens", str(fixture)])
        # weg tokens: expect BLOCK 0 (exit 0 or 1). A FIX for missing version is allowed.
        return rc in (0, 1), f"validate_design --tokens exit={rc} (expected 0/1)"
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
            return False, "RULES.md not generated"
        ok = out.read_text(encoding="utf-8") == mod.render()
        return ok, "RULES.md is up to date" if ok else "RULES.md does not match catalog.py"
    except Exception:
        return False, traceback.format_exc()


def run_byte_identity_dod() -> tuple[bool, str]:
    """DoD: the engine generator's output is byte-identical to the sibling
    docs/DESIGN/tokens.css.

    SKIP if the sibling data repo doesn't exist (the engine holds no data of
    its own — byte identity against the frozen fixture is separately
    guaranteed by test_token_gen).
    """
    from _meta.design_rules.profile import get_profile
    from _meta.design_rules.token_gen import render
    from _meta.design_rules.base import load_tokens
    prof = get_profile()
    src = (DESIGN / prof.data_tokens_relpath).resolve()
    out = (DESIGN / prof.data_css_relpath).resolve()
    if not (src.exists() and out.exists()):
        return True, f"SKIP (sibling docs absent: {src.name})"
    got = render(load_tokens(src))
    ok = got == out.read_text(encoding="utf-8")
    return ok, ("byte-identical to docs/DESIGN/tokens.css" if ok
                else "engine generator <-> docs tokens.css byte mismatch")


def main() -> int:
    print("=" * 64)
    print("lime-design verify — rule/generator unit tests + CLI smoke (stdlib)")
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
    print("\n" + ("✅ lime-design verify PASS" if ok else "❌ lime-design verify FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
