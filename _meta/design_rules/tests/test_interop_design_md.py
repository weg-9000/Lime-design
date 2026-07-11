# -*- coding: utf-8 -*-
"""DESIGN.md <-> engine token JSON interop tests (ingest/render + CLI)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import interop_design_md as imd  # noqa: E402
from _meta.design_rules.base import Severity, load_tokens  # noqa: E402
from _meta.design_rules.profile import get_profile  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
CLI = _ENGINE / "scripts" / "design_md_convert.py"


def _ids(findings):
    return {f.id for f in findings}


def _severities(findings):
    return {f.severity for f in findings}


# ──────────────────────────────────────────────────────────────────────────
# ingest — colors / role mapping / dark theme
# ──────────────────────────────────────────────────────────────────────────

def test_ingest_colors_become_primitives_with_hex():
    text = (FIXTURES / "sample.design.md").read_text(encoding="utf-8")
    tokens, findings = imd.ingest(text)
    prim = tokens["primitive"]
    assert prim["primary"]["$value"] == "#BA3D04"
    assert prim["primary"]["$type"] == "color"
    assert prim["on_primary"]["$value"] == "#FBF9F5"
    assert prim["background"]["$value"] == "#FBF9F5"
    assert prim["foreground"]["$value"] == "#120F05"
    assert prim["muted_foreground"]["$value"] == "#706A56"
    assert prim["danger"]["$value"] == "#9E2524"


def test_ingest_meta_populated():
    text = (FIXTURES / "sample.design.md").read_text(encoding="utf-8")
    tokens, _ = imd.ingest(text)
    assert tokens["$meta"]["name"] == "Weg Sample"
    assert tokens["$meta"]["version"] == "0.1.0"
    assert tokens["$meta"]["source"] == "DESIGN.md import"


def test_ingest_proposes_semantic_light_role_mappings():
    text = (FIXTURES / "sample.design.md").read_text(encoding="utf-8")
    tokens, findings = imd.ingest(text)
    sem = tokens["semantic"]["light"]
    assert sem["primary"] == "{primary}"
    assert sem["primary-foreground"] == "{on_primary}"
    assert sem["background"] == "{background}"
    assert sem["foreground"] == "{foreground}"
    assert sem["muted-foreground"] == "{muted_foreground}"
    assert sem["danger"] == "{danger}"
    info = [f for f in findings if f.id == "IMD-I01"]
    assert len(info) == 1
    assert info[0].severity == Severity.INFO.value
    assert "primary-foreground" in info[0].found


def test_ingest_typography_rounded_spacing():
    text = (FIXTURES / "sample.design.md").read_text(encoding="utf-8")
    tokens, _ = imd.ingest(text)
    assert tokens["font"]["heading"] == "'Satoshi', system-ui, sans-serif"
    assert tokens["fs"]["base"] == "0.9375rem"
    assert tokens["lh"]["normal"] == "1.55"
    assert tokens["radius"]["DEFAULT"] == "0.75rem"
    assert tokens["space"]["4"] == "1rem"


def test_ingest_dark_theme_missing_emits_info():
    text = (FIXTURES / "sample.design.md").read_text(encoding="utf-8")
    tokens, findings = imd.ingest(text)
    assert tokens["semantic"]["dark"] == {}
    dark_info = [f for f in findings if f.id == "IMD-I02"]
    assert len(dark_info) == 1
    assert dark_info[0].severity == Severity.INFO.value
    assert "dark" in dark_info[0].found.lower()


# ──────────────────────────────────────────────────────────────────────────
# color format conversion
# ──────────────────────────────────────────────────────────────────────────

def test_normalize_hex_expands_shorthand_and_uppercases():
    assert imd.normalize_hex("#abc") == "#AABBCC"
    assert imd.normalize_hex("#BA3D04") == "#BA3D04"
    assert imd.normalize_hex("#ba3d04") == "#BA3D04"


def test_ingest_rgb_conversion():
    text = (FIXTURES / "design_md_rgb.design.md").read_text(encoding="utf-8")
    tokens, findings = imd.ingest(text)
    assert tokens["primitive"]["brand"]["$value"] == "#BA3D04"
    assert tokens["primitive"]["brand_alpha"]["$value"] == "#120F05"
    assert not any(f.severity == Severity.BLOCK.value for f in findings)


def test_ingest_unsupported_color_format_finding():
    text = (FIXTURES / "design_md_bad_color.design.md").read_text(encoding="utf-8")
    tokens, findings = imd.ingest(text)
    assert "primary" not in tokens["primitive"]
    assert tokens["primitive"]["danger"]["$value"] == "#9E2524"
    fix = [f for f in findings if f.id == "IMD-E03"]
    assert len(fix) == 1
    assert fix[0].severity == Severity.FIX.value
    assert "unsupported color format" in fix[0].found


# ──────────────────────────────────────────────────────────────────────────
# reference resolution
# ──────────────────────────────────────────────────────────────────────────

def test_ingest_reference_resolution():
    text = (FIXTURES / "design_md_refs.design.md").read_text(encoding="utf-8")
    tokens, findings = imd.ingest(text)
    assert tokens["primitive"]["brand"]["$value"] == "#BA3D04"
    assert tokens["primitive"]["primary"]["$value"] == "#BA3D04"
    assert "ghost" not in tokens["primitive"]
    unresolved = [f for f in findings if f.id == "IMD-E02"]
    assert len(unresolved) == 1
    assert unresolved[0].severity == Severity.FIX.value
    assert "ghost" in unresolved[0].found


# ──────────────────────────────────────────────────────────────────────────
# fallback parser (PyYAML forced unavailable)
# ──────────────────────────────────────────────────────────────────────────

class _ForceNoYaml:
    """Context manager that makes `import yaml` raise ImportError inside the block."""

    def __enter__(self):
        self._had = "yaml" in sys.modules
        self._prev = sys.modules.get("yaml")
        sys.modules["yaml"] = None  # type: ignore[assignment]
        return self

    def __exit__(self, *exc):
        if self._had:
            sys.modules["yaml"] = self._prev
        else:
            sys.modules.pop("yaml", None)
        return False


def test_fallback_parser_handles_flat_and_one_level_nesting():
    text = (FIXTURES / "design_md_fallback_flat.design.md").read_text(encoding="utf-8")
    with _ForceNoYaml():
        tokens, findings = imd.ingest(text)
    assert tokens["primitive"]["primary"]["$value"] == "#BA3D04"
    assert tokens["primitive"]["background"]["$value"] == "#FBF9F5"
    assert tokens["radius"]["DEFAULT"] == "0.75rem"
    assert not any(f.severity == Severity.BLOCK.value for f in findings)


def test_fallback_parser_blocks_on_excess_nesting_depth():
    text = (FIXTURES / "design_md_too_deep.design.md").read_text(encoding="utf-8")
    with _ForceNoYaml():
        tokens, findings = imd.ingest(text)
    # colors (one level) still parses fine
    assert tokens["primitive"]["primary"]["$value"] == "#BA3D04"
    # typography (two levels below top) is abandoned, not guessed
    assert "font" not in tokens
    blocks = [f for f in findings if f.severity == Severity.BLOCK.value]
    assert len(blocks) == 1
    assert blocks[0].id == "IMD-E01"
    assert "fontFamily" in blocks[0].found


# ──────────────────────────────────────────────────────────────────────────
# render — determinism + section order + round trip
# ──────────────────────────────────────────────────────────────────────────

def test_render_is_deterministic():
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    a = imd.render(tokens, get_profile())
    b = imd.render(tokens, get_profile())
    assert a == b


def test_render_has_canonical_section_order():
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    text = imd.render(tokens, get_profile())
    positions = [text.index(f"## {name}") for name in imd.BODY_SECTIONS]
    assert positions == sorted(positions), "sections must appear in canonical order"


def test_render_produces_valid_frontmatter_and_tables():
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    text = imd.render(tokens, get_profile())
    assert text.startswith("---\n")
    assert "colors:" in text
    assert "`--primary`" not in text  # engine CSS var naming should not leak into DESIGN.md
    assert "| `pure_orange` |" in text
    assert "## Colors" in text
    assert "## Do's and Don'ts" in text


def test_round_trip_primitives_preserved_by_name_and_hex():
    tokens = load_tokens(FIXTURES / "weg.tokens.json")
    rendered = imd.render(tokens, get_profile())
    reingested, findings = imd.ingest(rendered)
    assert not any(f.severity == Severity.BLOCK.value for f in findings)
    for name, node in tokens["primitive"].items():
        assert name in reingested["primitive"], f"primitive '{name}' lost in round trip"
        assert reingested["primitive"][name]["$value"] == node["$value"], (
            f"primitive '{name}' hex changed in round trip")


# ──────────────────────────────────────────────────────────────────────────
# CLI (subprocess) — exit codes
# ──────────────────────────────────────────────────────────────────────────

def _run(args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(CLI)] + args,
        capture_output=True, text=True, encoding="utf-8")


def test_cli_tokens_to_designmd_exit_0():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "out.design.md"
        r = _run(["--in", str(FIXTURES / "weg.tokens.json"), "--out", str(out), "--to", "designmd"])
        assert r.returncode == 0, r.stdout + r.stderr
        assert out.exists()
        assert "## Colors" in out.read_text(encoding="utf-8")


def test_cli_designmd_to_tokens_exit_1_on_fix_finding():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "out.tokens.json"
        r = _run(["--in", str(FIXTURES / "design_md_bad_color.design.md"),
                   "--out", str(out), "--to", "tokens"])
        assert r.returncode == 1, r.stdout + r.stderr
        assert out.exists()


def test_cli_missing_input_exit_3():
    with tempfile.TemporaryDirectory() as td:
        r = _run(["--in", str(Path(td) / "does-not-exist.design.md"),
                   "--out", str(Path(td) / "out.json"), "--to", "tokens"])
        assert r.returncode == 3, r.stdout + r.stderr


def test_cli_exit_2_on_block_via_forced_fallback():
    """Force the fallback parser (no PyYAML) inside the CLI subprocess to reliably
    trigger a BLOCK finding (excess nesting depth) regardless of whether PyYAML
    happens to be installed in the current environment."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "out.tokens.json"
        src = FIXTURES / "design_md_too_deep.design.md"
        code = (
            "import sys, runpy\n"
            "sys.modules['yaml'] = None\n"
            "sys.argv = ['design_md_convert.py', '--in', r'%s', '--out', r'%s', '--to', 'tokens']\n"
            "runpy.run_path(r'%s', run_name='__main__')\n"
        ) % (src, out, CLI)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code],
                            capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 2, r.stdout + r.stderr
