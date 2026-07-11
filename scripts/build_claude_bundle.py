#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Claude Design bundle builder CLI — Hub DESIGN/ -> dist/claude-design/ (tokens-only).

    python scripts/build_claude_bundle.py                          # --hub . --out dist/claude-design
    python scripts/build_claude_bundle.py --hub ../weg_project --out dist/claude-design

See `skills/ds-push/SKILL.md` §Step 2 for the bundle's target layout — this
CLI is the actual builder step `/ds-push` calls before staging an upload.

Exit: 0=ok, 1=FIX findings, 2=BLOCK (nothing written), 3=internal error.
Findings are printed one per line: "[SEVERITY] ID: found — fix_hint".
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.emit_claude_bundle import build_bundle  # noqa: E402
from _meta.design_rules.base import Severity  # noqa: E402
from _meta.design_rules.profile import set_profile_from_file  # noqa: E402


def _print_finding(f) -> None:
    tail = f" — {f.fix_hint}" if f.fix_hint else ""
    print(f"[{f.severity}] {f.id}: {f.found}{tail}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Build the Claude Design tokens-only bundle (see skills/ds-push/SKILL.md)")
    ap.add_argument("--hub", default=".", help="Design Hub root (contains DESIGN/) — default: .")
    ap.add_argument("--out", default="dist/claude-design", help="bundle output directory")
    ap.add_argument("--profile", help="domain profile YAML")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)

    try:
        hub_root = Path(args.hub).resolve()
        out_dir = Path(args.out).resolve()
        written, findings = build_bundle(hub_root, out_dir)
        for f in findings:
            _print_finding(f)
        block = any(f.severity == Severity.BLOCK.value for f in findings)
        fix = any(f.severity == Severity.FIX.value for f in findings)
        if block:
            print("[build_claude_bundle] BLOCK — nothing written", file=sys.stderr)
            return 2
        print(f"[build_claude_bundle] wrote {len(written)} file(s) to {out_dir}")
        return 1 if fix else 0
    except Exception as e:
        import traceback
        print(f"[build_claude_bundle] internal error: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
