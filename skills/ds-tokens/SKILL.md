---
name: ds-tokens
description: Design or extend the token palette and semantic layer (methodology P1) — propose accessible colors, map semantic roles, and validate every change through the gate before it lands in the SSoT.
triggers:
  - "ds tokens"
  - "design tokens"
  - "palette"
  - "semantic layer"
phase: any
effort: high
model: opus
user-invocable: true
---

## Purpose

The one high-judgment skill: palette design, semantic-role mapping, and theme
work. Everything it produces is still subject to the deterministic gate — the
model proposes, the engine verdicts.

> **Windows note:** always `python -X utf8 …`.

## Workflow

### 1 — Load current state

Read `DESIGN/design-tokens.json` and print the contrast-audit table so decisions
start from the engine's numbers, not intuition:

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --tokens DESIGN/design-tokens.json --profile design.profile.yml --audit-table
```

### 2 — Propose as a diff, never write directly

For the user's request (new brand color, new status color, dark-theme tuning,
new component-level tokens…):

- Work **primitive-first**: a new color enters `primitive` with `$description`
  stating its role and known contrast; `semantic` entries only reference
  primitives by `{name}` (the engine BLOCKs direct hex in semantic — D-T05).
- Accessibility is a design input, not an afterthought: when the user asks for
  a color that cannot meet its role's threshold (e.g. a pale brand yellow as
  text), say so with the numbers and propose the nearest accessible shade,
  keeping the original as a surface/chip-only primitive marked
  `"background only"` in its `$description`.
- Show the change as a before/after diff of the JSON fragments and wait for
  the user's pick if you offered variants.

### 3 — Apply, gate, rebuild

Write the agreed tokens, then:

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --tokens DESIGN/design-tokens.json --profile design.profile.yml --out reports --format both
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_tokens.py --src DESIGN/design-tokens.json --out DESIGN/tokens.css --profile design.profile.yml
```

BLOCK → revert or fix before ending the turn; never leave the SSoT in a
BLOCKed state. Bump `$meta.version` per semver (new tokens = minor, changed
values = patch unless breaking renames = major) and note the change for
`CHANGELOG.md` if the Hub keeps one.

### 4 — Report

Summarize: tokens added/changed, contrast results for every new pair, version
bump, and whether `/ds-push` should re-publish.
