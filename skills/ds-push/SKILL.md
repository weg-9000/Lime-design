---
name: ds-push
description: Publish the design system to Claude Design (claude.ai/design) as a tokens+guidelines bundle via the DesignSync tool, or build the bundle locally with --local-only. Fail-closed on /ds-gate BLOCK.
triggers:
  - "ds push"
  - "publish design system"
  - "claude design"
  - "design sync"
phase: any
effort: medium
model: direct
user-invocable: true
---

## Purpose

Bridge the token SSoT OUT to Claude Design, so its design agent generates UI
constrained by *your* tokens. Claude Design consumes tokens as **CSS custom
properties** reachable from the project's root `styles.css` `@import` closure —
exactly what `/ds-gen` produces. A tokens-only design system (no React
components) is a supported shape.

> ⚠️ The bundle layout below follows the observed `/design-sync` contract, which
> is not officially documented and may change. Prefer the built-in `/design-sync`
> skill when it is available in the session and the Hub has a React component
> package; use this skill's direct path for **tokens-only** pushes.

## Step 1 — Gate (mandatory, fail-closed)

Run `/ds-gate` (tokens mode). Exit 2 (BLOCK) → **stop**; report findings; do not
build or upload. Exit 1 (CONDITIONAL) → list the FIX findings and ask the user
whether to proceed.

Also run `/ds-gen --check` — never upload a stale `tokens.css`.

## Step 2 — Build the bundle → `dist/claude-design/`

```bash
python -X utf8 ${CLAUDE_PLUGIN_ROOT}/scripts/build_claude_bundle.py --hub . --out dist/claude-design --profile design.profile.yml
```

The builder is itself fail-closed: it BLOCKs (exit 2, nothing written) when
`DESIGN/tokens.css` is missing or older than the SSoT. It produces:

```
dist/claude-design/
├── styles.css          # root stylesheet: @import "./tokens/tokens.css";
├── tokens/tokens.css   # verbatim copy of DESIGN/tokens.css
├── _ds_bundle.js       # empty-bodied bundle (tokens-only shape)
└── guidelines/         # DESIGN.md split into per-topic .md files
    ├── tokens.md       #   (Tokens + Accessibility sections)
    └── principles.md   #   (Principles, Do/Don't, Voice & Tone)
```

- `styles.css` matters: rendered designs receive **only its transitive @import
  closure** — a token file not imported there is invisible to the design agent.
- Review the builder's findings: unmatched DESIGN.md sections (INFO) and 4k-char
  truncations (FIX) are reported, not silently dropped.
- Do not fabricate `_ds_manifest.json`, adherence configs, or version files —
  the app regenerates those server-side.

With `--local-only` (or when DesignSync is unavailable): stop here and tell the
user the bundle is ready for manual import at claude.ai/design.

## Step 3 — Upload via DesignSync (requires the DesignSync tool)

Follow the tool's required ordering — read → plan → write:

1. `list_projects` → if the Hub's `.ds-project.json` pins a `projectId`, use it;
   else ask the user to pick or `create_project`.
2. `get_project` → verify `type: PROJECT_TYPE_DESIGN_SYSTEM` (the type is
   immutable — pushing at a regular project never converts it).
3. `list_files` → build a structural diff; on re-push, plan only changed paths.
4. `finalize_plan` with the exact write paths (globs allowed), `localDir` =
   `dist/claude-design/`. **The user reviews this plan — wait for it to succeed
   before any write.**
5. `write_files` with `localPath` entries, ≤256 files per call (tokens-only
   bundles are far smaller). On a 500, halve the chunk and retry.
6. Verify with `list_files`; pin the `projectId` to `.ds-project.json` in the Hub.

Do not write `_ds_sync.json` — omitting the sync anchor is the honest choice for
a hand-built bundle (the app simply re-verifies on open).

## Step 4 — Report

Project URL (`https://claude.ai/design/p/{projectId}`), files uploaded, verdict
that gated the push, and a reminder: after token changes, `/ds-gen` + `/ds-push`
re-publishes.
