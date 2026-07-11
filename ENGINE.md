# weg-9000-design 엔진 — 설계서

> **weg-9000-design = 데이터(특정 팔레트)가 아니라 "디자인 시스템마다 인스턴스화하는
> 재사용 엔진"이다.** weg-9000-revamp 가 정책 도메인마다 fork 되는 검증 엔진이듯,
> 본 엔진은 디자인 시스템(테마·표면·브랜드)마다 인스턴스화된다. 첫 인스턴스는
> **weg 어시 테마**(데이터: `weg-9000-docs/DESIGN/`).

---

## 1. 아키텍처 — 엔진·데이터·소비의 3분할

revamp(검증 엔진) ↔ re/docs(정책 데이터) ↔ pm(실행) 구도와 **동형**이다.

| 역할 | 무엇 | 어디 | 비고 |
|---|---|---|---|
| **ENGINE (방법론 툴링)** | 토큰 생성기·DTCG 검증·a11y 감사·DESIGN.md 스캐폴딩·D계층 참조 게이트·거버넌스 | **`weg-9000-design`** (본 레포) | 도메인 무관. 데이터 미보유 |
| **DATA (디자인 시스템)** | 토큰 JSON·`tokens.css`·`DESIGN.md`·팔레트(인스턴스) | **`weg-9000-docs/DESIGN/`** | weg 인스턴스. 엔진이 읽음 |
| **CONSUMER (표면)** | 생성된 `tokens.css` + 컴포넌트 | `web_app`·`viz` | `tokens.css` vendoring |

- **엔진은 데이터를 보유하지 않는다.** CLI 는 `--src/--tokens/--doc`(기본: 프로파일의
  sibling docs 경로)로 데이터를 가리킨다. `design.profile.yml` 의 `data_*_relpath`.
- **도메인 의존 값은 전부 프로파일.** 팔레트·테마·명암비 페어/임계·참조 패턴·박제
  명암비 앵커·경로 — 코드(.py)가 아니라 `DesignProfile`(profile.py) ← `design.profile.yml`.

## 2. gen_tokens.py 이전 (docs → 엔진)

방법론 툴링은 본래 `weg-9000-docs/DESIGN/gen_tokens.py` 에 데이터와 임시 동거했다.
본 엔진이 그 변환 로직을 **정본으로 이전**한다(`_meta/design_rules/token_gen.py`).

- **데이터는 docs 에 잔류** — `design-tokens.json`(SSoT)·`tokens.css`(산출물).
- docs 측 `gen_tokens.py` 는 엔진 정본으로 위임하는 얇은 shim 으로 전환(데이터 레포는
  엔진을 sibling 으로 발견; 부재 시 셋업 안내).
- **DoD: 바이트 동일.** 엔진 생성기는 기존 `docs/DESIGN/tokens.css` 를 **바이트 단위로
  재현**한다. 프로파일 기본값(생성기명 라벨·SSoT 라벨·HSL 산식)이 weg 인스턴스에 맞춰져
  있어 회귀를 `test_token_gen.py`(frozen fixture) + `verify.py`(sibling 교차검증)가 강제.
- **멀티출력 = Abstract Factory.** `token_gen.RENDERERS`(형식 키 → concrete 렌더러)가
  방법론 P3 §4-2(Web CSS·iOS Swift·Android XML·RN JS)의 출력 추상화를 담당한다. 현재
  CSS 단일, 새 플랫폼은 렌더러 함수 1개 등록으로 확장(룰/검증 코드 불변).

## 3. 룰 군 (D-*) — 결정론 게이트

`catalog.py`(SSoT) → `RULES.md`(자동 생성) → `test_catalog_sync.py`(드리프트 차단).
심각도→exit: BLOCK=2, FIX=1, INFO=0 (revamp 와 동일 계약).

| 군 | 룰 | 대상 | 방법론 근거 |
|---|---|---|---|
| **DTCG** | D-T01~T06 | 토큰 JSON | P1 §2-2/§2-3 (계층·DTCG) |
| **접근성** | D-A01~A04 | 토큰 JSON | P0/P1 접근성 · WCAG 2.2 AA |
| **거버넌스** | D-G01 | 토큰 $meta | P5 §6 (semver) |
| **D계층 참조 게이트** | D-R01~R04 | 화면설계서 MD | §4·§10 (PM 연계) |

핵심 룰:
- **D-T05 계층 규율** — semantic 값은 primitive 참조여야(직접 hex 금지). DTCG 2계층 규율.
- **D-A03 텍스트 금지색** — caramel 처럼 `$description` 에 "텍스트 금지/배경 전용" 표기된
  primitive 가 `*-foreground`(전경)으로 새면 BLOCK.
- **D-A04 명암비 회귀 앵커** — 수작업 검증값(muted #706A56=5.1·info-strong #4F668D=5.5·
  caramel=2.3 등)을 **박제**해 산식 회귀를 감시. 데이터 무관 고정 hex.
- **D-R01/02 직기재 금지** — revamp S1-C02(수치 직기재 금지)와 동형. 화면설계서가 색
  (#hex)·사이즈(px/rem)를 직접 적지 않고 DS 토큰·컴포넌트를 이름으로 참조하는지 검사.
  코드펜스·Don't 예시(❌·하드코딩 키워드) 줄은 스킵.

## 4. revamp 감사 교훈 계승

revamp 가 이전 세대에서 수리한 결함을 본 엔진은 **처음부터** 방지한다.

| revamp 교훈 | weg-9000-design 적용 |
|---|---|
| prefix 하드코딩 → 영구 skip 버그 | 도메인 값 전부 `DesignProfile` 단일 출처(팔레트·페어·경로) |
| 룰 카탈로그 13↔16 드리프트 | `catalog.py` SSoT + `build_rule_catalog.py` 자동 생성 + `test_catalog_sync.py` |
| pytest 하드 의존(PyPI 차단 환경) | stdlib `verify.py` 게이트(+ pytest 호환) |
| 안전룰 prefix 스니핑 | 텍스트 금지색은 `$description` 마커 + 프로파일 명시(스니핑 아님) |

## 5. 벤치마크 — nexu-io/open-design 대비

오픈소스 디자인 시스템 엔진 [`nexu-io/open-design`](https://github.com/nexu-io/open-design)
(Apache-2.0, local-first Claude Design 대안; 142+ 디자인 시스템·259+ Skills, stdio MCP)을
분석해 본 엔진의 위치를 정리한다.

| 축 | open-design | weg-9000-design |
|---|---|---|
| 디자인 시스템 표현 | `design-systems/<brand>/DESIGN.md` 단일 MD(9섹션), **컴파일 없음** | DTCG **토큰 JSON(SSoT) → 컴파일 → tokens.css**(2계층 참조형) + DESIGN.md |
| 토큰 파이프라인 | "No theme JSON" — 생성 시 에이전트가 MD 파싱 | 결정론 생성기(`--check` 멱등·바이트 동일·멀티출력 대비) |
| 접근성 | 5차원 self-critique(디자인 의견) — **WCAG/명암비 게이트 없음** | **자동 WCAG 명암비 감사 + 박제 회귀 앵커**(D-A01~A04) |
| 검증 모델 | artifact lint + self-critique(생성물 품질) | **결정론 룰 게이트**(DTCG 계층·참조 무결성·D계층 직기재 금지) |
| 재사용 | 브랜드 = 데이터 폴더, 에이전트가 읽음 | **엔진/데이터 분리** + `design.profile.yml` 로 도메인 인스턴스화 |
| 노출 | read-only stdio MCP(`od get-file …`) | CLI + JSON 리포트(`eval.design.*.json`) — CI 게이트 지향 |

**차별점**: open-design 은 *생성 다양성*(다수 브랜드·다수 출력물)에 강하고 검증은
의견 기반이다. 본 엔진은 *검증 엄밀성*(컴파일 가능한 토큰 SSoT·WCAG 자동 감사·계층
규율·D계층 참조 게이트)에 강하다. 두 접근은 상보적이다 — open-design 의 `DESIGN.md`
9섹션 스키마는 향후 `scaffold` 의 추가 프로파일(섹션 매핑)로 수용할 수 있다.

**채택 후보**(향후): ① open-design 식 MCP `get-file`/`search` 노출로 PM 에이전트가 토큰을
구조화 API 로 읽기 ② 멀티 브랜드 프로파일 레지스트리 ③ `scaffold` 의 9섹션 변형.

## 6. 인스턴스화 (새 디자인 시스템)

1. `design.profile.yml` 복사·수정 — 팔레트 계층 이름·테마·a11y 페어/앵커·경로.
2. 데이터 레포에 `design-tokens.json` 작성(또는 `scaffold` 로 DESIGN.md 골격 생성).
3. `python scripts/gen_tokens.py --src … --out …` → `tokens.css`.
4. `python scripts/validate_design.py --tokens …` → DTCG·a11y·거버넌스 게이트.
5. `python verify.py` 로 엔진 무결성 확인 후 표면에 vendoring.
