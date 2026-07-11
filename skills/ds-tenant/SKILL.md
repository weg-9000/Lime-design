---
name: ds-tenant
description: Provision or update a tenant brand override (methodology P5) — tenants override primitive leaves only, inherit semantic structure and a11y discipline, and are provisioned fail-closed (a BLOCK means no CSS is generated).
triggers:
  - "ds tenant"
  - "tenant theme"
  - "brand override"
  - "white label"
phase: any
effort: low
model: haiku
user-invocable: true
---

## Purpose

Multi-brand theming on one shared base. A tenant override swaps brand
primitives (colors, fonts); because the semantic layer references primitives
by name, one swapped primitive re-brands the whole theme through the
reference chain — and the merged result is re-audited, so a tenant can never
inherit its way past an accessibility failure.

> **Windows note:** always `python -X utf8 …`.

## Workflow

### 1 — Scaffold (new tenant)

Create `tenants/{id}/design/override.tokens.json`:

```json
{
  "$meta": { "name": "{id}", "version": "0.1.0" },
  "primitive": {}
}
```

Ask which primitives the tenant re-brands (typically the `primary` chain and
fonts) and add ONLY those primitive leaves — never semantic entries, never
new token names (renames break the reference chain).

### 2 — Audit the merged result (mandatory, fail-closed)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_design.py --base DESIGN/design-tokens.json --tokens tenants/{id}/design/override.tokens.json --profile design.profile.yml --out reports --format both
```

- Exit 2 (BLOCK): **stop — do not generate CSS.** Report the failing pairs
  with the engine's contrast numbers and propose nearest accessible shades.
- Exit 0/1: proceed (list FIX findings if any).

### 3 — Generate tenant CSS

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_tokens.py --base DESIGN/design-tokens.json --src tenants/{id}/design/override.tokens.json --out tenants/{id}/design/tokens.css --profile design.profile.yml
```

### 4 — Report

Tenant id, overridden primitives, audit verdict, output path. Note that
consumer apps load the tenant CSS in place of the base `tokens.css`.
