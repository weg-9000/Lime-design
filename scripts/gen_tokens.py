#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Token generator CLI — design-tokens.json (SSoT) -> tokens.css.

The transform step of the methodology's P3 token pipeline (engine canonical
implementation). The engine holds no data (JSON/CSS) of its own — that lives
in the Design Hub's sibling docs repo. This CLI points at the data via
`--src`/`--out` (default: the profile's sibling docs path).

    python scripts/gen_tokens.py                       # generate at the profile default paths
    python scripts/gen_tokens.py --src a.json --out a.css
    python scripts/gen_tokens.py --check                # verify SSoT match only (no write, CI)
    python scripts/gen_tokens.py --profile design.profile.yml

Exit: 0=success/match, 1=mismatch (--check), 2=input error.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.token_gen import render  # noqa: E402
from _meta.design_rules.base import load_tokens, merge_tokens  # noqa: E402
from _meta.design_rules.profile import get_profile, set_profile_from_file  # noqa: E402


def _default_src() -> Path:
    return (_ENGINE_ROOT / get_profile().data_tokens_relpath).resolve()


def _default_out() -> Path:
    return (_ENGINE_ROOT / get_profile().data_css_relpath).resolve()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="design-tokens.json -> tokens.css (engine canonical)")
    ap.add_argument("--src", help="input token JSON (default: profile docs path)")
    ap.add_argument("--base", help="brand-override base JSON — deep-merges --src on top of base"
                                   "(tenant instantiation: base=shared theme, src=tenant override)")
    ap.add_argument("--out", help="output CSS (default: profile docs path)")
    ap.add_argument("--format", default="css", help="output format (currently css)")
    ap.add_argument("--check", action="store_true", help="verify SSoT match only (no write)")
    ap.add_argument("--profile", help="domain profile YAML")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)

    src = Path(args.src).resolve() if args.src else _default_src()
    out = Path(args.out).resolve() if args.out else _default_out()
    if not src.exists():
        print(f"[gen_tokens] input token JSON not found: {src}\n"
              f"  Specify the path with --src (data lives in the Design Hub's docs repo).",
              file=sys.stderr)
        return 2

    tokens = load_tokens(src)
    if args.base:
        base_path = Path(args.base).resolve()
        if not base_path.exists():
            print(f"[gen_tokens] base JSON not found: {base_path}", file=sys.stderr)
            return 2
        tokens = merge_tokens(load_tokens(base_path), tokens)
    css = render(tokens, fmt=args.format)
    if args.check:
        cur = out.read_text(encoding="utf-8") if out.exists() else ""
        if cur != css:
            print(f"{out.name} does not match {src.name} — regeneration needed", file=sys.stderr)
            return 1
        print(f"{out.name} OK (matches SSoT)")
        return 0
    out.write_text(css, encoding="utf-8")
    print(f"Generated: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
