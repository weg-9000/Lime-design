# -*- coding: utf-8 -*-
"""Token generator tests — byte-identity (idempotency) · HSL formula · multi-output."""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules.token_gen import render, render_css  # noqa: E402
from _meta.design_rules.base import load_tokens, hex_to_hsl  # noqa: E402
from _meta.design_rules.profile import DEFAULT_PROFILE  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def test_byte_identical_to_docs_tokens_css():
    """DoD: the engine generator reproduces docs/DESIGN/tokens.css byte-for-byte."""
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    expected = (FIXTURES / "weg.expected.css").read_text(encoding="utf-8")
    got = render(tokens, fmt="css", profile=DEFAULT_PROFILE)
    assert got == expected, "generated CSS is byte-different from the frozen tokens.css"


def test_hex_to_hsl_known_values():
    assert hex_to_hsl("#FFFFFF") == "0 0% 100%"
    assert hex_to_hsl("#000000") == "0 0% 0%"
    # off_white #FBF9F5 -> 40 43% 97% (matches docs tokens.css)
    assert hex_to_hsl("#FBF9F5") == "40 43% 97%"
    # 3-digit shorthand should also be handled
    assert hex_to_hsl("#fff") == "0 0% 100%"


def test_render_idempotent():
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    a = render(tokens, profile=DEFAULT_PROFILE)
    b = render(tokens, profile=DEFAULT_PROFILE)
    assert a == b


def test_min_render_has_light_and_dark():
    tokens = load_tokens(FIXTURES / "min_valid.tokens.json")
    css = render_css(tokens, DEFAULT_PROFILE)
    assert ":root {" in css
    assert '[data-theme="dark"]' in css
    assert "--primary:" in css


def test_unknown_format_raises():
    tokens = load_tokens(FIXTURES / "min_valid.tokens.json")
    try:
        render(tokens, fmt="swift")
    except ValueError:
        return
    assert False, "an unsupported format should raise ValueError"
