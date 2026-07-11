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

## Phase B — Deterministic interop modules (DONE 2026-07-11)

New modules follow the `_meta/design_rules/` conventions exactly (stdlib,
profile-driven, the Finding contract, verify.py tests). Suite: 112 tests.

- [x] `interop_design_md.py` + `scripts/design_md_convert.py` — deterministic
      Google DESIGN.md <-> DTCG conversion (ingest with PyYAML-or-fallback
      front-matter parsing, role-mapping proposals as INFO findings, honest
      FIX/BLOCK findings for anything unconvertible; render emits the
      canonical 8-section DESIGN.md). Wired into `/ds-import`.
      Deferred sub-item: a smoke comparison against `npx @google/design.md
      lint` output (needs node/network — CI follow-up).
- [x] `interop_tokens_studio.py` + `scripts/import_tokens.py` — legacy
      `value/type` read support (set flattening, light/dark reference
      stripping, `$themes`/`$metadata` ignored with INFO findings).
- [x] DTCG 2025.10 read compatibility in the token loader (`base.py`) —
      structured color objects (srgb components -> hex, hex fallback) and
      dimension objects normalized; old hex-string files byte-identical;
      new rules `D-T07` ($deprecated, INFO) and `D-T08` (unconvertible
      color, FIX); catalog now 18 rules.
- [x] `emit_llms_txt.py` + `scripts/gen_llms_txt.py` — llms.txt generation
      (Nuxt UI/Ant Design pattern) with `--check` for CI. Wired into `/ds-doc`.
- [x] `emit_claude_bundle.py` + `scripts/build_claude_bundle.py` —
      fail-closed bundle builder (BLOCK on missing/stale tokens.css,
      guideline splitting with 4k caps, exact-byte `styles.css`).
      Wired into `/ds-push`.
- [x] verify.py Windows cp949 crash fixed (UTF-8 stdout guard).
- [x] `hooks/hooks.json` — SessionStart Hub status line; PostToolUse
      staleness nudge on token-SSoT and tokens.css edits.
- [x] `scripts/bump_version.py` (3-field sync + `--check`) and GitHub
      Actions CI (verify, catalog check, hooks compile, starter-template
      E2E, skill-frontmatter lint).

## Phase C — Expansion

- [x] `/ds-tokens` (P1, effort high) — palette/semantic design assistance
      (Opus) with an immediate gate.
- [x] `/ds-doc` (P4) — DESIGN.md prose + llms.txt regeneration; interactive
      `/ds-tenant` and `/ds-adopt`.
- [x] Marketplace packaging basics: English README, bump_version script, CI.
- [ ] **MCP server exposure** — get-token/audit-contrast/list-components
      (following the shadcn registry MCP model). A follow-up to ENGINE.md
      §5's open-design benchmark.
- [ ] A Stitch round trip: `/ds-screens` — feed our DESIGN.md to Stitch to
      generate screens (the `ui-gen` capability), then re-validate the
      resulting HTML/CSS against the D-S01 surface gate.
- [ ] A React component preview path (a `@dsCard` card) — a Claude Design
      bundle that includes components.
- [ ] A DTCG Resolver Module (themes/modes) — once the preview draft
      stabilizes, behind an experimental flag.
- [ ] Marketplace publication itself (public repo, release tagging) — waits
      for the user-provided repository address.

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
