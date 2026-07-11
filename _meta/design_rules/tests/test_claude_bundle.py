# -*- coding: utf-8 -*-
"""Claude Design bundle builder tests — happy path, BLOCK gates, DESIGN.md
splitting/routing/truncation, stale-leftover cleanup, CLI exit codes."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules.emit_claude_bundle import (  # noqa: E402
    build_bundle, STYLES_CSS_CONTENT, BUNDLE_JS_CONTENT,
)
from _meta.design_rules.base import load_tokens, TokenContext, Severity  # noqa: E402
from _meta.design_rules.token_gen import render  # noqa: E402
from _meta.design_rules.scaffold import scaffold  # noqa: E402
from _meta.design_rules.profile import DEFAULT_PROFILE  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
BUILD_BUNDLE_CLI = _ENGINE / "scripts" / "build_claude_bundle.py"


def _weg_tokens() -> dict:
    return load_tokens(FIXTURES / "weg.tokens.json")


def _make_hub(tmp_root: Path, with_design_md: bool = True,
              design_md_text: str | None = None) -> Path:
    """Build a temp Design Hub: DESIGN/design-tokens.json + tokens.css (+ DESIGN.md)."""
    hub = tmp_root / "hub"
    design_dir = hub / "DESIGN"
    design_dir.mkdir(parents=True, exist_ok=True)
    tokens = _weg_tokens()
    (design_dir / "design-tokens.json").write_text(
        (FIXTURES / "weg.tokens.json").read_text(encoding="utf-8"), encoding="utf-8")
    css = render(tokens, profile=DEFAULT_PROFILE)
    (design_dir / "tokens.css").write_text(css, encoding="utf-8")
    if with_design_md:
        text = design_md_text
        if text is None:
            ctx = TokenContext.from_dict(tokens)
            text = scaffold(ctx, title="weg")
        (design_dir / "DESIGN.md").write_text(text, encoding="utf-8")
    return hub


def _findings_by_id(findings, fid: str):
    return [f for f in findings if f.id == fid]


# ── happy path ──────────────────────────────────────────────────────────

def test_happy_path_all_four_artifacts():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)

    assert not any(f.severity == Severity.BLOCK.value for f in findings), findings

    styles_css = out / "styles.css"
    tokens_css = out / "tokens" / "tokens.css"
    bundle_js = out / "_ds_bundle.js"
    tokens_md = out / "guidelines" / "tokens.md"
    principles_md = out / "guidelines" / "principles.md"
    for p in (styles_css, tokens_css, bundle_js, tokens_md, principles_md):
        assert p.exists(), f"missing: {p}"
        assert p in written

    assert styles_css.read_text(encoding="utf-8") == STYLES_CSS_CONTENT
    assert tokens_css.read_text(encoding="utf-8") == (hub / "DESIGN" / "tokens.css").read_text(encoding="utf-8")
    assert bundle_js.read_text(encoding="utf-8") == BUNDLE_JS_CONTENT


def test_styles_css_exact_content():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)
    out = tmp / "dist"
    build_bundle(hub, out)
    assert (out / "styles.css").read_bytes() == b'@import "./tokens/tokens.css";\n'


# ── BLOCK gates ─────────────────────────────────────────────────────────

def test_missing_tokens_css_blocks_and_writes_nothing():
    tmp = Path(tempfile.mkdtemp())
    hub = tmp / "hub"
    hub.mkdir()  # no DESIGN/ at all
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)
    assert written == []
    assert not out.exists()
    blocks = _findings_by_id(findings, "D-BUNDLE-T01")
    assert blocks and blocks[0].severity == Severity.BLOCK.value


def test_stale_tokens_css_blocks():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)
    tokens_css = hub / "DESIGN" / "tokens.css"
    tokens_json = hub / "DESIGN" / "design-tokens.json"
    now = time.time()
    os.utime(tokens_css, (now - 1000, now - 1000))
    os.utime(tokens_json, (now, now))
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)
    assert written == []
    assert not out.exists()
    blocks = _findings_by_id(findings, "D-BUNDLE-T02")
    assert blocks and blocks[0].severity == Severity.BLOCK.value


# ── DESIGN.md absent ────────────────────────────────────────────────────

def test_design_md_absent_gives_info_and_omits_guidelines():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp, with_design_md=False)
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)
    assert not any(f.severity == Severity.BLOCK.value for f in findings)
    assert not (out / "guidelines").exists()
    info = _findings_by_id(findings, "D-BUNDLE-D01")
    assert info and info[0].severity == Severity.INFO.value
    # only the three non-guideline artifacts were written
    rels = {p.relative_to(out).as_posix() for p in written}
    assert rels == {"styles.css", "tokens/tokens.css", "_ds_bundle.js"}


# ── section routing ─────────────────────────────────────────────────────

def test_section_routing_from_scaffolded_design_md():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)  # DESIGN.md generated via scaffold() -> 8 standard sections
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)

    tokens_md = (out / "guidelines" / "tokens.md").read_text(encoding="utf-8")
    principles_md = (out / "guidelines" / "principles.md").read_text(encoding="utf-8")

    assert "Tokens" in tokens_md
    assert "Accessibility" in tokens_md
    assert "Principles" in principles_md
    assert "Do / Don't" in principles_md
    assert "Voice & Tone" in principles_md

    unmatched = _findings_by_id(findings, "D-BUNDLE-D02")
    assert unmatched, "Components/Patterns/Governance should be reported as unmatched"
    assert "Components" in unmatched[0].found
    assert "Patterns" in unmatched[0].found
    assert "Governance" in unmatched[0].found


# ── 4000-char truncation ────────────────────────────────────────────────

def test_truncation_at_4000_chars_with_marker_and_fix_finding():
    tmp = Path(tempfile.mkdtemp())
    big_body = "x" * 3000
    design_md = (
        "# Big DS (DESIGN.md)\n\n"
        f"## 1. Tokens\n\n{big_body}\n\n"
        f"## 2. Accessibility\n\n{big_body}\n\n"
        f"## 3. Accessibility again\n\n{big_body}\n"
    )
    hub = _make_hub(tmp, design_md_text=design_md)
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)

    tokens_md = (out / "guidelines" / "tokens.md").read_text(encoding="utf-8")
    assert len(tokens_md) <= 4000
    assert tokens_md.rstrip("\n").splitlines()[-1].startswith("<!-- truncated:")
    assert tokens_md.rstrip("\n").splitlines()[-1].endswith("sections omitted -->")

    fixes = _findings_by_id(findings, "D-BUNDLE-D03")
    assert fixes and any(f.severity == Severity.FIX.value for f in fixes)
    assert any("tokens.md" in f.found for f in fixes)


def test_no_truncation_when_under_cap():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)  # scaffold()-generated DESIGN.md is small
    out = tmp / "dist"
    written, findings = build_bundle(hub, out)
    assert _findings_by_id(findings, "D-BUNDLE-D03") == []


# ── stale-guideline cleanup on rebuild ──────────────────────────────────

def test_stale_guideline_cleanup_on_rebuild_without_design_md():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)  # has DESIGN.md
    out = tmp / "dist"
    build_bundle(hub, out)
    assert (out / "guidelines" / "tokens.md").exists()

    # A file the user (or another tool) placed in out_dir must survive.
    sentinel = out / "USER_NOTES.txt"
    sentinel.write_text("do not touch\n", encoding="utf-8")

    # Now remove DESIGN.md and rebuild -> guidelines/* should be cleaned up.
    (hub / "DESIGN" / "DESIGN.md").unlink()
    build_bundle(hub, out)

    assert not (out / "guidelines").exists()
    assert (out / "styles.css").exists()
    assert (out / "tokens" / "tokens.css").exists()
    assert (out / "_ds_bundle.js").exists()
    assert sentinel.exists() and sentinel.read_text(encoding="utf-8") == "do not touch\n"


# ── CLI exit codes ───────────────────────────────────────────────────────

def _run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-X", "utf8", str(BUILD_BUNDLE_CLI), *args],
                           cwd=str(_ENGINE), capture_output=True, text=True)


def test_cli_happy_path_exit_0():
    tmp = Path(tempfile.mkdtemp())
    hub = _make_hub(tmp)
    out = tmp / "dist"
    r = _run_cli(["--hub", str(hub), "--out", str(out)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert (out / "styles.css").exists()


def test_cli_block_exit_2_and_prints_finding():
    tmp = Path(tempfile.mkdtemp())
    hub = tmp / "hub"
    hub.mkdir()
    out = tmp / "dist"
    r = _run_cli(["--hub", str(hub), "--out", str(out)])
    assert r.returncode == 2, r.stdout + r.stderr
    assert "D-BUNDLE-T01" in r.stdout
    assert not out.exists()


def test_cli_fix_exit_1_on_truncation():
    tmp = Path(tempfile.mkdtemp())
    big_body = "x" * 5000
    design_md = f"# Big DS\n\n## 1. Tokens\n\n{big_body}\n"
    hub = _make_hub(tmp, design_md_text=design_md)
    out = tmp / "dist"
    r = _run_cli(["--hub", str(hub), "--out", str(out)])
    assert r.returncode == 1, r.stdout + r.stderr
    assert "D-BUNDLE-D03" in r.stdout
