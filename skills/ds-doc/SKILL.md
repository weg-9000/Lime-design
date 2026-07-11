---
name: ds-doc
description: Build and maintain DESIGN.md (methodology P4) — regenerate the scaffolded token/accessibility tables from the SSoT and write the narrative sections (Principles, Do/Don't, Voice & Tone) with the user.
triggers:
  - "ds doc"
  - "design md"
  - "design documentation"
phase: any
effort: medium
model: direct
user-invocable: true
---

## Purpose

`DESIGN/DESIGN.md` is the human- and agent-readable face of the design system
(it also feeds `/ds-push`'s `guidelines/` bundle). Its data tables are
generated from the token SSoT; its narrative sections are authored here.

> **Windows note:** always `python -X utf8 …`.

## Workflow

### 1 — Refresh the generated skeleton

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/scaffold_design_md.py --tokens DESIGN/design-tokens.json --out DESIGN/DESIGN.md --profile design.profile.yml --check
```

- `--check` exit 1 means the tables drifted from the SSoT. If DESIGN.md has no
  hand-written content yet, regenerate outright (drop `--check`). If it has
  narrative content, regenerate to a temp file and merge: generated tables
  replace old tables, narrative sections are preserved verbatim.

### 2 — Author the narrative sections

Fill the standard sections with the user (short, concrete, example-driven —
these lines are consumed by AI design agents with limited context):

- **Principles** — 3–5 rules that decide real disputes ("density over
  decoration", "one primary action per view").
- **Do / Don't** — pair each Don't with the token/component to use instead;
  literal hex or px in an example must sit on a line with a whitelist keyword
  (`Don't`, `hardcoded`, …) or the reference gate will flag it.
- **Voice & Tone** — microcopy rules: capitalization, error-message shape,
  empty-state tone.

### 3 — Gate the result

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --doc DESIGN/DESIGN.md --profile design.profile.yml --out reports --format both
```

Fix any D-R01/R02/R03 findings (usually an example missing its whitelist
keyword).

### 4 — Regenerate the agent-facing surface

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_llms_txt.py --tokens DESIGN/design-tokens.json --design-md DESIGN/DESIGN.md --out llms.txt --profile design.profile.yml
```

`llms.txt` is how coding agents outside this plugin discover the design system —
keep it in lockstep with DESIGN.md. Then remind the user: `/ds-push`
re-publishes the guidelines to Claude Design.
