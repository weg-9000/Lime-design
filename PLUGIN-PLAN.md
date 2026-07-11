# orange-ds 플러그인화 계획 (내부 로드맵)

> 2026-07-11 작성. 연구 근거: DTCG 2025.10 안정판(2025-10-28 발표), Google DESIGN.md
> 오픈소스화(2026-04, Apache-2.0, 공식 lint CLI `@google/design.md`), Claude Design
> 출시(2026-04) 및 /design-sync 양방향 동기화(2026-06), Figma Dev Mode MCP
> (`get_variable_defs`), Tokens Studio 레거시 포맷의 실전 지배력.

## 포지셔닝

AI 디자인 툴(Claude Design·Stitch·v0·Figma Make)은 **생성**에 강하고 **검증**이 없다
(Stitch lint는 명암비만). 본 엔진은 검증에 강하고 생성·연동이 없었다. 플러그인의
가치 = **생성 툴과 검증 엔진 사이의 다리**: 어떤 툴이 만든 테마든 DTCG SSoT로
수렴시키고, WCAG fail-closed 게이트를 통과한 것만 소비 표면(웹앱·Claude Design·
테넌트)으로 내보낸다.

```
 Stitch DESIGN.md ─┐                        ┌─→ tokens.css → web_app/viz vendoring
 Figma variables ──┤→ /ds-import → DTCG SSoT ──→ /ds-gate(WCAG·DTCG·거버넌스)
 Tokens Studio ────┘         (DESIGN/)      └─→ /ds-push → Claude Design 번들
                                            └─→ tenants/{id} fail-closed 프로비저닝(CP)
```

## Phase A — 플러그인 골격 (본 커밋, 엔진 무수정)

- [x] `.claude-plugin/plugin.json` + `marketplace.json` (orange-pm 스키마 준용, v0.1.0)
- [x] `CONNECTORS.md` — capability 프로토콜: `design-canvas`(DesignSync→Claude Design),
      `ui-gen`(Stitch MCP), `design-file`(Figma MCP), 전부 미연결 시 로컬 파일 경로
- [x] `templates/starter.tokens.json` — 중립 팔레트, 기본 프로파일 a11y_pairs의
      시맨틱 명칭 전부 포함, 엔진 검증 통과 확인
- [x] `templates/design.profile.template.yml` — 인스턴스 프로파일 (weg 기본값 오버라이드)
- [x] 스킬 5종: `/ds-init` `/ds-gen` `/ds-gate` `/ds-import` `/ds-push`
- 원칙: 엔진 `.py`는 이 단계에서 한 줄도 수정하지 않는다 (순수 추가)

## Phase B — 결정론 인터롭 모듈 (엔진 확장, 룰 컨벤션 준수)

새 모듈은 `_meta/design_rules/` 컨벤션(stdlib·프로파일 주도·Finding 계약·verify.py
테스트) 그대로 따른다.

1. `interop/design_md.py` — Google DESIGN.md ⇄ DTCG 결정론 변환
   - ingest: YAML front matter(colors/typography/rounded/spacing/components,
     `{path.to.token}` 참조) → 엔진 SSoT 형태. `/ds-import`의 LLM 매핑을 대체.
   - render: DTCG → DESIGN.md (8섹션 + YAML) — Stitch가 우리 토큰을 소비하는 입력.
   - 검증 상호운용: `npx @google/design.md lint` 결과(JSON)와 우리 a11y 감사 비교
     스모크.
2. `interop/tokens_studio.py` — 레거시 `value/type` 포맷 read 지원.
3. `dtcg_validate` 확장 — **DTCG 2025.10 read 호환**: 구조화 color 객체
   (colorSpace/components/hex fallback)·dimension 객체 `{value,unit}`를 읽고
   내부 hex/문자열로 정규화. 구형(hex 문자열)은 계속 지원. `$deprecated` 인식.
4. `emit/llms_txt.py` — DESIGN.md + 토큰에서 llms.txt 생성 (AI 에이전트 노출 표면,
   Nuxt UI/Ant Design 패턴).
5. `scripts/build_claude_bundle.py` — `/ds-push` Step 2의 결정론화
   (styles.css @import 클로저·guidelines 분할·빈 _ds_bundle.js).
6. `verify.py` Windows cp949 크래시 수정 — 다른 CLI와 동일한 UTF-8 stdout 가드 추가.
7. `hooks/hooks.json` — PostToolUse(`DESIGN/design-tokens.json` 편집) →
   `gen_tokens --check` 권고, SessionStart → 게이트 상태 요약.

## Phase C — 확장

1. `/ds-tokens` (P1, effort high) — 팔레트/시맨틱 설계 보조(Opus) + 즉시 게이트.
2. `/ds-doc` (P4) — DESIGN.md 섹션 서술 채움. `/ds-tenant` `/ds-adopt` 대화형.
3. **MCP 서버 노출** — get-token/audit-contrast/list-components (shadcn registry
   MCP 모델). ENGINE.md §5의 open-design 벤치마크 후속.
4. Stitch 왕복: `/ds-screens` — 우리 DESIGN.md를 Stitch에 공급해 화면 생성
   (`ui-gen` capability), 산출 HTML/CSS를 D-S01 표면 게이트로 재검증.
5. React 컴포넌트 프리뷰 경로(@dsCard 카드) — Claude Design 컴포넌트-포함 번들.
6. 마켓플레이스 공개: README 영어 재작성, bump_version 스크립트, CI(verify.py).
7. DTCG Resolver Module(테마/모드) — preview draft 안정화 후 experimental 플래그로.

## 리스크 / 미확정

- **DesignSync 번들 계약은 비공식** (시스템 프롬프트 추출본 기반) — 버전업에 따라
  변경 가능. `/ds-push`는 계약 변경에 대비해 built-in `/design-sync` 우선 정책.
- Stitch MCP 툴 목록은 2차 출처 — 실제 연결 시 스키마를 읽고 사용(하드코딩 금지).
- 기본 프로파일(DEFAULT_PROFILE)은 여전히 weg 인스턴스 값 — Phase B에서 중립화
  여부 결정(테스트 45개가 weg 기본값에 의존하므로 신중히; 현재는 인스턴스
  프로파일 오버라이드로 충분).
- a11y 감사는 light 테마만 — dark 감사는 엔진 로드맵.

## 불가침

- **orange-pm 리포는 수정하지 않는다** (사용자 확정). 연계는 훗날 queue 파일
  계약으로만.
- weg-9000-docs/DESIGN 데이터·weg-9000-viz neutral 토큰·drift 테스트 불가침
  (ENGINE.md 기존 원칙).
- revamp는 orange-pm의 상류 데이터 생산자로 별도 존속 — 본 플러그인과 무관.
