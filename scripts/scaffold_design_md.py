#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DESIGN.md scaffolding CLI — generates the methodology's Section 5 standard
7-section skeleton.

Given a token JSON, the §Tokens/§Accessibility tables are auto-filled from
the data.

    python scripts/scaffold_design_md.py --tokens design-tokens.json --out DESIGN.md
    python scripts/scaffold_design_md.py --title "My DS"        # empty skeleton (stdout)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.scaffold import scaffold  # noqa: E402
from _meta.design_rules.base import TokenContext  # noqa: E402
from _meta.design_rules.profile import set_profile_from_file  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="DESIGN.md scaffolding (methodology §5)")
    ap.add_argument("--tokens", help="token JSON (auto-fills the Tokens/Accessibility tables)")
    ap.add_argument("--out", help="output path (stdout if omitted)")
    ap.add_argument("--title", default="Design System", help="document title")
    ap.add_argument("--profile", help="domain profile YAML")
    ap.add_argument("--check", action="store_true", help="verify match with --out only (no write)")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)
    ctx = None
    if args.tokens:
        tp = Path(args.tokens).resolve()
        if not tp.exists():
            print(f"[scaffold] token JSON not found: {tp}", file=sys.stderr)
            return 2
        ctx = TokenContext.from_path(tp)

    content = scaffold(ctx, title=args.title)
    if args.out:
        out = Path(args.out).resolve()
        if args.check:
            cur = out.read_text(encoding="utf-8") if out.exists() else ""
            if cur != content:
                print(f"{out.name} does not match the scaffold", file=sys.stderr)
                return 1
            print(f"{out.name} OK")
            return 0
        out.write_text(content, encoding="utf-8")
        print(f"Generated: {out}")
    else:
        sys.stdout.write(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
