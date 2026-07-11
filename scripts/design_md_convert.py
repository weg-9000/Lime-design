#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DESIGN.md <-> engine token JSON bidirectional converter CLI.

  python scripts/design_md_convert.py --in DESIGN.md --out design-tokens.json --to tokens
  python scripts/design_md_convert.py --in design-tokens.json --out DESIGN.md --to designmd

Exit: 0=success (no findings, or designmd render) | 1=success with FIX findings |
      2=BLOCK findings | 3=internal/input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.interop_design_md import ingest, render  # noqa: E402
from _meta.design_rules.base import Severity, load_tokens  # noqa: E402
from _meta.design_rules.profile import set_profile_from_file, get_profile  # noqa: E402


def _print_findings(findings) -> None:
    for f in findings:
        loc = f"L{f.line}" if f.line is not None else "-"
        line = f"[{f.severity}] {f.id} ({loc}): {f.found}"
        if f.fix_hint:
            line += f" -- {f.fix_hint}"
        print(line)


def _exit_code(findings) -> int:
    if any(f.severity == Severity.BLOCK.value for f in findings):
        return 2
    if any(f.severity == Severity.FIX.value for f in findings):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Convert between the engine's token SSoT JSON and DESIGN.md "
                    "(Google design.md format, github.com/google-labs-code/design.md)")
    ap.add_argument("--in", dest="inp", required=True, help="input file")
    ap.add_argument("--out", required=True, help="output file")
    ap.add_argument("--to", required=True, choices=["tokens", "designmd"],
                    help="output format: 'tokens' (JSON) or 'designmd' (markdown)")
    ap.add_argument("--profile", help="domain profile YAML")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)

    inp = Path(args.inp).resolve()
    out = Path(args.out).resolve()
    if not inp.exists():
        print(f"[design_md_convert] input not found: {inp}", file=sys.stderr)
        return 3

    try:
        if args.to == "tokens":
            text = inp.read_text(encoding="utf-8")
            tokens, findings = ingest(text)
            _print_findings(findings)
            out.write_text(json.dumps(tokens, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"Generated: {out}")
            return _exit_code(findings)
        else:  # designmd
            tokens = load_tokens(inp)
            content = render(tokens, get_profile())
            out.write_text(content, encoding="utf-8")
            print(f"Generated: {out}")
            return 0
    except Exception as e:
        import traceback
        print(f"[design_md_convert] internal error: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
