#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""디자인 시스템 검증 게이트 — CLI 마스터.

대상별로 룰을 실행해 eval.design.*.json(옵션: .md) 산출. 순수 Python(LLM/네트워크
호출 없음). 룰 목록은 catalog SSoT(RULES.md) 참조. 도메인 의존 값은 프로파일에서.

  python scripts/validate_design.py --tokens design-tokens.json   # DTCG+a11y+governance
  python scripts/validate_design.py --doc screen-2100.md          # D계층 참조 게이트
  python scripts/validate_design.py --docs DESIGN_DOCS/           # 디렉토리 일괄(ref_gate)
  python scripts/validate_design.py --tokens <json> --audit-table  # a11y 감사표 출력
  python scripts/validate_design.py                                # 프로파일 기본 토큰 경로

Exit: 0=PASS(BLOCK0/FIX0) · 1=FIX-only · 2=BLOCK · 3=내부 오류.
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
    L = [f"# 디자인 검증 — {report['target']} ({report['kind']})", "",
         f"- **status**: {report['status']}",
         f"- **BLOCK**: {report['block_count']} / **FIX**: {report['fix_count']} / "
         f"**INFO**: {report['info_count']}",
         f"- **timestamp**: {report['ts']}", ""]
    if not report["findings"]:
        return "\n".join(L + ["_검출 항목 없음 (전 룰 PASS)_"]) + "\n"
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
    ap = argparse.ArgumentParser(description="디자인 시스템 검증 게이트. 룰: _meta/design_rules/RULES.md")
    ap.add_argument("--tokens", help="토큰 JSON 검증(DTCG·a11y·governance)")
    ap.add_argument("--base", help="브랜드 오버라이드 base JSON — --tokens 를 base 위에 병합 후 검증"
                                   "(테넌트 디자인 a11y/DTCG 게이트)")
    ap.add_argument("--doc", help="단일 D계층 마크다운 검증(참조 게이트)")
    ap.add_argument("--docs", help="디렉토리 일괄 D계층 검증(*.md, 참조 게이트)")
    ap.add_argument("--surface", help="소비 표면 디렉토리 채택 게이트(CSS/TSX 하드코딩 색 D-S01)")
    ap.add_argument("--audit-table", action="store_true", help="(--tokens 와) a11y 감사표 출력")
    ap.add_argument("--out", help="결과 출력 디렉토리")
    ap.add_argument("--format", choices=["json", "md", "both"], default="json")
    ap.add_argument("--profile", help="도메인 프로파일 YAML")
    args = ap.parse_args(argv)

    if args.profile:
        set_profile_from_file(args.profile)
    out_dir = Path(args.out).resolve() if args.out else None

    # 기본: 인자 없으면 프로파일 기본 토큰 경로
    if not (args.tokens or args.doc or args.docs or args.surface):
        args.tokens = str((_ENGINE_ROOT / get_profile().data_tokens_relpath).resolve())

    try:
        worst = 0
        if args.tokens:
            tp = Path(args.tokens).resolve()
            if not tp.exists():
                print(f"[validate_design] 토큰 JSON 없음: {tp}", file=sys.stderr)
                return 3
            if args.base:
                bp = Path(args.base).resolve()
                if not bp.exists():
                    print(f"[validate_design] base JSON 없음: {bp}", file=sys.stderr)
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
                print(f"[validate_design] 문서 없음: {dp}", file=sys.stderr)
                return 3
            report = _summarize(dp.name, "doc", run_doc_rules(DocContext.from_path(dp)))
            _emit(report, args.format, out_dir, "eval.design.refgate")
            worst = max(worst, _exit_code(report))
        if args.surface:
            sd = Path(args.surface).resolve()
            if not sd.exists():
                print(f"[validate_design] 표면 디렉토리 없음: {sd}", file=sys.stderr)
                return 3
            report = _summarize(sd.name, "surface", surface_findings(sd))
            report["adoption"] = adoption_metrics(sd)
            _emit(report, args.format, out_dir, "eval.design.surface")
            worst = max(worst, _exit_code(report))
        if args.docs:
            dd = Path(args.docs).resolve()
            if not dd.exists():
                print(f"[validate_design] 디렉토리 없음: {dd}", file=sys.stderr)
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
