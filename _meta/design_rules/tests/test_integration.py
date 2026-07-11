# -*- coding: utf-8 -*-
"""Integration tests — CLI wiring smoke tests (gen_tokens · validate_design · scaffold)."""
from __future__ import annotations

import importlib.util
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

FIXTURES = Path(__file__).parent / "fixtures"


def _load(script: str):
    path = _ENGINE / "scripts" / script
    spec = importlib.util.spec_from_file_location(f"_it_{script[:-3]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_validate_design_tokens_valid_pass():
    mod = _load("validate_design.py")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = mod.main(["--tokens", str(FIXTURES / "min_valid.tokens.json")])
    # min_valid: BLOCK 0. version present -> expect FIX 0 -> exit 0
    assert rc == 0, f"min_valid should PASS, got {rc}\n{buf.getvalue()[:500]}"


def test_validate_design_tokens_fail_block():
    mod = _load("validate_design.py")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = mod.main(["--tokens", str(FIXTURES / "fail_dtcg_bad_ref.tokens.json")])
    assert rc == 2, f"bad_ref should BLOCK (exit 2), got {rc}"


def test_validate_design_doc_fail_block():
    mod = _load("validate_design.py")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = mod.main(["--doc", str(FIXTURES / "d_doc_fail.md")])
    assert rc == 2, f"d_doc_fail should BLOCK, got {rc}"


def test_validate_design_doc_pass():
    mod = _load("validate_design.py")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = mod.main(["--doc", str(FIXTURES / "d_doc_pass.md")])
    assert rc == 0, f"d_doc_pass should PASS, got {rc}\n{buf.getvalue()[:500]}"


def test_gen_tokens_check_byte_identity():
    """Engine gen_tokens --check is idempotent against the frozen weg fixture."""
    mod = _load("gen_tokens.py")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = mod.main(["--src", str(FIXTURES / "weg.tokens.json"),
                       "--out", str(FIXTURES / "weg.expected.css"), "--check"])
    assert rc == 0, f"--check idempotency failed, got {rc}\n{buf.getvalue()}"


def test_scaffold_cli_stdout():
    mod = _load("scaffold_design_md.py")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = mod.main(["--tokens", str(FIXTURES / "weg.tokens.json"), "--title", "X"])
    assert rc == 0
    assert "## 1. Principles" in buf.getvalue()
