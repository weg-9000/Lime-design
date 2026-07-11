# 디자인 시스템 구축 방법론 (P0–P5) — 도메인 무관

본 문서는 weg-9000-design 엔진이 인코딩하는 방법론 표준이다(특정 팔레트 무관).
revamp 의 `METHODOLOGY.md`(정책, prefix 무관)와 동위. 각 단계 옆에 **엔진 도구 매핑**을
명시한다.

---

## 0. 로드맵 (Phase Overview)

| Phase | 명칭 | 핵심 목표 | 산출물 | 엔진 도구 |
|---|---|---|---|---|
| P0 | 준비·감사 | 현황 파악·범위 | UI 인벤토리·감사 | (a11y 감사 일부) |
| P1 | 기반 설계 | Foundation·토큰 | 토큰 JSON·원칙 | `dtcg_validate` |
| P2 | 컴포넌트 구축 | 재사용 컴포넌트 | 라이브러리·코드 | (소비 표면) |
| P3 | 연동·자동화 | 디자인↔코드 | 토큰 파이프라인 | `token_gen` |
| P4 | 문서화 | 사용 규칙 | DESIGN.md | `scaffold` |
| P5 | 거버넌스·운영 | 채택·유지·확장 | 거버넌스·지표 | `governance` |
| — | PM 연계 | D계층 참조 정합 | 화면설계서 | `ref_gate` |

---

## 1. P0 — 준비·감사

기존 UI 인벤토리, 중복(버튼 N종·색 N개) 분석, 우선순위(빈도×영향), 범위(MVP 5~10개),
이해관계자 합의, 기술 스택 결정. **감사 체크리스트**: 색·타이포·간격·컴포넌트·접근성.

- **엔진**: 접근성 감사(명암비)는 `a11y_audit` 가 자동화 — P0 의 "명암비·포커스 준수"
  점검을 토큰 단계에서 결정론적으로 수행한다.

## 2. P1 — 기반 설계 (Foundation)

**Foundation**: Color·Typography·Spacing·Radius·Elevation·Icon·Motion·Grid.

**토큰 계층** (기업=3계층, 소규모=2계층):

| 계층 | 역할 | 참조 |
|---|---|---|
| Primitive | 순수 값 | 실제 값 |
| Semantic | 용도·의미 | Primitive 참조 |
| Component | 컴포넌트 전용 | Semantic 참조 |

**DTCG 표준**: `$value`(값/참조) · `$type`(color·dimension·fontFamily…) · `$description`.

- **엔진**: `dtcg_validate` 가 $value/$type/$description·참조 무결성·**계층 규율**(semantic
  은 primitive 참조여야, 직접 hex 금지)을 강제. weg 인스턴스는 2계층(primitive→semantic).

## 3. P2 — 컴포넌트 구축 (Atomic)

Atom→Molecule→Organism→Template→Page. 각 컴포넌트 필수 정의: Variant·Size·**State
(default/hover/active/disabled/loading)**·Property·Slot·접근성(role·aria·키보드·명암비).
구축 우선순위: ① Button·Input·Typography → ② Select·Checkbox·Radio → ③ Modal·Toast·
Tooltip → ④ Table·Card·Tabs → ⑤ Nav·Layout.

- **엔진**: 본 엔진은 툴링만 보유 — 컴포넌트는 소비 표면(`web_app`·`viz`)에 구현. State
  매핑(idle/loading/success/error)은 a11y 페어로 명암비 검증된 색만 사용.

## 4. P3 — 연동·자동화 (Design-to-Code)

토큰 파이프라인: 편집 → Git(SSoT JSON) → 변환(Style Dictionary 류) → CI 검증 → Storybook.
출력 플랫폼: Web(CSS var)·iOS(Swift)·Android(XML)·RN(JS object).

- **엔진**: `token_gen` 이 변환 단계. `design-tokens.json` → `tokens.css`(HSL 채널,
  라이트 우선 + `[data-theme=dark]`), `--check` 멱등(CI 게이트). 멀티 출력은 `RENDERERS`
  레지스트리로 확장(현재 CSS; iOS/Android/RN 추가 지점).

## 5. P4 — DESIGN.md 작성

코드 저장소 루트의 평문 MD — 사람과 AI(LLM)가 함께 읽는 단일 참조. **표준 7섹션**:
Principles · Tokens · Components · Patterns · Accessibility · Do/Don't · Voice&Tone (+Governance).

작성 원칙: 명시적 값(색 이름❌→`#hex`/토큰✅)·이유 서술·예시 코드·금지 명시·기계 가독성.

- **엔진**: `scaffold` 가 표준 7섹션 골격을 생성하고, 토큰 JSON 이 주어지면 §Tokens·
  §Accessibility 표를 데이터에서 자동 채운다.

## 6. P5 — 거버넌스

모델: 중앙형(대기업)·연합형(중·대규모)·커뮤니티형(소규모). 운영 요소: 기여 모델·리뷰
워크플로(RACI)·버전(semver·changelog·deprecation)·채택 측정(사용률·override 비율).

- **엔진**: `governance` 가 `$meta.version` semver(D-G01) 강제 + 채택 지표 헬퍼
  (표면 스캔: 토큰 사용 vs 하드코딩 비율).

## 7. PM 연계 — D계층 참조 게이트

"스펙은 D, 룩은 DS." D계층 화면설계서는 색/사이즈를 **직접 기재하지 않고** DS 토큰·
컴포넌트를 *이름으로* 참조한다(시각 스펙 재기재 금지). revamp 의 SSoT 중복방지(C 가 B를
재기재 않고 참조)와 동형.

- **엔진**: `ref_gate` 가 hex(D-R01)·px/rem(D-R02) 직기재 금지, 색 이름 직기재(D-R03)
  FIX 권고, 토큰/컴포넌트 참조 카운트(D-R04) 채택 신호. 코드펜스·Don't 예시는 스킵.

## 8. 단계 전환 기준 (Gate)

| 전환 | 조건 |
|---|---|
| P1→P2 | 토큰 계층·Foundation 확정 (DTCG 게이트 PASS) |
| P2→P3 | 핵심 컴포넌트 5~10개 |
| P3→P4 | 토큰 파이프라인 `--check` 멱등 |
| P4→P5 | DESIGN.md 가동 |
| 운영 | 채택률 안정·거버넌스 작동 (a11y 감사 PASS·하드코딩 0 지향) |
