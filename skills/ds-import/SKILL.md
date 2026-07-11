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

## Source detection (capability protocol — see CONNECTORS.md)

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

## Mapping rules → DTCG (`DESIGN/design-tokens.json` shape)

The engine's SSoT shape: `$meta` / `primitive` (DTCG objects: `$value` hex string,
`$type: color`, `$description`) / `semantic.light` + `semantic.dark` (plain
`"{primitive_name}"` reference strings) / `radius` / `space` / `fs` / `lh` /
`font` / `shadow`.

- **Colors** → `primitive` entries. Derive snake_case names from the source's own
  names. Convert any CSS color to 6-digit hex (the engine consumes hex strings —
  the structured DTCG-2025.10 color object is not yet supported; note this to the
  user if the source uses oklch etc.).
- **Semantic roles** → map source roles onto the standard semantic set
  (`background/foreground/card/muted/border/ring/primary/accent/info/success/warning/danger`
  + `*-foreground`). Where the source has no role (common in Stitch DESIGN.md,
  which is primitive-heavy), propose a mapping and ask the user to confirm the
  ambiguous ones — never guess silently on `primary` and `background`.
- **`{path.to.token}` references** in DESIGN.md → flatten to the engine's
  `{primitive_name}` form.
- **Dark theme**: if the source has no dark palette, generate a proposal
  (darkened surfaces, lightened accents) and mark it `$description: "proposed —
  not from source"` so the user knows what to review.
- **Tokens Studio**: `value`→`$value`, `type`→`$type`; shadow `x/y` →
  `offsetX/offsetY` semantics are irrelevant here (shadows land in the `shadow`
  group as CSS strings).
- **Typography/spacing/radius** → `font` / `space` / `fs` / `radius` groups as
  CSS value strings.

Write the mapped result to `imports/{date}-{source}/mapped.tokens.json` first.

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
