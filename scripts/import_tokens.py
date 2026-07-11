#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Token import CLI — legacy formats -> engine SSoT design-tokens.json.

Converts either a Tokens Studio (Figma plugin) legacy export or a DTCG
2025.10-shaped token file into this engine's SSoT shape (`$meta` /
`primitive` / `semantic.light`+`dark` / `radius` / `space` / `fs` / `lh` /
`font` / `shadow`), the shape `dtcg_validate` / `a11y_audit` / `token_gen`
already understand.

  python scripts/import_tokens.py --in tokens-studio.json --out design-tokens.json
  python scripts/import_tokens.py --in dtcg2025.json --out design-tokens.json --format dtcg-2025
  python scripts/import_tokens.py --in export.json --out out.json --format tokens-studio

`--format auto` (default) detects the shape via
`interop_tokens_studio.detect()`. `dtcg-2025` input is loaded through the
same normalizing loader `base.normalize_tokens` uses (2025.10 color/dimension
objects, `$deprecated`) and re-emitted as-is (already engine-shaped).

Findings (conversion gaps — never silently dropped) print one per line as
`[SEVERITY] ID message (rule_ref) — fix_hint`.

Exit: 0=clean conversion | 1=FIX/INFO findings present | 2=BLOCK finding present
(reserved; not emitted by this CLI today) | 3=internal error (bad input/IO).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules.base import Severity, normalize_tokens  # noqa: E402
from _meta.design_rules import interop_tokens_studio as ts  # noqa: E402


def _print_findings(findings) -> None:
    for f in findings:
        tail = f" — {f.fix_hint}" if f.fix_hint else ""
        print(f"[{f.severity}] {f.id} {f.found} ({f.rule_ref}){tail}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Import a legacy token format into the engine SSoT JSON shape.")
    ap.add_argument("--in", dest="inp", required=True, help="input token JSON path")
    ap.add_argument("--out", dest="out", required=True, help="output engine-shape JSON path")
    ap.add_argument("--format", choices=["auto", "tokens-studio", "dtcg-2025"], default="auto",
                    help="source format (default: auto-detect)")
    ap.add_argument("--profile", help="domain profile YAML")
    args = ap.parse_args(argv)

    if args.profile:
        from _meta.design_rules.profile import set_profile_from_file
        set_profile_from_file(args.profile)

    inp = Path(args.inp)
    if not inp.exists():
        print(f"[import_tokens] input not found: {inp}", file=sys.stderr)
        return 3

    try:
        data = json.loads(inp.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[import_tokens] failed to parse input JSON: {type(e).__name__}: {e}", file=sys.stderr)
        return 3

    fmt = args.format
    if fmt == "auto":
        try:
            fmt = "tokens-studio" if ts.detect(data) else "dtcg-2025"
        except Exception as e:
            print(f"[import_tokens] format auto-detect failed: {type(e).__name__}: {e}", file=sys.stderr)
            return 3

    try:
        if fmt == "tokens-studio":
            out_tokens, findings = ts.convert(data)
        else:
            out_tokens, findings = normalize_tokens(data)
    except Exception as e:
        import traceback
        print(f"[import_tokens] internal error: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return 3

    outp = Path(args.out)
    try:
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(json.dumps(out_tokens, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"[import_tokens] failed to write output: {type(e).__name__}: {e}", file=sys.stderr)
        return 3

    _print_findings(findings)

    if any(f.severity == Severity.BLOCK.value for f in findings):
        return 2
    if findings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
