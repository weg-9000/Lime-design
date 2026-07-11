# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-07-11

### Added

- **Plugin layer** — Claude Code plugin manifest (`lime-design`), marketplace
  metadata, and nine skills: `/ds-init`, `/ds-import`, `/ds-tokens`, `/ds-gen`,
  `/ds-gate`, `/ds-doc`, `/ds-push`, `/ds-tenant`, `/ds-adopt`.
- **Connector protocol** (`docs/CONNECTORS.md`) — vendor-agnostic capability
  detection: `design-canvas` (Claude Design via DesignSync), `ui-gen`
  (Google Stitch MCP), `design-file` (Figma MCP); graceful local-only
  degradation when nothing is connected.
- **Hub templates** — neutral starter token SSoT (passes the full gate with
  zero findings) and an instance-profile template.
- **Hooks** — SessionStart Hub status line; PostToolUse staleness nudge on
  token SSoT edits.
- **Interop** — deterministic converters: Google DESIGN.md ⇄ DTCG
  (`scripts/design_md_convert.py`), Tokens Studio legacy import and DTCG
  2025.10 normalization (`scripts/import_tokens.py`), llms.txt generation
  (`scripts/gen_llms_txt.py`), and a fail-closed Claude Design bundle builder
  (`scripts/build_claude_bundle.py`).
- **Rules** — `D-T07` ($deprecated token present, INFO) and `D-T08`
  (DTCG 2025.10 color without a supported conversion, FIX); catalog now
  18 rules.
- **Tooling** — `scripts/bump_version.py` (3-field version sync + `--check`)
  and GitHub Actions CI (engine verify, catalog drift, hooks compile,
  starter-template E2E, skill-frontmatter lint).
- **Engine** (inherited, internationalized to English) — DTCG token
  validation (D-T01…06), WCAG 2.2 AA contrast audit (D-A01…04), deterministic
  tokens.css generator with `--check` idempotency, DESIGN.md scaffolding,
  D-layer reference gate (D-R01…04), governance/semver (D-G01) and surface
  adoption scan (D-S01), tenant override merge with fail-closed audit.

### Changed

- Rebranded from the original engine instance to **lime-design**; all code,
  docs, rule messages, and templates are English.
- `verify.py` gained a UTF-8 stdout guard (no longer crashes on Windows cp949
  consoles).
