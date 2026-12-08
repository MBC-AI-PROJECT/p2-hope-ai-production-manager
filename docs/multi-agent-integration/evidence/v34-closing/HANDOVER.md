# V3.4 집중 E2E 마감 — 담당자 전달용

2026-12-08 KST. 사용자 확정: **전달용 패치만 준비**. 제품 코드 반영·서비스 재시작·Commit·Push 없음.
15:00 DEVELOPMENT FREEZE. 미반영 항목은 이월하며 동결 시각을 자동 적용 권한으로 해석하지 않는다.

## 현재 확인된 사실

- B04/B17/B21 GET 재조회: PRJ-001 `estimating`, revision 4, 견적 4,912,600원, 견적 문서 `draft`, 내부 Approval `approved`.
- 프로젝트·견적·승인 객체 모두 기존 v31 보존 기록과 일치. Approval의 project/target/version/hash가 견적과 일치.
- B20은 승인 결정 쓰기 API이며 재실행하지 않았다. 기존 B20 결과는 B21 GET으로 조회했다.
- 기존 8010 run의 `/result`를 5173 프록시로 GET하여 HTTP 200 및 `REVIEW_REQUIRED`를 확인했다. 새 run을 만들지 않았다.
- 실제 공개 응답에는 `diagnostic_handoff`가 없다. 내부 `last_result.flow`를 브라우저 응답으로 간주하면 안 된다.
- 기존 Validation·제작계획을 다시 실행하거나 변경하지 않았다. 현재 진단은 과거 계획·정책·B18 자료를 재사용한다.

## 원인 및 최소 패치

### A. Frontend 담당 강신영님 검토 — frontend-review.patch

| 파일 | 변경 목적 |
|---|---|
| `frontend/src/shared/ui/Header.tsx` | 실제 등록된 Reader Preflight 경로를 제목 사전에 추가. 해당 연결 화면만 INTEGRATION DEMO로 분류. 다른 UI MOCK 유지 |
| `frontend/src/shared/api/agentPreflightApi.ts` | 고정 PRJ-001 B21 GET, 기존 승인 ID·target/version/hash/Validation 결합 확인, 미완료 페이지/중복/불일치 거절. 선택적 Handoff 응답 검증 |
| `frontend/vite.config.ts` | 기존 읽기 프록시에 정확히 일치하는 B21 GET 경로만 허용. 서버 측 기존 Reader 자격증명 사용, 브라우저 Token 없음 |
| `frontend/src/features/agentLog/ReaderPreflightPage.tsx` | 견적 문서 상태와 내부 Approval을 별도 표시. 조회 실패는 미확인으로 표시. 현재 run에 Handoff 응답이 없으면 미제공 표시 |

`Page not found`는 Router 404가 아니라 Header 제목 매핑 누락이다. `router.tsx`의 기존 미커밋 라우트는 수정할 필요가 없다.

### B. Agent 담당 검토 — agent-projection-review.patch

| 파일 | 변경 목적 |
|---|---|
| `agent-service/integration/service_final_readonly.py` | 이미 실행한 읽기 전용 flow 결과에서 단계별 상태만 executor 반환값으로 전달 |
| `agent-service/integration/service.py` | allowlist를 통과한 진단 필드만 해당 run의 workspace에 추가 투영 |

새 Agent·새 업무 실행 경로를 만들지 않는다. Backend 및 공통 OpenAPI를 수정하지 않는다. 로컬 `/result` 확장 필드 후보로 별도 담당 검토가 필요하다. 기존 승인 여부를 facade의 `human_approval.approved=false`로 덮어쓰지 않는다. 전역 `last_result`를 다른 run에 붙이지 않는다.

표시할 의미는 **PM integration_fixture → 로컬 Verification 진단 → Negotiator 읽기 전용 인계 준비 → Finance 후보 준비**이다. 7개 live Agent의 업무 완료, 고객 수락, 계약·청구·결제 완료로 표현하지 않는다. 과거 자료의 PASS를 현재 8010 응답에 대입하지 않는다. 이미 생성된 run은 패치 반영만으로 새 필드를 얻지 않는다.

## 검증 결과와 적용 조건

- 후보 파일 overlay로 기존 app/node TypeScript 설정 모두 검사 통과. 실제 제품 파일을 교체하지 않고 `noEmit` 사용.
- 승인 누락·중복·페이지 미완료·project/target/type/version/hash/Validation 불일치 거절 검사 통과.
- Handoff 범위·읽기 전용 조건·상태 enum 검사, 필드 미제공 처리 통과.
- Agent 순수 투영 함수: 추가 원본 payload 제거, 잘못된 필드 거절, bool을 호출 횟수로 받지 않는 검사 통과. 서비스 실행 검증이 아님.
- 두 패치 모두 현재 working tree에 `git apply --check --ignore-space-change` 통과. 일부 미추적 원본의 CRLF 때문에 일반 `--check`는 실패했으며 실제 적용하지 않았다.
- `patch-base-sha256.json`은 기존 미커밋 파일 내용 기준이다. 담당자 변경이 생기면 자동 적용하지 말고 다시 비교해야 한다.
- 전체 QA·설치·Migration·Seed·DB 변경·Analytics Flag/Token 활성화는 수행하지 않았다.

## 담당자 반영 후에만 진행할 집중 E2E

1. 담당자 합의 후 변경 파일과 패치 기준 hash를 비교하고 필요한 부분만 반영.
2. 기존 Backend V0.15를 유지. Frontend 프록시 및 8010 응답 변경 반영은 각 담당자가 기존 인증·scope 설정을 보존해 처리. 현재 서비스는 본 작업에서 재시작하지 않음.
3. 허용된 Frontend 전용 Chrome 창에서 Reader Preflight 제목과 INTEGRATION DEMO 표시 확인.
4. B17 조회 `draft / 4,912,600원`과 B21 조회 `approved`가 별도 표시되는지 확인. B20 요청·승인 버튼은 누르지 않음.
5. 기존 결과 GET으로 Handoff 미제공 표시 확인. 새 필드의 실제 8010 검증은 담당자가 허용한 읽기 전용 진단 run에 한정. 부족한 응답을 과거/합성 데이터로 대체 금지.
6. PM 모드·입력 재사용·각 단계 상태·업무 쓰기 없음·고객 수락 없음 표시를 확인. Finance `CANDIDATE_ONLY`를 업무 완료로 표시하지 않음.
7. 기존 6개 캡처를 덮어쓰지 않고 별도 `v34-final-captures/`에 보안 캡처 저장. 주소창·프로필·북마크·내부 ID/hash/Token 제외.

**현재 상태:** 패치 준비 및 집중 정적 검사 완료. 담당자 반영, 수정 후 브라우저 E2E, 최종 캡처는 미실행/대기. 기존 브라우저 부분 통과 결과와 6개 캡처는 유효한 이전 증거로 보존.

## V3.3 최신 Main 정적 호환성

로컬 Git 객체의 Main `4b09f114a77931dd5e5a3f3b1cda16464378aee1` / Integration `f4f1d1108175e0438605cd47476539c2efd5c86f` 비교:

- V0.15 → V0.16: 기존 40개 경로 및 155개 공통 Schema 변경/삭제 0. 신규 Analytics 경로 2.
- Integration V0.14 → Main V0.16: 기존 38개 경로 및 150개 공통 Schema 변경/삭제 0.
- Merge base `31f0501d5ec910eb5283b518d8107d46458c52c9`, 고유 commit Main 7 / Integration 2, 공통 변경 파일 README.md.
- PR #7 MERGED 및 Main CI #15 SUCCESS는 중앙 Chat 독립 검증 전달 사항으로 기록. 본 작업에서 GitHub CI 재실행하지 않음.
- Backend 담당자 245 PASS·격리 복원은 **별도 환경 보고**. 현 V0.15 환경 결과나 V0.16 실행 성공으로 기록하지 않음.

근거: `static-compatibility.json`, `fresh-readonly-summary.json`, `existing-8010-response-summary.json`, `focused-check-results.json`, `projection-check-results.json`.
