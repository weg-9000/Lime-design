# -*- coding: utf-8 -*-
"""llms.txt emitter tests — resolved hex, determinism, --check, CLI exit codes."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules.emit_llms_txt import render_llms_txt  # noqa: E402
from _meta.design_rules.base import load_tokens  # noqa: E402
from _meta.design_rules.profile import DEFAULT_PROFILE  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
GEN_LLMS = _ENGINE / "scripts" / "gen_llms_txt.py"


def _weg_tokens() -> dict:
    return load_tokens(FIXTURES / "weg.tokens.json")


def test_render_has_name_and_sections():
    md = render_llms_txt(_weg_tokens(), profile=DEFAULT_PROFILE)
    assert md.startswith("# weg-9000")
    assert "## Design tokens" in md
    assert "## Usage rules" in md
    assert "## Docs" in md


def test_render_resolves_hex_values():
    md = render_llms_txt(_weg_tokens(), profile=DEFAULT_PROFILE)
    # primary -> {pure_orange} -> #BA3D04 ; background -> {off_white} -> #FBF9F5
    assert "`--primary` → #BA3D04" in md
    assert "`--background` → #FBF9F5" in md


def test_render_reports_group_counts():
    tokens = _weg_tokens()
    md = render_llms_txt(tokens, profile=DEFAULT_PROFILE)
    n_prim = len(tokens["primitive"])
    n_space = len(tokens["space"])
    n_typo = len(tokens["fs"]) + len(tokens["lh"])
    assert f"{n_prim} primitive colors" in md
    assert f"{n_space} spacing steps" in md
    assert f"{n_typo} typography scales" in md


def test_render_is_deterministic_and_byte_stable():
    tokens = _weg_tokens()
    a = render_llms_txt(tokens, profile=DEFAULT_PROFILE)
    b = render_llms_txt(tokens, profile=DEFAULT_PROFILE)
    assert a == b
    assert a.endswith("\n") and not a.endswith("\n\n")


def test_render_default_name_and_summary_without_note():
    tokens = load_tokens(FIXTURES / "min_valid.tokens.json")
    md = render_llms_txt(tokens, profile=DEFAULT_PROFILE)
    assert md.startswith("# min")
    assert "Design tokens and usage rules exposed for AI coding agents." in md


def test_docs_section_lists_design_md_headings():
    design_md = ("# weg (DESIGN.md)\n\nIntro.\n\n"
                 "## 1. Principles\n\nbody\n\n## 2. Tokens\n\nbody\n")
    md = render_llms_txt(_weg_tokens(), design_md_text=design_md, profile=DEFAULT_PROFILE)
    assert "[1. Principles](DESIGN.md#1-principles)" in md
    assert "[2. Tokens](DESIGN.md#2-tokens)" in md


def test_docs_section_without_design_md():
    md = render_llms_txt(_weg_tokens(), design_md_text=None, profile=DEFAULT_PROFILE)
    assert "not provided" in md


def test_usage_rules_mentions_css_vars_and_dark_theme():
    md = render_llms_txt(_weg_tokens(), profile=DEFAULT_PROFILE)
    assert "var(--" in md
    assert '[data-theme="dark"]' in md


def _run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-X", "utf8", str(GEN_LLMS), *args],
                           cwd=str(_ENGINE), capture_output=True, text=True)


def test_cli_generates_llms_txt():
    d = Path(tempfile.mkdtemp())
    out = d / "llms.txt"
    r = _run_cli(["--tokens", str(FIXTURES / "weg.tokens.json"), "--out", str(out)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.exists()
    assert out.read_text(encoding="utf-8").startswith("# weg-9000")


def test_cli_check_mode_matches_after_generation():
    d = Path(tempfile.mkdtemp())
    out = d / "llms.txt"
    r1 = _run_cli(["--tokens", str(FIXTURES / "weg.tokens.json"), "--out", str(out)])
    assert r1.returncode == 0, r1.stdout + r1.stderr
    r2 = _run_cli(["--tokens", str(FIXTURES / "weg.tokens.json"), "--out", str(out), "--check"])
    assert r2.returncode == 0, r2.stdout + r2.stderr


def test_cli_check_mode_mismatch_exits_1():
    d = Path(tempfile.mkdtemp())
    out = d / "llms.txt"
    out.write_text("stale content\n", encoding="utf-8")
    r = _run_cli(["--tokens", str(FIXTURES / "weg.tokens.json"), "--out", str(out), "--check"])
    assert r.returncode == 1, r.stdout + r.stderr


def test_cli_missing_tokens_file_exits_2():
    r = _run_cli(["--tokens", str(FIXTURES / "does_not_exist.tokens.json")])
    assert r.returncode == 2, r.stdout + r.stderr


def test_cli_no_tokens_arg_falls_back_to_profile_default_and_exits_2():
    # This engine repo has no sibling DESIGN/ folder, so the profile default
    # token path doesn't exist -> missing-required-input.
    r = _run_cli([])
    assert r.returncode == 2, r.stdout + r.stderr
