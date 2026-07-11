# Design system methodology (P0–P5) — domain-agnostic

This document is the methodology that the lime-design engine encodes
(independent of any specific palette). It is the counterpart to the sibling
revamp engine's `METHODOLOGY.md` (policy, prefix-agnostic). Each phase is
annotated with its **engine tool mapping**.

---

## 0. Roadmap (phase overview)

| Phase | Name | Core goal | Deliverable | Engine tool |
|---|---|---|---|---|
| P0 | Preparation & audit | Assess current state and scope | UI inventory, audit | (part of the a11y audit) |
| P1 | Foundation design | Foundation, tokens | Token JSON, principles | `dtcg_validate` |
| P2 | Component construction | Reusable components | Library, code | (consumer surface) |
| P3 | Integration & automation | Design <-> code | Token pipeline | `token_gen` |
| P4 | Documentation | Usage rules | DESIGN.md | `scaffold` |
| P5 | Governance & operations | Adoption, maintenance, scaling | Governance, metrics | `governance` |
| — | PM integration | D-layer reference consistency | Screen specs | `ref_gate` |

---

## 1. P0 — Preparation & audit

Inventory the existing UI, analyze duplication (N button variants, N colors),
prioritize (frequency x impact), scope (an MVP of 5-10 components), align
stakeholders, decide the tech stack. **Audit checklist**: color, typography,
spacing, components, accessibility.

- **Engine**: the accessibility audit (contrast) is automated by
  `a11y_audit` — it performs P0's "verify contrast and focus compliance"
  check deterministically, at the token stage.

## 2. P1 — Foundation design

**Foundation**: Color, Typography, Spacing, Radius, Elevation, Icon, Motion,
Grid.

**Token layers** (enterprises use 3 layers; smaller teams use 2):

| Layer | Role | Reference |
|---|---|---|
| Primitive | Raw value | An actual value |
| Semantic | Purpose/meaning | References a Primitive |
| Component | Component-specific | References a Semantic |

**DTCG standard**: `$value` (value/reference), `$type` (color, dimension,
fontFamily, …), `$description`.

- **Engine**: `dtcg_validate` enforces `$value`/`$type`/`$description`,
  reference integrity, and **layering discipline** (a semantic value must
  reference a primitive — raw hex is forbidden). The first instance uses two
  layers (primitive -> semantic).

## 3. P2 — Component construction (Atomic)

Atom -> Molecule -> Organism -> Template -> Page. Every component must
define: Variant, Size, **State** (default/hover/active/disabled/loading),
Property, Slot, and accessibility (role, aria, keyboard, contrast). Build
priority: (1) Button, Input, Typography -> (2) Select, Checkbox, Radio ->
(3) Modal, Toast, Tooltip -> (4) Table, Card, Tabs -> (5) Nav, Layout.

- **Engine**: this engine holds tooling only — components are implemented on
  the consumer surface. State mappings (idle/loading/success/error) must use
  only colors that have passed contrast validation via an a11y pair.

## 4. P3 — Integration & automation (design-to-code)

Token pipeline: edit -> Git (SSoT JSON) -> transform (Style Dictionary-like)
-> CI validation -> Storybook. Output platforms: Web (CSS vars), iOS (Swift),
Android (XML), RN (JS object).

- **Engine**: `token_gen` is the transform step. It turns
  `design-tokens.json` into `tokens.css` (HSL channels, light-first plus
  `[data-theme=dark]`), with `--check` idempotency (a CI gate). Multi-output
  is extended via the `RENDERERS` registry (CSS today; iOS/Android/RN are
  future extension points).

## 5. P4 — Writing DESIGN.md

A plain-text MD file at the code repo root — a single reference read by both
humans and AI (LLMs). **Standard 7 sections**: Principles, Tokens,
Components, Patterns, Accessibility, Do/Don't, Voice & Tone (+Governance).

Writing principles: explicit values (a color name is a ✗, a `#hex` value or
token is a ✓), state the rationale, include example code, spell out
prohibitions, keep it machine-readable.

- **Engine**: `scaffold` generates the standard 7-section skeleton, and when
  given a token JSON, auto-fills the §Tokens/§Accessibility tables from the
  data.

## 6. P5 — Governance

Models: centralized (large enterprises), federated (mid-to-large scale),
community (small scale). Operational elements: a contribution model, review
workflow (RACI), versioning (semver, changelog, deprecation), adoption
measurement (usage rate, override ratio).

- **Engine**: `governance` enforces `$meta.version` semver (D-G01) and
  provides adoption-metric helpers (scanning a surface for token usage vs.
  the hardcoded-value ratio).

## 7. PM integration — the D-layer reference gate

"Specs are D, look is DS." A D-layer screen spec must **not** write colors or
sizes directly — it references DS tokens/components *by name* (never
re-stating the visual spec). This mirrors the sibling revamp engine's
SSoT anti-duplication rule (C references B rather than re-stating it).

- **Engine**: `ref_gate` forbids literal hex values (D-R01) and px/rem values
  (D-R02), recommends a FIX for literal color names (D-R03), and counts
  token/component references (D-R04) as an adoption signal. Code fences and
  "Don't" examples are skipped.

## 8. Phase transition criteria (gates)

| Transition | Condition |
|---|---|
| P1 -> P2 | Token layers and Foundation finalized (the DTCG gate PASSes) |
| P2 -> P3 | 5-10 core components built |
| P3 -> P4 | The token pipeline's `--check` is idempotent |
| P4 -> P5 | DESIGN.md is live |
| Operations | Adoption is stable, governance is functioning (the a11y audit PASSes, hardcoded values trend to zero) |
