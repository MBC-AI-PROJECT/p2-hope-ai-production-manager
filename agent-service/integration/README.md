# STEP03 — Common Adapter & PM Orchestration

2026-12-07 · TEAM HOPE · 김형석

Communication → PM → Producer → Human Plan Review의 **실제 Native Runtime을 독립 프로세스로 실행**한다. 입력·모델 응답·도구 데이터는 합성 Offline Fixture다. Backend 업무 API, DB, 외부 LLM 및 HTTP 서버는 실행하지 않는다. 현재 결과는 통합 전체 E2E 성공이 아니다.

## 재현

공통 Python 3.12.10 x64 및 기존 19개 Runtime Dependency를 사용한다. 팀원의 실제 경로를 아래 변수에 지정한다. 설치 명령은 필요하지 않다. 실제 .env는 읽지 않는다.

```powershell
$IntegrationRoot = '<실제 14_MULTI_AGENT_INTEGRATION 절대 경로>'
$Python = Join-Path (Split-Path $IntegrationRoot -Parent) '12_COMMON_RUNTIME_ENVIRONMENT\.venv-integration\Scripts\python.exe'
Set-Location (Join-Path $IntegrationRoot 'agent-service')
& $Python -B -m integration --scenario normal
# Exit 0; state=REVIEW_REQUIRED; Producer decision=GO; can_submit_estimate=false
& $Python -B -m integration --scenario missing
# Exit 0; state=BLOCKED; Producer 호출 0
& $Python -B -m integration.run_qa
# 현재 기준 고유 집중 시험 28개 PASS. 새 evidence 디렉터리에 결과 저장.
```

Host CLI는 stdout에 JSON을 출력하며 서버를 시작하지 않는다. QA runner는 해당 Worktree의 docs/multi-agent-integration/evidence 아래 새로운 디렉터리를 생성하므로 과거 증거를 덮어쓰지 않는다. 팀원 PC 재현은 NOT_TESTED다.

## 코드 구조

| 파일 | 책임 |
|---|---|
| host.py | 실제 분석 결과 전달, PM 배정 확인, Producer 실행, Human Review 정지, process-local 중복 방지 |
| registry.py | Communication/PM/Producer만 허용; source commit과 진입점 고정 |
| process.py / worker.py | `-I -B` 자식 Python, JSON-line 요청/응답, 1 MiB frame 제한, timeout·취소·종료 |
| native.py | AgentService.start/execute, PMOrchestrator.handle, ProducerRuntime.run 호출 |
| contracts.py | Common Context, Native Schema, Revision/Snapshot, Handoff 및 선택 의도 검증 |
| backend.py | Main V0.14 OpenAPI 기반 모의 HTTP 계약 Adapter; Reader/Agent 분리, allowlist, 오류·재시도 |
| ../pm_orchestrator/interfaces.py | PM read/dispatch Protocol, 접수/Review/Blocked/Unknown/Done 의미 |
| tests/ / qa_catalog.json | 구체적 시험 코드, 입력·기대 결과와 INT/AUD 추적 연결 |

세 Worker의 cwd와 import root는 이 checkout의 `agent-service`로 명시한다. 같은 소스 디렉터리를 읽지만 서로 다른 PID와 Python 모듈 공간에서 실행한다. 전역 PYTHONPATH를 합치지 않는다. Worker 환경은 SYSTEMROOT/WINDIR/SYSTEMDRIVE만 전달한다. 토큰, 프록시, 실제 .env, LLM 키를 상속하지 않는다. Socket 연결·bind·DNS 및 subprocess 실행을 Worker audit hook으로 차단한다. 이는 검토된 코드를 위한 방어 장치이며 악성 Python에 대한 완전한 OS sandbox 보장은 아니다.

## 데이터와 실제 호출 구분

정상 입력은 승인된 Producer P01 Fixture의 복사본에 `project.status=planning`을 명시한 합성 시험 사전조건이다. 원본 JSON은 변경하지 않았다. 실제 Backend 문의 상태를 자동 전환한 것이 아니다. 문의 상태 그대로 입력하면 PM의 BACKEND_PLANNING_REQUIRED Gate로 차단된다.

Communication은 원본 이메일을 FakeInquiryModel의 정규식 분석과 실제 Harness/AgentService로 처리한다. 저장된 Communication 성공 JSON을 반환하지 않는다. 분석 결과가 실제 ProducerInput.communication_result에 들어간다. Brief·RAG·단가 자료는 기존 P01 합성 자료이며 Communication이 새로 추론했다고 주장하지 않는다.

Producer는 기존 ScriptedFake의 P01 모델 응답을 재생하지만 NativeRuntime의 도구 호출·근거·Schema·금액/참조·Gate 검증을 실제 수행한다. response_origin=FIXTURE_REPLAY이며 Live 생성 능력 시험이 아니다. GO와 REVIEW_REQUIRED, can_submit_estimate=false, backend_saved=false, estimator_dispatched=false를 유지한다.

사람 A/B 선택 API는 **로컬 선택 의도**만 기록한다. actor='human'은 인증 증거가 아니며 어떤 호출도 Estimator 권한을 부여하지 않는다. 실제 사람 인증, Plan Version/Hash, 저장된 Review와 B29 결과를 검증하는 재개 기능은 후속 단계다.

## ENV 및 Backend 경계

[.env.example](.env.example)은 설정 이름 설명용이며 자동으로 로드하지 않는다. BACKEND_API_URL, P2_READ_TOKEN, P2_AGENT_TOKEN은 추후 승인된 Host가 명시적으로 주입할 값이다. 현재 CommonBackendAdapter는 MockTransport가 없으면 생성 자체를 거부한다. 예시 파일을 채워도 실제 연결이 활성화되지 않는다.

P2_AGENT_PRINCIPAL_ID는 Backend 서버 측 설정이다. Operator/Approver Token, DB URL, Supabase 자격증명을 Agent에 전달하지 않는다. B02 프로젝트 생성과 B29/B20/B23/Plan Review는 현재 allowlist 밖이다. B35는 모의 계약 시험만 제공하고 mode=live의 501을 성공으로 바꾸지 않는다. B36–B39 전체 구현은 없다.

## 상태·복구 제한

같은 Host 세션의 같은 key/같은 요청은 결과를 재사용하고 다른 요청은 충돌이다. 자식 timeout 또는 쓰기 결과불명은 OUTCOME_UNKNOWN으로 보존한다. 쓰기를 자동 재시도하지 않는다. 읽기는 일시 오류에 한 번만 추가 시도한다. Worker 취소 시 프로세스를 종료한다.

Host cache, PM store, mock journal은 메모리 기반이다. 재시작 후 exactly-once/중복 방지를 보장하지 않는다. Unknown 결과를 해결하려고 프로세스를 다시 띄워 실제 쓰기를 반복하면 안 된다. 영속 Journal·Backend 재조회·인증된 재개 계약은 별도 설계가 필요하다.

## 결과와 다음 단계

[STEP03 문서](../../docs/multi-agent-integration/STEP03_ARCHITECTURE_HANDOFF_v0.1.md), [QA Matrix](../../docs/multi-agent-integration/STEP03_QA_MATRIX.md), [Audit Tracker](../../docs/multi-agent-integration/GEMINI_AUDIT_TRACKER_STEP03.md)를 참조한다. 제품 전체 QA/Runtime 구축은 반복하지 않았다. Stage/Commit/Push/Merge/PR 생성 및 Main 동기화는 별도 승인이 필요하다.


## STEP04 / SPRINT V1.6 (2026-12-07)

Use the existing `$Python` and `agent-service` working directory above:

```powershell
& $Python -B -m integration --scenario normal --chain reviewed --option A --workspace
& $Python -B -m integration --scenario normal --chain reviewed --option B --workspace
# Exit 0, HUMAN_APPROVAL_REQUIRED; offline_synthetic, approved=false.
& $Python -B -m integration.run_sprint_qa
# 19 new + 3 affected existing tests; unique timestamped evidence, expected 22 PASS.
```

`--option` is mandatory for reviewed mode. Original Producer Preview stays REVIEW_REQUIRED and cannot submit an estimate. A separate hash-pinned synthetic review/B29 context drives a NEW PM worker, then actual Estimator and Verification Native runtimes. This is not approval of the original Preview or live Backend E2E. A/B have equal cost baskets; different-price choices are NOT_TESTED. Verification uses a declared derived in-memory synthetic case bound to an independent B14 fixture, not a newly attested original reference.

`SprintHost.run_offline` coordinates the two contexts. `pm_review.reviewed_handoff` reuses Native PM gates. `extended_native` validates Native handoffs. `frontend.workspace_view` emits display-only JSON; no service is started. Working directory/import root remain this checkout's agent-service; six isolated workers represent five Agent types, including a fresh PM at the context boundary.

`run_qa` remains restricted to the original STEP03 catalog. Do not run full independent Agent QA for this sprint. Memory-only replay caches do not provide restart exactly-once guarantees. Backend adapter accepts MockTransport only; no live fallback.

See [implementation, QA, audit and handover](../../docs/multi-agent-integration/STEP04_IMPLEMENTATION_HANDOVER_v0.1.md) and [STEP05 connection plan](../../docs/multi-agent-integration/STEP05_CONNECTION_PLAN_v0.1.md). Actual connection, writes and servers require the approvals in that plan. Teammate-PC reproduction NOT_TESTED.


## SPRINT02 V1.7 (2026-12-07)

Implementation and synthetic boundary verification: 29 PASS. Actual server/Backend/DB connection remains NOT_TESTED and explicitly unapproved. Follow the [single SPRINT report](../../docs/multi-agent-integration/SPRINT02_IMPLEMENTATION_REPORT_20261207_v0.1.md) for all API/auth/G01-G03/Frontend contracts, blockers and evidence.

```powershell
# Same $Python and agent-service cwd as above; no listener/network started:
& $Python -B -m integration.run_sprint02_qa
# Expected 29 PASS / 0 FAIL, new evidence directory.
```

- `backend.CommonBackendAdapter(mode="http", activation=HTTPActivationGrant(...))` requires exact approved origin/project/operation scopes. No implicit live fallback. `P2_READ_TOKEN` and `P2_AGENT_TOKEN` are injected only by an approved host; no .env autoload.
- `recovery.FileReservationLedger(existing_directory)` atomically reserves hashes before HTTP writes; the directory is an execution recovery record, NOT a business DB. A prior or corrupt reservation always blocks automatic retry. Reconciliation remains human-led.
- `business.BusinessWorkflow.read_project` probes approved project/email/rate/plan/estimate views. `estimate_reviewed` refreshes stored candidate/context and calls B14/B17/B18, ending at human approval. It is NOT an actual Native Producer generation pipeline.
- `business_handoff.map_business_handoff` preserves returned IDs/versions/hashes/options and external human review bindings. Native Producer v0.1 remains blocked by Backend eligibility and unresolved policy. Do not relabel a Preview as an approved candidate.
- `service.create_app(mode="business", executor=..., authorize=..., authorized=True)` requires trusted async Principal authorization and a bound executor. Default `service:app` is offline. No production business factory is wired by default.
- G01/G02 are schema-compatible; G03 returns 409 HUMAN_REVIEW_REQUIRED. G02 uses failed/WORKFLOW_REVIEW_REQUIRED without a fabricated approval_id; frontend reads /result for actual review state, blocking reason and document bindings.
- Uvicorn listener startup (8010 candidate), actual HTTP read/write, human review/approval and frontend E2E require the separate approvals listed in the report. They were not executed here.

Existing STEP03/04 evidence remains separate. Teammate-PC deployment, general Producer policy resolution, original Verification live runtime and full business E2E are NOT_TESTED or REVIEW_REQUIRED.


## SPRINT03 V1.8 - Frontend connection preparation

See the **SPRINT03 V1.8 addendum at the top** of the [consolidated report](../../docs/multi-agent-integration/SPRINT02_IMPLEMENTATION_REPORT_20261207_v0.1.md) for the G01/G02/result mapping, G03 limitation, state display table, three-terminal 5173/8000/8010 commands and the Frontend-owner request draft.

- Central-reported remote Main: e520d53583b2cd18c06a299e869ec868a913bf73; local integration base remains 31f0501. No pull/merge/rebase/reset.
- Existing Frontend Vite proxy supports only limited Backend GETs. Agent proxy and browser integration are not implemented; Agent ASGI currently has no CORS/OPTIONS support.
- Default integration.service:app is OFFLINE. Server startup requires separate approval. Starting it does not connect live Backend business workflows.
- Business uses trusted authorization callback, executor and explicit Backend grant. No ENV flag alone authorizes live mode.
- G02 failed/WORKFLOW_REVIEW_REQUIRED must be interpreted with /result. G03 retry is blocked; human review and approval stay in Backend human-role flows.
- All real connection and browser E2E tests remain NOT_TESTED. Existing 29/29 evidence reused without rerun. No Frontend product edits or server startup in this increment.


## V1.9 actual loopback service verification

Approved test command (agent-service cwd, existing common Python):

```powershell
& $Python -B -m integration.run_local_service_check
```

This runner checks 8010 availability, starts Uvicorn ONLY on 127.0.0.1:8010, injects synthetic auth/project scope, invokes actual Communication/PM/Producer workers via HTTP, and shuts down its own server in finally. It fails if the port is occupied and never stops another listener. Outbound sockets/DNS are restricted; no Backend, DB or LLM connection. It writes fresh evidence. Do not rerun outside the authorized local-service test scope.

Observed: HTTP checks 13/13 PASS; Native 3 isolated processes; GO/REVIEW_REQUIRED/can_submit_estimate=false; Estimator dispatch0. Server shutdown confirmed. Existing affected service tests9/9 PASS. Optional auth callback now applies to offline mode as well; the default offline app still has no configured client authentication. See V1.9 section of the consolidated report for exact HTTP responses and remaining team approvals.


## V2.2 PRJ-001 Reader execution

Backend startup and PRJ-001 Reader access are now user-authorized. Actual execution is blocked by missing approved environment path/token and existing Backend Python Exit103 in Codex; no business writes approved.

After the approved Backend is started and P2_READ_TOKEN is safely injected into this execution process:

```powershell
& $Python -B -m integration.run_backend_reader_check --as-of 2026-12-07
```

Uses existing Adapter with fixed localhost origin/PRJ-001 and GET-only grant. Does not start servers, load .env, use Agent/Operator/Approver credentials or perform mutations. Missing Reader Token stops BEFORE HTTP. Current Health/Project state/revision are NOT_TESTED. See V2.2 report section for actual environment observations. Never substitute local TEST data or fixture IDs.


## V2.3/V2.4 actual Reader result

Approved e520 Backend: seven GETs passed HTTP200/schema validation for PRJ-001 (inquiry/revision1), one email, no plans/estimates/approvals, 20 operational rates. Real response snapshots were passed to separate Communication/PM workers; PM correctly blocks BACKEND_PLANNING_REQUIRED. No mutations or server restart.

The approved Backend .env supplied ONLY the Reader token to a short-lived process without printing values. run_backend_reader_check still expects safe process injection; it never forwards Operator/Approver credentials.

See the consolidated report V2.3/V2.4 section and linked proposed-requests.json for the unexecuted B08 draft/B12 search approval bundle. V0.15 worktree/env/server transition is a separate approval. Pinned fb8 object exists locally; dependencies unchanged statically, new runtime/Reference APIs NOT_TESTED. Public Reference price observations are not operational rates or B12 Evidence IDs.

## V2.5 actual execution ? 2026-12-07

B08 draft saved and reread PASS; B12 HTTP 503, no retry. Backend now runs pinned fb8a846 on localhost:8000 (server PID 24556), existing venv, P2_REFERENCE_CATALOG=1 process flag. Focused actual Reader/Reference checks 13/13 PASS; B08 and B13 preserved. PRJ-001 inquiry/revision 1; Producer candidate blocked pending valid RAG Evidence and human policy/review gates. See existing SPRINT02 implementation report V2.5 section and evidence/v25-server-transition. Do not start a duplicate server. No full QA rerun, package installation, migration or human gate execution.

## V2.6 · 2026-12-08

B12 local diagnosis confirmed missing RAG dependencies and model snapshot; recovery awaits scoped provisioning approval. Backend restarted from existing fb8a846/env on 8000; six GET observations confirm PRJ-001 inquiry/revision1 and unchanged B08 draft, no plans/estimates/approvals. No new business writes. Safe Host blocking codes now survive /result; new focused tests5 PASS, affected service regression9 PASS, counted separately. STEP06 LOCAL MOCK four existing IDs PASS; full live/Frontend E2E remains NOT_TESTED. See consolidated SPRINT02 report V2.6 and evidence/v26-recovery/BACKEND_REQUEST.md. GitHub main fb8a846 verified; seven Agent PRs absent from complete six-PR collection. No Git mutations or Drive upload. Earlier dated sections are historical.
