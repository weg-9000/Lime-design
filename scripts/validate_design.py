#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Design system validation gate — CLI master.

Runs the applicable rules per target and emits eval.design.*.json (optionally
.md). Pure Python (no LLM/network calls). See the catalog SSoT (RULES.md) for
the rule list. Domain-dependent values come from the profile.

  python scripts/validate_design.py --tokens design-tokens.json   # DTCG+a11y+governance
  python scripts/validate_design.py --doc screen-2100.md          # D-layer reference gate
  python scripts/validate_design.py --docs DESIGN_DOCS/           # batch directory (ref_gate)
  python scripts/validate_design.py --tokens <json> --audit-table  # print the a11y audit table
  python scripts/validate_design.py                                # profile default token path

Exit: 0=PASS (BLOCK0/FIX0) | 1=FIX-only | 2=BLOCK | 3=internal error.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from _meta.design_rules import (  # noqa: E402
    run_token_rules, run_doc_rules, TokenContext, DocContext, Severity,
)
from _meta.design_rules.profile import get_profile, set_profile_from_file  # noqa: E402
from _meta.design_rules.a11y_audit import audit_table  # noqa: E402
from _meta.design_rules.base import load_tokens, merge_tokens  # noqa: E402
from _meta.design_rules.governance import surface_findings, adoption_metrics  # noqa: E402


def _summarize(target: str, kind: str, findings) -> dict:
    block = sum(1 for f in findings if f.severity == Severity.BLOCK.value)
    fix = sum(1 for f in findings if f.severity == Severity.FIX.value)
    info = sum(1 for f in findings if f.severity == Severity.INFO.value)
    return {
        "target": target, "kind": kind,
        "status": "PASS" if block == 0 and fix == 0 else "FAIL",
        "block_count": block, "fix_count": fix, "info_count": info,
        "findings": [f.to_dict() for f in findings],
        "ts": datetime.now().isoformat(timespec="seconds"),
    }


def _exit_code(report: dict) -> int:
    if report["block_count"] > 0:
        return 2
    if report["fix_count"] > 0:
        return 1
    return 0


def _render_md(report: dict) -> str:
    L = [f"# Design validation — {report['target']} ({report['kind']})", "",
         f"- **status**: {report['status']}",
         f"- **BLOCK**: {report['block_count']} / **FIX**: {report['fix_count']} / "
         f"**INFO**: {report['info_count']}",
         f"- **timestamp**: {report['ts']}", ""]
    if not report["findings"]:
        return "\n".join(L + ["_No findings (all rules PASS)_"]) + "\n"
    for sev in ("BLOCK", "FIX", "INFO"):
        bucket = [f for f in report["findings"] if f["severity"] == sev]
        if not bucket:
            continue
        L += [f"## {sev} ({len(bucket)})", "", "| ID | line | found | rule_ref | fix_hint |",
              "|---|---:|---|---|---|"]
        for c in bucket:
            ln = "—" if c["line"] is None else str(c["line"])
            L.append(f"| {c['id']} | {ln} | {(c['found'] or '').replace('|', '⎮')} | "
                     f"{(c['rule_ref'] or '').replace('|', '⎮')} | "
                     f"{(c['fix_hint'] or '').replace('|', '⎮')} |")
        L.append("")
    return "\n".join(L) + "\n"


def _emit(report: dict, fmt: str, out_dir: Path | None, stem: str) -> None:
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{stem}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        if fmt in ("md", "both"):
            (out_dir / f"{stem}.md").write_text(_render_md(report), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Design system validation gate. Rules: _meta/design_rules/RULES.md")
    ap.add_argument("--tokens", help="validate token JSON (DTCG, a11y, governance)")
    ap.add_argument("--base", help="brand-override base JSON — merges --tokens on top of base before"
                                   " validation (tenant design a11y/DTCG gate)")
    ap.add_argument("--doc", help="validate a single D-layer markdown file (reference gate)")
    ap.add_argument("--docs", help="batch-validate a directory of D-layer files (*.md, reference gate)")
    ap.add_argument("--surface", help="consumer-surface adoption gate (hardcoded colors in CSS/TSX, D-S01)")
    ap.add_argument("--audit-table", action="store_true", help="print the a11y audit table (with --tokens)")
    ap.add_argument("--out", help="output directory for results")
    ap.add_argument("--format", choices=["json", "md", "both"], default="json")
    ap.add_argument("--profile", help="domain profile YAML")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)
    out_dir = Path(args.out).resolve() if args.out else None

    # Default: fall back to the profile's default token path when no args given
    if not (args.tokens or args.doc or args.docs or args.surface):
        args.tokens = str((_ENGINE_ROOT / get_profile().data_tokens_relpath).resolve())

    try:
        worst = 0
        if args.tokens:
            tp = Path(args.tokens).resolve()
            if not tp.exists():
                print(f"[validate_design] token JSON not found: {tp}", file=sys.stderr)
                return 3
            if args.base:
                bp = Path(args.base).resolve()
                if not bp.exists():
                    print(f"[validate_design] base JSON not found: {bp}", file=sys.stderr)
                    return 3
                ctx = TokenContext.from_dict(merge_tokens(load_tokens(bp), load_tokens(tp)))
            else:
                ctx = TokenContext.from_path(tp)
            if args.audit_table:
                print(json.dumps(audit_table(ctx), ensure_ascii=False, indent=2))
            report = _summarize(tp.name, "tokens", run_token_rules(ctx))
            _emit(report, args.format, out_dir, "eval.design.tokens")
            worst = max(worst, _exit_code(report))
        if args.doc:
            dp = Path(args.doc).resolve()
            if not dp.exists():
                print(f"[validate_design] document not found: {dp}", file=sys.stderr)
                return 3
            report = _summarize(dp.name, "doc", run_doc_rules(DocContext.from_path(dp)))
            _emit(report, args.format, out_dir, "eval.design.refgate")
            worst = max(worst, _exit_code(report))
        if args.surface:
            sd = Path(args.surface).resolve()
            if not sd.exists():
                print(f"[validate_design] surface directory not found: {sd}", file=sys.stderr)
                return 3
            report = _summarize(sd.name, "surface", surface_findings(sd))
            report["adoption"] = adoption_metrics(sd)
            _emit(report, args.format, out_dir, "eval.design.surface")
            worst = max(worst, _exit_code(report))
        if args.docs:
            dd = Path(args.docs).resolve()
            if not dd.exists():
                print(f"[validate_design] directory not found: {dd}", file=sys.stderr)
                return 3
            mds = sorted(dd.rglob("*.md"))
            agg = {"kind": "docs", "dir": str(dd), "total": len(mds), "summary": [],
                   "ts": datetime.now().isoformat(timespec="seconds")}
            for md in mds:
                rep = _summarize(md.name, "doc", run_doc_rules(DocContext.from_path(md)))
                agg["summary"].append({"target": md.name, "status": rep["status"],
                                       "block": rep["block_count"], "fix": rep["fix_count"]})
                worst = max(worst, _exit_code(rep))
            print(json.dumps(agg, ensure_ascii=False, indent=2))
        return worst
    except Exception as e:
        import traceback
        print(f"[validate_design] internal error: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
