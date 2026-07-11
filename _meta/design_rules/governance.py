# -*- coding: utf-8 -*-
"""Governance rules + helpers (D-G01) — target: token JSON $meta / adoption metrics.

Methodology P5 (governance/operations) §6: semver, changelog, adoption
measurement. Lightly enforces semver discipline on the token SSoT (D-G01),
and provides helpers to compute surface (CONSUMER: web_app · viz) adoption
metrics (hardcoded vs. token usage rate).

D-G01 (FIX): $meta.version is in semver (X.Y.Z) notation

References: METHODOLOGY §6 governance / DESIGN §8 (lightweight governance · adoption metrics)
"""
from __future__ import annotations

import re
from pathlib import Path

from .base import Finding, Severity, TokenContext, excerpt
from .profile import get_profile

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def is_semver(s: str) -> bool:
    return bool(SEMVER_RE.match(s.strip())) if isinstance(s, str) else False


def bump_semver(version: str, level: str = "patch") -> str:
    """Bump a semver string. level in {major, minor, patch}."""
    core = version.split("-")[0].split("+")[0]
    try:
        major, minor, patch = (int(x) for x in core.split("."))
    except ValueError:
        raise ValueError(f"not semver: {version!r}")
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    if level == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"invalid level: {level!r} (major|minor|patch)")


def run(ctx: TokenContext) -> list[Finding]:
    p = get_profile()
    meta = ctx.tokens.get("$meta", {})
    ver = meta.get(p.semver_meta_key)
    if ver is None:
        return [Finding(
            id="D-G01", severity=Severity.FIX.value, line=None,
            found=f"$meta.{p.semver_meta_key} missing",
            rule_ref="METHODOLOGY §6 / DESIGN §8",
            fix_hint=f'Add "{p.semver_meta_key}": "0.1.0" to design-tokens.json $meta')]
    if not is_semver(str(ver)):
        return [Finding(
            id="D-G01", severity=Severity.FIX.value, line=None,
            found=f"$meta.{p.semver_meta_key} is not semver: {ver!r}",
            rule_ref="METHODOLOGY §6 / DESIGN §8",
            fix_hint="Use semver (X.Y.Z) notation")]
    return []


# ──────────────────────────────────────────────────────────────────────────
# Adoption metrics (helper — used by the CLI governance subcommand)
# ──────────────────────────────────────────────────────────────────────────

def surface_findings(surface_dir: str | Path,
                     exts: tuple[str, ...] = (".tsx", ".ts", ".jsx", ".js", ".css", ".scss")) -> list[Finding]:
    """Surface (CONSUMER) code adoption gate (D-S01) — detects hardcoded (hex) colors.

    A **consumer-side complement** to ref_gate (D-layer .md screen design docs) and
    a11y_audit (token JSON). Checks whether surface code (web_app etc.) hardcodes
    colors (`#RRGGBB`) instead of using tokens. Size literals like a `1px` border are
    legitimate in CSS, so this rule only gates colors (avoiding ref_gate's CSS false
    positives). Vendored `tokens.css` and node_modules are excluded.
    """
    p = get_profile()
    root = Path(surface_dir)
    hex_re = re.compile(p.refgate_hex_pattern)
    out: list[Finding] = []
    if not root.exists():
        return out
    for fp in sorted(root.rglob("*")):
        if not fp.is_file() or fp.suffix not in exts:
            continue
        if "node_modules" in fp.parts or fp.name == "tokens.css":
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        in_block = False
        for i, line in enumerate(text.splitlines()):
            s = line.strip()
            if s.startswith("/*") or s.startswith("//"):  # skip comment lines
                continue
            m = hex_re.search(line)
            if m:
                out.append(Finding(
                    id="D-S01", severity=Severity.FIX.value, line=i,
                    found=f"{fp.name}: {excerpt(line)}",
                    rule_ref="DESIGN §6 Do/Don't / §8 adoption metrics",
                    fix_hint=f"Use a token instead of the hardcoded color ({m.group(0)}) — e.g. hsl(var(--primary))"))
    return out


def adoption_metrics(surface_dir: str | Path,
                     exts: tuple[str, ...] = (".tsx", ".ts", ".jsx", ".js", ".css", ".scss")) -> dict:
    """Scan a surface directory and compute the token-usage vs. hardcoded-value ratio.

    - token_uses: occurrences of `var(--x)` / `hsl(var(--x)`
    - hardcoded: hex colors · px/rem literals (an approximation outside real code context)
    Returns: {files, token_uses, hardcoded_color, hardcoded_size, adoption_ratio}
    """
    p = get_profile()
    root = Path(surface_dir)
    token_re = re.compile(r"var\(--[a-z][a-z0-9-]*\)")
    hex_re = re.compile(p.refgate_hex_pattern)
    size_re = re.compile(p.refgate_size_pattern)
    files = token_uses = hardcoded_color = hardcoded_size = 0
    for fp in root.rglob("*"):
        if not fp.is_file() or fp.suffix not in exts:
            continue
        if "node_modules" in fp.parts or "tokens.css" in fp.name:
            continue
        files += 1
        text = fp.read_text(encoding="utf-8", errors="ignore")
        token_uses += len(token_re.findall(text))
        hardcoded_color += len(hex_re.findall(text))
        hardcoded_size += len(size_re.findall(text))
    total_color_decisions = token_uses + hardcoded_color
    ratio = round(token_uses / total_color_decisions, 3) if total_color_decisions else None
    return {
        "surface": str(root),
        "files": files,
        "token_uses": token_uses,
        "hardcoded_color": hardcoded_color,
        "hardcoded_size": hardcoded_size,
        "adoption_ratio": ratio,
    }
