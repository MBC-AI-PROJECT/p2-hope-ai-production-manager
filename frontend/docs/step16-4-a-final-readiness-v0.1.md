# STEP 16-4-A API Contract 및 연동 환경 최종 검증 v0.1

## 1. 작업 개요

- HOPE · Frontend & UI/UX 강신영 · 2026-12-04 KST
- 시작 상태 확인 15:16 KST. 종료 시각은 최종 검증 출력 및 보고 참조.
- CHECKPOINT A **PARTIALLY_BLOCKED**. 후보 명세 기반 검토 가능. STEP 16-4-B 확정 구현은 보류.

## 2. 작업 목적

기존 8개 화면, UI MOCK, Dashboard Portfolio Showcase를 보존하면서 Backend 조회와 Communication Agent 연동의 명세, 환경, 승인 조건을 확인한다.

## 3. Frontend 기준 상태

`feature/frontend`와 HEAD `785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb` 모두 기준 일치. origin은 HOPE 공동 저장소. 시작 시 tracked 및 staged 변경 0건. 기존 untracked는 STEP 16-4 문서 10개와 UI 관련 파일 6개였다. Git worktree는 Frontend와 detached Backend 2개였다.

## 4. Backend 기준 상태

- 기본 샌드박스의 fetch는 `.git/FETCH_HEAD` 권한 오류로 종료 1. 승인된 실행의 `git fetch origin`은 종료 0.
- 공유 기준 `ed02cc91cbc1457edf636fd3495af493664b6ed6`. 원격 HEAD `226b077220aada5b99cd3abd9b2a4168c5abb46a`. `log`, 원격 및 공유 SHA의 `rev-parse`, `cat-file -t`, `show --stat`, `merge-base --is-ancestor` 각각 종료 0. 공유 SHA는 commit 객체이며 원격 이력에 포함된다. 이후 한 커밋에서 계약·지급·납품 Workflow와 v0.12 후보가 추가됐다.
- `C:/workspace/p2-backend-local-9d59533` HEAD는 `9d59533b344778234f917ec58987f4b2e9a74ad9`. 기존 modified 9개는 `data/metadata/{cleaning_log,data_dictionary,source_registry}.csv` 및 `data/synthetic/development/{clients,deliveries,emails,payments,projects,rates}.csv`. 세션에서 이 경로만 대상으로 명령별 `safe.directory`를 적용했다. `C:/workspace/p2-backend-local-ed02cc9`는 NOT_CREATED.

## 5. AI Agent 기준 상태

v0.3 인계 가이드가 참조한 구현 SHA `1b6b6a7a78b708c55d0826d1711cca659c908c93`는 확인한 원격 `feature/ai-communication-mock` HEAD `06d50d8d7ef5ff0464dcd62c88adb4997654d4c2`의 조상이다. 인계 가이드는 Fake Model과 Mock HTTP Backend를 사용한 ASGI 및 localhost 실행 증거를 보고한다. 가이드의 기준 주소는 `http://127.0.0.1:8010/agent/v1/runs`. run/checkpoint는 memory-only이며 Frontend 브라우저 연동은 인계 가이드에서도 NOT_TESTED다. 이 세션에서 Agent HTTP는 실행하지 않았다.

## 6. 공식 자료 목록 및 출처

`C:/workspace/P2_HOPE_REFERENCE/{backend,agent,frontend,approvals}` 모두 존재하며 숨김 파일 포함 0건. 아래 자료는 Drive와 Git 객체에서 읽었다. 따라서 로컬 Reference 저장 경로는 전 항목 해당 없음. Drive checksum은 파일 공급처 메타데이터다. 원본을 로컬에서 직접 검증하려면 팀에서 동일 파일을 지정 폴더에 다운로드해야 한다.

| ID | 파일·버전 | 확보 경로 및 크기 | SHA-256 및 검증 | 승인 |
|---|---|---|---|---|
| S01 | P2_BE_OpenAPI_20261202_v0.7-candidate.json | [Drive](https://drive.google.com/file/d/1GolyC-qz578-xuw02ErKe5T3C9q1s8dT/view), 153009 B | Drive `f4169f047a52e8bca108850a414b7ccbf0d161be8f527f11689d55d8c9a15878` 기준 일치. 원문 바이트 미확보, 파싱 NOT_TESTED | 12/03 개발 기준. 최종 미확인 |
| S02 | P2_BE_Backend실행및인증연동가이드_이진욱_20261203_v0.1.md | [Drive](https://drive.google.com/file/d/1sCl0DB9ojw3Sps-2B6W_9fIHT0DyGxU-/view), 24933 B, 본문 조회 | Drive `436f077fae865583da6e01b2d789fed8e07f3e90f73bc5dd8d9ab3698e4f7e55` | REVIEW |
| S03 | P2_BE_OpenAPI_20261203_v0.11-candidate.json 및 20261204 v0.12-candidate | [v0.11 Drive](https://drive.google.com/file/d/1avbL5GJ0UQcr5gUStCMqPd7X4CHqpYUA/view) 244900 B, [v0.12 Drive](https://drive.google.com/file/d/1qjmCnI1V5P4GURuUf-fDOwwswPVSzOSj/view) 281628 B. Git `docs/openapi-v0.11-candidate.json`, `docs/openapi-v0.12-candidate.json` | PASS, CRLF 비교 상세 §7 | CANDIDATE, 적용 버전 미확인 |
| S04 | PostgreSQL 19.0 호환성 검증 결과서 | 지정 폴더와 확인한 기록에서 미확보 | NOT_VERIFIED | 사용 승인 미확인 |
| S05 | P2_AI_Communication_Agent_FE_Mock_김형석_20261202_v0.2.json | [Drive](https://drive.google.com/file/d/115oqLgA2441Kfr-pBgvTq9MFJxn5B3VW/view) 및 Git `docs/communication-agent/`, 191446 B | PASS `faa97d678fa7cc24d1e3bb0c27df75ad44a1f3d08e070dafae331cffb0df0b79` | 합성 Mock 사용 방향 합의, 최종 Contract REVIEW_REQUIRED |
| S06 | P2_AI_Communication_Agent_FE_API_Contract_김형석_20261202_v0.2.md | [Drive](https://drive.google.com/file/d/1gcrw6G1V1pKhtdWBA6MAHqw-X6FYp_vR/view) 및 같은 Git 경로, 46409 B | PASS `bd59ef6a72cb5a06b27c1e1b249f8886c18c42fa2e012542791cd5200b0ebaca` | REVIEW_REQUIRED |
| S07 | P2_AI_Communication_Agent_FE_Handover_김형석_20261202_v0.2.md | [Drive](https://drive.google.com/file/d/1DLO5-Y_BimwBZSSb-BOI5tE-RvvQ1ZVe/view) 및 같은 Git 경로, 37909 B | PASS `df935e25e592f3eaf28f9aaafed2477c7743e4e085ee2f31922c814edfbfe040` | 인계 자료 |
| S08 | P2_인계_Communication_G01-G03_FE연동검증_김형석_20261203_v0.3 | [Google Docs](https://docs.google.com/document/d/1adOh1CFp2rg0T6kKqWXvd9b9_TITYTztE2tVxCRhcXk/edit), Drive 표시 4035 B | 본문 확인, native Docs SHA 미제공 | IN PROGRESS / REVIEW_REQUIRED |
| S09 | 최신 Agent 실행 및 인증 가이드 | [통합인계 v0.2](https://docs.google.com/document/d/1h0tEE-ruG2_Uwq3ioiPSMzRoHzzpALawYBPxDyOvVaA/edit), Drive 표시 6730 B. 실행 참고 S08 | native Docs SHA 미제공. 별도 최신 인증 표준 미확인 | 공동 승인 미확인 |
| S10 | P2_FE_API매핑표_강신영_20261201_v0.1 | [Google Docs](https://docs.google.com/document/d/1AucuhS7rqgVIO0Wdtyicd4bcItVyddRToB7jNNvvXsw/edit), Drive 표시 15590 B | 본문 확인, native Docs SHA 미제공 | 공동 검토 초안 |
| S11 | 최신 공동 API Contract | [API Contract 폴더](https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz) 후보 확인, 최종 승인본 미확보 | NOT_VERIFIED | REVIEW_REQUIRED |
| S12 | FE·BE·Agent 연동 기준 회의록 v1.0 및 승인 | [12/03 회의록](https://docs.google.com/document/d/1XsVuGPeZMX0bvnPLLmIDL7FlxOZzqYQeucrlfmHdj-4/edit), Drive 표시 3398 B | 본문 확인, native Docs SHA 미제공 | 초기 개발 방향 합의. 최신 버전 확정 증거 미확인 |

## 7. 파일 무결성 검증

Node.js에서 `git show <ref>:<path>`의 stdout 바이트를 직접 SHA-256 계산하고 JSON 파싱했다. Git의 LF와 Drive 체크섬 간 최초 차이는 CRLF 변환으로 재현했다. 디스크 파일을 바꾸지 않고 메모리에서 줄바꿈만 변환했다.

| 후보 | Git LF 크기 및 SHA-256 | CRLF SHA-256, Drive와 일치 | OpenAPI / info.version | Paths / Operations / Schemas |
|---|---|---|---|---|
| v0.7 | 원문 미확보 | Drive 메타데이터만 일치 | NOT_VERIFIED | 기대 21 / 24 / 71, GET 13 및 POST/PATCH 11 재계산 불가 |
| v0.11 | 235845 B, `c63654a6c81cccfaed7ab911a7b406b4f1b6c2353bea7ff4ac8ae5c0d49017b3` | `427561594442fa6566b7b596926789ddce2f24a4d2af8a4c31186cfbfd5f9a42` | 3.1.0 / 0.3 | 29 / 33 / 113. GET 15, POST 17, PATCH 1 |
| v0.12 | 271234 B, `d7fd6ec2e8eb1e87e1f768c893369afaf7518c801815f601111e760e0bee06f4` | `7c93c40d85dbbf4ad2bbb2c7b478513a90c9a8435ac8e044a5fa56a43b5dc7b8` | 3.1.0 / 0.3 | 33 / 38 / 128. GET 17, POST 20, PATCH 1 |

Backend 최상위에 `openapi`, `info`, `paths`, `components`, 후보 확장 필드가 있다. Mock v0.2 최상위는 객체이며 `package_metadata`, `sources`, `schemas`, `backend_reuse`, `scenarios`, `agent_api_examples`, `error_examples`, `ui_examples`, `workflow_scenarios`, `coordination_proposals`, `semantic_examples`가 있다. 기본 시나리오 3개는 `normal_inquiry`, `missing_shoot_date`, `reply_draft_preview`. 별도 Workflow 시나리오 3개는 `saved_draft`, `failed_run`, `approval_waiting_future`. Agent API 예시 8개와 오류 예시 13개. 파일 SHA와 파싱 검사를 수행했으며 전체 JSON Schema 적합성 테스트는 NOT_TESTED.

## 8. API Contract 비교

Backend 후보 두 버전에서 아래 GET 5개의 Operation 및 전이적 응답 Schema가 동일했다. 문서에 `servers`가 없고 `paths` 자체가 `/api/v1`을 포함한다. 로컬 origin은 인계 가이드의 `http://127.0.0.1:8000` 기준이다. 각 GET의 요청 본문은 없다.

| API | 의뢰·기존 매핑 기준 | 후보 또는 인계 확인 | 차이 및 대응 |
|---|---|---|---|
| B41 | GET /health | /api/v1/health, 인증 선언 없음, 200 Health, 500/503 Failure | MATCH. mode=demo, status=ok, schema_version=1.1 상수 |
| B40 | GET /dashboard/summary | /api/v1/dashboard/summary, `mode` 필수이며 `demo`만 허용. 200 DashboardSummary | MATCH, 필수 쿼리 계약 확인 |
| B03 | GET /projects | /api/v1/projects, optional status enum, 200 Page<Project> | MATCH, 미지정·미인식 status 처리 확인 필요 |
| B04 | GET /projects/{project_id} | /api/v1/projects/{id}, 필수 문자열 1–200자, 정규식 `^[A-Za-z0-9][A-Za-z0-9_.:-]*$`, 200 ProjectDetail | CHANGED, 의뢰 표의 placeholder를 후보 `id`에 매핑. FE 매핑 v0.1에는 이미 `{id}` |
| B06 | GET /projects/{project_id}/emails | /api/v1/projects/{id}/emails, B04와 같은 id 제약, 200 Page<Email> | CHANGED, 동일 placeholder 차이. 프로젝트별 페이지 |
| G01 | POST /agent/v1/runs | project_id, workflow=intake, mode=demo, expected_project_revision, Idempotency-Key. 202 queued에 run_id와 poll_path | MATCH, 202는 접수. 입력 revision은 B04에서 조회 |
| G02 | GET /agent/v1/runs/{run_id} | 200 내부 run 상태와 stage 확인. queued/running/succeeded/failed/cancelled/waiting_human 후보. communication_result, input_context, output_refs, errors, events, human_wait | REVIEW_REQUIRED, 부분 결과와 중단 사유 표시. waiting_human 참조 규칙 승인 필요 |
| G03 | POST /agent/v1/runs/{run_id}/retry | failed 상태와 실제 failed_stage, 부모 run의 expected_revision, Idempotency-Key. 202 자식 run과 parent_run_id | REVIEW_REQUIRED, 실패 확인 후 사용자 선택. 부모 revision과 프로젝트 revision을 구분. 동일 키·본문은 같은 결과 재생, 다른 본문 충돌, 동시 자식 제한 합의 필요 |

- B03/B06의 `limit`은 선택 정수 1–100, 기본 20. `cursor`는 선택·nullable 문자열 1–1024자. 서버 `next_cursor`를 그대로 넘기며 null에서 종료한다. `items`와 `next_cursor`는 모두 필수. 필터 변경 시 cursor를 초기화한다.
- 보호된 4개 GET은 DemoReadToken Bearer. 공통 401/409/422/500/503, B04/B06은 404 추가. 별도 DemoWriteToken이 존재한다.
- 성공 envelope 필수 `data`, `meta`, `meta.request_id`. `meta.schema_version`은 후보 Schema에서 상수·기본값 1.1이며 required 목록에는 없다. 오류 envelope는 최상위 `request_id` 및 `error.code/message/details` 필수.
- Project 필수 ID, title, status, revision, requirements, synthetic 등. ProjectDetail의 contract_id와 contract는 필수 키이면서 nullable. Requirements의 budget_krw·일정·기타 항목은 nullable이며 missing_fields는 배열. Email은 필수 email_id, project_id, source_message_id, sender, received_at, subject, body, synthetic. received_at과 Dashboard as_of는 date-time, 일정은 date, 화면 표시는 Asia/Seoul. 금액은 서버가 반환하는 KRW 정수이며 UI는 표시만 담당한다.
- B03 상태 enum은 inquiry, needs_info, planning, estimating, review_blocked, awaiting_internal_approval, awaiting_client, clarification_required, on_hold, cancelled, confirmed, in_production, delivered, invoicing, awaiting_payment, closed.
- Agent 오류 제안의 401은 인증 확인, 409는 stale revision·멱등 충돌·검토 필요 구분, 422는 입력 검토. 200 안의 업무 실패는 HTTP 오류와 별도로 표시. polling은 같은 run_id, 허용된 origin/path만 사용. 이전 요청 완료 후 2초 이상, 동시 1건, 최대 5분 제안. succeeded/failed/cancelled/waiting_human에서 중단. 5분 경과 시 마지막 상태 유지. G02 일시 오류는 기존 run_id 조회로 복구하는 방향이다. 이 규칙의 구현과 승인 상태는 S06/S08/S12 기준 REVIEW_REQUIRED.

## 9. 로컬 개발환경

| 서비스 | 포트 | 실제 관찰 | 검증 |
|---|---|---|---|
| Frontend | 5173 | TCP 연결 실패, 리스너 미관측 | Dashboard HTTP NOT_TESTED |
| Backend | 8000 | TCP 연결 실패, 리스너 미관측 | 실제 GET NOT_TESTED |
| AI Agent | 8010 | TCP 연결 실패, 리스너 미관측 | G01/G02/G03 NOT_TESTED |
| PostgreSQL | 5432 | TCP 연결 성공, postgres PID 51644 및 postgresql-x64-19 Running | TCP PASS. 실행 파일 psql/postgres 19.0 PASS. SQL 서버 버전 및 19.0 호환성 NOT_TESTED |

Node v24.21.0, npm 11.19.0. package.json, tracked package-lock.json, Vite 설정, node_modules 존재. 의존성 건강 및 build/lint는 이번 범위에서 미실행. 이전 Backend Worktree에 requirements.txt와 venv Python 실행 파일 존재. 이 세션에서 `py -0p`는 설치 Python을 찾지 못했고, venv 실행은 구성된 기반 Python 경로를 사용할 수 없어 실패했다. 기존 preflight는 Python 3.12.10 및 pip check PASS를 기록한다. Windows 사용자 환경에서 재현 여부는 별도 확인해야 한다.

`ed02cc9`의 고객응답·계약 v0.2 보고서는 **PostgreSQL 18**, 213 PASS / 0 FAIL / 0 SKIP, 71.40초, 종료 0을 기록한다. 실행 로그 원본 및 정확한 서버 minor는 독립 확인하지 못했다. 로컬 19.0에 대한 결과나 승인으로 적용할 수 없다. 사용자 기준의 18.7을 유지하고 19.0은 REVIEW_REQUIRED로 둔다.

## 10. 인증 및 Proxy

`frontend/vite.config.ts`는 React/Tailwind 플러그인만 설정한다. `.gitignore`의 환경 파일 제외를 확인했고, 예시 파일에서는 `BACKEND_API_URL`, `AGENT_API_URL`, `BACKEND_SERVICE_TOKEN` 등 이름만 확인했다. HTTP transport는 설정으로 base URL을 받으며 호출자에 연결된 환경 설정이 관측되지 않았다. Authorization 주입 없음. Vite Proxy는 회의록에서 초기 로컬 조회에 한해 방향 합의. 구체적인 allowlist, 토큰 주입, CORS, 세션과 프로젝트 권한은 REVIEW_REQUIRED. Backend 가이드의 제안은 loopback, 다섯 GET 경로만 허용, 클라이언트 Authorization 제거 후 서버 측 조회 토큰 주입이다. Agent v0.3 가이드는 host 인증 주입을 설명한다. 공통 브라우저 인증 규격은 미확정이다.

## 11. 기존 Frontend 코드 분석

| 파일·기능 | 현재 구현과 재사용 | 변경·신규 범위 및 선행 조건 |
|---|---|---|
| `frontend/src/shared/api/httpTransport.ts` | fetch, JSON, timeout, AbortController, 동일 origin 검사, redirect 차단, 유형화 오류 재사용 가능 | 계약 승인 전 변경 보류. 응답 unknown을 Validator에서 검사. 상대 경로와 base pathname 결합 확인. 오류 본문을 그대로 로그나 UI에 노출하지 않도록 정규화 |
| `frontend/src/app/queryClient.ts` | QueryClient 기반 재사용 후보 | 실제 query key, 오류·취소·retry 정책 검토. Agent polling과 일반 GET 재시도를 분리 |
| `frontend/src/mocks/ui-demo/{demoData,types,portfolioData}.ts` | UI ViewModel 및 합성 Mock 재사용 | Backend·Agent DTO와 새 변환 경계 필요. Mock 표시 유지, 실제 오류 시 자동 fallback 금지 |
| `frontend/src/features/dashboard/{DashboardPage,PortfolioShowcase}.tsx` | 합성 Dashboard 및 Showcase | B40/B03 매핑 후보. 서버 합계 표시, Showcase 보존 |
| `frontend/src/features/inbox/InboxPage.tsx` | 합성 Inbox, 로컬 상태 및 검색 | B06 및 Agent 부분 결과, 연결 ID, 출처, 대기·중단 사유 표시 필요 |
| `frontend/src/features/projects/ProjectDetailPage.tsx` | route projectKey 및 합성 상세 | 서버 project_id 대응과 B04/B06 조회 필요 |
| `frontend/src/shared/ui/{StatePanel,DemoBadge,DemoNotice,ModeLabel}.tsx` | 안내·표시 구성 요소 재사용 후보 | Loading/Empty/Error 상태, 실제·Mock 출처 및 request ID 전달 연결 필요 |
| API DTO, Runtime Validation, Backend GET Adapter, Communication Mock Adapter, Agent HTTP Adapter, Polling Controller | `frontend/src` 검색 및 현재 매핑에서 전용 구현을 확인하지 못함 | STEP 16-4-B 이후 별도 승인. DTO/Validator부터 검토하고 HTTP와 화면은 후속 |

## 12. 공동 승인 상태

12월 3일 회의록은 9d59533 + v0.7-candidate, Contract/Mock v0.2 개발 사용, Vite Proxy 서버 측 조회 토큰 방향을 기록한다. 이번 의뢰의 공유 SHA ed02cc9와 원격 최신 226b077을 반영한 신규 공동 승인은 확인되지 않았다. Backend DEMO Bearer 가이드는 REVIEW. Agent 실행 가이드 v0.3, 정식 인증, DTO/Adapter 기준, Polling/Retry 구현 세부, PostgreSQL 19.0, 첫 브라우저 통합 범위의 최종 승인 증거는 미확인이다.

검토할 첫 흐름은 PC의 Dashboard → AI Inbox → Project Detail. PRJ-001과 EML-001의 B04/B06 조회 연결, Agent Mock 출처 표시, 실제 Agent 연동이 승인되면 202 이후 같은 run_id 조회와 부분 결과 표시를 확인한다. 회의록의 Evidence는 후속 항목으로 유지한다. B07/B08은 별도 협의 범위다.

## 13. 테스트 결과

| 단계 | 상태 | 근거 |
|---|---|---|
| A-01 Frontend 기준 | PASS | HEAD/branch/origin 및 시작 상태 확인 |
| A-02 Backend 기준 | PASS | fetch 및 6개 Git 확인 종료 0, 원격과 공유 SHA 차이 확인 |
| A-03 공식 자료 | REVIEW_REQUIRED | Drive 자료 확인, Reference에 파일 0개, 최종 승인본 미확인 |
| A-04 무결성 | REVIEW_REQUIRED | v0.11·v0.12 및 Agent Mock/Markdown 체크섬 확인. v0.7 독립 파싱 미실행 |
| A-05 Contract | REVIEW_REQUIRED | 최신 두 Backend 후보의 5개 GET 구조 일치. 이전 원본 파싱 및 최종 승인 미완료 |
| A-06 환경 | REVIEW_REQUIRED | PostgreSQL TCP PASS. Backend venv 실행 FAIL. HTTP/19.0 호환성 NOT_TESTED |
| A-07 인증/Proxy | REVIEW_REQUIRED | 개발 방향 확인, 실제 보안 정책과 구현 미확정 |
| A-08 코드 분석 | PASS | Transport, Mock, 화면, 재사용 및 신규 범위 확인 |
| A-09 승인/준비도 | REVIEW_REQUIRED | 참고 자료와 합의 범위를 구분해 기록 |
| A-10 문서 | 검증 명령 및 최종 보고 참조 | 신규 Markdown 1개. 공식 Drive NOT_UPLOADED |

## 14. 발견된 문제

공유 커밋, 최신 원격 및 12월 3일 회의록의 Backend 기준이 서로 다르다. B04/B06 path parameter 문구 차이가 있으며, v0.7의 원문 파싱은 하지 못했다. PostgreSQL 19.0 실행 파일과 TCP는 확인했지만 기존 213건은 PostgreSQL 18에서 실행됐다. 현재 세션에서 Backend venv 기반 Python을 실행할 수 없다.

## 15. 차단 요소

| ID | 문제와 원인 | 영향 | 해소 및 담당 |
|---|---|---|---|
| A-B01 | Backend SHA/OpenAPI 및 공동 Contract 적용 승인 미확인, v0.7 원문 미확보 | 확정 DTO/Validator, GET Adapter | Backend·Frontend 공동으로 기준 SHA, 후보 버전/해시와 승인 기록 확인 및 v0.7 원본 제공 |
| A-B02 | Python 실행 실패, Backend 포트 미가동, PG19 재현 및 승인 미확인 | 실제 조회와 오류 재현 | Backend·Frontend가 승인된 로컬 DEV 환경과 Python/DB 검증 결과 확보 |
| A-B03 | Agent runtime 미가동, 공동 인증과 Polling/Retry 조건 미확정 | Agent HTTP | Agent·Frontend가 host 인증/허용 Origin과 실행 SHA, Retry/Revision 조건 확정 |
| A-B04 | same-origin Proxy 구현 세부 및 조회 권한 미확정 | 브라우저 실제 조회 | 공동 Decision Log에 경로·인증·오류 처리 및 권한 범위 승인 |

## 16. 담당자별 협업 요청

- Frontend 강신영은 승인되는 매핑 버전에 맞춰 DTO/Validator 검토 범위를 갱신하고 기존 UI ViewModel 변환을 정의한다.
- Backend 이진욱은 공유 커밋 및 OpenAPI 적용 버전, 조회 권한과 PostgreSQL 19.0 호환성 결과를 확인한다.
- AI Agent 김형석은 Mock·Contract·v0.3 인계 사이 적용 범위와 Agent 실행·인증·재시도 조건을 확인한다.
- 팀은 PRJ-001/EML-001 읽기 통합 범위와 Proxy 규칙, 승인 담당을 Decision Log에 기록한다.

## 17. CHECKPOINT A

**PARTIALLY_BLOCKED**. DTO_DESIGN_READINESS **PARTIALLY_BLOCKED**로 후보 기반 필드 설계 검토 가능. DTO_IMPLEMENTATION_READINESS **BLOCKED**. BACKEND_LIVE_READ_READINESS **BLOCKED**. AGENT_MOCK_READINESS **PARTIALLY_BLOCKED**로 fixture 정적 검토 가능, Adapter 착수 승인 대기. AGENT_HTTP_READINESS **BLOCKED**. Backend GET Adapter **BLOCKED**. PostgreSQL 승인 대기는 DTO 설계 검토와 독립이다.

## 18. STEP 16-4-B 착수

확정 DTO, Validator, Adapter와 화면 연동 구현은 보류. 별도 착수 승인 후 적용 가능한 작업을 §19에 정리했다.

## 19. 다음 작업 계획

승인된 Backend 5개 GET과 Agent Mock G01–G03부터 전송 DTO를 고정한다. Runtime Validation은 envelope, 필수/nullable, enum, cursor, KRW 정수, 날짜/시간, request_id 및 schema_version을 검사한다. Agent는 202 vs 업무 결과, run 상태와 부분 결과, 부모·자식 ID와 revision을 검사한다. 오류에 필드 위치와 출처를 남기는 변환을 검토한다. 미확정 live 인증, Proxy, Polling/Retry 및 B07/B08은 해당 승인 이후 범위를 확정한다.

## 20. 참고 자료 및 검증 증거

- Git: [Frontend 기준](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/785b304baa8b2bc3c5fa6c4f06a0c94eed7232cb), [Backend 공유](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/ed02cc9), [Backend 최신](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/226b077), [Agent 인계 기준](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1b6b6a7).
- 이전 기록: [API 매핑](api-mapping.md), [DB 준비 상태](step16-4-backend-db-readiness-v0.1.md), [preflight v0.3](step16-4-local-backend-preflight-v0.3.md), [Contract 검토 v0.3](step16-4-contract-review-v0.3.md).
- 검증 재현: `git --no-pager log -1 --oneline origin/feature/backend-data`, `git merge-base --is-ancestor ed02cc9 origin/feature/backend-data`, `git show ed02cc9:docs/openapi-v0.11-candidate.json`, `git show origin/feature/backend-data:docs/openapi-v0.12-candidate.json`. 원본 파일을 확보한 경우 `Get-FileHash -LiteralPath <file> -Algorithm SHA256`로 바이트 검증.
- 세션 변경 범위: 원격 참조 fetch 및 결과서 1개. Stage/Commit/Push/Merge/Rebase/Worktree 변경, DB·외부 업무 변경 작업 미실행.
- 공식 Drive 제출 파일명 `P2_FE_API연동환경최종검증_강신영_20261204_v0.1.md` · **NOT_UPLOADED**. 팀 검토와 교차 재현 대기.
