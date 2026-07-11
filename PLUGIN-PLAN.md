# lime-design plugin-ification plan (internal roadmap)

> Written 2026-07-11. Research basis: the DTCG 2025.10 stable release
> (announced 2025-10-28), Google DESIGN.md going open source (2026-04,
> Apache-2.0, with an official lint CLI `@google/design.md`), the Claude
> Design launch (2026-04) and its bidirectional `/design-sync` (2026-06), the
> Figma Dev Mode MCP (`get_variable_defs`), and the real-world dominance of
> the Tokens Studio legacy format.

## Positioning

AI design tools (Claude Design, Stitch, v0, Figma Make) are strong at
**generation** and have no **validation** (Stitch's lint checks contrast
only). This engine has been strong at validation but had no generation or
integration. The plugin's value is **the bridge between generation tools and
the validation engine**: converge whatever theme any tool produces into a
DTCG SSoT, and ship to a consumer surface (web app, Claude Design, tenant)
only what passes the WCAG fail-closed gate.

```
 Stitch DESIGN.md ─┐                        ┌─→ tokens.css → app vendoring
 Figma variables ──┤→ /ds-import → DTCG SSoT ──→ /ds-gate (WCAG, DTCG, governance)
 Tokens Studio ────┘         (DESIGN/)      └─→ /ds-push → Claude Design bundle
                                            └─→ tenants/{id} fail-closed provisioning (CP)
```

## Phase A — Plugin skeleton (this commit, engine untouched)

- [x] `.claude-plugin/plugin.json` + `marketplace.json` (following the
      orange-pm schema, v0.1.0)
- [x] `CONNECTORS.md` — the capability protocol: `design-canvas`
      (DesignSync -> Claude Design), `ui-gen` (Stitch MCP), `design-file`
      (Figma MCP), all falling back to local file paths when nothing is
      connected
- [x] `templates/starter.tokens.json` — a neutral palette covering every
      semantic name in the default profile's `a11y_pairs`, confirmed to pass
      engine validation
- [x] `templates/design.profile.template.yml` — the instance profile
      (overriding the first instance's defaults)
- [x] 5 skills: `/ds-init`, `/ds-gen`, `/ds-gate`, `/ds-import`, `/ds-push`
- Principle: not a single line of engine `.py` code is touched in this
  phase (pure addition)

## Phase B — Deterministic interop modules (engine extension, following rule conventions)

New modules follow the `_meta/design_rules/` conventions exactly (stdlib,
profile-driven, the Finding contract, verify.py tests).

1. `interop/design_md.py` — deterministic Google DESIGN.md <-> DTCG
   conversion
   - ingest: YAML front matter (colors/typography/rounded/spacing/
     components, `{path.to.token}` references) -> the engine's SSoT shape.
     Replaces `/ds-import`'s LLM-based mapping.
   - render: DTCG -> DESIGN.md (8 sections + YAML) — the input Stitch
     consumes for our tokens.
   - Interop validation: a smoke comparison between `npx @google/design.md
     lint` output (JSON) and our a11y audit.
2. `interop/tokens_studio.py` — read support for the legacy `value/type`
   format.
3. Extend `dtcg_validate` — **DTCG 2025.10 read compatibility**: read
   structured color objects (colorSpace/components/hex fallback) and
   dimension objects (`{value,unit}`), normalizing them to internal
   hex/strings. Continue supporting the older hex-string form. Recognize
   `$deprecated`.
4. `emit/llms_txt.py` — generate `llms.txt` from DESIGN.md and tokens (an
   AI-agent-facing surface, following the Nuxt UI/Ant Design pattern).
5. `scripts/build_claude_bundle.py` — make Step 2 of `/ds-push`
   deterministic (a `styles.css` `@import` closure, guideline splitting, an
   empty `_ds_bundle.js`).
6. Fix verify.py's Windows cp949 crash — add the same UTF-8 stdout guard
   the other CLIs use.
7. `hooks/hooks.json` — PostToolUse (on editing
   `DESIGN/design-tokens.json`) -> recommend `gen_tokens --check`;
   SessionStart -> summarize gate status.

## Phase C — Expansion

1. `/ds-tokens` (P1, effort high) — palette/semantic design assistance
   (Opus) with an immediate gate.
2. `/ds-doc` (P4) — fill in DESIGN.md section prose. Interactive
   `/ds-tenant` and `/ds-adopt`.
3. **MCP server exposure** — get-token/audit-contrast/list-components
   (following the shadcn registry MCP model). A follow-up to ENGINE.md
   §5's open-design benchmark.
4. A Stitch round trip: `/ds-screens` — feed our DESIGN.md to Stitch to
   generate screens (the `ui-gen` capability), then re-validate the
   resulting HTML/CSS against the D-S01 surface gate.
5. A React component preview path (a `@dsCard` card) — a Claude Design
   bundle that includes components.
6. Marketplace publication: rewrite the README in English, a
   bump_version script, CI (verify.py).
7. A DTCG Resolver Module (themes/modes) — once the preview draft
   stabilizes, behind an experimental flag.

## Risks / open questions

- **The DesignSync bundle contract is unofficial** (reverse-engineered from
  a system-prompt extraction) — it may change with new versions.
  `/ds-push` therefore prefers the built-in `/design-sync` as a hedge
  against contract changes.
- The Stitch MCP tool list comes from a secondary source — read its actual
  schema on connection and use that (never hardcode it).
- The default profile (`DEFAULT_PROFILE`) still carries the first
  instance's values — whether to neutralize it in Phase B is still open
  (45 tests depend on those defaults, so proceed carefully; an
  instance-profile override is sufficient for now).
- The a11y audit covers the light theme only — a dark-theme audit is on the
  engine roadmap.

## Non-negotiables

- **The orange-pm repo is not modified** (confirmed by the user).
  Integration will happen later, only through a queue-file contract.
- The docs data repo, the neutral tokens in the viz repo, and the drift
  tests are **non-negotiable** (an existing ENGINE.md principle) — this
  plugin does not modify them.
- The revamp engine continues to exist separately as orange-pm's upstream
  data producer — unrelated to this plugin.
