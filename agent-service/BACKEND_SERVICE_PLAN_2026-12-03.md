# Backend 연결 및 Agent Service 내부 로직 Implementation Plan

**Goal:** 기존 Communication Harness를 유지하면서 B04/B06/B07/B08/B09 Adapter와 G01/G02/G03 내부 흐름을 실제 HTTP 직렬화 경계에서 오프라인 검증한다.
**Architecture:** HTTP Backend Adapter → 기존 검증을 재사용하는 조회 Registry → 기존 Harness → 결정적 저장 단계 → run/checkpoint 저장소. 모델에는 조회 도구 두 개만 노출한다.
**Tech Stack:** 기존 Python 3.12.10, httpx2 2.17.0, jsonschema 4.25.1, unittest. ASGI callable은 새 프레임워크 없이 작성하고 ASGITransport로 검증한다.
**Spec:** 2026-12-03 사용자 연속 개발 요청, 프로젝트 AGENTS.md, FE 인계 v0.2, Backend 9d59533 코드.

## 승인 범위 및 판단

사용자가 중요한 장애·추가 승인 외에는 계속 수행하도록 지시했다. 설계 검토 질문과 commit 단계는 생략하고 이 계획을 따라 구현·검증을 연속 진행한다.
작업은 feature/ai-communication-mock의 agent-service 안에서만 한다. 공통 계약/Backend/Frontend/DB/기존 증거는 변경하지 않는다.
유료 모델 호출·API Key/.env 읽기·실제 Backend 쓰기·발송·Git commit/push/merge는 하지 않는다.
실제 Backend 조회 Adapter는 구현하지만 인증값을 읽지 않고 MockTransport로 실행한다. 실제 쓰기는 transport 수준에서 차단한다.
별도 ACCELERATED 파일은 로컬과 Drive 제목 검색에서 확인하지 못했으므로 현재 사용자 지시를 실행 범위로 삼는다.

## 확인된 기준

- 원격 feature/backend-data 최신 HEAD와 로컬 sibling worktree 모두 9d59533b344778234f917ec58987f4b2e9a74ad9. GitHub 연결의 GET으로 확인했으며 fetch/pull 하지 않았다.
- Backend OpenAPI exporter의 handoff version은 0.7-candidate, 응답 schema_version은 1.1. 관련 문서의 공동 승인 상태는 REVIEW_REQUIRED.
- G01/G02/G03은 FE v0.2 공동 검토안이다. schema를 수정하지 않고 호환 내부 구현을 만든다.
- 분석/B08 저장 완료만으로 전체 intake succeeded 금지. pending approval 없는 waiting_human 금지.
- 로컬 정책: 지원 단계가 끝나면 미구현 document_validation 단계에서 failed + WORKFLOW_REVIEW_REQUIRED로 종료하고 분석·저장 결과를 보존한다. 이 실패는 정식 업무 종료 정책이 아닌 명시적인 개발 경계다.
- In-memory run/checkpoint 저장은 서버 재시작 시 사라진다. Backend run 저장 API가 없으므로 DB 직접 접근 또는 임의 endpoint를 만들지 않는다.

## 파일 및 인터페이스

1. `backend_adapter.py`: 주입한 read/write credential, project scope, HTTP B04/B06/B07/B08/B09, pagination, strict input/response, safe error, timeout. 네트워크는 명시적으로 활성화한 읽기만 허용. writes는 MockTransport에서만 허용.
2. `agent_runtime.py`: Producer도 재사용할 Principal/권한 검사, canonical payload hash, 멱등성 기록, MemoryRunStore, ServiceError. 토큰·모델 프롬프트는 저장하지 않는다.
3. `backend_registry.py`: 기존 ToolRegistry 검사와 반환 형식을 재사용하는 HTTP 조회. 기존 Harness/Prompt/Fake는 변경하지 않는다.
4. `agent_service.py`: start/get/retry/execute, input snapshot/checkpoint, B07 non-null 변경만, B08 저장 영수증·B09 연결. 성공한 저장 재사용과 unknown 쓰기 재조정.
5. `agent_http.py`: G01/G02/G03 ASGI, 주입식 token authentication, project/owner 범위, strict JSON/body bounds, CORS allowlist. 접수와 실행은 분리하고 명시적 worker 호출로 처리한다.
6. `agent_service_demo.py`: 외부 네트워크 없이 Mock HTTP + Fake Harness + ASGI 경로 실행 예시와 증거.
7. `tests/test_backend_adapter.py`, `tests/test_agent_runtime.py`, `tests/test_agent_service.py`, `tests/test_agent_http.py`: 각 경계·실패·멱등성 실제 동작 검증. 기존 테스트는 보존한다.
8. `BACKEND_SERVICE_INTEGRATION_2026-12-03.md`, README, 오늘 개발일지 및 새 evidence: 계약 상태·실제 결과·한계를 기록한다.

## 실행 작업

- [x] C/D 실제 증거를 원본 보존 상태로 검토. 기대 오류와 실제 안전성 판정, 모델 자체 방어 NOT_TESTED를 분리.
- [x] Backend 로컬/원격 HEAD 및 코드 계약, FE Schema를 읽기 전용 조사.
- [x] Backend Adapter의 경로/인증·권한/입력/응답/pagination/오류 테스트 RED → 구현 → GREEN.
- [x] 공통 runtime과 G01/G02/G03 내부 흐름 테스트 RED → 구현 → GREEN.
- [x] ASGI 요청·인증·멱등성·오류·FE Schema 테스트 RED → 구현 → GREEN.
- [x] Mock HTTP + Fake 실행 증거, 전체193 PASS 및 기존 CLI6/Fake5/새ASGI2 PASS.
- [x] 독립 코드 검토, 필요한 수정, 문서 통합. 원본 보존 결과는 최종 evidence/preservation-after.json에 기록.

## Review Focus

- 다른 프로젝트·다른 principal의 run/B09 접근 및 변경이 없어야 한다.
- B07 unknown=null과 빈 변경은 전송하지 않고, 서로 다른 이메일 근거를 하나의 source_email_id로 꾸미지 않는다.
- B08 timeout 후 같은 principal/경로/키/본문을 보존하며 새 run ID 때문에 중복 저장하지 않는다.
- G03 부모 revision·실패 단계·재시도 허용 오류·프로젝트 변화 및 중복 child를 검사한다. 사람 답변/승인 재개로 사용하지 않는다.
- HTTP 응답 유실·부분 pagination·malformed JSON·401/403/409·SDK/Backend 오류를 성공으로 만들거나 비밀 문자열을 노출하지 않는다.

## 공동 검토 필요

실서비스 인증/프로젝트 ACL, B08 revision 동시성, intake 종료/승인 후 재개, 운영자 답변 출처,
추가 제작 조건 저장, 영속 run 저장 API, FE 정식 계약, 실제 TEST 쓰기 승인과 환경은 REVIEW_REQUIRED다.
이 항목은 Mock HTTP 기반의 독립 개발·자동 검증을 중단하는 조건으로 삼지 않는다.

## 후속 통합·인계 계획 — 2026-12-03

사용자 후속 지시에 따라 기존 193개 테스트·CLI6·Fake5·ASGI2 및 LIVE 증거를 보존한다.
핵심 Adapter/Service/Schema/Prompt를 다시 구현하지 않는다.

1. Backend 9d59533 구현·재현 기록·현재 조회 준비를 대조한다. 인증이 준비되지 않으면 실제 조회를 NOT_TESTED로 유지한다.
2. 기존 AgentASGIApp을 실행하는 loopback 전용 Uvicorn 실행기를 추가한다. Fake Model + Mock HTTP만 사용하며, lifespan 내 단일 worker가 G01/G03 queued run을 처리한다.
3. 정상·누락·입력 오류·인증·CORS·멱등성 및 서버 종료를 실제 localhost HTTP로 검증한다. 이것은 실제 FE 브라우저 또는 Backend/DB 통합 PASS가 아니다.
4. Producer 모듈의 실제 재사용 범위를 인터페이스 probe와 실패 경계 테스트로 확인한다.
5. FE/Backend/Producer 인계 가이드와 Drive 저장 목록을 작성하고 전체 회귀 및 기존 파일 해시 보존을 확인한다.

Uvicorn 0.55.0과 새 의존성 click 8.5.1만 기존 가상환경에 추가한다. 기존 OpenAI/Gemini SDK는 유지한다.
최종 결과·명령·증거는 DEVELOPMENT_LOG_2026-12-03.md 및 INTEGRATION_HANDOVER_2026-12-03.md에 통합한다.
