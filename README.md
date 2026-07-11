# weg-9000-design — 디자인 시스템 구축·검증 엔진

도메인 무관 **디자인 시스템 엔진**. 「디자인 시스템 구축 방법론」(P0–P5)을 실행 가능한
도구로 인코딩한다. weg-9000-revamp(정책 검증 엔진)와 **동형**: 엔진은 규칙·도구,
데이터는 별도 레포.

> **아키텍처 (결정됨)** — ENGINE=`weg-9000-design` · DATA=`weg-9000-docs/DESIGN/` ·
> CONSUMER=`web_app`·`viz`. (revamp ↔ re/docs 와 동형)
>
> **핵심 원칙**: 도메인 의존 값(팔레트·테마·명암비 페어·참조 패턴·경로)을 코드에
> 하드코딩하지 않는다. 모든 도메인 값은 `design.profile.yml`(프로파일) 한 곳에서
> 온다. 새 디자인 시스템은 이 YAML 만 고치면 된다 — 룰 코드(.py)는 건드리지 않는다.

- **설계서**: [`ENGINE.md`](ENGINE.md) — 아키텍처·revamp 동형성·open-design 벤치마크
- **방법론**: [`METHODOLOGY.md`](METHODOLOGY.md) (도메인 무관 P0–P5)
- **도메인 프로파일**: [`design.profile.yml`](design.profile.yml) — 팔레트/테마/명암비/경로 오버라이드
- **룰 카탈로그**: [`_meta/design_rules/RULES.md`](_meta/design_rules/RULES.md) (catalog.py 에서 자동 생성)

## 엔진이 하는 일 (방법론 → 도구)

| # | 방법론 | 엔진 도구 | 모듈 |
|---|---|---|---|
| ① | P3 토큰 파이프라인 | **토큰 생성기**(hex→HSL, 라이트우선+`[data-theme=dark]`, `--check` 멱등, 멀티출력 대비) | `token_gen` |
| ② | P1 DTCG | **DTCG 검증**($value/$type/$description·참조 무결성·계층 규율) | `dtcg_validate` |
| ③ | P0/P1 접근성 | **WCAG 명암비 감사**(자동 산식 + 박제 검증값 회귀) | `a11y_audit` |
| ④ | §5 DESIGN.md | **DESIGN.md 스캐폴딩**(표준 7섹션, 데이터에서 표 자동 채움) | `scaffold` |
| ⑤ | §4·§10 PM 연계 | **D계층 참조 게이트**(화면설계서가 색/사이즈 직기재 없이 토큰/컴포넌트만 참조, 마크다운) | `ref_gate` |
| ⑥ | P5 거버넌스 | **거버넌스**(semver·채택지표) + **표면 채택 게이트**(소비 표면 CSS/TSX 하드코딩 색 D-S01) | `governance` |

## 빠른 시작

```bash
python verify.py                                   # 도그푸딩 게이트 (stdlib, 39 tests + smoke + DoD)
python scripts/build_rule_catalog.py               # RULES.md 재생성
python scripts/gen_tokens.py --check               # 토큰 생성 멱등 확인(docs tokens.css 와 바이트 동일)
python scripts/validate_design.py --tokens ../weg-9000-docs/DESIGN/design-tokens.json   # DTCG+a11y+거버넌스
python scripts/validate_design.py --tokens ../weg-9000-docs/DESIGN/design-tokens.json --audit-table  # 명암비 감사표
python scripts/validate_design.py --doc <화면설계서.md>         # D계층 참조 게이트(마크다운)
python scripts/validate_design.py --surface <web_app/src>       # 표면 채택 게이트(CSS/TSX 하드코딩 색 D-S01)
python scripts/scaffold_design_md.py --tokens <tokens.json>     # DESIGN.md 골격 생성
```

Exit code: `0`=PASS · `1`=FIX-only · `2`=BLOCK · `3`=내부 오류 (revamp 와 동일 계약).

### 테넌트 인스턴스 — 브랜드 오버라이드 (`--base`)

테넌트는 공유 base 테마 위에 primitive(브랜드 색·폰트)만 override 한다(semantic·a11y 상속).
`merge_tokens` 가 base+override 를 병합하며, primitive 한 곳만 갈아끼워도 semantic 참조로
테마 전체가 리브랜딩된다. a11y/DTCG 는 **병합된 effective 토큰**에 대해 검증된다.

```bash
python scripts/gen_tokens.py --base DESIGN/design-tokens.json --src tenant.override.json --out tenant/tokens.css
python scripts/validate_design.py --base DESIGN/design-tokens.json --tokens tenant.override.json   # a11y 게이트
```

CP 의 `services/design`(서브프로세스 경계 `DESIGN_ENGINE_ROOT`)가 이를 `tenants/{id}/design/`
프로비저닝으로 노출하며, a11y BLOCK 시 fail-closed 로 거부한다.

## 디렉토리 (엔진 = 리포 루트)

```
weg-9000-design/
  README.md  ENGINE.md  METHODOLOGY.md
  design.profile.yml                 # 도메인 프로파일(오버라이드) — 코드 기본값은 profile.py
  verify.py                          # 도그푸딩 게이트(stdlib)
  _meta/design_rules/
    profile.py                       # DesignProfile (도메인 값 단일 출처)
    base.py                          # Finding·Severity·색/명암비 산식·토큰 로더·Context
    catalog.py                       # 룰 카탈로그 SSoT
    RULES.md                         # 자동 생성(수정 금지)
    token_gen.py  dtcg_validate.py  a11y_audit.py  ref_gate.py  governance.py  scaffold.py
    tests/                           # 39 단위/통합 테스트 + fixtures
  scripts/
    gen_tokens.py                    # 토큰 생성 CLI (--check, --src/--out)
    validate_design.py               # 검증 마스터 CLI (--tokens/--doc/--docs)
    build_rule_catalog.py            # RULES.md 자동 생성/검사
    scaffold_design_md.py            # DESIGN.md 스캐폴딩 CLI
```

## 데이터는 어디에 (엔진 ≠ 데이터)

엔진은 **툴링만** 보유한다. 첫 인스턴스인 weg 어시 테마의 **데이터**(토큰 JSON·
`tokens.css`·`DESIGN.md`·팔레트)는 [`weg-9000-docs/DESIGN/`](../weg-9000-docs/DESIGN)
에 잔류한다. 표면(`web_app`·`viz`)은 생성된 `tokens.css` 를 vendoring 해 소비한다.

> ⚠️ `weg-9000-pm/weg-9000-viz` 의 neutral 토큰·drift 테스트는 **불가침** — 본 엔진은
> 이를 수정하지 않는다.

## revamp 대비 (동형 설계)

| revamp (정책) | weg-9000-design (디자인) |
|---|---|
| `revamp.profile.yml` | `design.profile.yml` |
| `stage1_rules` (S1-*) | `design_rules` (D-*) |
| `catalog.py` + `RULES.md` 자동생성 + sync 테스트 | 동일 |
| `verify.py` stdlib 게이트 | 동일 |
| S1-C02 수치 직기재 금지 | **D-R01/02 색·사이즈 직기재 금지**(D계층 참조 게이트) |
| `--check`·dry-run | `gen_tokens --check`·`scaffold --check` |
