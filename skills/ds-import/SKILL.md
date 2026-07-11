---
name: ds-import
description: Import an external theme into the DTCG token SSoT — from a Google Stitch DESIGN.md, Figma variables (via MCP or exported JSON), or a Tokens Studio JSON. Always lands in imports/ first, maps to DTCG, then must pass /ds-gate before touching the SSoT.
triggers:
  - "ds import"
  - "import design"
  - "import theme"
  - "stitch"
  - "figma tokens"
phase: any
effort: medium
model: direct
user-invocable: true
---

## Purpose

Bridge AI design tools INTO the token SSoT. External themes are treated as
**untrusted input**: they land in `imports/`, get mapped to DTCG, get audited,
and only then (with the user's confirmation on the diff) replace or extend
`DESIGN/design-tokens.json`.

## Source detection (capability protocol — see docs/CONNECTORS.md)

Ask which source, or infer from what the user provided:

1. **Google `DESIGN.md` file** (Stitch export, awesome-design-md, or any source)
   — a markdown file whose YAML front matter holds `colors` / `typography` /
   `rounded` / `spacing` / `components` with `{path.to.token}` references.
2. **Stitch project** — if a `ui-gen` MCP tool (stitch) is connected: list the
   user's projects, pull the screen/theme, and ask Stitch to emit a DESIGN.md
   (its documented extraction flow), then continue as (1).
3. **Figma** — if a `design-file` MCP tool is connected: `get_variable_defs` on
   the user's selection; otherwise accept an exported variables/tokens JSON file.
4. **Tokens Studio JSON** — detect by `value`/`type` keys (no `$` prefix).

Save the raw artifact to `imports/{date}-{source}/` before any transformation.

## Conversion — deterministic first, judgment second

Run the engine's converters; never hand-map what they already handle. Both print
findings one per line and use the standard exit codes (0/1/2/3).

**Google DESIGN.md:**

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/design_md_convert.py --in imports/{date}-{source}/DESIGN.md --out imports/{date}-{source}/mapped.tokens.json --to tokens --profile design.profile.yml
```

**Tokens Studio legacy JSON or DTCG 2025.10 file** (auto-detected):

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/import_tokens.py --in imports/{date}-{source}/tokens.json --out imports/{date}-{source}/mapped.tokens.json --format auto --profile design.profile.yml
```

**Figma variables** (from `get_variable_defs` or an export): no deterministic
converter yet — map by hand into the SSoT shape (`primitive` DTCG objects with
hex `$value`; `semantic.light`/`dark` as `"{primitive_name}"` reference strings)
and note in `$meta.source` that it was a manual Figma mapping.

Then apply judgment ONLY where the converter's findings ask for it:

- **Proposed semantic mappings** (INFO finding listing role guesses like
  `primary`/`background`): confirm each with the user — never accept `primary`
  or `background` silently.
- **Missing dark theme** (INFO finding, `semantic.dark` left empty): propose a
  dark palette (darkened surfaces, lightened accents), each entry marked
  `$description: "proposed — not from source"`.
- **Unconvertible values** (FIX findings — oklch without hex fallback, unmapped
  Tokens Studio types): show the user exactly what was skipped and ask for hex
  replacements; never invent them.

## Gate before merge (mandatory)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --tokens imports/{date}-{source}/mapped.tokens.json --profile design.profile.yml --out reports --format both
```

- BLOCK (usually a11y — AI-generated palettes frequently fail contrast): report
  each failing pair with the engine's numbers, propose nearest accessible shades,
  and re-validate. The import does not proceed to the SSoT while BLOCK stands.
- PASS/CONDITIONAL: show the user a diff against the current
  `DESIGN/design-tokens.json` (added/changed/removed tokens) and ask **replace**
  or **merge**. Only then write the SSoT, then run `/ds-gen` to rebuild the CSS.

## Honesty rules

- Never fabricate token values the source didn't contain — proposed values are
  always labeled as proposed.
- If a `ui-gen`/`design-file` capability is missing, say
  `[capability not connected — skipping]` and offer the local-file route.
