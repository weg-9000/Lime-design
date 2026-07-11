#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""llms.txt generator CLI — design-tokens.json (+ optional DESIGN.md) -> llms.txt.

    python scripts/gen_llms_txt.py                                  # profile default token path
    python scripts/gen_llms_txt.py --tokens design-tokens.json
    python scripts/gen_llms_txt.py --tokens design-tokens.json --design-md DESIGN.md --out llms.txt
    python scripts/gen_llms_txt.py --tokens design-tokens.json --check   # verify only (CI)

Exit: 0=success/match, 1=mismatch (--check), 2=missing required input, 3=internal error.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.emit_llms_txt import render_llms_txt  # noqa: E402
from _meta.design_rules.base import load_tokens  # noqa: E402
from _meta.design_rules.profile import get_profile, set_profile_from_file  # noqa: E402


def _default_tokens() -> Path:
    return (_ENGINE_ROOT / get_profile().data_tokens_relpath).resolve()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="design-tokens.json (+DESIGN.md) -> llms.txt")
    ap.add_argument("--tokens", help="input token JSON (default: profile docs path)")
    ap.add_argument("--design-md", help="DESIGN.md path (optional — adds '## Docs' section links)")
    ap.add_argument("--out", help="output path (default: llms.txt beside --tokens)")
    ap.add_argument("--profile", help="domain profile YAML")
    ap.add_argument("--check", action="store_true", help="verify match with --out only (no write)")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)

    try:
        tp = Path(args.tokens).resolve() if args.tokens else _default_tokens()
        if not tp.exists():
            print(f"[gen_llms_txt] token JSON not found: {tp}\n"
                  f"  Specify the path with --tokens (data lives in the Design Hub's docs repo).",
                  file=sys.stderr)
            return 2

        design_md_text = None
        if args.design_md:
            dp = Path(args.design_md).resolve()
            if not dp.exists():
                print(f"[gen_llms_txt] DESIGN.md not found: {dp}", file=sys.stderr)
                return 2
            design_md_text = dp.read_text(encoding="utf-8")

        out = Path(args.out).resolve() if args.out else tp.parent / "llms.txt"
        tokens = load_tokens(tp)
        content = render_llms_txt(tokens, design_md_text)

        if args.check:
            cur = out.read_text(encoding="utf-8") if out.exists() else ""
            if cur != content:
                print(f"{out.name} does not match {tp.name} — regeneration needed", file=sys.stderr)
                return 1
            print(f"{out.name} OK (matches SSoT)")
            return 0

        out.write_text(content, encoding="utf-8", newline="\n")
        print(f"Generated: {out}")
        return 0
    except Exception as e:
        import traceback
        print(f"[gen_llms_txt] internal error: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
