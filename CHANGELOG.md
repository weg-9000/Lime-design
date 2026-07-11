# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-07-11

### Added

- **Plugin layer** — Claude Code plugin manifest (`lime-design`), marketplace
  metadata, and nine skills: `/ds-init`, `/ds-import`, `/ds-tokens`, `/ds-gen`,
  `/ds-gate`, `/ds-doc`, `/ds-push`, `/ds-tenant`, `/ds-adopt`.
- **Connector protocol** (`CONNECTORS.md`) — vendor-agnostic capability
  detection: `design-canvas` (Claude Design via DesignSync), `ui-gen`
  (Google Stitch MCP), `design-file` (Figma MCP); graceful local-only
  degradation when nothing is connected.
- **Hub templates** — neutral starter token SSoT (passes the full gate with
  zero findings) and an instance-profile template.
- **Hooks** — SessionStart Hub status line; PostToolUse staleness nudge on
  token SSoT edits.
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
