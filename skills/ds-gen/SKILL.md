---
name: ds-gen
description: Build tokens.css from the DTCG token SSoT (deterministic, idempotent). Use --check to verify the committed CSS matches the SSoT byte-for-byte (CI gate). Supports tenant builds with --base.
triggers:
  - "ds gen"
  - "generate tokens"
  - "build tokens.css"
phase: any
effort: low
model: haiku
user-invocable: true
---

## Purpose

`DESIGN/design-tokens.json` is the SSoT; `tokens.css` is a **build artifact** and is
never hand-edited. This skill runs the engine's deterministic generator
(light-first `:root` + `[data-theme="dark"]`, HSL channels).

> **Windows note:** always `python -X utf8 …`.

## Modes

### Build (default)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_tokens.py --src DESIGN/design-tokens.json --out DESIGN/tokens.css --profile design.profile.yml
```

### Check (idempotency / CI gate)

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_tokens.py --src DESIGN/design-tokens.json --out DESIGN/tokens.css --profile design.profile.yml --check
```

Exit `0` = CSS is up to date; exit `1` = mismatch (SSoT changed but CSS wasn't
regenerated, or someone hand-edited the CSS). On mismatch, show the user what
drifted, then rebuild.

### Tenant build (brand override on a shared base)

Tenants override only primitive leaves (brand color, font); semantic structure and
a11y discipline are inherited through the reference chain.

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/gen_tokens.py --base DESIGN/design-tokens.json --src tenants/{id}/design/override.tokens.json --out tenants/{id}/design/tokens.css --profile design.profile.yml
```

**Fail-closed rule:** before a tenant build, run the merged-token audit
(`/ds-gate --tenant {id}`). If it returns BLOCK, do **not** generate the tenant CSS.

## After any build

Remind the user that consumer surfaces vendor `tokens.css` — if this Hub feeds a
Claude Design project, `/ds-push` re-uploads the refreshed CSS.
