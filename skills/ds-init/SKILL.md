---
name: ds-init
description: Scaffold a Design Hub in the current directory — instance profile, DTCG token SSoT skeleton, generated tokens.css, and DESIGN.md. Run this once per design system, from an empty (or existing Hub) directory.
triggers:
  - "ds init"
  - "design hub"
  - "init design system"
phase: init
effort: low
model: haiku
user-invocable: true
---

## Purpose

Create the **Design Hub** — the data workspace this plugin operates on. The plugin
ships the engine (rules + CLIs); the Hub holds *your* design system's data.
Mirrors the ENGINE ≠ DATA principle: the plugin never stores your tokens.

## Environment check (always first)

1. `python --version` must be 3.10+. If missing, stop and tell the user.
2. Confirm the current working directory is where the user wants the Hub.
   If it already contains a `DESIGN/design-tokens.json`, this is a re-init:
   **never overwrite existing data** — run only the missing pieces.

> **Windows note:** always invoke engine CLIs as `python -X utf8 …` — the engine
> prints Unicode (em-dashes, ✅) that crashes cp949 consoles otherwise.

## Steps

### 1 — Ask minimal branding questions (skip on re-init)

Ask the user (one question, all parts optional): design-system name, primary
brand color (hex), base font stack. Defaults: directory name, `#1D4ED8`,
system-ui stack.

### 2 — Scaffold the Hub structure

```
{hub}/
├── design.profile.yml        # instance profile (from template)
├── DESIGN/
│   ├── design-tokens.json    # DTCG SSoT (from starter template)
│   ├── tokens.css            # generated — never hand-edited
│   └── DESIGN.md             # docs scaffold
├── imports/                  # ingested artifacts (Stitch DESIGN.md, Figma exports)
├── tenants/                  # brand overrides: tenants/{id}/design/
├── dist/                     # build outputs (e.g. dist/claude-design/ bundle)
└── reports/                  # eval.design.*.json / .md
```

- Copy `${CLAUDE_PLUGIN_ROOT}/templates/design.profile.template.yml` → `./design.profile.yml`,
  set `name:` to the chosen name.
- Copy `${CLAUDE_PLUGIN_ROOT}/templates/starter.tokens.json` → `./DESIGN/design-tokens.json`,
  set `$meta.name`; if the user gave a brand color, replace the `blue_700` primitive's
  `$value` with it (keep the token name — renaming primitives means updating every
  semantic reference).

### 3 — Generate and validate

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_tokens.py --src DESIGN/design-tokens.json --out DESIGN/tokens.css --profile design.profile.yml
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/scaffold_design_md.py --tokens DESIGN/design-tokens.json --out DESIGN/DESIGN.md --profile design.profile.yml
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --tokens DESIGN/design-tokens.json --profile design.profile.yml --out reports --format both
```

Exit codes: `0` PASS · `1` FIX-only · `2` BLOCK · `3` internal error.

If the user replaced the brand color and validation returns BLOCK (a11y contrast),
report exactly which pair failed (`reports/eval.design.tokens.md`) and propose the
nearest accessible shade — **do not silently keep an inaccessible brand color**.

### 4 — Report

Print a short dashboard: Hub path, token counts (primitive/semantic), validation
verdict, and next steps: `/ds-import` (bring in an existing theme), `/ds-tokens`
(design the palette), `/ds-push` (publish to Claude Design).
