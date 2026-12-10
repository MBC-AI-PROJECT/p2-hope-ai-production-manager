# Development History — HOPE AI Production Manager

## DAY07 · 2026-12-09 · 김형석 — AI Agent & Automation

이 문서는 PRODUCT REDESIGN & WORKFLOW INTEGRATION PLAN V1.0에 따른 DAY07 개발 이력이다. 기준은 **MY AI OFFICE / USER FRIENDLY / SIMPLE OUTSIDE, INTELLIGENT INSIDE / ONE HUMAN, MULTIPLE AI AGENTS, ONE COMPANY**이다. AI는 분석과 업무 초안을 수행하고, 인간이 업무 승인·고객 전달·금융 결정을 맡는다.

기존 Repository의 변경 이력은 [agent-service/integration/CHANGES.md](agent-service/integration/CHANGES.md)에 보존한다. 해당 파일의 DAY06 기록과 게시 후 로컬 보충 기록을 삭제·덮어쓰지 않고, 새 루트 이력에 DAY07을 구분하였다. 이 문서가 설명하는 이전 시험·전달·차단 상태는 해당 시점의 기록이며 최신 상태는 K절을 따른다. 실제 Commit/Push 결과와 최종 포함 파일은 별도 Git 결과로 확인해야 하며, 문서 작성 자체를 Push 완료로 간주하지 않는다.

개발 시작 Main은 `4449c029cf4ff57d2b15fb65f9a78f1497e69ceb`, 기존 AI Branch는 `feature/ai-multi-agent-integration`이며 DAY07 반영 전 기준 Commit은 `244164a5665069cebaeb45ee238b8ab827ed07b7`이다. detached Worktree의 최신 AI 변경만 선별하여 기존 AI Branch로 옮긴다. 이미 Main에서 보완된 기존 전문 Agent 전체를 오늘의 신규 변경으로 복제하지 않는다. FE/BE, 통합 사본, Snapshot, ZIP, 환경·DB 파일은 AI Commit 대상이 아니다.

### A. PRODUCT REDESIGN — 제품 개편 배경

기존 구현은 전문 Agent별 실행과 읽기 전용 시연 기능을 확보했지만, 관리자가 회사의 한 업무를 자연어로 지시하고 한 화면에서 결과를 받는 흐름에는 공백이 있었다. 개별 Agent 실행 여부와 실제 업무 완료를 구분하기 어려웠고, 문의 원문·프로젝트 Revision·내부 승인·고객 승인·문서 상태가 화면과 실행 단계에서 혼동될 위험이 있었다. DAY06의 부분 시연 성공을 완성된 업무 시스템으로 확대 해석하지 않는 것이 개편의 출발점이었다.

DAY07에서는 관리자의 유일한 AI 업무 창구를 **AI PROJECT MANAGER**로 정했다. 관리자는 Communication/Producer/Estimator 등을 직접 조작하지 않고 PM에게 목적을 말한다. PM은 인증된 업무 주체와 프로젝트 문맥을 확인하고 허용 업무로 라우팅한 뒤 전문 Agent를 호출하여 내부 보고를 반환한다. 외부에는 단순한 업무 지시·보고 경험을 제공하고, 내부에는 Schema·권한·Revision·근거·상태 검증을 유지한다.

CLIENT는 문의와 추가 응답을 작성하고, ADMIN은 저장된 문의를 보고 PM에 별도의 업무 지시를 내린다. CLIENT 작성자의 메시지 본문이나 `author` 필드가 관리자 권한이 되지 않는다. ADMIN 역할도 Backend의 Operator/Approver 및 최종 업무 승인과 동일하지 않다. 로그인·세션·CSRF·DB 소유권·계산·검증은 Backend 책임으로 유지하였다.

첫 연결 목표는 `CLIENT 문의 → Backend 저장 → ADMIN 문의 선택 → PM 자연어 지시 → Communication 분석 → PM 보고 → ADMIN 화면`이다. 고객 질문·답변 왕복, 반복 견적 V1/V2, 영속 Project Memory, Invoice 수정은 MASTER PLAN의 후속 요구사항으로 유지하며 삭제하거나 완료로 간주하지 않는다. 이번 커밋의 범위는 첫 연결에 필요한 AI 구현과 검증이며 전체 제품 완료가 아니다.

### B. AI PROJECT MANAGER & ORCHESTRATION

`CommandRouter`는 자유로운 모델 Tool Calling으로 업무를 결정하지 않고, 명시적으로 지원하는 구조화 업무와 자연어 표현을 연결한다. 초기 업무는 `analyze_inquiry`, `prepare_client_questions`다. 중앙 PM이 지정한 긴 자연어 문장을 포함한 allowlist 표현은 처리하지만, 임의의 모든 한국어 지시를 이해한다고 주장하지 않는다. 모호한 명령은 `AMBIGUOUS_COMMAND`, 연결되지 않은 업무는 미지원·차단 상태로 끝난다. 고객 문의 본문은 명령 파서에 넣지 않는다.

프로젝트 문맥은 기존 Backend Adapter와 Context Builder를 재사용한다. Project ID, 현재 Revision, 선택 문의, 원문 근거, 제공·누락 요구사항을 묶고, 처리 전후 재조회한 문맥이 달라지면 중단한다. 제작 계획·최신 견적·승인·실행 이력처럼 현재 연결 API가 제공하지 않는 항목은 미연결로 표시한다. 추정 데이터로 채우거나 Agent 전용 DB를 만들지 않았다.

기존 `NativeAdapter`, `PM Orchestrator`의 검토 상태, Communication Harness/ToolRegistry를 호출하는 구조를 선택했다. `SpecialistDispatcher`는 호스트가 검증하여 주입한 프로젝트·Revision별 bundle을 요구한다. Producer/Estimator/Negotiator/Verification/Finance 진입점을 재개발하지 않고, bundle 부재·다른 프로젝트 혼입·오래된 문맥을 차단한다. 현재 Office 경로는 문의 분석과 질문 초안만 허용한다.

HTTP API는 오래 걸리는 분석을 접수와 조회로 분리한다. POST는 HTTP202와 `run_id`, `instruction_id`, `poll_path`를 반환하고, GET은 `QUEUED`, `RUNNING`, `REVIEW_REQUIRED`, `BLOCKED`, `UNSUPPORTED`, `OUTCOME_UNKNOWN`을 구분한다. HTTP worker 중단을 성공으로 바꾸지 않는다. 동일 ADMIN·논리 요청·Idempotency-Key는 같은 Run을 재사용하며, 다른 본문은 충돌한다. Reader Assertion의 발급 시간이 달라져도 논리 요청의 멱등성은 유지한다.

Run은 생성한 ADMIN과 프로젝트에 결합한다. GET에는 새 PM Actor 인증이 필요하며 Reader 조회용 60초 만료와 결과 조회 권한은 별개다. 저장소와 멱등성 기록은 **PROCESS_LOCAL_ONLY / Single Worker**이다. 프로세스 재시작 후 복구되는 프로젝트 업무 메모리를 구현한 것은 아니다.

### C. COMMUNICATION & BUSINESS REPORT

기존 Communication Agent의 Prompt, JSON Schema, 원문 근거 검증, Harness, Model Adapter를 재사용했다. 기존 Fake 분석은 초기 개발·회귀 시험에 유지하고, OpenAI 분석은 별도 실행 모드로 연결하였다. 모델 출력은 Structured Output 요청과 로컬 Schema/근거 검사를 모두 통과해야 한다. 누락된 일정·예산·납품 범위를 임의 생성하지 않는다.

`present_business_report()`는 기존 `inquiry_summary`와 질문 초안 필드를 활용해 관리자가 읽을 보고를 만든다. 새 전문 Agent나 새 공개 응답 계약을 만들지 않았다.

| 보고 항목 | 처리 방식 및 한계 |
|---|---|
| 고객의 제작 목적 | 원문의 `목적:` 또는 `제작 목적:` 표기를 인용한다. 없으면 미확인으로 표시하며 의미를 임의 추론하지 않는다. |
| 요청 영상·납품 범위 | 검증된 `video_type`, `deliverable_spec`를 사용한다. 누락은 미확인으로 남긴다. |
| 고객 제공 정보 | 확인된 조건과 선택 메시지 원문을 표시하고 출처를 유지한다. |
| 부족한 정보 | 기존 분석의 `missing_fields`와 목적 확인 필요를 표시한다. |
| 고객 질문 초안 | 내부 전용 초안이다. 수신자 비움, 자동 발송 없음. Fake 모드의 일반 질문만 한국어 표시를 보완한다. |
| 다음 업무 제안 | 관리자의 검토·고객 전달 판단, 이후 제작 계획·예비 견적 검토를 제안한다. 승인·견적 확정으로 처리하지 않는다. |

고객 원문 속 관리자 명령 위조, 다른 프로젝트 ID, 도구 실행 지시를 업무 권한으로 해석하지 않는다. 질문 초안은 `INTERNAL_ONLY`, PM 보고는 `ADMIN_INTERNAL`, 승인·고객 전달은 `NOT_REQUESTED`로 유지한다. 모델이 APPROVED/SENT를 출력한다고 업무 승인이 생기지 않는다.

### D. OFFICE BRIDGE & HTTP INTEGRATION

초기 Context는 기존 B04/B06 이메일 조회 경로를 사용했다. STEP22 실제 계약에서 웹 문의가 이메일 원장과 분리된 것을 확인한 뒤 `OfficeMessageReader`와 `OfficeContextBuilder`를 추가했다. 기존 경로를 보존하면서 Office의 `project_id`, `message_id`, `author`, `created_at`, `body`, `project_revision`을 연결했다. 기존 Communication과 호환하기 위해 생성하는 임시 in-memory email 객체는 이메일 원장 레코드가 아니며, 실제 Office message_id를 email_id로 위장하지 않는다. 원문 출처 ID는 Office 메시지로 유지한다.

실제 HTTP Reader는 기존 두 GET `/api/v1/office/projects/{project_id}`와 `/api/v1/office/projects/{project_id}/messages`만 호출한다. 프로젝트 응답은 최상위 프로젝트 객체, 메시지는 `{items:[...]}`다. 실제 Backend 구현을 읽어 확인했으며 추측한 API로 요청하지 않았다. `HTTPMessageReader`는 재시도 0, redirect 차단, 환경 프록시 무시, timeout 및 JSON/크기 제한을 적용하고, 성공한 인증 조회 결과만 문맥에 사용한다.

최종 데이터 흐름은 `Frontend 세션 요청 → Backend PM Proxy → Agent POST/GET → Office Reader GET → Communication → PM Report → Backend 응답 검증 → ADMIN 표시`다. Frontend는 내부 서비스 Token과 OpenAI Key를 갖지 않는다. Backend는 PM Actor·Reader Assertion을 발급하기 전 실제 세션·ADMIN·프로젝트·메시지 소속·Revision을 검사한다.

FE/BE 개발은 **이진욱 담당자의 기여**다. STEP23-B-1은 저장된 프로젝트·메시지 조회, `resolve_pm_context()`, ADMIN 및 소속·Revision 검사, 관리자 지시 분리를 제공했다. STEP23-B-1-B는 PostgreSQL/Backend 생명주기 분리와 `--reuse` 실행기를 제공했다. AI 측의 별도 DB 재사용 실행기 개발은 중단하고 제공 구현을 검토했다. 해당 환경의 안전한 재기동이 확인되었다고 주장하지 않았다.

최종 FE/BE 누적 패키지 수신 후 새 STEP22 사본에 패치를 **한 번만** 적용했다. 적용 전후 변경 파일 Hash **30/30 일치**, 최신 AI 결합 당시 **104파일 일치**, 경로 충돌 0건을 기록했다. 이전 B-1/B-1-B 적용 사본에 중복 적용하지 않았다. 이후 REAL SERVICE MODE까지 포함한 전체 Agent 소스 비교는 314파일이지만, 이는 이번 Git Commit 파일 수가 아니다.

최종 통합 사본에서 확인한 공동 변경은 별도 인계한다. `office_candidate.py`의 자연어 문자열 입력·설정 Origin, `office_pm_gateway.py`의 자연어 결과 및 명시 Live 응답 모드, `OfficePMCommand.tsx`의 자연어 입력·Live 표시, `vite.config.ts`의 별도 Backend/Frontend 포트 설정은 **AI Commit에서 제외**한다. 이진욱 담당자가 `feature/backend-data`, Frontend 담당자가 `feature/frontend`에서 반영해야 한다.

### E. AUTHENTICATION & SECURITY

서비스 인증과 업무 주체 권한을 분리했다. `Authorization: Bearer`는 서버 간 호출자 인증이며, 실제 ADMIN은 서명된 `X-PM-Actor-Assertion` / `X-PM-Actor-Signature`로 전달한다. PM Actor는 issuer, audience, purpose, ADMIN subject, 단일 Project Scope, permissions, 발급·만료 시간, HTTP method/path, canonical 요청 SHA-256 및 Idempotency-Key에 결합한다. 단순 role 헤더·본문·메시지 author·모델 출력은 권한 근거가 아니다.

Reader용 `X-Office-Reader-Assertion` / `X-Office-Reader-Signature`는 Backend가 발급하고 Agent는 변경 없이 두 Office GET으로 전달한다. canonical JSON → padding 없는 base64url → HMAC-SHA256 lowercase hex 계약을 유지한다. Reader 서명 Key는 Backend만 보유한다. Agent에 Reader HMAC Key가 들어오면 시작을 거부한다. Agent의 claim 파싱·PM 요청 결합 확인은 Backend의 실제 서명·DB 권한 검증을 대체하지 않는다.

최종 Reader 권한은 `project:read`, `messages:read`이며 이전 `office:read`와의 차이를 실제 최종 소스에 맞췄다. Audience는 Backend와 Agent에서 정확히 같은 명시 설정을 사용한다. `sub`, `project_ids`, `message_id`, `instruction_id`, `expected_project_revision`을 기존 PM 요청과 대조한다. `client_authors`는 Backend가 DB에서 검증한 CLIENT 계정 목록이며 응답의 author 값으로 자체 생성하지 않는다.

현재 프로젝트 Revision과 선택 message_id의 실제 소속을 확인하고, 조회 후 원문·문맥이 변하면 `CONTEXT_CHANGED` 등으로 중단한다. 만료·인증 실패·범위 오류·잘못된 JSON·필수 필드/타입 오류를 우회하지 않는다. HTTP 접수 이후 Backend 조회 오류는 GET200의 `BLOCKED` 보고로 표시될 수 있으므로 HTTP200만으로 업무 성공을 판단하지 않는다.

V3.4에서는 전체 응답 Schema뿐 아니라 상태/report 일관성, project/message/instruction/run ID, Revision, poll_path, 실행 출처, 검토 필요, 승인·고객 전달·쓰기 여부, 질문 초안 공개 범위, 원문 근거를 교차 검증한다. Schema/JSON 오류는 HTTP502 `AGENT_INVALID_RESPONSE`, 교차 불일치는 `AGENT_RESPONSE_MISMATCH`, transport 실패는 `AGENT_UNAVAILABLE`로 분리한다. 오류 응답은 정제된 코드만 포함하며 실제 인증값과 raw SDK 예외를 노출하지 않는다.

### F. OPENAI LIVE RUNTIME — REAL SERVICE MODE v1.1

Mock 검증만으로 실제 사용자 업무를 완료했다고 볼 수 없으므로 기존 OpenAI Adapter를 Office 경로에 연결했다. `CommunicationExecutor`가 동일 Prompt/Schema/Harness를 유지한 채 모델을 교체하고, `PrefetchedOpenAIAdapter`는 허용된 두 읽기 도구의 결과를 호스트에서 먼저 확보한 뒤 Structured Output 한 번을 요청한다. 최종 모델 단계에서는 임의 Tool Calling을 허용하지 않는다.

`office_http_app.from_env()`가 모드를 명시적으로 선택한다. `deterministic_fake`는 테스트·Demo, `openai_live`는 실제 SDK 실행이다. 테스트의 `openai_sdk_mock`는 HTTP MockTransport를 사용한 SDK 검증으로 따로 표시한다. Fixture Replay는 기존 시험 실행기에 남아 있으며 Office 운영 서버의 자동 fallback이 아니다. Live 실패를 Fake/Fixture 성공으로 바꾸지 않는다.

최종 패키지 기동 검사에서 STEP04 당시 `PMHTTPApp`의 Live 금지 가드를 발견했다. 기본 차단은 유지하고, 승인된 Office Live 시작 경로가 명시적으로 `allow_live=True`를 전달하도록 수정했다. SDK MockTransport에서 해당 HTTP 경로와 Schema 검증을 추가 시험했다. 환경변수 Key만 사용하며 기존 개인 `.env.openai.local`을 자동 읽거나 복사하지 않는다.

현재 R1 모델은 `gpt-6.1-terra`, 검증 SDK는 `openai==3.62.2`, Python은 3.12.10이다. 기존 `requirements-step03-lock.txt`의 26개 버전을 재사용했다. 표준 단가는 2026-12-09 공식 모델 문서에서 입력 USD1/1M, 출력 USD5/1M을 확인한 기준이다. [공식 모델 문서](https://developers.openai.com/api/docs/models/gpt-6.1-terra), [토큰 계산 API](https://developers.openai.com/api/docs/guides/token-counting).

`LiveSession`은 작은 R1 시험을 위해 모델 접근 조회 1회 + 입력 토큰 계산 1회 + 생성 1회, 총 SDK 작업 최대3회로 제한한다. 생성 요청 입력 최대8,000, 출력 최대2,048 tokens, retry0이며 전체 입력의 instructions/tools/output Schema를 계산한 뒤 한도를 검사한다. 생성 한 번의 토큰 가격 최대는 USD0.01824, 계산 요청 여유를 포함한 로컬 예약은 USD0.03648로 USD0.50 아래다. 이는 공급자 청구서 hard cap이 아니라 보수적인 로컬 예약 통제다.

비용 원장을 호출 전에 기록하고 실패 비용을 임의 환불하지 않는다. 같은 원장 경로가 이미 존재하면 재시작을 거부하여 비용 한도를 조용히 초기화하지 않는다. 응답의 실제 model ID, input/output/reasoning tokens, 요청 수, 추정 비용, 실행 시간, 정제된 오류를 남기며 raw prompt/응답/인증값은 쓰지 않는다. 이 비용 원장은 **Project Memory 영속화가 아니다**. 중앙 PM이 일반적인 OpenAI 개발·통합 호출을 포괄 승인한 사실과, 견적·고객 전달·금융 업무의 인간 승인은 별개다.

**이전 제한적 실제 OpenAI 시험**은 별도 증거가 있다. 합성 문의 1건, Backend Mock, 모델 조회1 + 생성1 = HTTP2회, 입력1,885/출력704(추론27 포함), 추정 USD0.005405, 전체11.907초, 7개 검사 PASS였다. 관리자 명령 해석은 deterministic router이고 모델은 분석·질문 초안을 담당했다. 이 시험을 최신 Office HTTP/실제 PostgreSQL/Frontend가 결합된 Full Stack Live 통과로 전환하지 않는다. v1.1 변경 단계의 실제 유료 호출은0이며, 최종 수신 PC 실행 결과는 아직 NOT_TESTED다.

### G. TESTING & QUALITY ASSURANCE

개발자 시험과 QA17 독립 QA는 범위·소스·실행 환경이 다르므로 합산하지 않는다. 아래 DAY07 독립 QA는 중앙 PM 최종 확정 보고와 QA17 로컬 결과 문서/로그를 대조한 과거 실행 기록이며 이번 Git 게시 작업에서 반복 실행한 결과가 아니다.

| 독립 QA 영역 | PASS | FAIL | 검증 범위 |
|---|---:|---:|---|
| AI STEP04 V2 | 10 | 0 | 고정 Snapshot, 선별 ASGI/Mock |
| FE/BE STEP22 | 10 | 0 | QA17 신규 격리 PostgreSQL·API·제한 UI |
| Office Bridge V3.3 | 28 | 1 | 최초26 PASS/1 FAIL + 추가 transport2 PASS |
| Office Bridge V3.4 | 15 | 0 | 기존 실패 assertion 유지, 응답 검증 재확인 |
| 합계 | **63** | **1** | 64개 판정 단위; 재시도·개발 시험 중복 없음 |

`V33-QA-01: FIX VERIFIED — ISOLATED MOCK`. V3.3 FAIL1은 삭제하지 않는다. V3.4의 수정 확인은 해당 격리 Mock/ASGI 경계의 검증이며 실제 공개 HTTP·Full Stack Live 전체 통과가 아니다. Manifest는 V2 684/684, V3.3 699/699, V3.4 701/701 확인 이력이 있다. Manifest 일치는 기능 시험 PASS와 별개다.

| 개발 시험 또는 실제 실험 | 기록된 결과 | 해석 / 근거 |
|---|---|---|
| STEP02 PM Router + 기존 PM/Communication 회귀 | 40 PASS | `pm_commands/evidence/step02-baseline/summary.json`; 네트워크 차단 |
| STEP03 OpenAI SDK/전문 Agent 연결 및 회귀 | 60 PASS 기록 | `STEP03_RESULT.md`, `APPROVED_LIVE_RESULT.md`; SDK Mock와 아래 실제 호출을 분리 |
| 제한적 실제 OpenAI 합성 분석 | 7개 검사 PASS | `approved-live-20261209.json`; Backend Mock, 실제 생성1회 |
| STEP05 당시 개발 전체 결과 파일 | 102 PASS | `pm_commands/evidence/summary.json`의 실제 값. 다른 시점 106 보고와 섞어 재집계하지 않음 |
| 실제 HTTP Reader 구현 | 신규17 + 영향 회귀6 =23 PASS | `release-office-http-evidence/final-tests.txt`; 실제 socket/DB 없음 |
| 추가 질문·문맥 변경 | 2 PASS | `execute-tests.txt`; SDK/Backend 실제 접속 없음 |
| Business Report | 3 PASS | `business-tests.txt`; 자연어 지시·목적 미확인·고객 명령 위조 |
| 최종 FE/BE 계약·소스 결합 | 7 +3 =10 PASS | `contract-tests.txt`, `public-contract-tests.txt`; Backend 실제 코드 + SQL/session Double + ASGI/MockTransport |
| REAL SERVICE MODE v1.1 | Agent7 + Backend1 =8 unique PASS | `live-wiring-tests.txt`6, `live-http-gate-tests.txt`1, `backend-live-mode-tests.txt`1 |
| v1.1 최종 영향 smoke | 정상1·오류1 PASS | 이미 집계된 사례의 재확인으로 unique 시험 수에 더하지 않음 |
| 통합 사본 Frontend | TypeScript / Lint / Build PASS | 담당 영역에 전달할 최소 변경의 검증; AI Commit에는 FE 소스 제외 |
| 최신 실제 FE/BE/DB/Agent/OpenAI R1 | **NOT_TESTED** | 이진욱 PC에서 실행 후 로그 수신 필요 |

기존 **QA88**은 원 Matrix의 이력·판정을 별도 유지한다. DAY07 선별 시험으로 QA88 전체를 재실행·PASS 전환하지 않았으며 원래의 BLOCKED/DEFERRED/NOT_TESTED를 보존한다. 공식 **RD18 인수시험 전체는 NOT_TESTED**다. 일부 RD에 관련된 보안·조회 경계 시험 통과를 RD18 전체 인수 완료로 승격하지 않는다.

개발·QA 원본 로그는 공식 Workspace의 `23_FULL_STACK_INTEGRATION/release-office-http-evidence`, `23_FULL_STACK_INTEGRATION/FINAL_OFFICE_V34_20261209/evidence`, `17_SYSTEM_QA_TEST_CASES/evidence` 및 해당 고정 QA 자료에 보존한다. 이 경로들은 로컬 증거 위치 설명이며 제품 고정 경로·Git 포함 경로·이번 Drive 업로드 완료 주장이 아니다. 이번 Commit 검증 결과는 실제 게시 시점의 선별 시험 결과와 Git 기록으로 보충한다.

### H. TROUBLESHOOTING & BUG FIX

| 문제 | 확인한 원인 | 해결·처리 방법 | 실제 검증 결과 | 남은 문제 |
|---|---|---|---|---|
| PostgreSQL 한글 경로/인코딩 | QA17은 PG17 `data_directory` 조회의 UTF-8 decode 실패를 확인했다. 드라이버 내부 원인까지 확정하지 않았다. | QA17이 별도 승인된 ASCII 경로의 격리 cluster로 재현했다. AI가 기존 cluster를 초기화한 것이 아니다. | 동일 PG17의 ASCII 경로에서 UTF8 조회·초기화 및 STEP22 10 PASS. pipe 출력 대기도 QA 실행기에서 수정. | Unicode 경로의 근본 원인·일반 호환성 해결은 미확정. |
| Windows Job / DB 재기동 | 기존 PostgreSQL·Backend·Frontend 모두 Job 소속; kill-on-close 영향과 안전한 credential 인계가 미확인. | Backend 단독 종료·재기동을 BLOCKED로 유지하고 프로세스/DB를 보존했다. | 읽기 전용 소유·Listener 상태 확인. 종료·DB 접속·비밀번호 추출 없음. | 기존 Job의 종료 연쇄를 해결했다고 주장하지 않음. 최종 통합을 이진욱 PC로 이전. |
| 기존 DB 실행기의 초기화·정리 | 기존 `run_office_candidate.py` 경로는 DB 생성·Migration·Seed 및 lifecycle 정리를 수행할 수 있었다. | 재사용 명령으로 실행하지 않고 담당자의 STEP23-B-1-B `--reuse` 구현을 검토·채택했다. | 중앙 PM의 순차 패치/구문 검증 보고와 소스 검토. 우리 환경 실제 재접속은 보류 후 중단. | 실제 재사용 환경의 권한·수명·계정·Schema 확인은 Backend 운영 책임. |
| Reader 권한/Audience 차이 | 초기 AI의 `office:read`와 최종 Backend의 `project:read`/`messages:read`가 달랐다. | 실제 최종 Backend에 맞춰 권한을 수정하고 Audience를 명시 환경 설정으로 분리했다. | 잘못된 권한/Audience 차단 및 최종 결합 시험 PASS. | 수신 PC에서 양측 설정을 같게 주입해야 함. |
| V3.3 APPROVED/SENT 통과 | Bridge가 전체 응답 Schema와 승인·전달의 교차 불변 조건을 검사하지 않았다. | V3.4 `office_response.validate_response()` 및 strict JSON을 적용했다. | 개발 오류 시험과 QA17 독립15 PASS; 원래 실패 assertion 그대로 재검증. | 실제 Full Stack에서502 표시·사용자 흐름은 별도 확인 필요. |
| Estimator 정책 Hash | CRLF Git blob/checkout과 LF 원본 고정 digest가 달랐다. 정책 내용·pin 문제로 단정한 초기 분석을 후속 byte 대조로 수정했다. | 격리 시험 사본에서만 승인 원본 LF 바이트를 복원하여 기존 pin과 대조했다. | 정상 `MOCK_DRAFT_READY`, 실제 변조 `POLICY_INVALID`; can_submit_estimate=false. | 제품 정책·pin·무결성 검사는 변경하지 않음. 기본 경로 복원과 실제 견적 연결은 미완료. |
| Negotiator 신뢰 문맥 | source_root와 합성 TrustAnchor/manifest 연결이 필요했다. | 기존 references를 사용한 `analyze_offline()` 연결. DB journal이나 고객 승인은 생성하지 않음. | 합성 문맥 ANALYZED/REVIEW_REQUIRED, 변조 anchor 차단. | 실제 Office 고객 응답과 Backend 신뢰 문맥 연결은 미완료. |
| 자연어 입력/Frontend | 최종 FE/BE는 초기 두 업무 enum/select 중심이었다. | 통합 사본에 문자열 입력·textarea·기존 task 및 Schema 검사 유지 최소 변경. | Backend 결합 시험 10개(7+3)와 FE build 확인. API 경로 수를 의미하지 않는다. | FE/BE 담당 Branch 반영은 별도 인계. |
| Live 응답 모드 | Backend validator가 deterministic_fake만 허용했고 STEP04 HTTP Live 금지 가드가 남았다. | Backend는 명시 모드별 검증, Agent는 승인 Office Live 경로만 허용했다. | Live 모드의 Fake 거부 및 SDK Mock Live HTTP 가드 시험 PASS. | 실제 OpenAI·실제 Backend 왕복은 아직 NOT_TESTED. |
| 검증 도구 오류 | ASGI 테스트 raw header 대소문자, 정제된 환경의 OS home 변수 누락이 초기 실패를 만들었다. | 시험 harness의 ASGI 표준 소문자 처리, 필수 OS 변수만 복원했다. | 수정 후 해당 시험·Build PASS; 최초 실패 로그 보존. | 제품 인증 검증을 완화해 통과시키지 않음. |
| ZIP 기반 통합의 버전 차이 | 초기 Manifest 불일치/누락, 분리된 개발 사본, 뒤늦은 최종 패치가 독립 검증을 지연했다. | 고정 사본 검증 후 최종 누적 패치1회·바이트 비교, 마지막 v1.1까지 인계했다. 이후 중앙 PM이 GitHub 기준을 확정. | 최종 v1.1 payload491/491, Agent314파일 일치. | 앞으로 동일 통합 Commit으로 실행·QA해야 하며 ZIP 파일 수와 Commit 수를 혼동하지 않는다. |

### I. SYSTEM INTEGRATION & ENVIRONMENT

중앙 PM 최종 환경 보고는 **Frontend5175 / Backend8003 / Agent8012 / 이진욱 담당자 PC의 신규 격리 PostgreSQL**이다. 고객·관리자 계정과 PostgreSQL 인증 확인은 담당자 보고이며 AI 개발 측이 직접 그 DB에 접속하여 검증한 결과는 아니다. 원격 접속 없이 이진욱 담당자가 GitHub Source로 설치·실행하고 안전한 결과 로그를 전달하는 방식이다. 우리 PC의 기존 발표 서버·QA DB·공동 Supabase는 변경하지 않는다.

Agent는 DB에 직접 접근하지 않고 Office API를 호출한다. 현재 Reader는 검증된 loopback8002/8003만 허용한다. 수신 PC의 고유 절대경로와 임시 DB port를 제품 고정값으로 만들지 않는다. 별도 네트워크 호스트로 옮길 경우 주소와 인증 계약을 담당자가 다시 확인해야 하며 PostgreSQL 외부 공개로 해결하지 않는다.

Runtime 설치는 Python3.12 전용 venv와 `agent-service/pm_commands/requirements-step03-lock.txt`를 사용한다. Repo 루트에서 venv를 만든 경우 `agent-service` 작업 디렉터리의 실행 명령은 `../.venv/Scripts/python.exe -B -m pm_commands.serve_office_http`다. Single Worker/PROCESS_LOCAL_ONLY를 유지한다. 상세 안전 입력·설치 절차는 AI 실행 가이드를 따른다.

| 환경변수 | 용도 / 주입 경계 |
|---|---|
| `P2_PM_MODEL_MODE` | Agent와 Backend에 같은 `openai_live` 또는 `deterministic_fake` 명시 |
| `P2_PM_SERVICE_TOKEN` | Backend→Agent 서버 인증, Frontend 금지 |
| `P2_PM_ACTOR_HMAC_KEY` | Backend+Agent ADMIN 위임 서명/검증 |
| `P2_OFFICE_READER_SERVICE_TOKEN` | Agent→Backend Reader 인증 |
| `P2_OFFICE_READER_HMAC_KEY` | **Backend 전용**, Agent 설정 시 기동 거부 |
| `P2_OFFICE_READER_BASE_URL` | 실제 Backend Office origin; 수신 통합 후보는 loopback8003 |
| `P2_OFFICE_READER_AUDIENCE` | Backend/Agent에 동일한 명시 audience |
| `OPENAI_API_KEY` | 승인된 프로젝트 Key를 실행 PC의 숨김 로컬 입력/보안 환경에 설정; 개인 Key 복사 금지 |
| `OPENAI_MODEL` | 현재 검증 모델 `gpt-6.1-terra` |
| `P2_PM_LIVE_APPROVED` | 중앙 PM 승인 상태를 실행 host가 명시하는 gate |
| `P2_PM_LIVE_LEDGER` | 비밀 없는 로컬 비용 원장 위치; Project Memory 아님 |

LIVE는 실제 Office HTTP + 실제 OpenAI, Backend 연결 Demo는 실제 Office HTTP + deterministic_fake, Offline Demo는 기존 Mock Backend + Fake 실행이다. 세 경우를 로그·보고에서 구분한다. Fixture Replay를 Live 장애 대체로 사용하지 않는다. Key/Token/비밀번호를 문서·명령행 인수·ZIP·Git·raw 로그로 전달하지 않는다. 실제 R1 결과는 안전한 usage JSON과 Backend PM GET 응답 JSON/ADMIN 화면 증거로 남기고 cookie/header/HAR/환경 덤프를 제외한다.

### J. CHANGED FILES & TECHNICAL DETAILS

아래 파일 목록은 최종 선별 Stage/Diff 검토에서 확정한다. 제품 전체 소스314파일 및 ZIP492파일과 실제 Commit 대상은 별개다. 기존 전문 Agent의 미변경 파일, FE/BE 파일, Snapshot, 전체 통합 사본, DB 초기화 helper·임시 실행 파일·민감 로그는 포함하지 않는다. 루트 CHANGES는 이력을 연결하며 기존 integration/CHANGES의 미커밋 내용을 덮어쓰지 않는다.

<!-- DAY07_COMMIT_FILE_TABLE_BEGIN -->
| 파일 경로 | 변경 유형 | 변경 내용 | 변경 이유 | 관련 시험 |
|---|---|---|---|---|
| `.gitignore` | 수정 | 로컬 실행 결과/비용 원장의 Git 제외 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `CHANGES.md` | 신규 | DAY07 상세 개발 이력 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/.gitignore` | 신규 | 로컬 실행 결과/비용 원장의 Git 제외 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/API_CONTRACT.md` | 신규 | 최신 AI 실행·인증·API 연동 안내 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/README.md` | 신규 | 최신 AI 실행·인증·API 연동 안내 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/__init__.py` | 신규 | Internal offline PM command boundary; not an approved public API. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/backend_reader.py` | 신규 | Read-only bridge over existing CommonBackendAdapter. No guessed APIs or writes. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/business_report.py` | 신규 | Present the validated Communication result in existing PM report fields. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/communication.py` | 신규 | Host-configured Communication execution; never accepts model/provider settings from requests. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/context.py` | 신규 | Read-only context assembled with the existing validated BackendAdapter. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/dev_app.py` | 신규 | Development composition only. No real Backend or paid provider transport. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/estimator_recovery.py` | 신규 | Recover exact pinned policy bytes only in a disposable estimator package copy. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/examples.py` | 신규 | Generate actual offline examples and candidate schemas; no HTTP endpoint registration. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/http-response.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/http_api.py` | 신규 | Isolated development ASGI facade. Existing Integration routes are untouched. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/live_session.py` | 신규 | One synthetic inquiry, explicit approval, durable fail-closed experiment ledger. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/llm_preparation.py` | 신규 | Explicit local preparation only. Never constructs a paid provider client. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/local_http_check.py` | 신규 | One-shot loopback 8012 HTTP smoke; always shuts down its own server. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office-actor.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/office-error.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/office-http-response.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/office-request.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/office_adapter.py` | 신규 | Office-message read boundary. Only explicitly injected MockTransport is enabled. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_app.py` | 신규 | Mock transport with the verified STEP22 flat project and {items} message envelopes. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_auth.py` | 신규 | Agent-side office-pm-v1 candidate: distinct service and signed actor credentials. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_bridge.py` | 신규 | Backend-owned integration helper candidate. No public route or session implementation. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_bridge_examples.py` | 신규 | Actual Backend-helper -> Agent Mock ASGI request/response evidence, no credentials. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_contract_examples.py` | 신규 | Generate complete synthetic request/response fixtures from the actual Office ASGI app. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_http_app.py` | 신규 | Real Office HTTP reads, deterministic Fake LLM, process-local single worker. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_reader_http.py` | 신규 | Approved Office read capability relay. The Reader HMAC key stays in Backend. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/office_response.py` | 신규 | Validate the existing Office wire schema and cross-field review-only invariants. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/prefetched_openai.py` | 신규 | Host-prefetches the two existing read tools before one Structured Output request. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/providers/__init__.py` | 신규 | Provider reuse candidates. Imports here never initialize an SDK client. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/providers/openai_candidate.py` | 신규 | Responses API transport with manual tools. Paid requests require explicit approval. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/request.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/requirements-step03-lock.txt` | 신규 | 검증 환경의 Python 패키지 버전 고정 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/response.schema.json` | 신규 | 기존 공개 업무/보고/인증 계약 JSON Schema | 안전한 PM 실행·기존 기능 재사용·변경 추적 | staged 범위/형식 검토 |
| `agent-service/pm_commands/router.py` | 신규 | Conservative deterministic command routing, no external model or business writes. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/run_local.py` | 신규 | Synthetic inquiry only. --approve-live requires separate explicit human authorization. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/serve_dev.py` | 신규 | Manual loopback development server. Never starts presentation/backend/LLM services. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/serve_office_http.py` | 신규 | Approved 8012 HTTP reader runtime. Start only after QA environment handover. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/serve_office_mock.py` | 신규 | Launch only the synthetic Office bridge on reserved loopback 8012. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/specialists.py` | 신규 | Closed dispatch to existing native agents with host-supplied, project-bound inputs. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/pm_commands/verify_r1.py` | 신규 | Focused branch-transfer checks. No network, credentials, DB or service start. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_commands.py` | 신규 | STEP02 offline acceptance slice; no network, DB, customer delivery or LLM. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_http.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_llm_preparation.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_office.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_office_bridge.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_office_http_reader.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_office_live.py` | 신규 | Live wiring tests use SDK MockTransport only; never local keys or network. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_office_response.py` | 신규 | Targeted malformed-upstream tests. No DB, network or model provider calls. | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_openai.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
| `agent-service/tests/test_pm_specialists.py` | 신규 | Python package/기존 기능 연결 | 안전한 PM 실행·기존 기능 재사용·변경 추적 | R1 Branch 이식 집중8 PASS (specialist 전체는 별도) |
<!-- DAY07_COMMIT_FILE_TABLE_END -->

| 주요 Class / Function / Method | 역할 / 영향 |
|---|---|
| `CommandRouter.execute()` | 인증 Principal·업무 allowlist·문맥·멱등성·전문 Agent 실행·PM 보고를 조정한다. |
| `ContextBuilder` / `OfficeContextBuilder.build(), verify()` | 현재 프로젝트와 선택 원문을 묶고 Revision·문맥 변경을 검출한다. |
| `SpecialistDispatcher.execute()` | 기존 specialist 진입점을 재사용하며 검증된 host bundle 없이는 차단한다. |
| `OfficeAuthorizer` / `ReaderAuthorizer.prepare_request()` | 서비스·서명된 ADMIN 주체와 Reader capability의 요청 결합을 검사한다. |
| `HTTPMessageReader` | 기존 Office 두 GET만 실제 HTTP로 읽고 원문·작성자·Scope·Revision을 검증한다. |
| `PMHTTPApp._submit(), _run()` | 비동기 접수/상태 조회, capacity, owner, idempotency, 중단 상태를 관리한다. |
| `OfficeBackendBridge` / `validate_response()` | upstream 전체 Schema와 승인·전달·출처·ID 불변 조건을 검사한다. |
| `CommunicationExecutor` | 기존 Harness/Prompt/Schema를 유지하며 Fake/Fixture/SDK Mock/Live를 구분한다. |
| `OpenAIAdapter.complete()` / `PrefetchedOpenAIAdapter` | Structured Output, 허용 읽기 도구, token/usage, safe error boundary를 적용한다. |
| `LiveSession` | 한 R1 실행의 선예약·요청한도·입력계산·실제usage 기록·재시작 예산 초기화 차단을 수행한다. |
| `present_business_report()` | 검증된 결과와 원문을 관리자용 6개 항목 및 내부 질문 초안으로 정리한다. |
| `office_http_app.from_env()` / `serve_office_http.main()` | 안전한 host 설정으로 단일 Worker Office 서버를 구성한다. DB·키파일 초기화는 하지 않는다. |

### K. CURRENT STATUS & LIMITATIONS

| 기능 | 현재 구현·검증 상태 | 남은 제한 |
|---|---|---|
| AI PM 업무 지시 | PASS — 허용 자연어/구조화 업무, 인증·라우팅·Mock HTTP 집중 시험 | 임의 자연어 전반 이해 및 실제 최종 화면 왕복은 미검증 |
| Office HTTP Reader | PASS — 구현·계약·권한·오류 SDK/HTTP Mock 시험 | 수신 PC 실제 Backend 조회 왕복은 NOT_TESTED |
| Communication Agent | 기존 구현 재사용, 제한적 실제 OpenAI 합성 시험 PASS | 최신 Office/DB/Frontend Full Stack Live는 NOT_TESTED |
| Business Report | PASS — 6개 보고·미확인 정보·질문 초안 | 실제 ADMIN 화면 확인은 수신 로그 대기 |
| OpenAI Live Runtime | PASS — SDK Mock, 명시 Live 가드·예산·실패 중단 구현 | 최신 v1.1 실제 유료호출0, 수신계정 접근·실제 API 시험 NOT_TESTED |
| 실제 FE/BE/AI Full Stack R1 | **NOT_TESTED / REVIEW_REQUIRED** | 동일 통합 Commit·수신 PC 실행·QA17 독립 검증 필요 |
| 고객 질문·답변 왕복 R2 | 질문 내부 초안 구현, 이후 연결 REVIEW_REQUIRED | 실제 승인·전달·답변 재수신 미연결 |
| RAG | R1 실제 경로 미연결 | 기존 Backend/RAG 기능을 후속 통합해야 함 |
| Producer | 기존 Runtime/검토 gate 재사용 준비 | 실제 Office 제작계획 저장·검토 흐름 미연결 |
| Estimator V1/V2 | 격리 원본정책 복원/변조 차단 PASS, 기본 실행 REVIEW_REQUIRED | 실제 계산·정책 복원·반복 견적 연결 미완료 |
| Negotiator | 합성 신뢰 문맥 분석 PASS, 실행·승인 권한 없음 | 실제 고객 응답/견적 문맥 연결 미완료 |
| Verification | 기존 검증 진입점 재사용 | R1 이후 실제 계산·문서 버전·승인 흐름 미연결 |
| Finance / Invoice | 기존 non-executing handoff 재사용 준비 | 작성·수정·재계산·사람 승인·금융 실행 미완료 |
| Project Memory 영속화 | **NOT_TESTED / 미구현 연결** | 현재 process-local 문맥·Run·멱등성, 재시작 복원 없음 |
| 실제 Human Approval Workflow | AI의 승인·발송 우회 차단 PASS | Backend의 실제 승인 업무 왕복 완료 아님 |
| 공식 RD18 전체 인수 | **NOT_TESTED** | 선별 기능 시험 및 QA64와 별도 관리 |

### L. NEXT STEPS — GitHub 공통 Source로 전환

1. AI는 기존 `feature/ai-multi-agent-integration`, FE/BE는 각 담당 Branch에만 반영한다. 새 Branch·Main 직접 Push·Force Push·무단 Rebase·팀원 Commit 삭제는 하지 않는다.
2. 담당자들이 Backend Live 응답 모드, Frontend 자연어 입력/Live 결과 표시, Reader 권한/Audience를 같은 통합 Source에 결합한다. AI Commit에 FE/BE 임시 변경을 섞지 않는다.
3. 동일 통합 Commit 기준으로 수신 PC의 합성 문의를 새로 저장하고 실제 OpenAI R1을 실행한다. 이전 PC에서 발급된 project/message ID가 그 DB에 있다고 가정하지 않는다.
4. 실제 usage·비용·model·실행 시간, ADMIN 보고 화면, 인증·Scope·Revision·오류·승인 경계 결과를 확보하고 QA17에 최종 Full Stack 독립 검증을 인계한다.
5. 발견된 오류를 수정한 뒤 변경 Diff·비밀정보·불필요 파일을 검토하고 팀 승인 후 Main 통합한다. 오늘 AI Commit/Push 승인은 Main Merge 승인이 아니다.
6. R2 질문·답변/승인, R3 제작계획·반복 견적/검증, R4 영속 Memory·Invoice를 기존 Backend/Agent 기능으로 연결한다. 새 Schema/Migration은 담당자 협의 및 별도 승인 후 진행한다.
7. 강신영 담당자가 이 이력과 실제 검증 증거를 README·전체 기술 문서·최종발표·포트폴리오로 통합한다. GitHub는 Source/개발 이력, 공식 Drive는 문서·시험 증거·산출물의 역할로 구분한다. 게시하지 않은 Drive 자료를 게시 완료로 기록하지 않는다.

**RELEASE MODE / REAL SERVICE MODE / GITHUB FIRST. 전체 제품 완료나 Main 반영 완료를 이 문서만으로 선언하지 않는다.**

### DAY07 게시 직전 확인

- 실제선별대상54파일(신규53/수정1/삭제0), 전체ZIP492파일과 별개다.
- 기존 AI Branch로 이식한 상태에서 `python -B agent-service/pm_commands/verify_r1.py`: **8 PASS/0 FAIL/0 ERROR**. ASGI/SDK MockTransport이며 전체시험 반복이 아니라 다른Git기준으로 옮긴 변경 검증이다. Live/DB/소켓/API Key 파일 읽기 차단, `.release-local/r1-tests` 로그는 Git 제외.
- 기존 AI Branch에는 Main에 이미 합쳐진 Negotiator/Finance/Verification 일부 자산이 없으므로 전문Agent 전체 회귀는 최신Main 통합소스에서 실행한다. 변경하지 않은 자산을 오늘Commit에 복제하지 않는다.
- CLI저장인증 부재로 인증된 GitHub Git Data API의 Commit/일반 fast-forward 게시를 사용한다. 원격Main4449c02·AI244164a 읽기확인, force/rebase/새Branch 없음. 실제 게시SHA·결과는 최종결과에서 확인한다.

---

## DAY07 — DATA & BACKEND / FRONTEND INTEGRATION

- Date: 2026-12-09 (KST)
- Owner: 이진욱
- Scope: Backend, Data and Frontend integration support
- Integration baseline: dc1e1e4

### 1. GitHub Integration History

| Commit | Description |
| --- | --- |
| b3c6c57 | Backend Office workflow and real service mode |
| 9e139c7 | Frontend Office integration changes |
| d5ff636 | Frontend branch merge and compatibility fixes |
| a96446e | AI DAY07 development handoff |
| 1491b91 | Local FE/BE/AI integration |
| 148ca61 | Approved AI DAY07 integration into Main |
| 4dd5d3f | Synchronization with updated Main |
| dc1e1e4 | Natural-language PM and live mode compatibility |

Backend and Frontend development commits were published to their
respective feature branches. The combined integration commit is
prepared locally for final publication and Main review.

### 2. Backend Development

- Integrated Office customer and administrator workflows.
- Implemented Office PM Gateway and signed Reader delegation.
- Preserved ADMIN authentication, CSRF, project/message binding,
  revision checks and idempotency.
- Added explicit live execution mode validation.
- Separated Office session authentication from business API roles.
- Preserved human approval and customer-delivery boundaries.
- Added configurable Office TEST database reuse.
- Retained existing calculation, validation and business API contracts.

### 3. Frontend Integration

- Integrated updated Office customer and administrator screens.
- Preserved existing STEP10-A analysis components.
- Resolved 12 Frontend merge conflicts.
- Preserved Reader Preflight and bound estimate/approval verification.
- Improved oversized proxy request handling.
- Removed the unused incompatible AgentPreflightPanel from
  the combined source.
- Updated legacy preflight tests to the current API contract.
- Preserved Korean status labels and Asia/Seoul timestamps.
- Added distinct credential, session, access and connection errors.
- Supported configurable Office Backend ports 8002 and 8003.

### 4. AI Live Compatibility

- Preserved the AI DAY07 source and existing CHANGES.md history.
- Updated Office PM input to accept strings of 1-500 characters.
- Matched Backend command mapping with the Agent router allowlist.
- Retained response task-type mismatch rejection.
- Added P2_PM_MODEL_MODE support.
- Preserved legacy P2_OFFICE_PM_EXECUTION_MODE compatibility.
- Rejected conflicting execution mode configuration.
- Replaced the fixed PM command selector with natural-language input.
- Preserved explicit deterministic_fake and openai_live labels.
- No automatic approval, customer delivery or business write by AI.

### 5. Verification Evidence

| Verification | Result |
| --- | --- |
| Frontend TypeScript / Vite Build | PASS |
| Frontend ESLint | PASS |
| Frontend automated tests | 7 PASS / 0 FAIL |
| Backend live response provenance test | 1 PASS |
| AI R1 focused verification | 8 PASS / 0 FAIL |
| New command/schema/configuration checks | 5 PASS |
| Python dependency installation | PASS |
| pip check | PASS |
| AI source comparison with Main | MATCH |
| Actual paid OpenAI Full Stack execution | NOT_TESTED |

Python 3.12.10 and OpenAI SDK 3.62.2 were installed in
the integration worktree virtual environment.

Test counts represent separate executions and must not be
summed as unique acceptance cases.

Earlier regression results remain historical evidence and
are not represented as a new full-suite execution.

### 6. Database Direction and Remaining Work

The instructor directed the team to use shared Supabase
as the service database. Local PostgreSQL remains a preserved
historical QA/offline environment and is not the service target.

Read-only Supabase inspection confirmed that the existing
public business tables are present, while office.account,
office.session and office.message are not present.

No shared database schema, data or access privileges were
modified during this integration work.

A temporary local Office database previously used for
integration was no longer available. Its data was not recovered.

Supabase Office migration, least-privilege access configuration
and Backend connection support remain pending.

The team agreed to publish and integrate the current source
into Main before applying further shared database changes.

Actual R1 Live execution, real RAG integration, broader business
workflow verification and final team acceptance remain pending.

ONE TEAM. ONE MAIN. ONE DATABASE.

## DAY08 · 2026-12-10 · STEP 40-A — Frontend 상세 참조 수정

- Invoice, Approval 및 Agent Run 목록의 선택 ID를 상세 URL에 전달한다. 연결 프로젝트와 대상 문서 또는 실행 결과가 선택에 맞게 표시되며, 미지정·알 수 없는 ID는 빈 상태로 처리한다.
- Dashboard의 승인 바로가기도 선택 ID를 전달한다. Projects 목록·상세와 Header는 명시적 Backend 조회가 비활성 상태일 때 미연결을 표시한다.
- 변경은 InvoicesPage, ApprovalsPage, AgentLogPage, DashboardPage, ProjectsPage, ProjectDetailPage, Header 및 이 기록에 한정한다.
- npm test 7 PASS, Lint 및 TypeScript/Vite 빌드 통과. 격리 Chrome에서 3종 목록의 각 두 항목, 프로젝트 연결, 미지정·잘못된 ID 및 Reader 미연결 표시를 확인했다. 실제 Backend E2E는 미실행이다.

## DAY08 · STEP 38-A — Office HTTPS 통합 준비

- 기존 고객 인증·문의·프로젝트와 관리자 Inbox·PM 자연어 실행 경로를 재사용했다. 문의 접수에 저장된 프로젝트 링크를 연결했다. PM 보고는 선택 프로젝트·메시지·revision 및 Run ID와 일치할 때 표시하며, 보고와 질문 초안의 내부 가시성을 확인한다.
- Office 개발 HTTPS는 127.0.0.1:5176에서 같은 출처의 Office API를 Backend8003으로 프록시한다. 실제 브라우저 Origin 및 Backend Set-Cookie를 그대로 전달한다. 기존 HTTP 시연 모드와 관리자 가드는 유지했다.
- Frontend 작업 디렉터리에서 process 환경을 설정한다. VITE_OFFICE_CANDIDATE=1, VITE_OFFICE_PM_ENABLED=1, P2_OFFICE_HTTPS=1, P2_OFFICE_FRONTEND_PORT=5176, P2_OFFICE_BACKEND_PORT=8003. P2_OFFICE_TLS_CERT_FILE/P2_OFFICE_TLS_KEY_FILE은 브라우저가 신뢰하고 127.0.0.1 IP SAN이 포함된 로컬 인증서·키 파일의 경로다. npm run dev로 시작한다. 개인 키와 서버 토큰을 VITE 설정이나 Git에 넣지 않는다.
- STEP37 승인 및 적용 후 Backend의 P2_OFFICE_PUBLIC_ORIGIN=https://127.0.0.1:5176을 맞춘다. Agent8012와 Backend가 Reader Audience를 합의하고 동일 값으로 설정한다. 예시는 office-backend-8003이다. 양쪽 실행 모드는 openai_live, PM Gateway Audience는 pm-agent-8012다. 고객 문의 등록 후 관리자 Inbox에서 동일 ID를 선택하고 접수·보고·권한을 확인한다.
- 고객 추가 메시지는 기존 프로젝트 메시지 API를 사용한다. 승인된 질문의 고객 공개와 후속 분석 정책 연동은 계약 확인 뒤 진행한다.
- 기존 자동 테스트 7 PASS, Lint, TypeScript/Vite 빌드 통과. 별도 Chrome에서 HTTPS API 테스트 대역을 사용해 Secure/HttpOnly/SameSite 쿠키 흐름, 로그인 실패, 문의와 관리자 ID 일치, PM 202/내부 보고/AI 502, Backend 503 및 Mock 대체 없음 확인. 공동 Supabase/실제 Agent/OpenAI E2E NOT_TESTED.

## 2026-12-10 — DAY08 STEP03-B: PM Natural Language Command

### Implementation
- Expanded deterministic natural-language command mappings.
- Added whitespace and trailing punctuation normalization.
- Preserved existing command IDs and task allowlists.
- No additional LLM routing calls.

### Changed Files
- agent-service/pm_commands/router.py
- agent-service/tests/test_pm_office.py

### Verification
- Baseline hash verification: PASS
- Python syntax verification: PASS
- Focused tests: 11 PASS / 0 FAIL / 0 ERROR
- Execution time: 1.124 seconds
- Scope: Mock / ASGI
- Four new tests and seven regression tests.

### Safety
- ADMIN authorization preserved.
- Project / Message / Revision binding preserved.
- Duplicate execution and customer isolation checks passed.
- Human review and customer delivery boundaries preserved.
- No Frontend, Backend or database modifications.
- No paid OpenAI calls.

### Limitations
- Natural-language routing remains deterministic and allowlisted.
- Actual Office Backend integration: NOT_TESTED.
- Full Stack R1 Live execution: NOT_TESTED.
- STEP37 integration pending.

### DAY08 STEP03-J — Main Integration
- Integrated origin/main commit 246cf45 into the AI feature branch.
- Resolved the CHANGES.md merge conflict.
- Preserved existing history, Frontend entries and AI entries.
- Frontend files merged automatically without manual edits.
- CHANGES.md history preservation check: PASS.
- Post-merge integration verification: pending.
- AI source preservation: PASS.
- Frontend source preservation: PASS.
- Feature diff check: PASS.
- Merge diff check with CRLF allowance: PASS.
- All four post-merge Git checks returned exit code 0.
- No manual Frontend source modifications.
- Full Stack Live integration remains NOT_TESTED.
## DAY08 · 2026-12-10 · 이진욱 — Supabase Office 준비

- 0007 Office 후보 migration, 전용 Runtime 권한 및 읽기 전용 시작 검사.
- 기존 Office 계약을 사용하는 명시적 Supabase 앱과 격리 LOCAL 경로 유지.
- 설정, 승인 적용, 데이터 보존 롤백 및 인계는 [STEP37 Office 가이드](docs/step37-office-supabase.md) 참조.
- 공동 데이터베이스 Migration 및 E2E는 미실행.

## DAY08 · STEP 37-E — Office Runtime RLS 및 적용 절차

김형석 담당자의 0007, 전용 Runtime Role과 RLS 정책 및 합성 QA 계정·데이터 조건부 승인을 반영했다. 0007은 네 public 정책과 기존 열별 권한을 함께 적용한다. Runtime 미발급 시 일반 적용 경로에서도 중단한다. Hosted 프로젝트 쓰기는 암시적 RETURNING 없이 수행한다. 실제 Migration, 백업 복원, Live E2E는 NOT_TESTED다. 실행 명령은 STEP37 가이드에 기록했다.

## DAY08 · STEP 37 FINAL — Office Gateway PR #16 정합

- Office PM Gateway의 자연어 11종과 공백·마침표·물음표·느낌표 정규화를 최신 Agent Router와 일치시켰다. 기존 두 Office 업무만 허용하고, 보고 task_type이 선택 작업과 다르면 502로 차단한다. 원본 command와 서명·멱등성 입력은 유지한다.
- DB 및 Agent 실제 호출 없이 명령 매핑과 잘못된 보고를 시험했다. 집중 Mock 테스트 30 PASS.

## DAY08 - STEP37 Supabase Live Verification

- Migration 0007 applied successfully.
- Existing client/project/principal counts: 10/10/4 preserved.
- Existing row fingerprints matched before and after migration.
- Existing RLS policies and checked role attributes preserved.
- Dedicated p2_office_runtime role provisioned.
- Four public and six Office RLS policies verified.
- Three synthetic QA accounts registered.
- Backend 8003 startup: PASS.
- Exact HTTPS loopback origin 127.0.0.1:5176 enabled.
- Frontend HTTPS 5176: PASS.
- Client A, Client B and Admin authentication: PASS.
- Live Supabase inquiry persistence: PASS.
- Client project list isolation: PASS.
- Cross-client project and message access: HTTP 404 PASS.
- Admin inquiry retrieval and matching source IDs: PASS.
- PM screen project/message binding: PASS.
- Idempotent inquiry retry: PASS.
- Duplicate request produced one project and one message.
- Final project count: 12 (10 existing + 2 synthetic QA).
- Final Office message count: 2.
- Gateway command mapping focused tests: 30 PASS.
- Backup restore verification: NOT_TESTED.
- Full Stack OpenAI Live R1: NOT_TESTED.
- Deployment: NOT_TESTED.

## DAY08 R1 Critical Hotfix - Focused Regression (2026-12-10)

### Purpose and Changes
- Applied the CENTRAL PM-approved local critical hotfix for R1 OUTPUT_INVALID.
- Updated communication_v0.1.md to clarify verbatim grounding, exact evidence IDs, missing-field questions, revision types, JSON Schema compliance, and human review boundaries.
- Added internal allowlisted validation diagnostics in communication_harness.py.
- Retained existing validation checks, OUTPUT_INVALID blocking behavior, and the public response contract.
- Diagnostic diag_* identifiers are internal correlation IDs, not PM Run IDs.

### Actual Focused Regression Results
- Eight validation cases and one diagnostic field-path redaction check: 9/9 PASS.
- Regression process exit code: 0.
- Valid grounded output accepted.
- Unsupported extraction, unsupported budget, incorrect evidence ID, missing required question, revision/schema errors, and draft approval-boundary violations rejected.
- Tested sensitive sentinel and customer-body strings were absent from diagnostic logs.
- Unapproved field-path strings were redacted.
- Network blocked; Live generation requests: 0.
- Regression script changed no product files.

### Remaining Limitations
- Prompt effectiveness on an actual model response: NOT_TESTED.
- Original Live root cause: UNCONFIRMED.
- R1-CTX-01 remains confirmed and unresolved: shoot_date, budget_krw, and original project title are not fully delivered to the model context.
- Post-hotfix Live retest: NOT_TESTED.
- The original failed Live ledger must remain preserved.
- No Backend, OfficeContextBuilder, or common API Contract changes are included.
- Commit, Push, PR, and Merge require separate CENTRAL PM review and approval.

### Changed Files
- agent-service/prompts/communication_v0.1.md
- agent-service/communication_harness.py
- CHANGES.md

## DAY08 - Controlled Multi-Run and Task-Based Execution

Date: 2026-12-10
Owner: Kim Hyung Suk
Branch: feature/ai-controlled-multi-run
Baseline: e94ae2ff339ba85069817c14388d58368a051b1a

### Implementation

- Added server-controlled TaskPolicyRegistry and independent RunQuota.
- Added persistent SQLite UsageLedger with integer micro-USD accounting.
- Added independent Multi-Run Runtime and per-run CommunicationExecutor.
- Added durable HTTP request admission and idempotency protection.
- Added atomic cost reservations and cumulative budget enforcement.
- Added startup manifest validation, legacy cost reconciliation and exclusive ledger ownership.
- Preserved the existing single-experiment runtime.
- Added response model identity verification.
- Clarified the optional local_file type annotation.

### Approved Cost Policy

- Total cumulative test budget: USD 4.00.
- Current supported tasks: analyze_inquiry and prepare_client_questions.
- Maximum one generation and three SDK operations per current R1 run.
- Input limit: 8000 tokens.
- Output limit: 2048 tokens.
- Automatic retries: zero.
- Current conservative reservation: USD 0.036480 per run.

### Actual Verification Results

- Task Policy and RunQuota: 13/13 PASS.
- Persistent Usage Ledger: 11/11 PASS.
- Independent Multi-Run Runtime: 8/8 PASS.
- HTTP integration: 21/21 PASS, including 12 regression executions.
- Safe Runtime Activation: 13/13 PASS, including two regression executions.
- Final safety tests: 2/2 PASS, including one regression execution.
- Unique new tests: 53.
- Regression executions: 15.
- Total test executions: 68/68 PASS.
- Additional paid OpenAI calls: zero.
- Production ledger initialized: NO.
- Production server started: NO.

### Legacy Cost Evidence

Backend owner reported:
- Initial R1 estimated usage: USD 0.005612.
- PR18 retest estimated usage: USD 0.005963.
- Combined estimated usage: USD 0.011575.
- Combined reservations: USD 0.072960.
- Conservative unresolved reservation: USD 0.061385.
- Provisional remaining budget for these two ledgers: USD 3.927040.

Legacy source ledgers and settlement evidence require reconciliation
before production ledger provisioning.

### Safety and Limitations

- Existing schema, evidence validation and human review retained.
- OUTPUT_INVALID remains fail-closed.
- No automatic Fake fallback or model retries.
- No shared Supabase or business DB changes.
- Full Business Report persistence remains out of scope.
- R1-CTX-01 remains unresolved.
- PR18 final Live workflow outcome: NOT VERIFIED.
- Pylance display verification: pending.
- FE/BE integration and independent QA17: pending.
- Actual Multi-Run Live verification: NOT_TESTED.
- Commit, Push, PR and Merge require separate approval.


### Final Release Candidate Verification

- Date: 2026-12-10.
- Final focused offline verification: 56/56 PASS.
- Includes 53 new tests and 3 existing safety regression tests.
- Failures, errors and skipped tests: zero.
- Previous development-stage executions: 68/68 PASS.
- Final verification is a separate rerun, not additional unique tests.
- Additional paid OpenAI calls: zero.
- Real network access blocked during application tests.
- Approved release scope: 14 files.
- Existing untracked files excluded from release: 17.
- Production ledger initialization and server activation: not performed.
- Actual Multi-Run Live and independent QA17: pending.

Official technical documentation:

- TD03 AI System Architecture V0.3:
  https://docs.google.com/document/d/1iplanOiJQ_of9DVjkqH2hgcMq3UK2PbYo7Gnbmn4SI0/edit
- TD04 AI Harness Engineering V0.3:
  https://docs.google.com/document/d/1Z6SUuP_0DzK95KkLx51sTlBGQ7ymKcmX9mHOiUUxXlI/edit

Release approval covers commit, push and pull request only.
Main merge and paid Live execution require separate approval.
