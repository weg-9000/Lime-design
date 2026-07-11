# -*- coding: utf-8 -*-
"""Tokens Studio legacy import tests — interop_tokens_studio.py (detect/convert)
and scripts/import_tokens.py (CLI wiring)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[3]
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from _meta.design_rules import interop_tokens_studio as ts  # noqa: E402
from _meta.design_rules.base import Severity, load_tokens  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
CLI = _ENGINE / "scripts" / "import_tokens.py"


def _load_json(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _ids(findings):
    return {f.id for f in findings}


# ── detect ──────────────────────────────────────────────────────────────

def test_detect_true_for_tokens_studio_export():
    assert ts.detect(_load_json("tokens_studio_sample.json")) is True


def test_detect_false_for_engine_shape():
    assert ts.detect(load_tokens(FIXTURES / "weg.tokens.json")) is False


def test_detect_false_for_dtcg2025_shape():
    assert ts.detect(_load_json("dtcg2025_color_hex.tokens.json")) is False


def test_detect_false_for_non_dict_input():
    assert ts.detect([1, 2, 3]) is False  # type: ignore[arg-type]


# ── convert: primitive flattening / type routing ────────────────────────

def test_convert_primitive_flattening_and_types():
    out, _ = ts.convert(_load_json("tokens_studio_sample.json"))
    assert out["primitive"]["color_ink"]["$value"] == "#120F05"
    assert out["primitive"]["color_ink"]["$type"] == "color"
    assert out["primitive"]["color_ink"]["$description"] == "text"
    assert out["primitive"]["color_paper"]["$value"] == "#FBF9F5"


def test_convert_routes_borderradius_into_radius_group():
    out, _ = ts.convert(_load_json("tokens_studio_sample.json"))
    assert out["radius"]["radius_sm"] == "8px"
    assert "radius_sm" not in out["primitive"]


# ── convert: semantic sets / references ──────────────────────────────────

def test_convert_semantic_reference_prefix_stripped():
    out, _ = ts.convert(_load_json("tokens_studio_sample.json"))
    assert out["semantic"]["light"]["background"] == "{color_paper}"
    assert out["semantic"]["light"]["foreground"] == "{color_ink}"
    assert out["semantic"]["light"]["primary"] == "{color_action}"
    assert out["semantic"]["dark"]["background"] == "{color_ink}"
    assert out["semantic"]["dark"]["foreground"] == "{color_paper}"


def test_convert_themes_and_metadata_ignored_with_info():
    out, findings = ts.convert(_load_json("tokens_studio_sample.json"))
    info = [f for f in findings if f.severity == Severity.INFO.value]
    assert "TS02" in _ids(info)
    hit = [f for f in info if f.id == "TS02"][0]
    assert "$themes" in hit.found and "$metadata" in hit.found


# ── convert: honest partials (never silently dropped) ────────────────────

def test_convert_non_reference_semantic_leaf_reports_fix():
    out, findings = ts.convert(_load_json("tokens_studio_sample.json"))
    fix = [f for f in findings if f.severity == Severity.FIX.value]
    assert any(f.id == "TS04" and "accent" in f.found for f in fix), [f.found for f in fix]
    # the un-referenceable leaf is not present in semantic.dark (nothing to
    # guess at) but nothing else about the conversion is skipped because of it
    assert "background" in out["semantic"]["dark"]


def test_convert_unmapped_type_reports_fix_but_keeps_token():
    out, findings = ts.convert(_load_json("tokens_studio_sample.json"))
    assert "mystery" in out["primitive"]
    assert out["primitive"]["mystery"]["$value"] == "abc"
    assert out["primitive"]["mystery"]["$type"] == "custom-widget"
    fix = [f for f in findings if f.severity == Severity.FIX.value]
    assert any(f.id == "TS03" and "mystery" in f.found for f in fix)


def test_convert_non_ts_object_reports_fix():
    out, findings = ts.convert("not-a-dict")  # type: ignore[arg-type]
    assert out == {}
    assert any(f.id == "TS01" for f in findings)


# ── CLI wiring ────────────────────────────────────────────────────────────

def test_cli_tokens_studio_auto_detects_and_converts():
    with tempfile.TemporaryDirectory() as td:
        outp = Path(td) / "out.json"
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(CLI),
             "--in", str(FIXTURES / "tokens_studio_sample.json"), "--out", str(outp)],
            capture_output=True, text=True,
        )
        assert proc.returncode in (0, 1), proc.stderr
        payload = json.loads(outp.read_text(encoding="utf-8"))
        assert payload["primitive"]["color_ink"]["$value"] == "#120F05"
        assert "TS02" in proc.stdout  # $themes/$metadata INFO printed


def test_cli_dtcg2025_format_reemits_engine_shape():
    with tempfile.TemporaryDirectory() as td:
        outp = Path(td) / "out.json"
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(CLI),
             "--in", str(FIXTURES / "dtcg2025_color_srgb.tokens.json"), "--out", str(outp),
             "--format", "dtcg-2025"],
            capture_output=True, text=True,
        )
        assert proc.returncode in (0, 1), proc.stderr
        payload = json.loads(outp.read_text(encoding="utf-8"))
        assert payload["primitive"]["action"]["$value"] == "#BA3D04"


def test_cli_missing_input_exits_3():
    with tempfile.TemporaryDirectory() as td:
        outp = Path(td) / "out.json"
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(CLI),
             "--in", str(FIXTURES / "does-not-exist.json"), "--out", str(outp)],
            capture_output=True, text=True,
        )
        assert proc.returncode == 3


def test_cli_explicit_tokens_studio_format():
    with tempfile.TemporaryDirectory() as td:
        outp = Path(td) / "out.json"
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(CLI),
             "--in", str(FIXTURES / "tokens_studio_sample.json"), "--out", str(outp),
             "--format", "tokens-studio"],
            capture_output=True, text=True,
        )
        assert proc.returncode in (0, 1), proc.stderr
