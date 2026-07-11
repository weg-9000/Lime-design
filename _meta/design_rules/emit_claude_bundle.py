# -*- coding: utf-8 -*-
"""Claude Design bundle builder — tokens-only upload bundle for claude.ai/design.

Deterministically builds the `dist/claude-design/` bundle consumed by the
`/ds-push` skill (see `skills/ds-push/SKILL.md` §Step 2 for the target tree —
keep this module's output consistent with that tree). The engine holds no
data of its own: inputs are read from the Hub's `DESIGN/` folder (tokens.css
+ optional DESIGN.md) and copied/derived byte-for-byte into the bundle, so
re-running the builder on unchanged inputs reproduces an identical bundle.
Clean rebuild removes only files this builder itself produces — never
anything else a user (or another tool) may have placed in out_dir.

References: skills/ds-push/SKILL.md §Step 1-2 · METHODOLOGY §4 (P3 pipeline)
"""
from __future__ import annotations

import re
from pathlib import Path

from .base import Finding, Severity
from .profile import DesignProfile, get_profile

# styles.css matters: Claude Design only sees its transitive @import closure.
STYLES_CSS_CONTENT = '@import "./tokens/tokens.css";\n'

# Empty-bodied bundle — tokens-only shape (no React components).
BUNDLE_JS_CONTENT = (
    "// lime-design tokens-only bundle — no components; tokens are supplied "
    "via styles.css's @import closure.\n"
    "(function () {})();\n"
)

_SECTION_CAP = 4000

# Case-insensitive heading routing (methodology §5 standard section names).
_TOKENS_HEADING_RE = re.compile(r"token|accessibilit", re.I)
_PRINCIPLES_HEADING_RE = re.compile(r"principle|\bdo\b|don'?t|voice|tone", re.I)

# Paths (relative to out_dir) this builder may produce. Used both to know
# what to write this run and — on rebuild — which stale leftovers to remove.
_GENERATED_RELPATHS = (
    "styles.css",
    "tokens/tokens.css",
    "_ds_bundle.js",
    "guidelines/tokens.md",
    "guidelines/principles.md",
)


def _split_sections(design_md_text: str) -> list[tuple[str, str]]:
    """Split DESIGN.md on '## ' headings -> [(heading_text, section_text), ...].

    `section_text` includes the heading line itself and everything up to (but
    not including) the next '## ' heading. Content before the first '## '
    heading (H1 title, intro blurb) is dropped — it isn't a section.
    """
    lines = design_md_text.splitlines(keepends=True)
    sections: list[tuple[str, str]] = []
    heading: str | None = None
    buf: list[str] = []
    for line in lines:
        if line.startswith("## "):
            if heading is not None:
                sections.append((heading, "".join(buf)))
            heading = line[3:].rstrip("\n").strip()
            buf = [line]
        elif heading is not None:
            buf.append(line)
    if heading is not None:
        sections.append((heading, "".join(buf)))
    return sections


def _cap(header: str, sections: list[str], limit: int = _SECTION_CAP) -> tuple[str, int]:
    """Concatenate header + sections, capped at `limit` chars.

    Truncates at a section boundary (never mid-section); appends
    `<!-- truncated: N sections omitted -->` when sections had to be dropped.
    Returns (content, omitted_count).
    """
    full = header + "".join(sections)
    if len(full) <= limit:
        return full, 0
    included: list[str] = []
    total = len(header)
    n = len(sections)
    for i, sec in enumerate(sections):
        marker = f"<!-- truncated: {n - i} sections omitted -->\n"
        if total + len(sec) + len(marker) <= limit:
            included.append(sec)
            total += len(sec)
        else:
            break
    omitted = n - len(included)
    marker = f"<!-- truncated: {omitted} sections omitted -->\n"
    return header + "".join(included) + marker, omitted


def _route_sections(design_md_text: str) -> tuple[list[str], list[str], list[str]]:
    """Route DESIGN.md '## ' sections -> (tokens_sections, principles_sections, unmatched_headings)."""
    tokens_sections: list[str] = []
    principles_sections: list[str] = []
    unmatched: list[str] = []
    for heading, text in _split_sections(design_md_text):
        if _TOKENS_HEADING_RE.search(heading):
            tokens_sections.append(text)
        elif _PRINCIPLES_HEADING_RE.search(heading):
            principles_sections.append(text)
        else:
            unmatched.append(heading)
    return tokens_sections, principles_sections, unmatched


def _clean_stale(out_dir: Path, keep: set[str]) -> None:
    """Remove previously generated files this builder produced but won't write this run.

    Only touches paths in `_GENERATED_RELPATHS` — never anything else in out_dir.
    """
    if not out_dir.exists():
        return
    for rel in _GENERATED_RELPATHS:
        if rel in keep:
            continue
        fp = out_dir / rel
        if fp.exists():
            fp.unlink()
    guidelines = out_dir / "guidelines"
    if guidelines.exists() and guidelines.is_dir() and not any(guidelines.iterdir()):
        guidelines.rmdir()


def build_bundle(hub_root: Path, out_dir: Path,
                  profile: DesignProfile | None = None) -> tuple[list[Path], list[Finding]]:
    """Build the tokens-only Claude Design bundle at `out_dir`.

    Returns (written_paths, findings). On a BLOCK finding, written_paths is
    empty and nothing is written to out_dir (fail-closed — mirrors
    /ds-push's Step 1 gate).
    """
    _ = profile or get_profile()  # accepted for interface symmetry; reserved for future use
    hub_root = Path(hub_root)
    out_dir = Path(out_dir)
    design_dir = hub_root / "DESIGN"
    tokens_css_path = design_dir / "tokens.css"
    tokens_json_path = design_dir / "design-tokens.json"
    design_md_path = design_dir / "DESIGN.md"

    if not tokens_css_path.exists():
        return [], [Finding(
            id="D-BUNDLE-T01", severity=Severity.BLOCK.value, line=None,
            found=f"{tokens_css_path} not found",
            rule_ref="skills/ds-push/SKILL.md §Step 1-2",
            fix_hint="Run gen_tokens.py to generate DESIGN/tokens.css before building the bundle")]

    if tokens_json_path.exists() and tokens_css_path.stat().st_mtime < tokens_json_path.stat().st_mtime:
        return [], [Finding(
            id="D-BUNDLE-T02", severity=Severity.BLOCK.value, line=None,
            found=f"{tokens_css_path} is older than {tokens_json_path.name} — stale, run gen_tokens",
            rule_ref="skills/ds-push/SKILL.md §Step 1",
            fix_hint="stale, run gen_tokens")]

    findings: list[Finding] = []
    has_design_md = design_md_path.exists()
    keep = {"styles.css", "tokens/tokens.css", "_ds_bundle.js"}
    if has_design_md:
        keep.add("guidelines/tokens.md")
        keep.add("guidelines/principles.md")
    else:
        findings.append(Finding(
            id="D-BUNDLE-D01", severity=Severity.INFO.value, line=None,
            found=f"{design_md_path} not found — guidelines/ omitted",
            rule_ref="skills/ds-push/SKILL.md §Step 2",
            fix_hint="Add DESIGN/DESIGN.md to include guidelines/tokens.md and guidelines/principles.md"))

    _clean_stale(out_dir, keep)

    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    # newline="\n" pins LF-only output regardless of platform — the bundle's
    # exact-byte contract (styles.css, _ds_bundle.js) must not depend on the
    # OS running the builder.
    styles_css = out_dir / "styles.css"
    styles_css.write_text(STYLES_CSS_CONTENT, encoding="utf-8", newline="\n")
    written.append(styles_css)

    tokens_dir = out_dir / "tokens"
    tokens_dir.mkdir(parents=True, exist_ok=True)
    tokens_css_out = tokens_dir / "tokens.css"
    tokens_css_out.write_bytes(tokens_css_path.read_bytes())  # verbatim copy — byte-for-byte
    written.append(tokens_css_out)

    bundle_js = out_dir / "_ds_bundle.js"
    bundle_js.write_text(BUNDLE_JS_CONTENT, encoding="utf-8", newline="\n")
    written.append(bundle_js)

    if has_design_md:
        design_md_text = design_md_path.read_text(encoding="utf-8")
        tokens_sections, principles_sections, unmatched = _route_sections(design_md_text)

        guidelines_dir = out_dir / "guidelines"
        guidelines_dir.mkdir(parents=True, exist_ok=True)

        tokens_content, tokens_omitted = _cap("# Tokens\n\n", tokens_sections)
        tokens_md = guidelines_dir / "tokens.md"
        tokens_md.write_text(tokens_content, encoding="utf-8", newline="\n")
        written.append(tokens_md)
        if tokens_omitted:
            findings.append(Finding(
                id="D-BUNDLE-D03", severity=Severity.FIX.value, line=None,
                found=f"guidelines/tokens.md truncated at {_SECTION_CAP} chars "
                      f"({tokens_omitted} section(s) omitted)",
                rule_ref="skills/ds-push/SKILL.md §Step 2",
                fix_hint="Shorten DESIGN.md's Tokens/Accessibility sections so "
                         "guidelines/tokens.md stays under 4000 chars"))

        principles_content, principles_omitted = _cap("# Principles\n\n", principles_sections)
        principles_md = guidelines_dir / "principles.md"
        principles_md.write_text(principles_content, encoding="utf-8", newline="\n")
        written.append(principles_md)
        if principles_omitted:
            findings.append(Finding(
                id="D-BUNDLE-D03", severity=Severity.FIX.value, line=None,
                found=f"guidelines/principles.md truncated at {_SECTION_CAP} chars "
                      f"({principles_omitted} section(s) omitted)",
                rule_ref="skills/ds-push/SKILL.md §Step 2",
                fix_hint="Shorten DESIGN.md's Principles/Do-Don't/Voice&Tone sections so "
                         "guidelines/principles.md stays under 4000 chars"))

        if unmatched:
            findings.append(Finding(
                id="D-BUNDLE-D02", severity=Severity.INFO.value, line=None,
                found=f"DESIGN.md sections not routed to any guideline file: {', '.join(unmatched)}",
                rule_ref="skills/ds-push/SKILL.md §Step 2",
                fix_hint="These sections (e.g. Components/Patterns/Governance) have no "
                         "guidelines/*.md home yet"))

    return written, findings
