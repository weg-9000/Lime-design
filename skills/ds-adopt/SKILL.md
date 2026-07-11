---
name: ds-adopt
description: Measure design-system adoption in consumer code (methodology P5) — scan app surfaces for hardcoded colors (D-S01) and report the token-use vs. hardcoded ratio with a prioritized fix list.
triggers:
  - "ds adopt"
  - "adoption"
  - "hardcoded colors"
  - "surface scan"
phase: any
effort: low
model: haiku
user-invocable: true
---

## Purpose

Governance needs numbers. This skill scans consumer surfaces (CSS/SCSS/TSX/JS)
for hardcoded colors and reports adoption metrics, turning "please use tokens"
into a measurable trend.

> **Windows note:** always `python -X utf8 …`.

## Workflow

### 1 — Ask for the surface path(s)

The app source directory (e.g. `../my-app/src`). Multiple surfaces → run per
surface and aggregate.

### 2 — Scan

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --surface <app/src> --profile design.profile.yml --out reports --format both
```

The engine skips `tokens.css` itself, `node_modules`, and comment lines.

### 3 — Report

From `reports/eval.design.surface.md`:

- **Adoption ratio** — token references vs. hardcoded colors.
- **Top offenders** — files with the most D-S01 findings, each with its
  hardcoded value and the semantic token that should replace it (match by
  nearest hue/role from the SSoT; if no token fits, say so — that is palette
  feedback for `/ds-tokens`, not a lint nag).
- **Trend** — if a previous surface report exists in `reports/`, compare
  counts and state the direction.

Findings are FIX severity (advisory) — this skill informs; it does not block.
