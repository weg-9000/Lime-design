---
name: ds-gate
description: Run the design-system quality gate — DTCG structure validation, WCAG 2.2 AA contrast audit, governance (semver), D-layer reference gate on docs, and hardcoded-color scan on consumer surfaces. The single verdict other skills depend on.
triggers:
  - "ds gate"
  - "validate design"
  - "design audit"
  - "a11y check"
phase: any
effort: low
model: haiku
user-invocable: true
---

## Purpose

One command, one verdict. All publishing paths (`/ds-push`, tenant provisioning)
are **fail-closed** on this gate's BLOCK.

> **Windows note:** always `python -X utf8 …`.

## Modes (composable — run what the user asked; default = tokens)

### Tokens (DTCG + a11y + governance)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --tokens DESIGN/design-tokens.json --profile design.profile.yml --out reports --format both
```

Add `--audit-table` to print the full contrast-audit table (useful when the user
asks "which combinations are safe for text?").

### Tenant (merged effective tokens)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --base DESIGN/design-tokens.json --tokens tenants/{id}/design/override.tokens.json --profile design.profile.yml --out reports --format both
```

The audit runs on the **merged** result — a tenant can never inherit its way past
an accessibility failure.

### Docs (D-layer reference gate)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --doc <screen-spec.md> --profile design.profile.yml --out reports --format both
```

Screen specs must reference tokens/components by name — literal hex (D-R01),
literal px/rem/em (D-R02), and color-name prose (D-R03) are flagged.

### Surfaces (consumer code adoption)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --surface <app/src> --profile design.profile.yml --out reports --format both
```

Scans CSS/TSX/JS for hardcoded colors (D-S01) and reports the token-adoption ratio.

## Verdict interpretation

| exit | verdict | meaning |
|---|---|---|
| 0 | **PASS** | publishable |
| 1 | **CONDITIONAL** | FIX-severity findings only — publishable with a warning, list the fixes |
| 2 | **BLOCK** | not publishable — report each finding with its rule ID and fix hint from `reports/eval.design.*.md` |
| 3 | error | engine failure — show stderr, do not interpret as a design verdict |

Always summarize findings from the generated report file (rule ID → one-line
finding → fix hint), most severe first. Never re-derive contrast math yourself —
the engine's numbers are authoritative.
