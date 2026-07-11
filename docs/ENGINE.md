# lime-design engine — design document

> **lime-design is not data (a specific palette) — it is a reusable engine
> instantiated per design system.** Just as the sibling revamp engine is
> forked per policy domain, this engine is instantiated per design system
> (theme, surface, brand). The first instance was **the original theme**,
> whose data lived in a sibling docs repo.

---

## 1. Architecture — the three-way split of engine, data, and consumer

This mirrors the revamp (validation engine) <-> docs (policy data) <-> pm
(execution) shape.

| Role | What | Where | Notes |
|---|---|---|---|
| **ENGINE (methodology tooling)** | Token generator, DTCG validation, a11y audit, DESIGN.md scaffolding, D-layer reference gate, governance | **`lime-design`** (this repo) | Domain-agnostic. Holds no data |
| **DATA (design system)** | Token JSON, `tokens.css`, `DESIGN.md`, palette (instance) | A **Design Hub** workspace (e.g. `DESIGN/`) | The engine reads it |
| **CONSUMER (surface)** | The generated `tokens.css` plus components | Apps vendoring `tokens.css` | `tokens.css` vendoring |

- **The engine holds no data.** Its CLIs point at data via
  `--src`/`--tokens`/`--doc` (default: the profile's sibling docs path), set
  in `design.profile.yml`'s `data_*_relpath`.
- **All domain-dependent values live in the profile.** Palette, theme,
  contrast pairs/thresholds, reference patterns, frozen contrast anchors,
  paths — none of these live in code (`.py`); they all come from
  `DesignProfile` (`profile.py`) <- `design.profile.yml`.

## 2. Migrating gen_tokens.py (docs -> engine)

The methodology tooling originally lived alongside the data itself, as
`gen_tokens.py` inside the docs repo. This engine migrates that transform
logic to its canonical home (`_meta/design_rules/token_gen.py`).

- **The data stays in docs** — `design-tokens.json` (SSoT) and `tokens.css`
  (the build artifact).
- The docs-side `gen_tokens.py` becomes a thin shim delegating to the
  engine's canonical implementation (the data repo discovers the engine as a
  sibling; if absent, it points the user to setup instructions).
- **DoD: byte-identical.** The engine's generator **byte-for-byte
  reproduces** the existing `docs/DESIGN/tokens.css`. The profile defaults
  (generator-name label, SSoT label, HSL formula) are tuned to the first
  instance, and regressions are caught by `test_token_gen.py` (a frozen
  fixture) plus `verify.py` (sibling cross-check).
- **Multi-output = Abstract Factory.** `token_gen.RENDERERS` (a format-key ->
  concrete-renderer map) implements the output abstraction described in
  methodology P3 §4-2 (Web CSS, iOS Swift, Android XML, RN JS). Only CSS
  exists today; a new platform is added by registering one renderer function
  (the rule/validation code never changes).

## 3. Rule families (D-*) — deterministic gates

`catalog.py` (SSoT) -> `RULES.md` (auto-generated) -> `test_catalog_sync.py`
(blocks drift). Severity -> exit: BLOCK=2, FIX=1, INFO=0 (the same contract
as revamp).

| Family | Rules | Target | Methodology basis |
|---|---|---|---|
| **DTCG** | D-T01~T06 | Token JSON | P1 §2-2/§2-3 (layering, DTCG) |
| **Accessibility** | D-A01~A04 | Token JSON | P0/P1 accessibility, WCAG 2.2 AA |
| **Governance** | D-G01 | Token `$meta` | P5 §6 (semver) |
| **D-layer reference gate** | D-R01~R04 | Screen-spec markdown | §4/§10 (PM integration) |

Key rules:
- **D-T05 layering discipline** — semantic values must reference primitives
  (raw hex is forbidden). The DTCG two-layer discipline.
- **D-A03 text-forbidden colors** — a primitive whose `$description` marks it
  "not for text / surface-only" (e.g. an amber tone) must BLOCK if it leaks
  into a `*-foreground` role.
- **D-A04 contrast-regression anchors** — manually verified values (e.g. a
  muted gray at 5.1, an info-strong blue at 5.5, an amber at 2.3) are
  **frozen** to catch formula regressions. These are fixed hex values,
  independent of the active data.
- **D-R01/02 no literal values** — mirrors the sibling revamp engine's
  "no literal numeric values" rule. Checks that screen specs reference DS
  tokens/components by name rather than writing colors (`#hex`) or sizes
  (px/rem) directly. Code fences and "Don't" examples (marked with a "✗" or
  a "hardcoded" keyword) are skipped.

## 4. Lessons inherited from the revamp audit

This engine prevents **from the start** the defects that the previous-
generation revamp engine had to repair after the fact.

| Lesson from revamp | Applied in lime-design |
|---|---|
| Hardcoded prefixes -> a permanent skip bug | Every domain value comes from a single `DesignProfile` source (palette, pairs, paths) |
| Rule catalog drifted 13 vs 16 | `catalog.py` SSoT + auto-generated `build_rule_catalog.py` + `test_catalog_sync.py` |
| A hard pytest dependency (PyPI-blocked environment) | stdlib `verify.py` gate (pytest-compatible too) |
| Safety rules sniffed prefixes | Text-forbidden colors use a `$description` marker plus explicit profile entries (not sniffing) |

## 5. Benchmark — against nexu-io/open-design

We analyzed the open-source design-system engine
[`nexu-io/open-design`](https://github.com/nexu-io/open-design) (Apache-2.0,
a local-first Claude Design alternative; 142+ design systems, 259+ skills,
stdio MCP) to place this engine's position.

| Axis | open-design | lime-design |
|---|---|---|
| Design-system representation | A single `design-systems/<brand>/DESIGN.md` file (9 sections), **no compilation** | DTCG **token JSON (SSoT) -> compile -> tokens.css** (two-layer references) plus DESIGN.md |
| Token pipeline | "No theme JSON" — the agent parses the MD at generation time | A deterministic generator (`--check` idempotent, byte-identical, ready for multi-output) |
| Accessibility | Five-dimension self-critique (a design opinion) — **no WCAG/contrast gate** | **Automated WCAG contrast audit plus frozen regression anchors** (D-A01~A04) |
| Validation model | Artifact lint plus self-critique (output quality) | **Deterministic rule gates** (DTCG layering, reference integrity, D-layer no-literal-values) |
| Reuse | Brand = a data folder the agent reads | **Engine/data separation** plus `design.profile.yml` for domain instantiation |
| Exposure | Read-only stdio MCP (`od get-file …`) | CLI plus JSON reports (`eval.design.*.json`) — built for CI gating |

**Differentiation**: open-design is strong at *generation diversity* (many
brands, many outputs) with opinion-based validation. This engine is strong
at *validation rigor* (a compilable token SSoT, automated WCAG auditing,
layering discipline, D-layer reference gating). The two approaches are
complementary — open-design's 9-section `DESIGN.md` schema could be adopted
as an additional `scaffold` profile (a section mapping) down the road.

**Candidates for adoption** (future): (1) open-design-style MCP
`get-file`/`search` exposure so a PM agent can read tokens through a
structured API; (2) a multi-brand profile registry; (3) a 9-section variant
of `scaffold`.

## 6. Instantiation (a new design system)

1. Copy and edit `design.profile.yml` — palette layer names, theme,
   a11y pairs/thresholds/anchors, paths.
2. Author `design-tokens.json` in the data repo (or use `scaffold` to
   generate a DESIGN.md skeleton).
3. `python scripts/gen_tokens.py --src … --out …` -> `tokens.css`.
4. `python scripts/validate_design.py --tokens …` -> DTCG, a11y, governance
   gates.
5. Run `python tools/verify.py` to confirm engine integrity, then vendor into the
   consumer surface.
