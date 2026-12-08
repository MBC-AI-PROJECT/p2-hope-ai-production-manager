# SPRINT 02 — Actual Business Integration 준비 결과 V1.7

## V3.2 current baseline / 2026-12-08

- Published authorized 15-file commit: `f4f1d1108175e0438605cd47476539c2efd5c86f`, branch `feature/ai-multi-agent-integration`. User PowerShell Push completed; independent GitHub branch-ref query confirms Local/Remote SHA MATCH. Older unpublished/8bfb76d notes below are historical.
- Actual human B20 approval, Estimate Version 1 / content hash / KRW 4,912,600 remain preserved. No actual customer acceptance, contract, payment, invoice or email delivery.
- New local `integration/final_readonly_flow.py` reuses existing PM dispatch/state methods for Verification -> Negotiator -> Finance read-only handoffs. Input is a previously fetched actual snapshot, not fresh HTTP business execution. Communication/Producer/Estimator reuse historical actual receipts.
- Three focused methods PASS: normal handoff, stale approval binding block, timeout stop. Result REVIEW_REQUIRED / PM waiting_review / business_api_calls=0. No additional whole-Test-ID PASS counted against the existing 88 designs.
- 8010 remains Reader Preflight. Full PM live Executor, Negotiator/Finance Backend workflows and seven-agent live E2E remain incomplete. Frontend actual connection evidence will be reported separately.
- V3.2 PM/Frontend changes and this documentation supplement are local after f4f1d11, NOT included in that published commit.


## V2.3–V2.4 실제 Reader 완료 / V0.15 전환 준비 — 2026-12-07

**실제 Backend Reader 7/7 HTTP200·응답 Schema 검증 PASS. 업무 쓰기0. 기존 서버 재시작/종료0.** 아래 V2.2 환경 Blocker는 사용자 조치로 해소된 과거 기록이다. 기존 Python 설치·localhost QA를 반복하지 않았다.

실행 origin은 승인된127.0.0.1:8000이며 승인된 `p2-backend-shared-e520d53/.env`에서 P2_READ_TOKEN 항목만 선택해 프로세스 메모리에 전달했다. Token·Operator/Approver·DB URI를 출력/복사하지 않았다. 프로세스 종료 전 Reader 주입을 해제했다. HEADe520·PID27552·DB로그target=SUPABASE는 사용자 Terminal 보고이며 HTTP만으로 PID/실행Commit/DBTarget을 별도 증명했다고 하지 않는다. Health mode=demo는 고정 Schema 값으로 해석한다.

### 실제 업무 조회

| Test / Operation | 실제 Method·Path | 결과 |
|---|---|---|
| SYS-R01 B41 | GET /api/v1/health | 200, status=ok, schema_version1.1, mode=demo |
| SYS-R02 B04 | GET /api/v1/projects/PRJ-001 | 200, inquiry, Revision1, synthetic=true |
| SYS-R03 B06 | GET /api/v1/projects/PRJ-001/emails?limit=100 | 200, EML-001 1건, next_cursor=null |
| SYS-R04 plan | GET /api/v1/projects/PRJ-001/production-plans?limit=100 | 200, 0건, next_cursor=null |
| SYS-R05 B16 | GET /api/v1/projects/PRJ-001/estimates?limit=100 | 200, 0건, next_cursor=null |
| SYS-R06 B21 | GET /api/v1/approvals?project_id=PRJ-001&limit=100 | 200, 0건, next_cursor=null |
| SYS-R07 B13 | GET /api/v1/rates?as_of=2026-12-07 | 200, 운영 단가20건(crew10/equipment10), version1, KRW, 유효기간12/1–12/31 |

Project: 기업 홍보영상, 예산5,000,000원, 촬영2026-12-06, 장소SYNTH-SET-001, 납품2026-12-12, 4K 홍보영상3분1편. requirements.missing_fields=[]; contract_id/contract=null. 이메일 EML-001은12/6부터2일 촬영·수정1회를 명시한다. 현시점 일정 유효 여부는 사람이 확인해야 하며 날짜를 자동 변경하지 않는다. 운영 단가를 갱신하거나 다른 Project를 조회하지 않았다.

[실제 HTTP 입력·응답](evidence/backend-reader-20261207T120057153462Z/results.json) · [실제 응답 기반 Context·Native 분석](evidence/backend-reader-20261207T120057153462Z/prepared-context.json) · [SHA-256](evidence/backend-reader-20261207T120057153462Z/SHA256.json)

### Communication / PM 연결 결과 및 Candidate 판정

SYS-C01: 저장된 실제 Project/이메일 응답을 Communication Native Worker에 전달했다. 분석 결과 requirements_complete, source_email_ids=[EML-001], 요구사항6개 일치, missing_fields/conflicts=[]다. 외부 LLM 없이 기존 FakeInquiryModel과 읽기 snapshot replay를 사용했다. 이것은 실제 Backend 응답의 Native 분석이며 Worker가 Backend를 다시 조회하거나 초안을 저장한 결과는 아니다.

SYS-C02: 실제 Project 상태를 수정하지 않고 별도 PM Worker에 전달했다. run_id=`pm_d8548f79d2544e60ac8f27ef1d1660db`, status=blocked, reason=BACKEND_PLANNING_REQUIRED, assignments=[]다. 차단 유지 검증 PASS이며 업무진행 성공으로 합산하지 않는다. Context snapshot_id는 응답의 Host digest이며 Backend가 발급한 Snapshot ID라고 표시하지 않는다.

**Producer Candidate: REVIEW_REQUIRED.** inquiry→planning 전환이 우선 필요하며 Operator B29는 사람이 수행해야 한다. Native Preview→candidate 강제변환은 하지 않았다. 현재 확보된 기본 요구사항·운영 단가만으로 제작 인력/장비 수량·후반 범위·가용성·cost_exclusions를 확정하지 않는다. 목적/대상/스타일/참고영상/콘셉트/배포 채널/후반작업 상세, 유효 Evidence, 수수료·예비비 제외 근거와 사람 결정이 남아 있다. B12 검색은 이번 Reader 승인 범위 밖이므로 실행하지 않았다. Plan/Review/B29/Estimate/Approval의 실제 ID를 생성하거나 Fixture에서 가져오지 않았다.

### 사용자에게 제시할 첫 실행 승인 묶음 — 아직 미실행

[정확한 요청 본문·Key·재조회 방법](evidence/backend-reader-20261207T120057153462Z/proposed-requests.json)을 준비하고 B08/B12 요청 Schema만 검증했다.

- 공통 사전 조건: B04 재조회에서 PRJ-001 synthetic=true/Revision1 유지. 변경되면 중단·재검토.
- **B08 POST /api/v1/email-drafts 1회:** EML-001의 합성 수신자client-001@example.invalid 대상으로 제작범위/일정/비용정책 확인 초안 저장. 외부 이메일 발송 없음. Key=`prj001-r1-v24-email-draft-01`. 반환 document_version_id로 B09 재조회하여 본문·수신자·Version·Hash를 확인하고 B04 재조회.
- **B12 POST /api/v1/rag/search 1회:** PRJ-001 범위, top_k5, 기업 홍보영상/2일촬영/비용정책 검색. 검색 POST이며 계획·견적 생성과 구분한다. Key=`prj001-r1-v24-rag-search-01`. 실제 Evidence ID/정책 근거를 검사하며 Reference ID를 대체 사용하지 않는다. 유료 LLM 호출 없음.
- B07은 현재 기본 요구사항이 일치하므로 불필요한 재작성에서 제외. Plan 저장/B14/B15/B18/B19 및 사람 Plan Review/B29/B20/B23은 이번 묶음에서 제외.
- 불명 결과는 예약과 같은Key를 보존하고 중단한다. 새 Key로 자동 재전송하지 않는다. 사람 inquiry→planning 전환은 최신 Revision·근거를 확인한 별도 B29 절차다.

### V0.15 정적 검토 / 전환 승인 묶음

로컬 Git 객체 fb8a846ba473ba1e15b145883145fc4e97ffeb97을 읽기 전용으로 확인했다. e520→fb8 변경13개, paths38→40, 기존path변경0, 기존공통Schema변경0, 신규Schema5. requirements.txt/requirements-rag.txt 변경0이므로 **정적 의존성 변경 장애 없음**. 실제 신규환경 Import/Runtime 성공은 NOT_TESTED. PR#6 병합·최신 원격Main은 중앙 보고로 구분한다.

신규 GET: `/api/v1/reference-items`(candidateReferenceItemList), `/api/v1/reference-items/{id}`(candidateReferenceItemDetail), Reader Bearer. category=crew_role/equipment_model/facility/production_type/price_observation, q1–100자, limit1–100, cursor. 페이지 cursor는 동일category/trim된q에 종속된다. ReferenceSource의 source_id/url/provider/license/terms_url/source_revision/notice/related_source_ids/related_source_urls를 UI에 보존한다. ReferenceItem.synthetic=false인 공개자료를 실제 고객정보나 승인된 운영단가로 오인하지 않는다.

전환 최소 승인: (1) 기존에 있는 fb8 객체로 `p2-backend-shared-fb8a846` 새 Worktree 생성(현재 폴더 없음; pinned 객체가 있으므로 Fetch 불필요), (2) 기존 Backend venv 재사용 및 승인된 공유.env의 안전한 배치/참조와 ignore확인, (3) `P2_REFERENCE_CATALOG=1`을 실행 프로세스에 주입, (4) 합의된 시점에 이진욱/사용자가 기존 서버를 정상 종료하고 새 서버로 전환, 실패 시 기존e520 재시작. 기존 .env 파일을 자동 수정하지 않는다. 실행중인 서버의 소유권을 임의 행사하지 않는다. Git Stage/Commit/Push/Merge, migration/import/seed는 포함하지 않는다.

신규 테이블 reference_data.reference_item, migration0004_reference_items, 기존source FK가 대상DB에 준비·적재·SELECT 허용되었는지는 Backend 담당자 확인이 필요하다. 이번에는 DB직접조회나 Migration/Seed를 하지 않았다. 경로 등록 flag 미설정이면404일 수 있으며 이를 데이터0건으로 처리하지 않는다.

REF-01 flag/Reader, REF-02 목록·category/q, REF-03 동일필터 pagination, REF-04 실제 반환ID 상세, REF-05 Source/License/notice 표시, REF-06 운영단가·B12 Evidence 비혼용을 전환 후 시험에 연결한다. 현재 모두 **NOT_TESTED**. 공개Reference293/Source8/보류27/신규운영단가승인0은 Backend 보고이며 이번 실측 수치가 아니다. Reference 기능은 첫업무 연결의 필수 선행조건이 아니다.

### Frontend / Audit / 인계

강신영 요청: 기존 Agent proxy/G01/G02/result 계약 유지, 실제 Project/Revision 표시와 PM BACKEND_PLANNING_REQUIRED 안내, 사람 검토 경로 분리. Reference 검색은 Backend 새버전 전환 후 별도로 연결하고 Source/License/고지·가격관측 적용일 미확정을 표시한다. 공개 가격관측을 견적 단가 선택지로 자동 사용하지 않는다. Frontend 제품코드와 기존8010 시험은 변경·반복하지 않았다. 외부 메시지는 발송하지 않았다.

AUD-T07의 **현재e520 Reader 경계만 PASS**로 추가한다. 전체최신V0.15/쓰기/실제사람승인/FrontendE2E는 NOT_TESTED. DEF-07/08은 일부 실증이 추가됐으나 전체 RESOLVED 아님. SYS-R01–07 실제GET7건, SYS-C01/02 snapshot분석·Gate확인, REF-01–06 미실행을 기존29/13/9개 QA와 합산하지 않는다.

**중앙 인계:** 실제 PRJ-001 Reader7/7 PASS, inquiry/r1, 이메일1·계획0·견적0·승인0·단가20. Communication 실응답분석완료, PM planning선행Gate로 차단. 첫B08초안1건+B12검색1회 요청본과 검증계획 준비. V0.15 정적호환확인 및 별도전환 승인범위 준비. 서버·.env·Git·DB상태 변경0, 실제업무쓰기0, LLM호출0. 전체통합 REVIEW_REQUIRED.

---

## V2.2 실제 Backend Reader 착수 — 환경 Blocker 기록 (2026-12-07)

사용자의 Backend 시작 및 PRJ-001 Reader 조회 승인을 반영했다. origin127.0.0.1:8000, API prefix /api/v1, APP_MODE=development, P2_DB_TARGET=supabase, 기준e520d535를 다시 요청하지 않는다. 실제 업무 Mutation·사람 Review/B29/B20·Git 변경은 미승인이다.

### 실제 관측

| 항목 | 관측 | 판정 |
|---|---|---|
| 8000 Listener | Get-NetTCPConnection에서 Listener 없음 | VERIFIED — 현재 서버 없음 |
| e520d535 객체 | 기존 repository의 cat-file 결과 commit | VERIFIED — 로컬 객체 존재, 해당 checkout 실행 의미 아님 |
| 31f→e520 변경 | .gitignore, backend/db/import_batch.py, docs/step08-append-import.md, docs/step08c-public-price-readiness.md, scripts/verify_public_price_package.py, tests/test_import_batch.py, tests/test_verify_public_price_package.py | VERIFIED — Agent/API 계약 변경 없음 |
| Backend local Worktree | HEAD9d59533b344778234f917ec58987f4b2e9a74ad9 | 승인 실행 기준e520과 다름 |
| Backend test Worktree | HEAD6e2a09206e52d644e94633bf7590661cc103851e | 승인 실행 기준e520과 다름 |
| Integration Worktree | HEAD31f0501, 기존 Branch 유지 | Git 정렬 미실행 |
| 기존 local Backend Python | `-B --version` → No Python at EZ 사용자 설치 경로, 즉시 LASTEXITCODE=103 | FAIL — 기존 Codex 실행 환경 제한 재관측, 설치 손상으로 단정 안 함 |
| 공유 .env | Workspace 루트, 기존 Communication repo, Backend local/test, Integration의 `.env` 모두 없음 | 확인한5개 위치에서 NOT_FOUND. 다른 위치까지 없다고 주장하지 않음 |
| 실행 프로세스 설정 | APP_MODE/P2_DB_TARGET/DATABASE_URL/P2_READ_TOKEN/P2_AGENT_TOKEN 미주입 | 현재 실행 환경 준비 안 됨 |
| Backend Health / Reader / PRJ-001 | HTTP 요청 미수행 | NOT_TESTED |

`.env` 존재 여부 및 허용된 설정명/일반 모드만 확인하는 절차를 사용했으나 대상 파일이 없어 실제 비밀내용을 읽지 않았다. 전체 사용자 홈 탐색, 환경 복사·수정·설치, Sandbox 해제, Git 정렬, DB 직접 연결은 하지 않았다. 같은 Base Python의 동일103을 확인한 뒤 다른 유사 venv 실행을 반복하지 않았다.

### 수행한 안전한 준비

`integration/run_backend_reader_check.py`를 추가했다. 기존 CommonBackendAdapter/HTTPActivationGrant/Schema 검사를 재사용한다. origin·Project를 승인값에 고정하고 B41/B04/B06/plan목록/B16/B21/B13의 **GET만** 허용한다. write_operations는 빈 집합이다. 실제 Agent Token은 필요하지 않으며 생성자 호환용 비활성 문자열은 전송하지 않는다. P2_READ_TOKEN은 승인된 실행 환경에서만 주입하며 .env를 자동 탐색·로드하지 않는다. 포트/서버를 시작하거나 중지하지 않는다.

현재 실행 관측: `BLOCKED: P2_READ_TOKEN is not injected; no HTTP request performed.` 신규 Reader 성공 시험으로 집계하지 않는다. 환경이 준비되면 공통 Python으로 cwd=agent-service에서 `-B -m integration.run_backend_reader_check --as-of 2026-12-07` 실행한다. 실제 HTTP Method/Path/Status/응답과 Hash는 새 evidence 폴더에 기록한다. 페이지가 남으면 FIRST_PAGE_ONLY로 표시한다. 최초 오류에서 후속 조회를 멈춘다. 이 실행기는 실제 환경과 Token이 없는 상태를 우회하지 않는다.

### 정확한 차단 및 요청

필요한 것은 URL·Project 재승인이 아니라 **승인된 Backend checkout/venv/공유 .env의 실제 경로와 실행 주체**다. 일반 EZ Terminal에서는 기존 Backend Python이 정상이라는 이전 사용자 보고가 있으므로, 그 환경에서 승인된 checkout·공유 .env로8000을 시작하는 방법을 사용할 수 있다. Codex에는 Reader Token만 안전하게 주입해야 하며 비밀값을 채팅에 보내지 않는다. e520 checkout을 만들거나 기존 경로를 동기화해야 한다면 해당 Git 작업만 별도 승인 대상이다. 승인 없이 구형 checkout을 e520 서버로 표시하지 않는다.

현재 PRJ-001의 Status/Revision/Requirements/Email/Plan/Estimate/Approval/Rate는 **미조회**다. candidate 구성 가능 여부도 REVIEW_REQUIRED다. 미해결 조건은 실제 요구사항·유효 Evidence/단가, Native Preview와 승인 candidate 계약, 사람 cost_exclusions/Option, 실제 Review/B29다. Fixture 값이나 과거 팀원 DB 조회 결과를 현재 값으로 채우지 않는다.

실제 쓰기 승인 요청은 아직 제출하지 않는다. 먼저 실제 Reader 결과를 확보한 뒤 대상Revision·구체적요청본문·API목록·Idempotency·재조회 방법을 한 묶음으로 제시한다. 지금 포괄적인 Mutation 승인을 요청하지 않는다.

Frontend/3서비스: 기존8010 시험13 PASS는 유지하되 현재 서버 종료 상태. 8000 준비가 막혔고5173 Agent proxy/business executor/사람 Review 계약은 기존 담당자 협의 사항이다. 공식 PR 최신 병합 상태와 실제3서비스 E2E는 미확인이다.

**중앙 인계:** V2.2 Reader 실행 승인 후 최소 환경 점검을 수행했다. e520 로컬 객체·변경7파일은 확인했으나 실제 Backend 서버 없음, 기존 venv Exit103, 확인한5경로 공유.env 없음, Reader Token 미주입으로 실제 조회 NOT_TESTED. 기존 구현·Native·QA를 재사용했고 쓰기0/Git변경0/DB직접접근0. 실행 환경 경로/일반 Terminal 서버 기동/안전한 Reader 주입이 제공되면 PRJ-001 조회부터 재개한다.

---

## V1.9 실제 Agent Service 실행 결과 — 2026-12-07

**로컬 Offline/Synthetic 실제 HTTP 시험 13/13 PASS. 변경 영향 Service 시험 9/9 PASS. 신규 서버 정상 종료.** 기존29 PASS와 중복 합산하지 않는다. 아래 V1.8의 서버 미실행 기록은 당시 이력이며, 이번에는 사용자 명시 승인으로 localhost Agent Service만 실행했다.

- 실행: 공통 Python으로 `-B -m integration.run_local_service_check`, cwd=Integration `agent-service`.
- Listener: Uvicorn `127.0.0.1:8010`, 기존8010 Listener 없음 및 bind 가능 확인 후 시작. 승인된 시험 앱만 생성했고 시험 후 should_exit/lifespan shutdown으로 종료했다. 종료 후 connect_ex 연결 실패와 Listener 부재 확인.
- 앱: 기존 create_app + IntegrationHost 실제 Native 실행기, 합성 Principal 인증 callback. 기본 service:app의 무인증 Offline 동작을 운영 인증 성공으로 주장하지 않는다.
- 외부 연결 차단: 시험 프로세스의 socket connect/bind는127.0.0.1:8010만 허용, 외부 DNS 차단. Native Worker의 기존 네트워크 차단 유지. Backend·공동 DB·외부 LLM 호출 0.
- 실행 ID: `run_91067f415f134de1aa432b54c7c6a393` (종료된 프로세스의 시험 기록; 현재 조회 가능 ID 아님).

| 실제 HTTP 요청 | 실제 응답 / 검증 |
|---|---|
| GET /health | 200, mode=offline |
| G01 무인증 | 401, Native 호출 없음 |
| G01 허용하지 않은 Project | 403, Native 호출 없음 |
| G01 합성 Project + demo + Revision1 | 202, 위 run_id 반환 |
| G02 run 조회 | 200, failed/WORKFLOW_REVIEW_REQUIRED |
| GET run/result | 200, REVIEW_REQUIRED, HUMAN_REVIEW_REQUIRED, approved=false |
| 다른 합성 소유자의 result 조회 | 403 |
| 동일 G01 key 재요청 | 202, 같은 접수 응답, Native 재실행 없음 |
| G03 retry | 409 HUMAN_REVIEW_REQUIRED |
| 승인 필드 삽입 G01 | 422, Native 재실행 없음 |

Native 기록: Communication PID30724 1회, PM PID6408 handle 2회, Producer PID28740 1회. 서로 다른3개 Python 프로세스. Producer GO / REVIEW_REQUIRED / can_submit_estimate=false. Estimator0, backend_mutations0, external_llm0. 이번 실제 서비스 경유 시험은 **Communication→PM→Producer→Human Plan Review**이며, Estimator/Verification 또는 실제 Backend 업무 Chain까지 실행했다고 확대하지 않는다.

발견·수정: Offline 모드의 선택적 authorize 콜백이 무시되어 무인증 요청이 예상401 대신202를 반환했다. service.py의 인증·Project 권한·소유권 조건에 선택적으로 제공된 callback을 반영했다. 수정 전 실패를 관측했고 실제 HTTP에서401/403 및 정상202를 확인했다. Business 필수 인증 조건과 기본 Offline 호환성은 유지하며 기존 Service 영향시험9개도 PASS. 전체 독립 QA는 반복하지 않았다.

증거: [HTTP 입력·응답 및13개 판정](evidence/service-v19-20261207T111104480221Z/results.json), [Native 실제 trace](evidence/service-v19-20261207T111104480221Z/native-chain.json), [SHA-256](evidence/service-v19-20261207T111104480221Z/SHA256.json). 합성 인증 값만 사용했고 실제 Token/.env는 읽거나 기록하지 않았다. 별도 PowerShell Listener 조회는 부재 시 Exit1을 반환했으며, 이를 앞선 unittest 실패로 해석하지 않는다(unittest 출력9개 OK).

남은 NOT_TESTED: 실제 Backend Health/Reader/업무 쓰기, Frontend5173 브라우저 연동, 실제 사람 Review/Approval, 공식 PR 병합 진행의 최신 독립 확인. 원격 Main e520d535는 중앙 보고 기준 유지. Git 작업 없음.

팀 요청(미전송·협의 완료로 표시하지 않음): 강신영—동일 origin Agent proxy/auth·/result 검토 상태 표시 합의; 이진욱—실행 Commit·합성 Project·Reader 승인 및 Native Producer 비용/Plan Review/Option/B29 계약 확정; 병합 담당자—공식 PR별 상태/병합 SHA 전달. 전송 채널·수신자를 확정하지 않은 상태에서 외부 메시지를 임의 발송하지 않았다. 기존 요청 초안을 재사용한다.

---

## SPRINT03 V1.8 추가 기록 — Frontend 연결 준비 (2026-12-07)

이 절은 기존 결과를 변경하지 않는 후속 기록이다. 제품 코드·Frontend 코드·Runtime 변경 없이 기존 G01/G02/G03, Service, Vite 설정을 필요한 범위만 읽고 연결 계약과 실행 가이드를 완성했다. 기존 29/29 PASS 증거를 재사용하며 신규 시험은 실행하지 않았다.

### Main 및 실제 실행 상태

- 중앙 Chat 전달 원격 Main: `e520d53583b2cd18c06a299e869ec868a913bf73`. 기존31f 대비 3 Commit/7파일 변경, agent-service·Backend 계약 변경 없음은 **사용자/중앙 보고(REPORTED)**이며 이번 독립 원격 조회 결과가 아니다.
- Integration 기준은 `31f0501d5ec910eb5283b518d8107d46458c52c9` 유지. Pull/Merge/Rebase/Reset하지 않았다. 새 Main을 로컬에 반영했다고 표시하지 않는다.
- Backend URL 후보127.0.0.1:8000, 실제 실행 Commit·승인 Project·조회 권한은 계속 대기. Health 포함 실제 API 호출·서버 실행·공동 DB 쓰기 **NOT_TESTED**. 이전 팀원 실행 결과로 대체하지 않는다.
- Native Producer의 `producer_preview_review_required`와 미해결 비용 정책 유지. P01 강제 승인, Option 자동 선택, B29 대신 실행 없음.

### Frontend Agent Workspace 최소 API Mapping

| UI 동작 | Agent API / 필드 | 처리 원칙 |
|---|---|---|
| 연결 상태 | GET 8010 `/health`; data.status/mode/durability | Agent 프로세스 Health만 뜻함. Backend/DB Health와 구분 |
| 실행 버튼 | POST `/agent/v1/runs`, Idempotency-Key | body는 project_id, workflow=intake, mode, expected_project_revision 네 필드만. Revision은 Backend 조회 값 |
| 접수 | HTTP202 data.run_id/status/poll_path | queued는 접수 시점 값. 지금 구현은 요청 내 실행을 기다리므로 진짜 비동기 Queue로 표시하지 않음 |
| 기존 상태 카드 | GET `/agent/v1/runs/{run_id}` G02 | 원본 Schema 유지. failed + WORKFLOW_REVIEW_REQUIRED만으로 업무 장애/승인 완료를 추정하지 않음 |
| 상세 업무 상태 | GET `/agent/v1/runs/{run_id}/result` | data.state, data.blocking_reasons, data.workspace, data.durability 사용 |
| 결과 문서 | workspace.document.project_id/document_version_id/target_id/target_version/content_hash | 실제 반환 값만 표시. null이면 미확인으로 표시; Fixture ID로 채우지 않음 |
| 선택/Revision | workspace.selected_option_id/project_revision/requested_project_revision/backend_transport | 서버가 반환한 값을 표시. UI 로컬 Option 선택은 승인으로 취급하지 않음 |
| 재시도 G03 | POST `/agent/v1/runs/{run_id}/retry` | 현재409 HUMAN_REVIEW_REQUIRED. 자동 재시도 버튼 비활성; 승인 재개 Endpoint 아님 |
| 사람 검토·승인 | 현재 Agent Service에 구현된 승인 Endpoint 없음 | Backend의 사람 권한 UI/업무로 전달. Agent에 Operator/Approver Token 제공 금지 |

G01 body 예시(문서용 placeholder, 실행 증거 아님):

```json
{"project_id":"<BACKEND_RETURNED_PROJECT_ID>","workflow":"intake","mode":"live","expected_project_revision":1}
```

`1`도 예시일 뿐 실제 조회 Revision으로 바꿔야 한다. 기본 `integration.service:app`은 **offline**이며 demo만 허용한다. live 요청을 수용하려면 별도로 승인·구성된 business app/executor/authorize가 필요하다. Offline 기본 Fixture 외 Project는 FIXTURE_CONTEXT_MISMATCH로 차단한다. Frontend가 실제 Project를 Offline Fixture ID로 치환하면 안 된다.

| /result state | 권장 화면 표시 | 다음 행동 |
|---|---|---|
| REVIEW_REQUIRED | 제작계획 사람 검토 대기 | 견적 진행 차단, Backend 검토 경로 안내 |
| HUMAN_APPROVAL_REQUIRED | 검증 후 사람 승인 대기 | 승인됨 표시 금지, 실제 사람 승인 절차로 이동 |
| BLOCKED | 진행 차단 | blocking_reasons 표시; 자동 재실행 금지 |
| OUTCOME_UNKNOWN | 처리 결과 확인 필요 | 재실행 차단, 담당자가 Backend 결과 대조 |
| 401/403 | 인증/접근 권한 필요 | 프로젝트·소유자 권한 확인; Token 표시 금지 |
| 404 | 현재 프로세스에 실행 기록 없음 | 재시작 또는 잘못된 ID 가능. 업무 미실행으로 단정하지 않음 |

현재 G02는 검토 경계에 failed를 반환하고 실제 approval_id가 없으므로 waiting_human을 만들지 않는다. /result의 workspace는 오류 때 null일 수 있다. raw Native 응답, 상세 backend validation, 금액, 승인 레코드 전체는 현재 표시 계약에 없으며 별도 Backend 조회/계약 없이 있다고 가정하지 않는다. 상세 원인 코드도 현재 generic blocking reason으로 제한될 수 있다.

### 5173 / 8000 / 8010 동시 실행 가이드 — 승인 후만 사용

아래는 **명령 준비이며 실행하지 않았다**. 기존 설치만 사용한다. 서비스별 별도 Terminal, localhost 한정, 종료는 해당 Terminal에서 Ctrl+C. 포트 충돌 시 기존 프로세스를 임의 종료하지 말고 담당자와 조정한다.

1. 이진욱이 Backend checkout·실행 Commit·기존 venv·공동 DB 환경·시험 허용 범위를 확인한다. 구형 local checkout을 최신으로 간주하지 않는다. 코드 정렬에 Git 변경이 필요하면 별도 승인한다.
2. Backend 8000을 담당자가 시작하고 승인된 Health/Reader 조회를 확인한다.
3. Agent 8010은 Offline 시연과 Business 실행을 구분하여 시작한다. Business는 신뢰된 authorize(scope)→Principal, executor, 승인 origin/project/operation Grant, 쓰기 시 보호된 recovery ledger를 먼저 구성해야 한다. 기본 app을 live로 승격하는 ENV 스위치는 없다.
4. Frontend 5173을 강신영이 기존 프로젝트에서 실행한다. 별도의 Agent proxy가 아직 없으므로 세 서버가 떠도 Agent Workspace 연결 완료가 아니다.

```powershell
# Terminal 1 / Backend 담당자: 아래 경로는 승인된 실제 값으로 지정
$BackendRoot = '<approved Backend checkout>'
$BackendPython = '<existing Backend venv>\Scripts\python.exe'
Set-Location $BackendRoot
& $BackendPython -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2 / Agent: 승인된 Offline 시연만 (Backend 연결 아님)
$IntegrationRoot = '<actual Integration Worktree>'
$AgentPython = Join-Path (Split-Path $IntegrationRoot -Parent) '12_COMMON_RUNTIME_ENVIRONMENT\.venv-integration\Scripts\python.exe'
Set-Location (Join-Path $IntegrationRoot 'agent-service')
& $AgentPython -B -m uvicorn integration.service:app --host 127.0.0.1 --port 8010

# Terminal 3 / Frontend 담당자: 기존 dependency가 준비된 checkout
$FrontendRoot = '<approved existing Frontend directory>'
Set-Location $FrontendRoot
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Backend ENV/DB 책임은 이진욱, Frontend 개발서버 설정은 강신영, Agent 인증/executor는 김형석이다. 현재 Vite `frontend/vite.config.ts`는 `P2_ENABLE_PROJECT_READ=1`일 때 Health/Project 목록/상세 GET만 허용하고 Reader Token을 서버에서 주입한다. 실제 .env는 열지 않았다. 해당 기능을 켜는 것도 승인된 Backend 연결 범위에서 수행해야 한다. Backend Agent Token·Operator/Approver Token·DB URL을 VITE_* 또는 브라우저에 넣지 않는다.

### 강신영님 전달용 최소 요청서 (전송하지 않은 초안)

> Agent Workspace 연결을 위해 기존 Frontend에 최소 연동만 요청드립니다. 현재 Agent Service는 8010 후보이며 서버 실행은 미승인입니다. 기존5173 proxy는 제한된 Backend GET만 지원합니다. `/agent/v1/runs`, `/agent/v1/runs/{id}`, `/agent/v1/runs/{id}/result`를 동일 origin 개발 proxy로 연결하는 범위와 클라이언트 인증 방식을 협의하고 싶습니다. 기본 Agent app은 Offline이며 실제 업무 app은 별도 구성됩니다. G01 네 필드와 Idempotency-Key를 전달하고, /result의 REVIEW_REQUIRED/HUMAN_APPROVAL_REQUIRED/BLOCKED/OUTCOME_UNKNOWN을 표시해 주세요. G02의 failed/WORKFLOW_REVIEW_REQUIRED는 별도 사람 검토 표시로 처리하며 G03 자동 재시도·Agent 승인 버튼은 지원하지 않습니다. 실제 사람 Review/Option/B29/Approval은 Backend 사람 권한 절차를 유지합니다. Backend Token은 브라우저에 전달하지 않습니다. 요청 취소·Timeout 때 쓰기를 다시 POST하지 않고 받은 run_id로 조회하며, ID가 없거나 재시작되면 담당자 확인을 요청해야 합니다.

필수 협의: proxy route/method allowlist·Origin/CSRF 정책, 사용자별 Principal/Project 권한 연결, Agent 요청 Timeout(기존 Backend GET9초를 그대로 재사용하지 않음), polling 간격/종료조건, 통신 실패 UI, Backend 사람 검토 화면 링크. Agent Service는 현재 CORS 헤더/OPTIONS 처리가 없으므로 5173→8010 브라우저 직접 cross-origin fetch가 동작한다고 가정하지 않는다. CORS를 모두 허용하거나 기존 GET 전용 proxy 제한을 일괄 해제하지 않는다. Frontend 제품 코드는 이번에 수정하지 않았다.

### 실제 조회 실행표 / QA 추가 기록

| 시험 | 승인 후 기록할 증거 | 이번 판정 |
|---|---|---|
| Backend B41 Health / Reader 인증 | 실행 Commit, origin, HTTP/status, request_id(가능 시), 역할별 결과; Token 제외 | NOT_TESTED |
| 지정 Project B04 | 실제 project_id/status/revision/synthetic 및 담당자 허용 | NOT_TESTED |
| 이메일 B06 / 요구사항 | Project binding, 페이지 범위, 출처 ID, 내용 비밀값 제외 | NOT_TESTED |
| 단가 B13 | pricing_date, rate_id/version/kind; 실제 조회 결과 | NOT_TESTED |
| plan 목록/detail / B16 견적 | 반환 plan/document ID·Version·Hash, pagination 여부 | NOT_TESTED |
| Frontend5173→Agent8010 | 인증·G01/G02/result·검토표시·G03차단 | NOT_TESTED |
| 문서·실제 소스 대조 | service.py, frontend/vite.config.ts, package.json, 기존 실행 계획 읽기 | VERIFIED |

기존 SPRINT02 29/29는 기존 증거 그대로 재사용하고 이번 신규 PASS로 집계하지 않는다. Gemini DEF-02/06/07/08 상태와 AUD-T07 NOT_TESTED 유지. 문서 변경이므로 합성 QA 반복 없음. 기존 보고서의 이전 원격 Main 미확인 기록은 역사로 보존하며, 이번 중앙 전달 e520d535 기준을 별도 REPORTED로 추가했다.

공식 Drive/팀 인계 준비물: 이 통합 보고서, integration/README.md, .env.example(빈 Token), CHANGES.md, 기존29개 QA 결과·SHA256. Drive 저장 및 팀 메시지 전송은 **미실행**이며 저장 완료로 표시하지 않는다. 새 승인 정보를 받으면 실제 조회 결과만 이 표에 추가한다.

**중앙 인계:** SPRINT03 Frontend Mapping·Human Review 표시·8010 및3서비스 실행 가이드·강신영 요청 초안 준비 완료. 실제 연결/쓰기/서버 실행은 승인 대기. Native Producer 정책 차단 유지. 기존29 PASS 및 이전 Native Chain 증거 재사용, 제품 변경·Git 작업·환경 변경·QA 재실행 없음.

---

2026-12-07 · TEAM HOPE · 김형석 · PROJECT 2 BRAINSTORM #05

## 1. 최종 판정

**승인된 구현·합성 경계 검증 PASS. STEP05 실제 조회 / STEP06 실제 업무 실행 NOT_TESTED. 전체 실제 업무 통합 REVIEW_REQUIRED.**

사용자가 이번 작업 중 확인한 승인 상태: `http://127.0.0.1:8000`은 후보, Main 기준31f0501, 실행 Commit·Project ID·조회/쓰기 권한은 이진욱과 협의 중. 실제 서버 연결과 DB 쓰기는 명시적으로 미승인이다. Token은 채팅이나 문서에 기록하지 않으며 승인된 로컬 환경에서 분리 주입한다. 따라서 실제 연결 실행만 보류하고 구현·합성 시험을 계속했다.

기존 STEP03 28 PASS와 STEP04 22 PASS 증거를 보존했다. 이번 최종 집중 실행은 **신규 고유 29 PASS / 0 FAIL**이다. Backend 변경 영향 시험 17개도 담당 작업에서 PASS였지만 신규 29개에 중복 합산하지 않는다. 전체 독립 Agent QA와 공통 Runtime 설치/QA는 반복하지 않았다.

[최종 결과 JSON](evidence/sprint02-qa-20261207T105020307454Z/results.json) · [시험 로그](evidence/sprint02-qa-20261207T105020307454Z/test-run.txt) · [A/B 업무 경계 결과](evidence/sprint02-qa-20261207T105020307454Z/business-boundary.json) · [SHA-256](evidence/sprint02-qa-20261207T105020307454Z/SHA256.json)

## 2. 구현과 재사용

모든 제품 변경은 `agent-service/integration` 내부에 있다. 기존 Native 파일·Schema·Fixture·Reference 58개는 변경하지 않았다. [기존 Source Manifest](SOURCE_MANIFEST_STEP04_v0.3.json)를 그대로 재사용한다.

| Track / 파일 | 실제 구현 | 제한 |
|---|---|---|
| A: backend.py | mode=http, HTTPActivationGrant, 실제 AsyncHTTPTransport 구성, URL/Project/operation별 명시 승인, Reader/Agent 토큰 분리, Schema/Revision/Version/Hash, B41 Health·B16 견적 목록, 쓰기 예약 | 실제 요청 미실행. Grant는 신뢰된 Host의 승인 기록이며 권한을 자체 발급하는 수단이 아님 |
| B: business_handoff.py | 저장 요청/응답·최신 계획·실제 형식의 사람 Review·B29·현재 Project·Option·단가·Evidence 바인딩. Native 정책/단가/B14 wire 검증 재사용 | 승인 가능한 `p0-synthetic-candidate`만 지원. Native ProducerOutput을 승인 가능한 계획으로 변환하지 않음 |
| C: service.py | plain ASGI, Health, G01 실행 요청, G02 상태, G03 재시도 차단, /result 구조화 출력. 기존 IntegrationHost 기본 Offline 실행 | 서버 미기동. Business 실행기는 신뢰된 Host가 주입해야 함; 전체 Live Agent Host는 아직 연결되지 않음 |
| business.py | BusinessWorkflow.read_project 및 estimate_reviewed: 새 Backend 조회로 바인딩 갱신→B14→B17→B18→Human Approval 대기 | 이미 검토된 candidate의 업무 API 경계. Communication/PM/Producer의 실제 업무 생성부터 이어지는 전체 Host는 아님 |
| recovery.py | FileReservationLedger: atomic exclusive 파일 생성·fsync, Hash만 저장, 재시작 후 이미 예약된 쓰기 재전송 차단 | 실행 복구 기록일 뿐 업무 DB가 아님. 성공 결과 복구·자동 재개·운영자 조정은 미구현 |
| run_sprint02_qa.py / 신규 tests 5개 | 이번 변경 경계만 실행하고 덮어쓰지 않는 증거 저장 | 실제 Backend 산술/DB/사람 승인/Frontend 브라우저 E2E 검증은 아님 |

HTTP 모드 기본 네트워크 재시도는 0, 제한된 읽기 재시도만 기존 정책에 따라 허용한다. 쓰기는 전송 전에 durable ledger 예약이 필요하다. Timeout/불명 상태를 성공이나 Mock으로 대체하지 않는다. URL의 호스트 대소문자·기본 포트·trailing slash 차이는 같은 origin 예약으로 정규화했다. 예약을 지우거나 실행기/기록 디렉터리를 바꾸어 불명 쓰기를 반복하면 안 된다. 디렉터리 손실·다중 PC 간 공유·전원 장애 전체 시나리오는 NOT_TESTED다.

## 3. 실제 실행한 연결과 입력·출력

합성 HTTP 시험은 `mode=http` 승인 분기를 사용하되 **httpx2.MockTransport를 주입**하여 소켓 연결 없이 Request/Response Schema, Reader/Agent Bearer, 실제 응답에서 전달되는 ID/Version/Hash 경계를 실행했다. ASGI 시험도 in-process ASGITransport로만 실행했다. 시험용 Grant/Token/ID는 모두 합성이다.

BusinessWorkflow 시험 입력은 Backend 형식의 candidate 저장·검토·B29 기록이다. `PRJ-a95e8397`, `PLANV-c927d3` 등의 임의 합성 반환 ID를 사용해 고정 STEP04 ID 의존성을 제거했다. A/B는 이번 candidate에서 **서로 다른 항목 배열**로 B14에 전달된다. 결과에서 반환된 `document_version_id`, `target_version`, `content_hash`를 B17/B18에 사용하고 사람 승인 대기로 종료한다. 계산 값은 응답 그대로 전달하며 AI가 금액을 만들지 않는다. 저장된 응답 금액의 실제 서버 계산 정확성은 NOT_TESTED다.

대표 HTTP 경계 시험은 B04·최신 plan 목록·detail·B13 조회 후 B14 작성과 B17 재조회, B18 검증을 실행했다. 합성 POST 2회, 실제 Backend Mutation 0회다. B18 실패는 BLOCKED, Timeout은 OUTCOME_UNKNOWN이며 사람 승인 여부는 항상 false다.

현재 Native Verification Runtime은 Mock 사례와 고정 Reference를 전제로 한다. 이번 업무 경계는 Backend B18 검증 응답을 사용하며 이를 Native Verification 전체 실행 성공으로 표현하지 않는다. Native format 미지원도 그대로 유지한다.

## 4. Producer–Estimator 핵심 차단 사항

`backend/api/plan_service.py:eligible`은 result_schema_version=0.1인 Native Producer Preview에 `producer_preview_review_required`를 반환한다. Estimator 원본 `estimator/workflow.py:Estimator.run` 역시 producer_output을 `UNRESOLVED_POLICY`로 차단한다. ProducerRuntime 자체도 offline/mock provenance를 요구한다.

따라서 기존 P01을 accepted로 바꾸거나 fee/contingency를 임의로 not_required로 바꾸지 않았다. 다음 연결은 별개로 구분한다.

1. **현재 구현:** 이미 Backend가 승인 가능한 candidate를 저장하고 사람이 검토한 경우, 실제 반환 문서 식별자·검토·전환 기록으로 B14 요청을 구성하는 Adapter.
2. **아직 차단:** 실제 Native ProducerOutput의 비용·일정·정책을 보존하면서 사람 Review 후 Backend가 견적 가능 상태로 인정하는 공동 계약.

candidate에는 Native Estimator가 요구하는 crew/work_dates/schedule/risks/equipment_confirmations 전체 구조가 없다. 이 값을 창작해 Native Context를 꾸미지 않는다. `estimator_review_hash=None`, 별도 `adapter_context_hash`, 실제 Backend `content_hash`를 명확히 구분한다. Native `check_review`의 human_fixture를 실제 사람으로 위장하지 않고 Backend 검토 바인딩을 독립 검증한다.

사람 Review 조회용 별도 GET API는 현 계약에 없다. PlanDetail의 review와 신뢰된 Host가 기록한 사람 Review 요청·B29 응답을 결합해야 한다. 공개 Agent 실행 요청에 Review/B29 증거를 직접 넣을 수 없다. 이 기록 전달·재시작 복원 계약은 Backend/Frontend와 확정해야 한다. 최종 B14에서 Backend가 자신의 저장된 Review와 B29를 다시 검증해야 한다.

## 5. Frontend / G01–G03 계약

| Endpoint | 동작 |
|---|---|
| GET /health | 프로세스 Health·mode·메모리 저장 한계·8010 후보 표시; Backend Health 성공을 뜻하지 않음 |
| POST /agent/v1/runs | G01 네 필드 project_id/workflow/mode/expected_project_revision 및 Idempotency-Key. 새로운 승인 필드 허용하지 않음 |
| GET /agent/v1/runs/{id} | 원본 RunSnapshotEnvelope Schema에 맞는 G02 상태 |
| POST /agent/v1/runs/{id}/retry | G03은 409 HUMAN_REVIEW_REQUIRED. 재시도를 승인/자동 재실행으로 사용하지 않음 |
| GET /agent/v1/runs/{id}/result | Frontend 전용 확장: 실제 업무 상태·Blocking Reason·Project Revision·문서 ID/Version/Hash·선택 Option·미승인 표시 |

Business 모드는 `authorized=True`, executor, async authorize(scope)→Principal 콜백을 모두 요구한다. Principal의 read/run Project 범위와 run 소유권을 검사한다. idempotency는 소유자별로 분리하며 다른 사용자의 key가 같은 Host 요청으로 합쳐지지 않는다. 문서 Project가 요청과 다르면 내용을 노출하지 않고 BLOCKED 처리한다. Backend Reader/Agent Token을 Frontend 클라이언트 인증 Token으로 재사용하지 않는다.

기존 G02의 waiting_human에는 실제 approval_id가 필요하다. 없는 ID를 만들지 않기 위해 검토 중단은 기존 Communication 정책과 같이 `failed / WORKFLOW_REVIEW_REQUIRED`로 표현하고, `/result`에서 REVIEW_REQUIRED/HUMAN_APPROVAL_REQUIRED를 제공한다. Frontend는 failed만 보고 일반 장애로 표시하지 말고 이 계약을 반영해야 한다. 서비스 실행은 요청 안에서 직렬로 완료되며 최대100개 메모리 run을 유지한다. 202는 접수 기록이고 실행 대기열/내구성 보장을 뜻하지 않는다. Frontend 자체 코드는 수정하지 않았다.

## 6. QA / Gemini Audit

각 실행의 Test ID, 입력, 전제조건, 절차, Expected/Observed/Verdict와 Evidence는 결과 JSON에 기록했다. 구체적인 변조값·Assertion은 해당 테스트 함수에 있다.

| 테스트 모듈 | 고유 수 | 확인한 경계 |
|---|---:|---|
| test_backend_sprint02 | 9 | 명시 승인·URL/Project/operation·역할·Health·B16·권한 오류·Timeout·재시작 예약·origin 정규화 |
| test_business_handoff | 3 | A/B 다른 항목, 비초기 Version/Revision, 입력 보존, 18개 실패 Gate |
| test_service_sprint02 | 9 | ASGI Health/G01/G02/G03, Schema, 중복, 크기/필드, 인증/Project/소유권, 문서 표시·교차 Project 차단 |
| test_business_workflow | 6 | candidate 업무 경계·실제 형태 HTTP 전송, 미승인 차단, 검증 실패, replay/충돌/Unknown, 조회 probe |
| test_recovery_sprint02 | 2 | 새 ledger 인스턴스의 중복 차단, 손상 기록 fail-closed, payload 미저장 |

| Issue | 현재 판정 / 근거 |
|---|---|
| DEF-01 | 기존 Offline PM Adapter 제한 해결 범위 유지. 이번 HTTP transport 구현은 전체 Native Agent live 연결을 의미하지 않음 |
| DEF-02 | INTEGRATION_REQUIRED — candidate Handoff PASS, Native ProducerOutput 정책 차단 남음 |
| DEF-03 | NOT_VERIFIED — 유료/Live LLM 호출 없음 |
| DEF-04 | INTENTIONAL_SAFETY_CONTROL — 프로젝트 생성·사람 승인 권한은 Agent에 부여하지 않음 |
| DEF-05 | 기존 고정A 제한 해결 유지. candidate A/B 항목 선택 PASS; 실제 사람 UI는 NOT_TESTED |
| DEF-06 | REVIEW_REQUIRED — durable 예약으로 재전송 차단 보완. 완전한 Journal/결과 복구/다중 Host 영속성 미완료 |
| DEF-07 | REVIEW_REQUIRED — Backend 7개 정적 검토는 담당자 보고, 실제 실행 Commit 확인 대기 |
| DEF-08 | INTEGRATION_REQUIRED — V0.14 모의 HTTP 계약 PASS, 실제 서버 계약 확인 대기 |

AUD-T01/02/05/06/08/10은 이번 경계 시험과 연결한다. AUD-T03 Live LLM, AUD-T07 실제 Backend는 NOT_TESTED. AUD-T09 PM 완료 역행은 STEP03 증거 재사용. 기존 INT Matrix 전체 완료로 합산하지 않는다. Finance B26 HTTP409/payment_rejection_requires_schema_review 및 B35 live HTTP501은 유지하고 성공으로 대체하지 않는다. Negotiator/Finance/Run/Event는 후속 통합 범위이며 최종 제품에서 제외하지 않는다.

## 7. 코드 검토·협업·개발 기록

사용자가 범위·금지 작업·별도 실제 연결 승인 경계를 지정했다. AI는 HTTP/Handoff/Service를 파일별로 병렬 구현하고 root가 업무 경계·복구 기록·종합 시험을 연결했다. 초기 신규 모듈 부재 실패를 확인한 뒤 구현했다. HTTP 종합 시험에서 Project와 ProjectDetail 응답 차이를 발견해 테스트 응답을 올바른 계약으로 수정했다. 단위 합성 데이터를 실제 데이터로 기록하지 않았다.

최종 독립 검토에서 두 중요 사항을 수정했다.

- Business 결과의 최상위 document가 Frontend에서 누락됨: 회귀 시험 RED→GREEN, Project 바인딩과 안전한 표시 추가.
- 동일 origin의 URL 표기 변경으로 예약 키가 달라짐: 요청 2회 FAIL→1회 PASS, canonical origin으로 수정.

설계 결정: Native 정책 차단을 유지한다. 제거하면 미검토 비용 정책을 승인으로 취급할 위험이 있으므로 팀 계약 변경 전에는 원본 Preview 이후 실제 체인을 실행하지 않는다. UI 원본 G02에는 가짜 approval_id를 추가하지 않는다. 스킬의 일반 Git Commit/새 Worktree/전체 QA 절차보다 사용자의 기존 Worktree·Git 금지·집중 QA 지시를 우선했다.

## 8. Main / Git / 보존

Integration HEAD 기준 `31f0501d5ec910eb5283b518d8107d46458c52c9`, Branch `feature/ai-multi-agent-integration`. 최신 원격 Main 읽기 확인을 시도했으나 GitHub connector 도구 사용 실패 및 `git ls-remote`의 github.com:443 연결 실패로 **최신 원격 Main NOT_VERIFIED**. 로컬 ref를 원격 최신 결과로 대체하지 않았다. 제한 해제나 Fetch/Pull/Merge/Rebase/Reset을 하지 않았다.

공식 PR 순서: Communication → Producer → Estimator → Verification → PM → Negotiator → Finance. 병합 직전 담당자가 최신 Main/실제 병합 Source를 확인해야 한다. CHANGES 충돌 및 Reference Hash 보존 조건은 이전 계획을 유지한다.

[보존 기록](SPRINT02_PRESERVATION_AFTER.json)에 시작 대비 변경 목록·SHA-256·Git index/HEAD·기존 Native Hash·이전 QA 보존 결과를 기록한다. 독립 Agent·Backend·Finance Wheelhouse·.env·공동 DB는 변경하지 않았다. 제품 원본 58개 및 이전 QA 증거 Hash를 확인하지만 모든 기존 Worktree 본문의 재조사는 하지 않는다. Git Stage/Commit/Push/Merge, 패키지 설치, 실제 서버/DB/LLM 실행 없음. 공식 Drive 업로드와 외부 메시지 전송도 미실행이다.

## 9. 재현·ENV 및 다음 승인

공통 Python은 Workspace `12_COMMON_RUNTIME_ENVIRONMENT/.venv-integration/Scripts/python.exe`, cwd는 Integration `agent-service`다. 팀원 PC 경로를 동일하다고 가정하지 않는다. 설치나 새 venv는 필요 없다.

```powershell
$IntegrationRoot = '<실제 Integration Worktree 절대 경로>'
$Python = Join-Path (Split-Path $IntegrationRoot -Parent) '12_COMMON_RUNTIME_ENVIRONMENT\.venv-integration\Scripts\python.exe'
Set-Location (Join-Path $IntegrationRoot 'agent-service')
& $Python -B -m integration.run_sprint02_qa
# 기대: 29 PASS, 0 FAIL, 새 evidence 경로. 서버/DB 연결 없음.
```

Agent Service를 나중에 승인 후 시작할 때의 Offline 명령은 `& $Python -B -m uvicorn integration.service:app --host 127.0.0.1 --port 8010`이다. **이번에는 실행하지 않았다.** 이 app은 Offline이며 이를 실행했다고 실제 업무 연결이 되지는 않는다. Business 배포에는 검증된 인증 콜백과 업무 executor, 명시 Grant 및 ledger 디렉터리를 구성해야 한다. 서버 실행 승인 전에는 명령을 실행하지 않는다.

Backend 8000 / Frontend 5173 / Agent Service 8010 후보. BACKEND_API_URL은 승인된 origin만 사용한다. P2_READ_TOKEN/P2_AGENT_TOKEN은 Host에서 안전하게 주입하고 Worker·Frontend에는 전달하지 않는다. P2_AGENT_PRINCIPAL_ID와 DB 설정은 Backend 담당이다. Operator/Approver Token은 사람 전용이다. 기존 실제 .env는 읽거나 바꾸지 않았다.

다음 실행 선행 조건:

1. 이진욱: 실행 Commit, 승인 URL, 합성 Project·Revision, Reader 조회 범위 확정. B03 목록은 Project 필터가 없어 현재 미허용이며 승인된 Project를 B04로 조회한다. 전체 목록 조회는 별도 범위를 합의해야 한다.
2. 팀/강사: Native Producer 비용 정책·Review eligibility와 실제 사람 Option·B29 증거 전달 계약 결정. Native Preview 차단을 임의 해제하지 않는다.
3. 승인된 읽기만 먼저 실행: B41 Health, B04/B06/B13/plan/B16 조회, 실제 ID/Version/Hash 기록. 페이지가 남으면 전체 조회 완료라고 하지 않는다.
4. 지정 Project와 API별 쓰기·한도·전후 검증 승인 후 Communication 초안/계획 저장, 승인 Gate, 견적/검증을 단계적으로 연결. 실제 승인 지점에서 사람 결정을 기다린다.
5. Frontend 담당: G02 검토 오류와 /result 확장 계약, 인증·Owner 범위·8010 실행 책임 합의. 실제 브라우저 E2E 별도 실행.

## 10. 중앙 BRAINSTORM #05 인계

SPRINT02 HTTP activation/권한·candidate Handoff·Agent Service·복구 예약·Frontend 출력 구현과 집중 QA 29/29 PASS. 실제 서버·Backend API·DB·유료 LLM 호출은 0이며 미승인 상태를 유지했다. 원래 Producer P01 미승인·사람 Option/Review/B29/B20/B23 권한을 보존했다. Backend의 Native Producer Preview eligibility와 비용 정책, 실제 사람 검토 증거 전달, 실행 환경 승인이 첫 실제 체인의 차단 사항이다. 완성된 실제 Multi-Agent Integration으로 보고하지 않는다. 다음 SPRINT는 위 선행 조건을 확정한 후 실제 Reader 조회부터 시작하며, Negotiator·Finance·Run/Event는 후속 최종 범위로 유지한다.

## V2.5 actual business execution and V0.15 transition ? 2026-12-07

- B08 POST /api/v1/email-drafts: HTTP 201 PASS. Exact approved request body and current inquiry/revision 1 verified before submission. Key: `prj001-r1-v24-email-draft-01`. Returned document: `DOC-3a8aa62ef4fe4e96a5404f715ff35bcc`; draft `DRAFT-89d473f062364c6bbd4409800336cb05`. B09 reread matched body, recipients, subject and content hash. No email delivery.
- B12 POST /api/v1/rag/search: HTTP 503 SERVICE_UNAVAILABLE, FAIL / follow-up REVIEW_REQUIRED. Key: `prj001-r1-v24-rag-search-01`. One attempt only; no new-key replay. No valid Evidence obtained. Exact server-side cause NOT_DETERMINED; no assumption that Reference IDs replace RAG Evidence.
- Detached Backend worktree `p2-backend-shared-fb8a846`, HEAD `fb8a846ba473ba1e15b145883145fc4e97ffeb97`. Existing Backend venv import and pip check PASS. Shared .env safely copied byte-identically, ignored, new worktree CLEAN. No package install, migration or seed.
- Verified old PID 27552 received terminal Ctrl+C; port subsequently released. New launcher PID 41824 / server PID 24556, 127.0.0.1:8000, process-only P2_REFERENCE_CATALOG=1. Startup complete and target=SUPABASE log observed. Server remains running. Rollback not needed or tested.
- New focused actual GET checks: 13/13 PASS, separately counted from earlier QA: Health, PRJ-001, saved B08 preservation, B13 exact rate preservation, Reference list, pagination, five category filters, actual-name search, actual-ID detail with source/license. Every response validated against pinned V0.15 schema. This does not establish exhaustive catalog coverage or Frontend E2E.
- PRJ-001 remains inquiry / revision 1. Communication/PM prepared context updated with actual draft document and RAG failure. Native chain was not re-executed; PM planning gate remains blocked. Producer Preview remains REVIEW_REQUIRED and cannot be promoted to an approved candidate.
- Next gate: Backend owner diagnose B12 503; separately approve a bounded retry after recovery. Human must resolve scope/dates, producer_fee/contingency cost_exclusions and Option selection. Operator B29, candidate save, Plan Review, estimate, B18/B19 and B20 were NOT_TESTED / NOT_EXECUTED in this scope. A concrete plan-save approval request requires valid Evidence and human policy decisions first.
- Reference public prices remain separate from approved B13 operating rates; no data changes. Frontend proxy/Business Executor and three-service E2E remain REVIEW_REQUIRED. No Git stage/commit/push/merge, independent Agent edits, direct DB access or paid LLM calls.
- Evidence: `docs/multi-agent-integration/evidence/v25-business-20261207T121410158568Z/results.json`; `docs/multi-agent-integration/evidence/v25-server-transition/reader-reference-results.json`, `transition.json`, `prepared-context-v25.json`, `SHA256.json`. Local hashes verify artifact integrity, not an independent signature. Previous QA counts preserved without aggregation.
- Central handover: actual B08 draft saved and preserved across V0.15 transition; Reference Reader boundary passed. B12 503 blocks policy Evidence and Producer candidate. Actual full business integration remains REVIEW_REQUIRED. These handover notes are prepared, not sent to teammates or Drive.

### V2.5 repeated instruction reconciliation ? 2026-12-07

User reconfirmed pre-transition PID 27552 and SUPABASE console evidence. Current listener independently rechecked: 127.0.0.1:8000 PID 24556. Health, PRJ-001 and existing B08 document GETs returned HTTP 200; project remains inquiry/revision 1 and saved draft body/recipients/subject/hash unchanged. Evidence SHA256 verified. No new B08/B12 POST, server restart or Reference QA repetition. Existing B12 503 remains unresolved. Escalated EZ Git read encountered ownership protection; no safe.directory modification. Native sandbox Git read used separately for pinned HEAD verification. These reconciliation reads are not added to the prior 13-test QA count.

## DAY06 V2.6 — 2026-12-08 · REVIEW_REQUIRED

오늘의 신규 증거만 추가한다. 이전 합계와 합산하지 않는다. Integration HEAD31f0501 및 기존 미추적 소스를 보존했다.

### B12 진단과 복구 상태

현재 기존 Backend venv에 faiss/numpy/sentence_transformers/huggingface_hub/torch가 모두 없다. 실제 로컬 정책5개로 SearchEngine.rank를 실행해 SearchUnavailable를 재현했다. 정책 registry/file/hash5개는 정상, 지정 bge-m3 revision snapshot은 현재 기본/프로세스 cache 경로에 없다. 모델 lazy init이므로 서버 startup은 RAG 준비 완료가 아니다. 과거503 내부 traceback이 없어 당시 유일 원인이나 공동DB corpus 정상 여부까지 확정하지 않는다. 현재 환경의 확정 blocker는 RAG runtime 부재다. 설치/다운로드/B12 재시험0.

[Backend 담당자 변경 요청 및 한정 재시험 승인 묶음](evidence/v26-recovery/BACKEND_REQUEST.md)을 준비했다. requirements-rag 핀 검토·패키지/모델 준비·로컬 준비 검증·서버 재기동·기존 key 예약 조정 후 같은 B12 본문 최대1회가 범위다. 새 key 우회, 직접DB, seed/migration, 유료LLM, 사람 승인 대행은 제외한다. 실제 외부 전달은 채널/수신자 확인 대기.

### 현재 PRJ-001과 Backend

초기8000 listener가 없어 기존 승인된 fb8a846 checkout/Backend venv/.env/P2_REFERENCE_CATALOG=1로 재기동했다. launcher31956/server28684, localhost8000. Health 로그 target=SUPABASE. 기존 프로세스 강제종료0, 설정파일 수정0.

현재 Reader GET6개 HTTP200: Health/PRJ-001/기존Draft/plans/estimates/approvals. 이는 최신 상태 관측이며 기존 QA 합계에 추가하지 않는다. PRJ-001 inquiry/revision1, plan0/estimate0/approval0, 목록 next_cursor=null. B08 DOC-3a8aa62ef4fe4e96a5404f715ff35bcc version1 및 hash/body/subject/recipients 모두 이전과 일치. 새 초안/발송/업무쓰기0. 사람 비용제외·일정·Option·Plan Review·B29·B20 미실행. Producer Preview 제한과 p0-synthetic-candidate 조건 유지, Producer 이후 실제 체인 BLOCKED.

### Frontend 및 Integration 수정

Integration service.py가 Host의 BLOCKED 사유를 일반 코드로 덮던 문제를 수정했다. 고정된 안전 코드만 result.blocking_reasons에 보존하며 임의 문자열/비밀값/원문 예외는 숨긴다. HUMAN_REVIEW_REQUIRED와 approved=false 유지. 신규 집중5 PASS(수정전3 FAIL/2 PASS), 영향 기존 Service9 PASS. 합성 ASGI 범위이며 브라우저/실제 업무 E2E로 승격하지 않는다.

[강신영 인계](evidence/v26-frontend/HANDOVER.md): 기존 Frontend에 Agent/Reference proxy/client 없음, AgentLog/EvidencePanel은 UI mock. 재사용 가능한 설치된 frontend 의존성 부재. 제품Frontend 수정/설치0. 기본 integration.service:app은 offline, business authorize/executor/grant/ledger는 완성된 Native 체인 연결이 아니다. 5173/8010은 시작하지 않았고 3서비스 E2E NOT_TESTED.

### STEP06 신규 독립 QA

기존88 ID를 재설계하지 않았다. INT-T03/SQA-005/SQA-012/SQA-013의 LOCAL MOCK Host 경계4 ID PASS/FAIL0. 전송전 권한·프로젝트 차단, 응답유실 UNKNOWN/재전송방지, 별도프로세스 재시작/손상예약 차단 확인. 실제 Backend403/DB장애/전체88개/E2E로 승격하거나 교차참조 ID로 중복 집계하지 않는다. 실제 B12 의존시험 NOT_TESTED/readiness BLOCKED. [실행 보고](../../../17_SYSTEM_QA_TEST_CASES/P2_QA_STEP06_V26_Execution_20261208.md).

### GitHub / Drive / 중앙 인계

GitHub connector REST 전체 PR6개 및 main commit을 오늘 읽기 확인했다. 최신 main=fb8a846ba473ba1e15b145883145fc4e97ffeb97. PR1 shared, PR2/3/5/6 backend, PR4 frontend 병합. Communication/Producer/Estimator/Verification/PM/Negotiator/Finance 공식 Agent PR은 전체 목록에서 발견되지 않았다. 일곱 Agent 병합 완료로 보고하지 않는다. 공식 순서는 유지하며 Stage/Commit/Push/Merge/Fetch0. 검색 도구가 PR1만 반환하여 REST collection6개로 교차확인했다.

Drive 저장 및 중앙 BRAINSTORM #05 전달용은 이 보고서와 Backend/Frontend 인계, STEP06 보고, hash manifest로 준비했다. 업로드/외부발송0. 새 발표 가능 범위는 실제 B08 보존/Backend 조회, 기존 합성 통합 시연, 새 안전경계 시험과 차단사유 표시다. 전체 실제 업무통합/Frontend E2E/사람승인 완료 시연은 불가.

근거: evidence/v26-recovery/{diagnosis.json,current-reader.json,github.json,backend-stderr.log,SHA256.json}, evidence/v26-frontend, 17번 STEP06 증거. 전체 상태 REVIEW_REQUIRED. 남은 핵심은 RAG 패키지·모델 준비 승인, 공동DB corpus 확인(필요시 담당자), 사람정책/일정/Option, FE 담당자 연결과 의존성 준비, 실제 workflow 및 E2E다.

## DAY06 V2.7 — RAG 복구 및 최종 통합 준비 · 2026-12-08

**B12 검색 복구 PASS / 전체 업무통합 REVIEW_REQUIRED.** V2.6 구현·기존 QA는 유지했으며 아래만 신규 결과다.

### 설치와 공식 모델

기존 Backend venv `p2-backend-local-9d59533/.venv`에 공식 requirements-rag.txt 핀을 설치했다: torch2.15.0+cpu, sentence-transformers6.3.0, transformers5.25.0, faiss-cpu1.16.0, numpy2.5.5, huggingface-hub2.5.0. 하위 의존성 포함35개 추가, 기존32개 버전 변경0, 설치후67개. 설치 전후 pip check 모두 No broken requirements found. Backend venv만 사용했으며 공통 Agent venv 수정0, 삭제/재설치0. 설치계획·실제 report·전후 버전은 evidence/v27-recovery에 저장했다.

공식 BAAI/bge-m3 revision `5617a9f61b028005a4858fdac845db406aefb181` 고정. pip/HF/Xet cache 모두 Workspace `12_COMMON_RUNTIME_ENVIRONMENT/rag-cache/` 내부. 실제 모델 snapshot은 `huggingface/hub/models--BAAI--bge-m3/snapshots/<revision>`. 공식 pytorch_model.bin 2,271,145,830 bytes와 공급자 SHA256 일치. 라이선스 metadata MIT. 모델변경/원격코드신뢰/유료LLM0.

초기 준비에서는 해당 revision에 없는 safetensors 파일을 선택해 가중치가 빠졌고, 공식 bin을 보완한 뒤에도 huggingface-hub2.5.0의 IncompleteSnapshotError가 발생했다. 변경 없는 Backend loader는 필터 없는 local_files_only snapshot을 요구하므로 같은 revision의 전체30개 snapshot 파일을 완성했다. 실패 로그와 중간 manifest는 보존했고 최종 model-manifest.json의 weight_verified=true만 최종 증거다. 이후 기존 Backend SearchEngine + 로컬 정책5개 검색 PASS,11.67초. 개발 정책을 검색한 결과이며 실제 Backend API 결과와 구분한다.

### 정상 재시작과 실제 B12

V2.6 server28684의 parent31956/uvicorn/8000 소유를 확인하고 Ctrl+C로 정상 종료했다. Shutdown complete와 포트 해제를 확인했다. 기존 fb8a846/.env/Backend venv에 Workspace HF 캐시 및 offline 모델 로딩 플래그만 프로세스 주입해 재시작했다. launcher29260/server33228,127.0.0.1:8000. Health200, target=SUPABASE 로그 확인. Backend 제품코드/.env/공식 모델상수 변경0, migration/seed/직접DB0.

기존 B12 key `prj001-r1-v24-rag-search-01`와 본문을 그대로 사용해 V2.7 명시 승인된 재시험1회 수행했다. V2.5 예약파일을 삭제/수정하지 않았고 V2.7 일회 예약과 원본문hash를 새 실행 증거로 기록했다. Backend의 트랜잭션 rollback·동일key/body 멱등/재검증 코드를 확인하고 서버에 reconciliation을 맡겼다. 결과불명 자동재전송0, 새 key로 실패우회0.

**HTTP200 /9.53초 / 실제 유효 match1 / needs_review=false**. Source POL-02, Chunk `CHUNK-POL-02-bb71679758dbfd8a94a6c1c12a88926b7bd0599e20d85a7153ad36cc20cf751a`, score0.543504. 실제 반환 본문·URI·Source/Chunk·원본hash·score 범위·응답schema 검증 PASS. 등록된 합성 개발 정책이며 Fixture/Reference ID를 실제 응답으로 대체하지 않았다. B12에는 별도 evidence_id 필드가 없고 실제 chunk_id가 후속 evidence_ids다. 문서 evidence_link_id는 견적 저장 시 Backend가 생성한다.

### Producer 입력 준비 및 남은 업무 승인

실제 PRJ-001 inquiry/revision1 유지. 기존 B08 version1/hash/body/subject/recipients 및 전후 project/draft 일치. 실제 plans/estimates/approvals0, 최신목록 끝 확인. B13 운영단가20개가12월8일 기준 유효, KRW/단가버전/합성속성 검증. 새 초안·발송·계획·견적·상태전환·사람승인0. B12 자체 멱등 receipt만 승인 범위다.

POL-02는 촬영·납품 정보 확인에 적용 가능하지만 단가 정책POL-01은 원검색에서0.479766으로 threshold0.50 아래여서 실제 응답에 없다. 따라서 **Producer Candidate 생성/GO/blockers0 조건은 미충족**이며 p0-synthetic-candidate를 가짜 생성하지 않았다. 실제 입력은 [producer-candidate-inputs.json](evidence/v27-recovery/producer-candidate-inputs.json)에 모았고 backend_saved/can_submit_estimate=false, Plan Version/Hash=null을 유지했다.

[다음 업무 승인 묶음](evidence/v27-recovery/NEXT_APPROVAL_BUNDLE.md)에 별도 정책 검색1회 후보, 일정·창작요구·비용제외·Option 사람결정, 사람 초기B29→Candidate→Plan Save→사람Review/B29→B14/B18→별도B19/사람B20 순서를 정리했다. 로컬 단가정책 검색안은POL-01 score0.638583이지만 실제 B12 Evidence가 아니다. 승인된 복구 재시험1회를 사용했으므로 추가 서버 검색0. 제작자 수수료/예비비 제외와1000bps 테스트 수수료 정책을 혼동하지 않는다. 실제 Option 미생성, 사람결정 없음. Native Preview 제한 유지.

### 병렬 연결·QA·PR·발표

- 실제 업무 Executor 준비: 기존 G01 intake를 estimate_reviewed에 바로 연결할 수 없다. 실제 Candidate/Review/B29/최신Version/Hash와 승인된 executor/authorize/grant/ledger가 필요하다. B19는 Adapter allowlist 밖이며 Native Verification live와 B18 Backend 검증은 별도다. 제품코드 변경0. wiring 확인용 기존 집중 시험1 PASS는 신규QA로 집계하지 않는다.
- Frontend 담당자용 최소 Proxy/Client·상태/Source 표시·인증계약을 [인계 문서](evidence/v27-handover/EXECUTOR_FRONTEND_HANDOVER.md)에 준비. Frontend 제품코드/패키지 변경0,5173/8010 미기동, 실제 E2E NOT_TESTED. Backend8000만 실행 중.
- STEP06 V2.7: SQA-014 PASS1, SQA-017 REVIEW_REQUIRED1, FAIL0. 후자의 Reference→Evidence/Rate 대체차단2변형은 통과했으나 출처UI/실제Backend 미시험. V2.6 4ID 재실행0, 전체QA 반복0. [17번 보고서](../../../17_SYSTEM_QA_TEST_CASES/P2_QA_STEP06_V27_Execution_20261208.md).
- V0.14 기존 path/schema와 V0.15 정적 비교: 기존변경0,Reference GET2개 추가. 이는 실제 업무쓰기/E2E 검증이 아니다.
- GitHub 7 Agent remote branch와 owner-context local HEAD 모두 일치. main=fb8a846,각Agent main 대비 diverged/behind42. Communication/Producer 비교 목록300개는 cap 가능성을 명시. 병합충돌/최신CI 미검증. 공식 순서별 [7 PR 본문 초안](evidence/v27-handover/PR_DRAFTS.md)을 준비했으며 PR생성/Stage/Commit/Push/Merge0. 기존 로컬 미커밋 작업은 보존.
- [5분 발표가이드](evidence/v27-handover/PRESENTATION_GUIDE.md) 준비. 현재는 실제RAG 검색 복구·등록정책근거·B08보존·실제조회와 기존 합성 통합 흐름을 구분해 시연 가능. 실제 Candidate→견적→사람승인/Frontend E2E 완료로 발표할 수 없다. Drive업로드/팀외부발송0,전달용 준비만 완료.

핵심 Blocker: 실제 POL-01 추가조회 승인, 사람 일정/요구·cost_exclusions·Option, 승인된 Candidate 생성경로(유료LLM 미승인), 실제 Review/B29, FE 연결, Native Verification live 및 B19 호출계약. RAG 설치 자체는 복구됐으며 이를 전체통합 완료로 승격하지 않는다. 주요 증거·source hash는 evidence/v27-recovery/SHA256.json 및 v27-handover/SHA256.json. 서버 활성 로그는 별도 snapshot으로 고정한다.

## V2.8 FINAL BUSINESS INTEGRATION · 2026-12-08 · 사람 결정 화면

### 선택·확인 필요

고객예산500만원/촬영2일/12월12일 납품 조건을 사용했다. 아래는 실제 B13 운영단가와 Backend 순수 계산함수로 산출한 **미저장·미승인 비용 비교**다. Backend 정책 수수료10% 및 VAT10% 포함, 별도 프로듀서 인건비·예비비 제외는 아직 사람이 승인하지 않았다.

| 선택 | 구성 차이 | 원가 | 정책 수수료 | VAT | 예상 합계 | 500만원 잔여 |
|---|---|---:|---:|---:|---:|---:|
| A 인터뷰 안정형 | 촬영보조2일, 고정숏 중심 | 4,060,000 | 406,000 | 446,600 | **4,912,600원** | 87,400원 |
| B 이동촬영 절약형 | 촬영보조1일+짐벌2일,2일차 촬영감독 단독 운용 | 3,920,000 | 392,000 | 431,200 | **4,743,200원** | 256,800원 |

공통: 촬영감독2일/동시녹음1일/편집2일/카메라·렌즈·삼각대·조명·무선마이크 각2일. 두 안 모두 촬영감독의 연출 겸임 가능 여부를 사람이 확인해야 한다. 단가 ID/버전/수량/일수/산출은 [후보 검토자료](evidence/v28-business/candidate-review.json)에 있다.

**제안 일정/범위:**12월9~10일 SYNTH-SET-001 촬영,11~12일 편집,12일 정오 수정 피드백 마감·18시4K3분1편 납품(기본 한국어 자막/수정1회). 기업 소개·서비스 신뢰 형성용 인터뷰+B-roll,고객 온라인 채널 사용. 고객이 출연자/동의/브랜드자료/사용권 있는 음악 제공. 별도 모션그래픽·드론·배우/장소/교통비 미포함,추가 필요시 재산정. 장비2일 대여 외 준비·반납 추가요금 없음 확인 필요. 모두 AI 제안이며 고객확정이라고 기록하지 않았다.

**비용제외 확인:** 내부 제작 진행 조건으로 별도 producer_fee 인건비 미편성; 고정범위 변경시 재견적/재승인 조건으로 contingency 미편성. 정책수수료10%는 그대로 포함한다. 승인 전 두값은 unresolved, Candidate NO-GO/blockers4/can_submit_estimate=false다.

**실행승인 묶음:** [execution-approval.json](evidence/v28-business/execution-approval.json). 일정변경근거 확정→B07요구갱신1→사람B29 planning→GO후보 재검증/PlanSave1→실제사람Review/Option/제외사유→사람B29 estimating→B14견적1/B17재조회/B18검증1→별도B19/사람B20. 각실제ID/Version/Hash는 응답을 재조회해 연결한다. 현재정확히 확정 가능한 B14 A/B body와 나머지 동적바인딩/중단조건을 포함했다. EML-001은12월6일 촬영 요청이므로 12월9일 변경승인 근거로 거짓 재사용하지 않는다. 새 일정 확정근거가 없으면 B07을 보내지 않는다. 새 근거레코드 생성도 별도 승인 전0.

### 신규 실행 근거(기존 결과 반복 집계 없음)

- PRJ-001 inquiry/revision1 재확인. 추가 B12 POL-01 query1회 HTTP200. POL-01 score0.638583,Source/Chunk/text/URI/hash/schema 검증. 실제등록 POL-03/05/02도 반환·검증. 기존 POL-02 재사용,운영단가20건 재사용. 새로운 환경점검/설치/모델변경0.
- p0-synthetic-candidate schema의 실제데이터 기반 A/B 초안을 AI가 준비했다. Native Producer live 실행이라고 주장하지 않는다. SavePlan/CreateEstimate schema 검증 통과지만 사람결정 전 NO-GO/업무부적격 유지. PlanVersion/BackendContentHash/선택Option 미발급. Snapshot ID는 로컬 준비자료 식별자일 뿐 저장receipt가 아니다.
- Integration 소유 신규 service_business_preflight.py로 기존 service/backend adapter를 연결했다. G01 live는 실제 PRJ-001 B04만 읽는다. 업무mutating grant없음/별도ClientBearer/process-only/승인값필수. 응답에 PRJ-001-B04-READONLY-PREFLIGHT 표기. wiring합성7 PASS.
-8010 읽기전용 service 실제시작(launcher11764),G01/G02/result 포함 독립 HTTP경계9 PASS. INT-T27/SQA-018 전체ID는 각각REVIEW_REQUIRED(영속Event/문서연결/Worker/브라우저/전체로그미검증). 기존QA 반복0. 결과17/evidence/v28-http-20261208T013936Z/results.json. 정상G01은 B04읽기1회만 수행하고 BACKEND_PLANNING_REQUIRED로 차단. 실제업무통합 완료가 아니다.
-8000/8010 실행,5173은 기존Frontend 의존성/담당자Proxy·Client연결 대기. Frontend 제품코드·설치0. 강신영 담당 적용용 기존연동명세를 재사용하며 재개발하지 않았다. 서비스Client credential은 프로세스에만 보관하고 파일/채팅에 노출하지 않았다. FE연결 시 trusted launcher가 FE proxy와 service에 새 동일client credential을 안전하게 주입해야 한다.
- B08변경/중복생성0,업무PlanSave/B07/B29/B14/B18/사람승인0,실제이메일발송0,GitStage/Commit/Push/Merge0,Migration/Seed/직접DB0,유료LLM0. B12자체 멱등receipt만 승인된검색범위다.

남은 결정은 A/B,실제 촬영일과범위,비용제외사유,새 일정변경근거,단계별 정확요청의 실행승인 및 FE담당자연결이다.15시 목표를 이유로 사람결정이나 실패gate를 우회하지 않는다.

## V2.9 — 내부 시험 결정 반영 및 사람 B29 실행 대기

V2.8의 미결정 항목은 사용자 V2.9로 확정되었다. Option A, 촬영12/9~10·편집12/11~12·납품12/12 18:00 KST, 4K 기업 홍보영상3분1편·기본자막·수정1회. 내부 제작진행으로 별도 producer_fee 및 contingency 제외, 정책수수료10%와 VAT 유지, 범위변경시 재견적, 촬영감독 연출겸임, 고객제공 출연자·사용권자료 전제, 추가 장소·교통비 없음. 이는 합성 PRJ-001 내부 시험 결정이며 실제 고객 승인으로 기록하지 않았다.

- B07 승인 요구사항 PATCH 1회 HTTP200. 실제 B04 재조회 `inquiry / revision 2`, 촬영일12/9·예산500만원 및 위 조건 저장 확인. B08 기존 초안 내용 불변. [실행 증거](evidence/v29-business/requirements-result.json).
- 원시 결과의 `reread_matches=false`는 B04의 추가 contract 필드까지 포함한 전체 객체 비교 때문이다. B07 반환 필드 전부가 B04와 일치함을 별도 확인하고 독립 QA도 확인했다. 원시 증거는 보존했고 쓰기 재실행은 없다. [재조회 검증](evidence/v29-business/requirements-verification.json).
- [준비 후보](evidence/v29-business/candidate-prepared.json): p0-synthetic-candidate, GO, 내용상 blockers0, can_submit_estimate=false, Option A 선택. 실제 POL-01/POL-02 출처·Chunk·본문/hash 및 기존 단가 기반 basket, 스키마·claim coverage 사전검사 일치. 예상 합계4,912,600원(원가4,060,000+수수료406,000+VAT446,600). 실제 저장 견적 금액은 아직 미발급. Native Producer live 실행 결과라고 주장하지 않는다.
- 실행 Gate는 사람의 B29 inquiry→planning이다. [사람 직접 실행 도구](evidence/v29-business/human_planning.py)는 revision2와 정확한 요청을 표시하고 사람이 직접 입력한 경우에만 Operator API를 1회 호출한다. Agent는 실행하지 않았다. 실행 후 최신 revision/단가/문서/snapshot을 다시 확인하고 승인된 제작계획 저장을 이어간다.
- 실제 Plan Version/Content Hash는 아직 없음. 저장·재조회 후 이를 사람에게 제시하기 전 Plan Review를 실행하지 않는다. 실제 사람 Review 및 후속 B29 이전 B14 견적·Verification은 BLOCKED, 최종 B20은 별도 결정이다.
- Frontend 담당자용 기존 Proxy/Client 연동 패치 준비 완료, 미적용. git apply --check 및 TS 구문 준비검사 통과. 8000/8010 기존 읽기전용 연결을 재사용하며 5173 연결·typecheck/build·브라우저 E2E는 NOT_TESTED. 제품 코드 임의 변경 없음.
- 독립 QA는 `17_SYSTEM_QA_TEST_CASES/evidence/v29-candidate-audit.json`, `v29-prepared-check.json`에 기록. 준비자료 검증이며 기존88 Test ID 신규 전체 PASS 가산0. 통합 상태 REVIEW_REQUIRED 유지.
- B29/PlanSave/PlanReview/B14/B18/B20 실행0, 기존 RAG 복구·완료 QA 반복0. Git 변경 작업·직접DB·유료LLM·실제 이메일 발송0. Drive 업로드는 이번 단계에서 수행하지 않았다.

### V2.9 후속 — 사람 B29 확인 및 Option A 실제 저장

사람 직접 B29 결과 HTTP200/re-read 일치 확인, 최신 B04 `planning / revision3`. 승인된 Option A만 포함하도록 기존 후보의 B 및 해당 claim refs를 제외하고 최신 project/email/rate snapshot에 결합했다. 기존 운영 단가 및 B08 불변 확인. 초기 단가 GET의 필수 as_of 누락422는 쓰기 전 실패였으며 요청을 수정했다. PlanSave POST는 총1회 HTTP201, 중복 쓰기 없음.

- Plan ID: `PLAN-89da2380baca4478853a96ebbb873824`
- Plan Version ID: `PLANV-6ca5c764cd96438e9c25914bc546eafb`, Version `1`
- Content Hash: `73dd11f6443cc12554acf0a9a3bf93519b0f031a0f211d644b8fbe76685aed18`
- 실제 상세·목록 재조회 receipt 일치, 저장된 Option A 결과와 요청 일치, `input_current=true`, `input_project_revision=3`, `review=null`. Backend 상세 조회가 저장 hash를 검증한다. 프로젝트 planning/revision3 및 B08 불변.
- [저장 및 재조회 증거](evidence/v29-business/plan-save-result.json)에 실제 receipt와 아직 미승인인 정확한 Plan Review 요청을 포함했다. Review 대상은 위 Version/Hash, Option A, 승인된 비용제외 사유 및 내부 시험 조건이다. 사람 실행 전 최신 Revision 재확인이 필요하다.
- Plan Review/B20 실행0. B14 견적·Verification 미실행. 예상4,912,600원은 실제 견적 저장·계산 결과가 아니다. 후속 estimating B29도 아직 실행하지 않았다.
- Frontend 기존 패치는 최신 Revision과 REVIEW_REQUIRED 표시를 지원하므로 추가 변경 불필요. 담당자 적용/UI연결/5173 실행 검증은 여전히 대기이며 완료된 검사를 반복하지 않았다.
- 독립 저장 결과 대조 PASS (`17_SYSTEM_QA_TEST_CASES/evidence/v29-saved-plan-check.json`): receipt/detail/list Version·Hash 일치, Option A 9항목·18refs·9 claim paths 및 실제 POL-01/POL-02 연결 확인. API 비노출 내부필드를 포함한 canonical hash를 클라이언트에서 재계산했다고 주장하지 않는다. 신규 전체 QA PASS 가산0.

### DAY06 Frontend Integration Handover — BRAINSTORM #06

기존 [단일 인계 문서](evidence/v27-handover/EXECUTOR_FRONTEND_HANDOVER.md)를 현재 실제 코드·HTTP 증거·V2.9 업무 상태로 갱신했다. README에 진입 링크, 현재 실행 범위와 미게시 조건을 반영했다. 공통 Runtime의 승인 고정 의존성 목록을 `agent-service/integration/requirements-preflight.txt`로 복사해 다른 PC의 형석 절대경로 의존을 제거했다. 설치/서버변경/전체QA 반복은 없다. 기존 안전한 `.env.example`에 현재 preflight 필수 process 변수와 frontend 서버 전용 설정을 추가했다.

실측 로컬 branch `feature/ai-multi-agent-integration`, HEAD `31f0501d5ec910eb5283b518d8107d46458c52c9`; README 수정 및 Agent 소스/통합문서 다수 untracked. HEAD 자체에는 현재 실행 소스가 포함되지 않는다. 원격 integration branch 부재 및 최신 main `fb8a846ba473ba1e15b145883145fc4e97ffeb97`은 중앙 사용자 확인/기존 근거이며, 이번 실시간 조회는 GitHub connector link_id 부재 및 비대화 Git 인증 불가로 완료하지 못했다. 원격 확인 성공이라고 주장하지 않는다.

정확한 게시 후보는 [stage manifest](evidence/v29/frontend-stage-manifest.txt). 요청 Commit Message는 `feat(integration): publish reader preflight service and frontend handover`, Push 대상은 `origin HEAD:refs/heads/feature/ai-multi-agent-integration`. Stage/Commit/Push 승인을 하나로 요청하며 Merge와 main 동기화는 포함하지 않는다. 실제 Stage/Commit/Push0. 게시 이후 새 원격 commit을 확인해 실행 기준을 갱신해야 강신영 PC에서 checkout 재현이 가능하다.

현재 8010은 B04 실제 Reader preflight만 연결한다. G03/사람승인은 정상 실행 API로 보고하지 않는다. Backend V0.15 실제 RAG·B08·제작계획 성공은 별도 승인 실행 증거이고 이 factory가 전체 업무를 실행했다는 뜻이 아니다. Frontend E2E는 NOT_TESTED, 기존 patch 적용/신규 client credential 공동 주입은 Frontend/Agent 담당 조율 필요. Plan Review/B20은 이번 인계로 승인되지 않는다.

### 승인된 게시 사전 확인

DAY06 Integration Publish 사용자 승인에 따라108경로를 확인했다. 실제 변경 Stage107개, 기존 tracked `docs/openapi-v0.14-candidate.json`은 변경없음. 범위 밖 Stage0. 캐시/바이너리/실제env/실행receipt/사람실행스크립트 제외. 비밀 패턴 검사는 발견0이며 estimator/schemas/result.json은 실행receipt가 아닌 정상 schema로 확인했다. 원격 Integration branch 부재를 MBC AI CLASS GitHub 연결로 새로 확인했다(이전 link_id 미발견 제한 해소). README/CHANGES/기존 인계 자료에 설치·checkout·commit 정책을 추가했다. Diff check에서 인계 EOF 공백을 수정했으며 기존 .patch의 빈 context line은 patch 문법상 유지한다. 제품QA는 반복하지 않았다.

게시 실행 결과:107개 파일 Commit `8bfb76d8df687af710c3175ff078745bfd09d06f` 생성 완료. 정확한 메시지는 해당 Git commit body에 보존했다. 지정 origin/branch 일반 Push1회는 로컬 Git 인증 부재로 실패(exit1, unable to get password from user). GitHub 연결 조회는 가능하지만 로컬 Git 인증과 별개다. 사용자에게 Git Credential Manager device 로그인만 요청했고 토큰값 공유는 요청하지 않았다. 원격게시 및 SHA일치 NOT_VERIFIED, main/force push0. 이 문단과 handover의 실제commit 기록은 commit 생성 뒤 로컬 보충이며 아직 커밋되지 않았다. PlanVersion1 및 사람 Review 대기 상태는 변경없다.

### Backend baseline update — 실제 집중 재조회

### V3.1 B20 확인 및 후속 업무 통합

사람 B20 결과파일 HTTP200/reread_matches=true 확인 후 Reader GET4건으로 Project/Estimate/Approval/Plan을 재조회했다. Approval `APR-58498eae90a5497ab43f51eef514670c` approved, 실제 Estimate/Document/Version1/Hash/총4,912,600원과 일치. Project estimating/revision4, 문서draft 및 별도승인record approved를 사실대로 보존한다. `evidence/v31-handoff/approved-handoff.json`은 실제내부승인 인계이며 customer_acceptance=false/execution_enabled=false/writes_authorized=false다.

| Agent | 실제 연결·완료 범위 | 아직 완료로 주장하지 않는 범위 |
|---|---|---|
| Communication | B08 실제 초안 저장·재조회·보존 | 실제 이메일 발송, Live LLM |
| PM | 기존 orchestration 및8010 실제 Reader preflight | 전체업무 자동 Executor/영속 Run·Event E2E |
| Producer | 실제근거·단가 후보 PlanVersion1 저장, 사람 Review accepted | Native preview 자동승인, 전체Native live 생성 |
| Estimator | 승인A candidate/native validators, Backend실제 견적 계산·저장4912600 | full Native 컨텍스트 생성·live LLM |
| Verification | B18실제 passed + V3.0 실제데이터 Integration검증PASS | 기존MockRuntime 자체의live전환 |
| Negotiator | 실제승인견적 읽기전용handoff, 기존모듈 합성 응답분류·수정요청·차단 | PRJ-001 실제고객응답/수락/재견적쓰기 |
| Finance | 실제승인견적 후속단계 후보, 기존모듈offline 연결 | 실제계약/선금/납품수락/청구/잔금 실행 |

Negotiator 원본 `09_NEGOTIATOR_AGENT` feature/ai-negotiator-agent HEAD7c8380854dafb1fa92fbb06900572ea18e5b9d4d를 재사용했다. 새prepare_negotiator_handoff는 실제내부승인 tuple만 연결하고 고객응답을 생성하지 않는다. 집중3메서드PASS: 실제handoff, stale/pending/hash 불일치4건차단, 원본합성 conditional_acceptance/revision_requested/stale3시나리오. 외부호출0/고객수락False/쓰기False. 원본checkout 및 local실제입력 의존 없으면 실패하며 자동Mock fallback은 없다.

18_PRELIMINARY_PRESENTATION이 없음을 확인하여 README 인계진입점만 추가하고 기존 PRESENTATION_GUIDE.md를 최신 B20 증거로 갱신했다. 기존FE인계도 유지하며 신규모듈을8010실제업무버튼에 연결하지 않는다. 실제고객응답·계약·지급 근거가 없으므로 지금 실행할 후속 업무쓰기 묶음은 없다. 근거 확보 뒤 문서Version/Hash·API body·사람승인·호출상한을 한 묶음으로 제시해야 한다.

후속 게시 준비: `evidence/v31-handoff/followup-stage-manifest.txt`의15개 후보와 상세 `followup-commit-message.txt`. V3.0/3.1 소스·시험·필수합성공개입력 snapshot·기존문서만 대상으로 하며 토큰/env/캐시/사람실행스크립트 제외. 기존09/11checkout 의존은 새Integration게시만으로 사라지지 않는다. 17번QA/18번발표진입점은 Integration worktree 밖이므로 이manifest에 넣지 않았다. Stage/Commit/Push/Merge0, 기존8bfb76d 보존.

Finance 새 집중5메서드PASS(failures/errors/skips0). 실제승인견적 tuple은 CANDIDATE_ONLY로 연결하고 계약/선금/납품/인보이스/잔금 각각에 미확인근거 blocker를 유지했다. 별도 원본 PRJ-003 고정fixture로 contract_review/billing_review/draft_invoice/settlement_review4개 diagnosticPASS; B30은Mock1회만, 실제재정API쓰기0. 권한없는 원본Runtime 입력은 INVALID_INPUT/ledger0, 근거누락·tuple불일치·원본누락차단PASS. child audit network/write/subprocess0. 기존 Finance source feature/ai-finance-agent HEAD285e1edfb75a894744d179dffef8dcce17b77b23 재사용; P2_FINANCE_SOURCE_ROOT로 기존package를명시하며 없으면fail-closed. evidence/v31-handoff/finance-focused-results.json에 실제·합성 범위를 분리했다. 기존전체QA재실행0, 88TestID 신규전체PASS가산0.

### V3.0 Verification Connection / Final Approval 준비

원인: 기존 Native Runtime은 _new에서 LIVE_EXECUTION_DISABLED를 설정하고 _evaluate에서 Mock fixture key와 문서 전체 바인딩을 요구한다. actual_prj001은 미등록이므로 VER_UNKNOWN_FIXTURE이며 기존NativeFAIL은 정상적인 지원범위 차단이다. 이를 지우거나 실제값을 fixture에 넣지 않았다.

최소 Integration 어댑터 `agent-service/integration/verification_actual.py` 추가. 실제 Reader 재조회 견적·Plan/Review·단가, 기존 B12 정책 본문/hash, 실제 B18 결과와 실행기록을 결합했다. 실제 Estimate/Document/Version/Hash·선택A9항목·비용조건·금액·정책근거·Validation ID/오류없음 및 canonical hash 재계산 검증 PASS. 출력 HUMAN_APPROVAL_REQUIRED, human_approved=false/execution_enabled=false. 이는 별도 실제데이터 Integration 검증 성공이며 원본Native MockRuntime이 live로 전환됐다는 뜻은 아니다.

집중 unittest3개 메서드 PASS(정상1 + 불일치17 subcases + 필드누락2 subcases). 잘못된 최초 모듈경로의 import오류는 올바른 tests discovery로 수정했다. 기존 전체QA반복0. 실제 어댑터 실행도 PASS, Backend API쓰기0, 원래B18재실행0, Mock응답대체0. `evidence/v30-verification/actual-verification-input.json`, `actual-verification-result.json`, `verification-gate.json` 및 fresh-readback.json 보존.

B18 응답에는 doc/hash가 없고 별도 validation상세GET도 없다. 요청은 실제 execute_estimate.py와 receipt에서 재구성했다고 표시하며 latest_validation_proven=false를 유지한다. 최종적 최신검증/증거상태는 B19/B20 Backend가 다시 확인한다. 새 어댑터는 인증·승인을 대신하지 않는다.

현재 실제 견적draft/ready, 프로젝트estimating/r4, 승인목록0건. B20 전에 필요한 것은 **B19 POST /api/v1/approvals**뿐이며 별도 B29나 submit 상태전환은 불필요하다. 정확한 request는 document_version_id=DOC-35aeb5273f3b467a8ef678f3b37bfb10, validation_id=VAL-3889231e7a5242f1a16f64eaa1329a6b, 내부합성검토 comment. B19가 실제APR을 반환해야 B20 POST /api/v1/approvals/{actual_approval_id}/decision을 구성할 수 있다. B20 body: expected_target_version1, content_hash c5716183958bf4a836c945d97c0fdca894a959f97f6c04e69e69cbf44275a2d2, decision approved, 내부시험 한정 comment. APR ID를 임의 생성하지 않았다.

사람 직접 실행 helper `evidence/v30-verification/human_approval.py request`는 B19만, `... decide`는 실제B19성공·재조회후 B20만 실행하도록 분리했다. 각자 확인문구와 실제DTO재확인/버전변경중단/중복시도중단/쓰기후재조회가 있다. 둘 다 아직 미실행. 기존 승인된 4,912,600원·일정·제작범위·비용제외조건은 유지한다. Negotiator/Finance 준비는 기존 인계문서 §10에 정리했고 신규Agent/제품FE/업무쓰기/Commit/Push/Merge 없음.

### V2.9 실제 견적 생성 및 검증 — B20 미실행

사람 B29 estimating HTTP200 및 최신 PRJ-001 estimating/revision4를 확인했다. 기존 PlanVersion1/accepted OptionA/실제 Review ID·정책·단가를 결합하여 B14를1회 호출, HTTP201. 원본Native Estimator의 완전한 컨텍스트를 꾸며내지 않고 기존 candidate handoff와 Native policy/rate/wire validators를 재사용했다. B29 후 Plan input_current=false는 revision증가 때문이며 값을 변경하지 않았다. 실제 전환 직전 detail로 과거 승인 바인딩을 검증하고 현재 detail의 나머지 내용·Hash·Review 일치 및 새project revision을 확인했다. 기존 BusinessWorkflow의 자동 연결은 이 상태를 처리하지 못하므로 승인범위 Host에서 CommonBackendAdapter B14/B18을 직접 호출했다. Backend가 실제 estimating gate와 plan binding을 다시 검증했다.

- Estimate ID `EST-4c86ef57811845148386cd5f47691321`, Version1.
- Document Version ID `DOC-35aeb5273f3b467a8ef678f3b37bfb10`.
- Content Hash `c5716183958bf4a836c945d97c0fdca894a959f97f6c04e69e69cbf44275a2d2`.
- Backend 실제 계산: subtotal4,060,000 + fee406,000 + VAT446,600 = **4,912,600원**, 예상과 차이0.
- 실제 B17 재조회2회가 receipt ID/Version/Hash/금액과 일치. scope.production_plan은 실제 PlanVersion/Hash/Review/OptionA를 보존하고 실제 POL-01/POL-02 evidence refs2건을 반환했다.
- B18 1회 HTTP200: Validation `VAL-3889231e7a5242f1a16f64eaa1329a6b`, result=passed/errors=[]. 검증 후 실제 문서 재조회 완료.
- Native Verification Runtime은 실제문서 바인딩 입력으로1회 실행했으나 diagnostic_status=FAIL, LIVE_EXECUTION_DISABLED/VER_UNKNOWN_FIXTURE. Mock-only runtime의 실제문서 지원 부재이며 Backend 금액검증 실패와 구분한다. mock_calls0/actual_external_calls0/approval_decisions0. Native live 검증PASS로 보고하지 않는다.
- 추가 B09 문서목록은 QUERY_CONTRACT_INVALID로 어댑터에서 차단돼 미전송. B14/B18/B17은 이미 성공한 사실을 보존했고 쓰기 재실행0. 별도 로컬 완료 대조에서 문서·금액 일치를 확인했다.
- 증거: `evidence/v29-business/estimate-execution-result.json`, `estimate-final-verification.json`. 현재 estimating/revision4, 견적draft, B19/B20 실행0. 전체 상태 REVIEW_REQUIRED(Native live 미지원), 실제 Backend 검증PASS. 기존 환경/QA/Commit/Push 반복0.
- 독립 신규결과 대조PASS: 승인A9항목·실제B13·정책·Plan/Review binding 및 금액 일치. B17 snapshot과 정책source hash를 Backend 순수 estimate_content_hash 함수로 재계산해 실제c571...a2d2와 완전일치. `17_SYSTEM_QA_TEST_CASES/evidence/v29-estimate-check.json`. 기존 전체Test ID 신규PASS 가산0, Native 실행지원 한계는 유지.

**사람 Plan Review 완료 후:** 실제 결과 파일 HTTP201/reread_matches=true 및 Reader 재조회로 accepted/OptionA/Review `PLANREV-d679e34e61394dca8e2ccbffe4e3ac4b` 확인. 현재 planning/revision3(Review는 revision을 증가시키지 않음), PlanVersion1/hash 불변/input_current=true. `evidence/v29-business/pre-estimating-readback.json` 보존. 직접 실행용 human_estimating.py는 실제 Plan/Review ID와 expected_revision3을 바인딩하며 사람 입력 후 B29 1회와 재조회만 수행한다. Agent 실행0. 실제 estimating 전환 확인 이후 견적·계산·검증을 진행하고 예상4,912,600원과 비교한다. B20은 별도 승인 유지. 기존 QA/환경점검/Commit/Push 반복없음.

**최신 게시 결과(사용자 직접 실행 보고):** 일반 PowerShell Push 완료, feature/ai-multi-agent-integration의 Local/Remote `8bfb76d8df687af710c3175ff078745bfd09d06f` 일치PASS, 중앙 Chat 독립 GitHub 검증PASS. 이전 인증차단은 해소된 과거 기록이다. 이번 Agent는 재Commit/Push/QA/환경점검을 하지 않았다. README·CHANGES·기존 인계문서의 후속 상태를 로컬 미커밋으로 보존했다. 실제 PlanVersion1/hash는 유지하며 사람 직접 실행용 `evidence/v29-business/human_plan_review.py`를 준비했다. 실행 직전 revision3/최신Plan/Hash/미검토 여부를 읽고 사람이 명시수락한 경우에만 Approver Review1회 및 재조회한다. Agent 실행0, B29/Estimator/Verification/B20은 아직 진행하지 않았다.

Backend 이진욱 PC 사용자 전달 결과: mainfb8a846/Python3.12.10/8000, B41 200/SUPABASE, GET9/9·전체10/10 PASS, B12 정책2건·10.58초, planning/revision3. 다른 PC 결과이므로 기존 김형석 QA 집계에 합산하지 않는다.

김형석 PC 이번 Reader GET4건(B41/Project/Plan/B08): 모두HTTP200. B41 서버로그 target=SUPABASE, PRJ-001 planning/revision3, 실제 Plan ID·Version1·Content Hash 기존값 일치, input_current=true/review=null, B08 내용 불변. `evidence/v29-business/baseline-readback.json`에 보존. B12는 기존 성공 증거 재사용, 신규호출0·RAG재구축0·전체QA반복0. 이후 동일commit Push 재시도도 로컬 인증부재로 실패했고 GitHub 연결 조회상 branch없음. Merge/force push/DB변경0. 기존 인계문서에 출처별 결과·실제문서·실제 과거Run·게시Blocker 반영. 사람 Plan Review 및 이후 B29/견적/검증/최종승인 Gate 유지.

### V3.2 Frontend actual HTTP evidence

Approved lock-only npm ci completed (180 packages); build PASS, no lock version changes. Existing frontend now exposes `/agent-log/reader-preflight`. Actual 5173 -> 8010 / 8000: B04 200, G01 202, G02 200, result 200, B17 200. Run `run_a133580cef45461c9817f055885bbe76` is process-local Reader preflight, not a business execution run. G02 status is `failed` with `WORKFLOW_REVIEW_REQUIRED`; result is a review boundary, NOT completed business work.

B17 uses the document-version resource `DOC-35aeb5273f3b467a8ef678f3b37bfb10`, not the EST logical target. An initial EST-path 404 was corrected against the existing Backend adapter contract. Actual amount/version/hash match the preserved approved estimate. PRJ-001 remains estimating/revision4. Secrets stay server-process-only; new business writes=0.

HTTP evidence: `docs/multi-agent-integration/evidence/v32-frontend/live-http-results.json`. Browser click/screenshot E2E is pending: browser host unavailable and unrelated existing Chrome window access rejected by automatic approval review. Requested a dedicated local Frontend window. Full Frontend E2E is NOT_TESTED. These frontend source changes remain local/unpublished after f4f1d11.

## V3.2 final readonly service connection ? 2026-12-08

Current 8010 explicitly selects `integration.service_final_readonly:from_env`; the original B04 Reader factory remains available unchanged. Current 5173 selects `P2_PREFLIGHT_SCOPE_MODE=final_readonly`. New scope is `PRJ-001-FINAL-READONLY-DIAGNOSTIC-NO-BUSINESS-EXECUTION`; input mode is `FRESH-GET-BASELINE-CHECK-THEN-LOCAL-SNAPSHOT-REPLAY`. No automatic fallback or full business execution claim.

Actual TCP diagnostic and actual Backend B04/B17/B21/B16 GETs PASS: latest project/estimate/approval match the preserved baseline and estimate list. Existing PM dispatches local Verification, Negotiator and Finance handoff functions, returning REVIEW_REQUIRED. Historical Communication/Producer/Estimator receipts and Plan/policy/B18 evidence are reused, not freshly executed. Sequential reads are not an atomic snapshot.

Actual 5173 -> 8010/8000 run `run_1d3d324173814f64bfd06406ac92aa86`: B04 200, G01 202, G02 200, result 200, B17 200. Project estimating/revision4, Estimate Version1/hash unchanged, total KRW4,912,600. Existing B20 record matches. Facade human_approval=false means this execution grants no approval; it does not negate the stored approved B20. Backend writes=0, paid calls=0, tokens persisted=false.

New scoped tests: service factory 4 methods PASS (in-process transport, separate from real HTTP evidence); Frontend display 3 checks PASS; explicit mode 9 assertions PASS; final-mode build PASS. Do not add these counts to the original 88 whole cases or repeat prior suites. G02 failed/human_review_boundary and allowed error codes are now displayed with request/observed revision and bound document tuple. Browser click/render E2E remains NOT_TESTED pending the dedicated local window; no screenshot evidence is claimed.

Evidence: `evidence/v32-flow/live-service-result.json`, `paired-final-http-results.json`; `evidence/v32-frontend/display-check-results.json`, `mode-check-results.json`, `build-final-mode.log`. These changes are local after published f4f1d11, with no additional Stage/Commit/Push. Full seven-agent live business E2E, durable Run/Event, original Negotiator/Finance live business adapters and actual customer/financial stages remain incomplete.


## V3.4 병렬 마감 보충 — 2026-12-08

[통합 마감](V34_CLOSING_REPORT_20261208.md)가 최신 범위다. 이전 미연결·미게시 기록은 당시 관측으로 보존한다.
기존 실제 HTTP 및 전용 브라우저 부분 통과 결과를 유지하고, 견적4,912,600원/draft와 B21 조회 내부승인approved를 구분했다. Reader Preflight 제목 오류는 Header 매핑 누락이다. 현재8010 공개응답에는 단계별 Handoff가 없으며 후보패치는 미반영이다.
사용자 확인에 따라 Frontend 강신영님 협의 전에는 전달용 최소패치만 준비했다. Agent 후보는 기존 응답·run격리·owner검사·승인표시·allowlist·타입경계를 메모리 직렬화6그룹으로 추가 검증했다. 기존 시험/전체88QA 재실행·PASS수 합산0, 실제PM flow/새업무HTTP/서비스재시작0.
17번 최신QA·18번 발표 인계를 갱신하고 Git게시 allowlist와 상세Commit Message를 준비했다. Stage/Commit/Push0, BackendV0.15·DB·기존제품파일·원본6캡처 보존. 최신MainV0.16은 정적계약확인만이며 Backend담당245PASS/격리복원은 별도환경보고다. Analytics비활성 유지. 수정후집중브라우저E2E·최종캡처와 실제공개Handoff는 대기한다. 15:00 FREEZE 후 미반영 항목은 이월한다.


## V3.5 최종 마감 — 2026-12-08

사용자가 Frontend 강신영님 협의 완료를 확인한 뒤 준비된 Frontend4개·Agent Projection2개 파일만 반영했다. Header제목, B21기존B20승인 표시, 현재run Handoff표시의 집중 브라우저E2E를 통과했다. `npm.cmd run build` exit0 및 적용factory→result직렬화 집중검증PASS. 기존전체QA를 반복하지 않았다.

실제 화면: Reader Preflight / INTEGRATION DEMO, 견적4,912,600원·문서draft, 내부Approval approved, PM integration_fixture → Verification PASS → Negotiator PREPARED_READ_ONLY → Finance CANDIDATE_ONLY. 12:59 KST 동일run GET재조회와 B04/B17/B21 기록은 화면 및 기존 저장기준과 일치한다. 이전 'Handoff 미제공/패치 미반영' 문구는 V3.4 당시 이력이며 현재 최종결과로 대체해 해석한다.

Backend8000 PID33228 유지, 로컬8010/5173만 패치반영 재시작. 업무쓰기·B20재실행0, 기존캡처6장hash불변, 추가보안캡처4장확보. 원본비보안임시캡처삭제. Agent재시작 전process-local run은 저장증거로 보존했으며 현재run과 혼용하지 않는다.

전체7-Agent Live업무E2E는 REVIEW_REQUIRED 유지. 과거계획·정책·B18재사용, 고객수락·계약·지급·청구 미완료, 영속Run/Event 및 Native후속live미연결. BackendV0.15유지, Analytics비활성. 정적V0.16호환성과 별도환경245PASS를 현환경실행결과로 합산하지 않는다.

코드변경은종료하고 검증source hash와 캡처로15:00DEVELOPMENT FREEZE대상을고정한다. 최종Stage·Commit·Push는별도일괄승인대기이며 실제Git쓰기0. 공식Drive저장대상·GitHub기준링크를 정리했으나 신규Drive업로드·최종원격게시완료는아니다.


## V3.6 최종 추가 — 2026-12-08

목적: 승인된 FE-FIX-01~03 마감 및 공식 FE-R 매핑. 기존 6개 최소 패치와 미커밋 변경을 보존했고 추가 제품 수정은 없다. 원인/수정: Header route 매핑 누락, 문서/Approval 상태 혼용 및 run 응답 Projection 누락을 기존 패치로 해결했다. 실제 시험: 공식 FE-R PASS11, REVIEW_REQUIRED2(04/05 브라우저 오류 렌더링 미검증); 격리 proxy 오류2건 PASS, Lint exit0, 동일소스 Build PASS 재사용. 재현/Expected/Observed/Evidence는 FE_R01_13_FINAL.md에 기록했다. 기존 디자인·PRJ-001·견적v1/4,912,600원/hash/B20 및 기존6캡처 보존. 전체7-Agent live REVIEW_REQUIRED, 새 B18/업무 쓰기/유료LLM 없음. Runtime5173/8000/8010 유지. Stage/Commit/Push는 미실행, 별도 승인 대기.
