# Estimator V0.1 Implementation Plan

**Goal:** 제공된 MASTER DEVELOPMENT INSTRUCTION V0.2의 Phase A 오프라인 구현·검증·문서화.

**Architecture:** Producer 공식 원본 Schema를 읽기 전용 재사용한다. 미합의 정책이 필수인 실제 ProducerOutput은 중단한다. 별도 SYNTHETIC RAW fixture는 동일 Option/TaskItem 구조를 사용하고, 내부 Plan Review Gate 이후 엄격한 V0.7 wire 요청을 Fake Backend에 전달한다. 금액 계산 엔진과 HTTP/LLM 실행 경로는 만들지 않는다.

**Tech Stack:** 기존 Python 3.12.10, jsonschema 4.25.1, unittest, 표준 라이브러리. 신규 설치 없음.

**Spec:** 사용자 첨부 MASTER DEVELOPMENT INSTRUCTION V0.2 (2026-12-03), 로컬 AGENTS.md 및 agent-service/estimator/references 원본.

## 기준 및 결정 기록

- AI Base: 290525d572d3b1d772cf35f416984629aa52fec4. 이미 존재하는 깨끗한 feature/ai-estimator-agent Worktree 사용. merge/rebase/commit/push 금지.
- Backend: 9d59533b344778234f917ec58987f4b2e9a74ad9. OpenAPI handoff 0.7-candidate / info.version 0.3 / envelope 1.1.
- 현재 AI Base에는 .gitkeep만 있다. Communication 9f08282의 BackendAdapter/Harness는 B04/B06와 Communication 전용 schema에 결합. import를 위해 타 브랜치를 병합하거나 미커밋 코드를 복제하지 않는다.
- Producer Schema는 contingency와 producer_fee를 pending_review로 고정한다. 정상 테스트를 위해 이를 변조하지 않는다. 별도 RAW fixture임을 모든 결과에 표시하며 원본 Producer P01의 중단을 별도 검증한다.
- 내부 review record와 hash는 합성 테스트용이며 Backend 승인·인증을 대체하지 않는다. review fixture는 작성 시점에만 생성해 저장하고 runtime은 읽기만 한다.
- pricing_date는 Backend의 한국 현재 날짜 규칙. Mock은 명시적 고정 날짜 2026-12-02. 촬영일과 별개.
- 문서는 로컬 저장까지만. Drive 업로드 및 공동 승인 미수행.

## 구현 순서

- [x] 원본 계약·정책·단가를 보존하고 provenance/hash 기록.
- [x] EST-T01~19 및 추가 경계 테스트 작성, 구현 전 실패 확인.
- [x] contracts: 원본 JSON Schema와 strict integer, 중복 키 및 형식 검증.
- [x] workflow: 옵션/필수 비용 매핑, review binding, 날짜·단가·정책·장비 검증, fail-closed 결과.
- [x] Fake Backend: B13/B14/B15 allowlist, 요청/응답 원본, idempotency, Spy, 고정 응답만. B15 오류 재시도 없음.
- [x] 6개 CLI 데모 및 실제 request/response/call-count evidence 저장.
- [x] 전체 오프라인 unittest 실행, 결과·한계·인계 문서 작성.

## Review Focus

1. 같은 revision이라도 이메일/요구/계획 변경은 review 무효. 상태 전이만으로 revision 증가 시 content 동일 여부 구분.
2. bool/float/문자열 숫자 및 중복 JSON 키를 수락하지 않는다.
3. 필수 비용 누락, 같은 항목 중복 매핑, 다른 옵션의 item_ref를 거부한다.
4. 잘못된 성공 응답/다른 프로젝트/기존 version/hash 재사용은 성공으로 보고하지 않는다.
5. 불명확한 쓰기 오류 및 stale version은 재시도·대체 B14 없이 중단한다.

독립 구현을 요청한 사용자 지침에 따라 이 세션에서 순차 실행한다. 팀의 최종 계약 승인이나 전체 DONE으로 해석하지 않는다.
