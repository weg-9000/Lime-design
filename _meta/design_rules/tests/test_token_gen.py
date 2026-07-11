# -*- coding: utf-8 -*-
"""토큰 생성기 테스트 — 바이트 동일(멱등)·HSL 산식·멀티출력."""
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
    """DoD: 엔진 생성기가 docs/DESIGN/tokens.css 와 바이트 동일을 재현한다."""
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    expected = (FIXTURES / "weg.expected.css").read_text(encoding="utf-8")
    got = render(tokens, fmt="css", profile=DEFAULT_PROFILE)
    assert got == expected, "생성 CSS 가 frozen tokens.css 와 바이트 불일치"


def test_hex_to_hsl_known_values():
    assert hex_to_hsl("#FFFFFF") == "0 0% 100%"
    assert hex_to_hsl("#000000") == "0 0% 0%"
    # off_white #FBF9F5 → 40 43% 97% (docs tokens.css 와 일치)
    assert hex_to_hsl("#FBF9F5") == "40 43% 97%"
    # 3자리 단축형도 처리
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
    assert False, "미지원 형식은 ValueError 여야"
