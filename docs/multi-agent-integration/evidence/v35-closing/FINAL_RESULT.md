# V3.5 최종 결과 — 발표 버전 고정

2026-12-08 KST. 강신영님 Frontend 협의 완료를 사용자가 확인한 뒤 준비된 최소 패치를 반영했다. 신규 기능 개발은 종료한다. **15:00 DEVELOPMENT FREEZE** 대상은 이 검증 결과와 최종 source hash manifest로 고정한다. Stage·Commit·Push는 승인 대기다.

## 실제 반영 파일

| 파일 | 변경 |
|---|---|
| frontend/src/shared/ui/Header.tsx | Reader Preflight 제목 매핑, 해당 화면 INTEGRATION DEMO 표시 |
| frontend/src/shared/api/agentPreflightApi.ts | B21 기존 승인 조회·문서 결합 검증, Handoff 응답 allowlist |
| frontend/vite.config.ts | 고정 PRJ-001 B21 GET만 기존 서버 측 Reader 프록시로 허용 |
| frontend/src/features/agentLog/ReaderPreflightPage.tsx | 문서 draft와 Approval approved 분리, 실제 현재 run Handoff 표시 |
| agent-service/integration/service_final_readonly.py | 해당 진단 flow의 상태를 executor 반환값으로 전달 |
| agent-service/integration/service.py | 허용된 진단 필드를 해당 run.workspace에 투영 |

기존 router/AgentLogPage/preflight 프록시·scope의 V3.2 로컬 변경도 최종 게시 대상에 포함한다. 원래 변경은 덮어쓰지 않았다. 패치는 기준 SHA-256 일치 확인 후 적용했으며 새로운 API·Agent·Backend 업무 로직은 만들지 않았다.

## 수행 검증

- Frontend `npm.cmd run build`: exit 0. `tsc -b && vite build`, Vite 8.4.1, 2,293 modules. 실행 설정 `P2_PREFLIGHT_SCOPE_MODE=final_readonly`, `P2_ENABLE_PROJECT_READ=1`.
- 적용된 factory → 기존 `/result` 직렬화 집중 검증: PASS. 기존 저장 DTO와 MockTransport를 이용한 메모리 검증이며 실제 네트워크/DB 검증과 구분한다.
- 기존 확인된 Agent 8010 / Frontend 5173만 재시작했다. Backend 8000 PID 33228 유지. 인증값은 프로세스에만 전달하고 저장하지 않았다. 이전 process-local run은 재시작 후 사용할 수 없지만 저장된 V3.2/V3.4 증거를 보존했다.
- 허용된 `frontend - Chrome` 전용 창만 조작. 실제 메뉴 → Reader Preflight → 읽기 전용 진단 1회 → B21 GET → B17 GET 흐름을 확인했다.
- Header `Reader Preflight`, 환경 `INTEGRATION DEMO`, 실제 견적 **4,912,600원 / draft**, 별도 내부 Approval **approved / version 1** 표시 확인.
- 현재 8010 응답으로 **PM integration_fixture → Verification PASS → Negotiator PREPARED_READ_ONLY → Finance CANDIDATE_ONLY** 표시 확인. 기존 합성 시연 목록은 그대로 UI MOCK이며 실제 결과로 교체하지 않았다.
- 12:59 KST 화면 run을 GET으로 재조회: HTTP 200, 화면과 동일한 Handoff. B04/B17/B21 결과는 보존된 프로젝트·견적·승인 객체와 일치. 새 업무 쓰기·B20 재실행 없음.
- 기존 캡처 6장은 SHA-256 일치. 보안 처리한 수정 화면 4장을 추가 저장했다. 원본 픽셀 crop이며 생성형 이미지/값 재작성 없음. 주소창·프로필·북마크·문서ID/hash/run ID/idempotency key 제외. 임시 비보안 원본 삭제.

## 남은 제한

전체 **7-Agent Live 업무 E2E는 REVIEW_REQUIRED**다. 현재 연결은 fresh GET 기준 확인 후 local snapshot replay이며 PM 공개 live Executor/영속 Run/Event를 구현한 것이 아니다. Verification PASS는 과거 제작계획·정책·B18 자료 기반 로컬 진단이고 최신 B18 재실행을 입증하지 않는다. 내부 B20 승인과 고객 수락은 별개다. Negotiator/Finance 결과는 준비/후보이며 계약·입금·납품수락·청구·결제 완료가 아니다.

G02 `failed / human_review_boundary`는 서비스의 검토 경계 표기이며 result `REVIEW_REQUIRED`와 함께 설명한다. 원자적 DB 스냅샷 검증은 아니다. Runtime은 process-local이므로 재시작 시 기존 run을 복구하지 못한다. Vite 읽기 프록시는 로컬 개발 서버 기능이며 production dist 자체가 Backend 프록시를 제공하지 않는다. 기존 독립 Negotiator/Finance source checkout 의존을 유지한다.

Backend V0.15 유지, Analytics Flag/Token 비활성. V0.16 정적 API 호환성 결과와 Backend 담당자 별도 환경 245 PASS/격리 복원은 현 환경 실행 성공으로 합산하지 않는다. 기존 전체 QA·설치·Migration·Seed·공동 DB 변경·미승인 Git 작업을 수행하지 않았다.

## 최종 캡처

1. `01-reader-title-and-scope.png`: 수정 제목·환경·읽기 전용 범위.
2. `02-actual-estimate-total.png`: 실제 B17 총액.
3. `03-draft-approved-and-handoff.png`: 문서 draft, 내부 approved, 실제 run Handoff 및 제한.
4. `04-review-required-boundary.png`: REVIEW_REQUIRED와 업무 쓰기/승인 실행 없음.

기존 17번 88 Test ID Matrix는 재집계하지 않는다. 이번 집중 UI 검증 통과를 전체 제품 Release 또는 전체7-Agent live PASS로 승격하지 않는다.


## V3.6 최종 추가 — 2026-12-08

목적: 승인된 FE-FIX-01~03 마감 및 공식 FE-R 매핑. 기존 6개 최소 패치와 미커밋 변경을 보존했고 추가 제품 수정은 없다. 원인/수정: Header route 매핑 누락, 문서/Approval 상태 혼용 및 run 응답 Projection 누락을 기존 패치로 해결했다. 실제 시험: 공식 FE-R PASS11, REVIEW_REQUIRED2(04/05 브라우저 오류 렌더링 미검증); 격리 proxy 오류2건 PASS, Lint exit0, 동일소스 Build PASS 재사용. 재현/Expected/Observed/Evidence는 FE_R01_13_FINAL.md에 기록했다. 기존 디자인·PRJ-001·견적v1/4,912,600원/hash/B20 및 기존6캡처 보존. 전체7-Agent live REVIEW_REQUIRED, 새 B18/업무 쓰기/유료LLM 없음. Runtime5173/8000/8010 유지. Stage/Commit/Push는 미실행, 별도 승인 대기.
