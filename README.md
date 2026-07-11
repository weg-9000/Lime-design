# lime-design

A Claude Code plugin for design-system work: maintain a DTCG design-token
SSoT, generate `tokens.css` deterministically, audit WCAG 2.2 AA contrast,
scaffold `DESIGN.md` docs, and bridge to AI design tools — push your design
system to Claude Design, or import themes from Google Stitch or Figma.
Validation is **fail-closed**: nothing ships past an accessibility BLOCK.

- **Design document**: [`ENGINE.md`](docs/ENGINE.md) — architecture, the revamp
  parallel, an open-design benchmark
- **Methodology**: [`METHODOLOGY.md`](docs/METHODOLOGY.md) (domain-agnostic P0–P5)
- **Domain profile**: [`templates/design.profile.template.yml`](templates/design.profile.template.yml) — palette,
  theme, contrast, and path overrides
- **Rule catalog**: [`_meta/design_rules/RULES.md`](_meta/design_rules/RULES.md)
  (auto-generated from `catalog.py`)
- **Connector protocol**: [`CONNECTORS.md`](docs/CONNECTORS.md)

## Installation

```
/plugin marketplace add weg-9000/Lime-design
/plugin install lime-design@lime-design
```

## Create your Design Hub

The plugin ships the **engine** (rules and CLIs); it never stores your
tokens. Your design system's actual data — token JSON, `tokens.css`,
`DESIGN.md` — lives in a separate workspace called the **Design Hub**,
created in whatever directory you run this from:

```
/ds-init
```

This scaffolds:

```
{hub}/
├── design.profile.yml        # instance profile
├── DESIGN/
│   ├── design-tokens.json    # DTCG SSoT — hand-edited
│   ├── tokens.css            # generated — never hand-edited
│   └── DESIGN.md             # docs scaffold
├── imports/                  # ingested artifacts (Stitch DESIGN.md, Figma exports)
├── tenants/                  # brand overrides: tenants/{id}/design/
├── dist/                     # build outputs (e.g. dist/claude-design/)
└── reports/                  # eval.design.*.json / .md
```

Claude Code must be run **from within the Design Hub directory** — the
engine CLIs resolve paths relative to it.

## Skills

| Skill | Purpose |
|---|---|
| `/ds-init` | Scaffold a new Design Hub — profile, token SSoT, generated CSS, DESIGN.md |
| `/ds-import` | Import an external theme (Stitch `DESIGN.md`, Figma variables, Tokens Studio JSON) into the DTCG SSoT, gated before merge |
| `/ds-gen` | Build `tokens.css` from the SSoT — deterministic, idempotent (`--check` for CI), supports tenant builds |
| `/ds-gate` | Run the quality gate — DTCG structure, WCAG 2.2 AA contrast, governance, D-layer reference gate, surface adoption scan |
| `/ds-push` | Publish to Claude Design via DesignSync, or build the bundle locally with `--local-only` |
| `/ds-tokens` | Design or extend the palette and semantic layer — accessibility-first, every change gated before it lands |
| `/ds-doc` | Maintain DESIGN.md — regenerate token tables from the SSoT, author Principles / Do & Don't / Voice & Tone |
| `/ds-tenant` | Provision tenant brand overrides — primitives only, merged-token audit, fail-closed CSS generation |
| `/ds-adopt` | Measure adoption in consumer code — hardcoded-color scan and token-use ratio with a prioritized fix list |

## Connectors

The plugin bundles no MCP servers and hardcodes no vendors — skills detect
whatever tools are available in the session and use them by capability, with
every skill still working on local files when nothing is connected.

| Capability | Used for | Detected surface |
|---|---|---|
| `design-canvas` | Push tokens to an AI design canvas | **Claude Design**, via the built-in `DesignSync` tool |
| `ui-gen` | Prompt-to-UI generation and theme extraction | **Google Stitch** MCP |
| `design-file` | Read variables/styles out of a design file | **Figma** Dev Mode MCP (`get_variable_defs`) |

See [`CONNECTORS.md`](docs/CONNECTORS.md) for the full detection order and
graceful-degradation rules.

## Quick start

```bash
/ds-init                              # scaffold the Design Hub
/ds-gen                               # build tokens.css from the SSoT
/ds-gate                              # validate DTCG + WCAG + governance
/ds-import                            # (optional) bring in an existing theme
/ds-push --local-only                 # build a Claude Design bundle locally
```

Or drive the engine CLIs directly (always `python -X utf8 …` on Windows —
the engine prints Unicode that crashes cp949 consoles otherwise):

```bash
python -X utf8 tools/verify.py                                          # engine dogfooding gate
python -X utf8 scripts/gen_tokens.py --check                      # idempotency check
python -X utf8 scripts/validate_design.py --tokens DESIGN/design-tokens.json
python -X utf8 scripts/validate_design.py --tokens DESIGN/design-tokens.json --audit-table
python -X utf8 scripts/validate_design.py --doc <screen-spec.md>   # D-layer reference gate
python -X utf8 scripts/validate_design.py --surface <app/src>      # surface adoption gate
python -X utf8 scripts/scaffold_design_md.py --tokens DESIGN/design-tokens.json --out DESIGN/DESIGN.md
```

### Exit-code contract

Every engine CLI shares one contract:

| Exit | Verdict | Meaning |
|---|---|---|
| `0` | **PASS** | success, or fully up to date |
| `1` | **FIX / CONDITIONAL** | mismatch (`--check`), or FIX-severity findings only — publishable with a warning |
| `2` | **BLOCK** | validation failure — not publishable |
| `3` | **error** | internal/input error |

## What the engine does

| Methodology phase | Engine tool | What it does |
|---|---|---|
| P3 — token pipeline | `token_gen` | `design-tokens.json` → `tokens.css`; `--check` is idempotent and byte-identical |
| P1 — DTCG foundation | `dtcg_validate` | `$value`/`$type`/`$description`, reference integrity, primitive/semantic layering |
| P0/P1 — accessibility | `a11y_audit` | Automated WCAG 2.2 AA contrast audit, with frozen regression anchors |
| P4 — documentation | `scaffold` | Generates the standard 7-section `DESIGN.md`, auto-filling Tokens/Accessibility tables |
| PM integration | `ref_gate` | Screen specs must reference tokens/components by name — never literal hex or px/rem values |
| P5 — governance | `governance` | Enforces `$meta.version` semver, and measures token-adoption vs. hardcoded-value ratio |

See [`METHODOLOGY.md`](docs/METHODOLOGY.md) for the full P0–P5 methodology this
engine encodes.

## Requirements

- Claude Code v1.0+
- Python 3.10+ on `PATH`

The engine itself is **pure standard library** (PyYAML is optional, used
only for reading `design.profile.yml` if present) and its scripts perform
**zero network I/O** — every external call goes through a model tool call
(MCP/DesignSync), which carries its own auth and permission prompts.

## Versioning & releases

This project follows [SemVer](https://semver.org). There is no in-repo
changelog — the change history lives on the
[**Releases page**](https://github.com/weg-9000/Lime-design/releases), with
notes generated automatically from the pull requests merged into each version.

To cut a release:

```bash
python scripts/bump_version.py minor        # syncs the 3 version fields
git commit -am "release: vX.Y.Z"
git tag vX.Y.Z && git push origin HEAD --tags
```

The tag push triggers `.github/workflows/release.yml`, which verifies the tag
matches `plugin.json` and publishes a GitHub Release. Label your PRs
(`feat` / `fix` / `docs` / `chore`) so the generated notes group cleanly
(see `.github/release.yml`).
