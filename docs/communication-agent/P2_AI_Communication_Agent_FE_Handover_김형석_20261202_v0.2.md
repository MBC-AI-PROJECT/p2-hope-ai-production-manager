# Communication Agent FE 인계 가이드

## 01. 목적·버전·확인 범위

| 항목 | 내용 |
|---|---|
| 프로젝트 | PROJECT 2 — AI PRODUCTION MANAGER / TEAM HOPE |
| 문서명 | P2_AI_Communication_Agent_FE_Handover_김형석_20261202_v0.2 |
| 작성일·시간대 | 2026-12-02 / Asia/Seoul |
| 담당·연결 작업 | 김형석 / AI-03 Communication Agent, AI-06 Agent Service & Integration |
| 수신 대상 | 강신영 / Frontend & UI/UX; 후속 공통 실행 규격 담당 08_PM_ORCHESTRATOR |
| 상태 | REVIEW_REQUIRED — 기존 FE 설계를 재사용하는 공동 검토용 인계 |
| 개정 범위 | v0.1을 보존하고 FE 추가 요구, 확인한 Backend 조회 API, Polling·Retry 및 상태 예시를 통합 |
| 이번 작업 | 원문·원격 코드·Schema 확인, 문서 및 합성 Mock 개정. 제품 코드 구현·서버 실행·실제 LLM 호출·통합 테스트는 수행하지 않음 |

기존 Communication Agent 개발을 이어가면서 강신영님이 Mock으로 Frontend를 독립 개발하도록 지원한다. 기존 앱·컴포넌트·Adapter를 재사용하며 API·화면 제안은 공동 승인이나 구현 완료를 뜻하지 않는다.

제품 코드 작업 위치는 `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager`, AI 주 작업 영역은 `agent-service/`다. 이번 환경에서는 해당 Windows VS Code 프로젝트에 직접 접근하지 못했다. 원격 코드와 김형석 PC의 구현·설치·실행 상태를 구분하고, 재개 시 기존 변경·구현·실행 증거부터 확인한다.

Backend 기준은 `feature/backend-data`의 `a228b0ed62ff36cba5bac25258f1c8be9b93da3c`·OpenAPI **v0.3**이다. 확인 시점의 공통 main은 `290525d`, 신규 Backend 변경의 main 병합은 미완료다. 이전 `88adbad`·v0.2와 구분한다. 담당자 TEST 37/37·DEV 조회 13/13 보고는 **우리 통합 테스트가 아니며 FE·Agent 연동은 NOT_TESTED**다. [조회 인계](https://drive.google.com/file/d/1MJxGICFUhOjsFUq7pgpz6l7tz92PwWsf/view), [Backend 보고 v0.3](https://drive.google.com/file/d/1x3XReeXpUn3YNFLR6f-aRN5YihqxIi8D/view)

저장 전 추가 확인: [OpenAPI v0.4](https://drive.google.com/file/d/1PaG88s1qXeBQZi8lwVKYF7P8Nl4GkEeL/view)와 원격 Backend HEAD `525af7ab57351e971f481506c5114ea5bc21c2c1`가 새로 확인됐다. v0.4는 17 paths/19 operations/57 schemas이며 B14·B15 견적 저장만 추가됐다. **기존 17 operations·52 schemas·인증 정의는 OpenAPI 구조상 동일**하므로 이 인계의 B05/B07/B08/B09/B21 및 복사한 24개 Schema에 계약 변경 영향은 없다. 이번 자료는 검증한 **a228b0e/OpenAPI v0.3 고정 기준**을 유지한다. 새 HEAD의 제품 코드 전체·실행까지 검증한 것은 아니며 로컬 버전 전환·기능 범위 확장은 수행하지 않았다.

## 02. 전달 파일과 기준 자료

| 파일 | 용도 | 공식 사본 |
|---|---|---|
| [FE Handover v0.2](P2_AI_Communication_Agent_FE_Handover_김형석_20261202_v0.2.md) | 업무 흐름, 화면 매핑, 적용 순서, 공동 협의·인계 | 현재 문서 / 06_Handover |
| [FE Mock v0.2](P2_AI_Communication_Agent_FE_Mock_김형석_20261202_v0.2.json) | 합성 입력·분석 결과·Backend 응답·실행 상태·오류와 내장 JSON Schema | [공식 Mock JSON](https://drive.google.com/file/d/115oqLgA2441Kfr-pBgvTq9MFJxn5B3VW/view?usp=drivesdk) |
| [FE API Contract v0.2](P2_AI_Communication_Agent_FE_API_Contract_김형석_20261202_v0.2.md) | 구현된 Backend 형식 재사용, Agent API·Polling·Retry 공동 검토안 | [공식 API Contract](https://docs.google.com/document/d/1gcrw6G1V1pKhtdWBA6MAHqw-X6FYp_vR/edit?usp=drivesdk&ouid=110938025391230133409&rtpof=true&sd=true) |

세 파일은 같은 버전으로 사용한다. Backend 응답 Schema와 Agent/ViewModel 제안을 구분하고 화면용 필드를 실제 Backend 응답으로 취급하지 않는다.

| 기준 자료 | 적용 범위 |
|---|---|
| [MASTER PLAN v0.3](https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit) | 책임 경계, 업무 흐름, 사람 승인, Demo·문서화 기준 |
| [Frontend 설계 폴더](https://drive.google.com/drive/folders/1HfnZq5QyGdqhhBJzauz3Sq7aE4sF81Be) | 강신영님의 기존 설계 10종 |
| [FE API Contract & Mapping v0.1](https://docs.google.com/document/d/1AucuhS7rqgVIO0Wdtyicd4bcItVyddRToB7jNNvvXsw/edit) | FR/UI/API 연결, G01~G03, 공통 run 상태 |
| [FE Architecture v0.1](https://docs.google.com/document/d/1rgLNsp03HE6xuF8vaYbEeZv1e1I8k692v-tNQc3fEkA/edit) | Route, Adapter, Mock/HTTP 분리, Polling 제안 |
| [FE 화면설계서 v0.1](https://docs.google.com/document/d/1IJWYqg40u1CxdRHSH3ewArQi9jetxFPlVN-uHWHDpws/edit) | SCR/FR/RT/UI와 입력·표시·권한·상태 |
| [FE DAY 01 개발일지](https://drive.google.com/file/d/17PCifuFyenjF0V8e8cdcif6KHvBDZ3Ob/view) | 문서 작성·저장 범위와 구현·실행 NOT_TESTED 구분 |
| [Backend 등록·수정 인계](https://docs.google.com/document/d/1krDq9b2lcotmU34jooQhZfuwShWL79XK/edit), [문서·이력 조회 인계](https://drive.google.com/file/d/1MJxGICFUhOjsFUq7pgpz6l7tz92PwWsf/view) | B05/B07/B08 쓰기와 B09/B21 등 최신 조회 조건 |
| [OpenAPI v0.3](https://drive.google.com/file/d/1IJM7F_VtcvuYytcYm0X479fztn7vEcna/view) | 고정 기준 Backend 요청·응답·경로·오류·인증 |
| [조회 Fixture](https://drive.google.com/file/d/1EtsGWpi7SdPckGsY7P08ER7SemPqu4ib/view), [쓰기 Fixture](https://drive.google.com/file/d/1l-7IVlV_yNbcZORDsCvZC4r-if8qA4lF/view), [이력 조회 Fixture](https://drive.google.com/file/d/1jSKDf5pv-Die5IKZ0PIFtUE4t3o5_IBq/view) | EXPECTED 예시 재사용. 실제 테스트 기록과 구분 |
| [Backend 기준 코드](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/a228b0ed62ff36cba5bac25258f1c8be9b93da3c/backend) | 확인한 원격 커밋의 구현. 로컬 환경·서버 실행 증거와 구분 |

충돌은 10절에서 공동 검토하며 공통 계약을 임의 변경하지 않는다. FE DAY 01의 문서·ID 집계는 설계 수치다. 문서 텍스트 조회를 실제 구현·브라우저·Figma 검증으로 보고하지 않는다.

## 03. 업무 흐름과 현재 API 준비 상태

최소 흐름은 프로젝트·이메일 조회 → 요구사항·근거 추출 → 부족 정보·충돌 판단 → 질문·답변 초안 → B07 변경 저장 → B08 초안 저장이다. 검증·사람 승인·모의 발송은 별도 단계다. Agent는 승인하거나 실제 이메일을 발송하지 않는다.

| 기능·API | 현재 확인 범위 | FE 연결 원칙 |
|---|---|---|
| 프로젝트·이메일 조회 B03/B04/B06 | Backend 코드·OpenAPI 있음; 우리 통합 NOT_TESTED | 프로젝트 문맥과 cursor 페이지 범위를 유지 |
| B05 문의 등록 | Backend 코드·계약 있음; 우리 통합 NOT_TESTED | 신규 접수에 필요할 때 연결. sender/client_id 조건 반영 |
| B07 요구사항 수정 | Backend 코드·계약 있음; Agent 연결·TEST 실행 별도 | 확인된 변경만 PATCH, 생략/null 구분, 반환 missing_fields 사용 |
| B08 이메일 초안 등록 | Backend 코드·계약 있음; 우리 통합 NOT_TESTED | Agent 저장 결과를 FE가 재등록하지 않음 |
| **B09 초안 조회** | **OpenAPI v0.3 및 기준 코드에서 구현 확인** | 저장 초안·같은 버전의 승인 이력 조회에 활용; 실제 연동 NOT_TESTED |
| **B21 승인 목록 조회** | **OpenAPI v0.3 및 기준 코드에서 구현 확인** | 목록·필터·페이지 계약에 따라 읽기; 승인 생성·결정 기능과 구분 |
| B10 새 버전, 검증, 승인 생성·결정, 모의 발송 | 기준 Backend 구현·OpenAPI에서 제공 경로 확인 안 됨 | 계획 기능으로 표시. 실행 버튼은 준비되기 전 비활성 |
| B38/B39 실행 이력 조회 | 기준 Backend 구현·OpenAPI에서 제공 경로 확인 안 됨 | Mock 표시와 향후 연결만 준비; 존재를 가정해 호출하지 않음 |
| G01/G02/G03 Agent 실행·조회·재시도 | 기존 FE 계약을 잇는 공동 검토안; 현재 Windows 구현·실행 확인 없음 | 합의·구현·인증·지속 저장 확인 후 실제 HTTP로 전환 |

OpenAPI v0.3의 16개 경로·17개 operation·52개 Schema는 명세 집계다. v0.2의 기존 operation·Schema·보안 정의를 재사용하며 조회가 확장됐고, 로컬 실행·권한·통합 성공은 별도 검증 대상이다. [OpenAPI v0.3](https://drive.google.com/file/d/1IJM7F_VtcvuYytcYm0X479fztn7vEcna/view)

## 04. 기존 화면·기능·Route·UI 매핑

기존 ID를 재사용하며 실제 컴포넌트 존재는 FE 환경에서 확인한다. Missing Information 전용 새 ID를 임의 부여하지 않는다. [화면설계서](https://docs.google.com/document/d/1IJWYqg40u1CxdRHSH3ewArQi9jetxFPlVN-uHWHDpws/edit), [Architecture](https://docs.google.com/document/d/1rgLNsp03HE6xuF8vaYbEeZv1e1I8k692v-tNQc3fEkA/edit)

| 화면 | FR / UI Component | Route | 데이터·동작 |
|---|---|---|---|
| SCR-02 Inbox | FR-03 / **UI-02-01 IntakeForm** | RT-03 `/inbox/new` → RT-04 `/inbox/:projectId` | B05 접수. sender·source_message_id·프로젝트/고객 관계 확인 |
| SCR-02 Inbox | FR-04 / **UI-02-02 InboxListOriginal** | RT-02 `/inbox`, RT-04 | B03으로 프로젝트 선택, B06 이메일 목록·원문. 전역 Inbox 지원을 가정하지 않음 |
| SCR-02 Inbox | FR-05 / **UI-02-03 AnalyzeAction** | RT-04 → RT-26 또는 같은 화면 결과 | G01 intake 요청, G02 상태. 분석 대상 범위와 source_email_ids 표시 |
| SCR-02 Inbox | FR-06 / **UI-02-04 DraftEditor** | RT-04 | 분석 초안과 B08 저장 문서 구분. B09 조회. B10은 준비 전 편집 저장 비활성 |
| SCR-02 Inbox | FR-07 / **UI-02-05 SendGate** | RT-18 → RT-19 → RT-04 | EMAIL 별도 승인·최신 버전·해시 확인 후 모의 발송하는 계획. 현재 실행 비활성 |
| SCR-03 Project Detail | FR-08 / **UI-03-01 OverviewTimeline** | RT-06 `/projects/:projectId` | B04의 project_id/title/status/revision/requirements와 관련 기록 |
| SCR-03 Project Detail | FR-09 / **UI-03-02 RequirementsForm** | RT-07 `/projects/:projectId/requirements` | 저장 요구사항과 AI 제안을 구분. B07 revision·출처·변경 목록 |
| SCR-05 Approval | FR-19 / **UI-05-01 ApprovalQueue** | RT-17 `/approvals` | B21 승인 목록. pending/approved/rejected는 실제 조회값 또는 명시한 합성 예시 |
| SCR-05 Approval | FR-18 / **UI-05-02 ValidationPanel** | SCR-05 공통, RT-17~19 문맥 | 검증 요청·결과 표시 계획. HTTP 200이어도 result=failed면 승인 진행 차단 |
| SCR-05 Approval | FR-19 / **UI-05-03 ApprovalRequest** | RT-18 `/approvals/request?document_version_id=:documentVersionId` | 실제 검증·문서 버전에 연결된 승인 요청. 생성 API 준비 전 비활성 |
| SCR-05 Approval | FR-20 / **UI-05-04 DecisionDialog** | RT-19 `/approvals/:approvalId` | 사람 approver의 결정. 구현·서버 권한 준비 전 비활성 |
| SCR-07 Agent Log | FR-25 / **UI-07-01 RunList** | RT-25 `/agent-log` | 실행 목록 설계. B38 준비 전 합성 목록임을 표시 |
| SCR-07 Agent Log | FR-25·26 / **UI-07-02 RunDetailTimeline** | RT-26 `/agent-log/:runId` | G02의 run/status/stage/events/output_refs/errors 및 실행 범위. B39 준비 여부 별도 |
| SCR-07 Agent Log | FR-27 / **UI-07-03 RetryDialog** | RT-26 → 새 run의 RT-26 | G03 허용 실패 단계 재시도. parent_run_id와 이전 실행 이력 보존 |

RT-07은 프로젝트 상세 하위 경로다. UI-05-02는 공유 검증 영역이며 원문에 없는 단일 Route를 확정하지 않는다.

### 화면별 Mock 필드 매핑

기존 preview의 view_model과 추가 workflow 사례의 view_model은 다르다. 저장 후 본문은 workflow_scenarios.*.g02_response.data.communication_result.draft_preview 또는 backend.B09.response.data를 사용한다. 저장 영수증은 같은 G02의 communication_result.draft_save_receipt, 단계는 data.stage_results다.

| 표시 대상 | v0.2 패키지의 기준 경로·값 | 표현 원칙 |
|---|---|---|
| AI Inbox 원문 | `scenarios.*.backend.emails_response.data.items`, `data.next_cursor` | email_id와 프로젝트 소속을 보존. 선택 이메일과 실제 분석 범위 구분 |
| Project Detail | `scenarios.*.backend.project_response.data` | 서버 status/revision 표시. contract null을 계약 완료·0원으로 변환하지 않음 |
| Customer Requirements | `data.requirements`; `view_model.analysis_result.extracted_requirements`, `field_evidence`, `additional_details` | 기존 저장값·새 추출 제안·근거를 분리. 촬영 기간·수정 횟수는 추가 정보로 보존 |
| Missing Information | `analysis_result.missing_fields`, `questions`, `conflicts`; B07 후 서버 requirements.missing_fields | 분석 단계 누락과 저장 후 서버 누락을 구분. 질문이 있다는 이유로 승인 대기로 표시하지 않음 |
| AI Generated Email Draft | `view_model.draft_preview`, `draft_persistence`, `document_validation` | 미리보기·저장·검증을 따로 표시. 저장 응답의 실제 문서 참조를 보존 |
| Human Approval | `view_model.human_approval`, `document_validation`, `sending`; `workflow_scenarios.approval_waiting_future` | 현재 미요청과 미래 합성 승인 예시를 구분. 실제 동작은 비활성 |
| Agent Activity & Execution Logs | `view_model.activity`, `analysis_result.coverage`, `next_action`, `stop_reason`; `agent_api_examples`, `workflow_scenarios.*` | 정적 Mock 로그와 실제 실행 기록을 구분. 비공개 내부 추론·인증정보 제외 |

Inbox 분석·누락 경고는 UI-02-03 주변 결과 영역, 상세 요구사항은 UI-03-02를 재사용한다. 저장값·분석값, 희망 예산·확정 견적을 구분하며 누락 없음이 업무 승인을 뜻하지 않는다.

## 05. ID 연결과 G01·G02·G03 협의안

| ID·버전 | 연결 규칙 |
|---|---|
| project_id | Backend 프로젝트 ID. Route·Agent 요청·이메일·문서의 문맥 기준 |
| email_id / source_email_ids | 조회 이메일 ID / 실제 분석에 포함한 ID 목록 제안. 프로젝트 소속·페이지 coverage 확인 |
| run_id / parent_run_id | 실제 접수된 실행 / G03 child run의 이전 실행. FE가 실제 ID를 임의 생성하지 않음 |
| project revision | G01 expected_project_revision, B07 expected_revision의 기준 |
| run revision | **G03 expected_revision의 기준으로 제안**. project revision으로 대체하지 않음 |
| document_version_id / target_id / target_version / content_hash | Backend 반환 문서 참조. 임의 생성·재계산·ID 교환 금지 |
| approval_id | 실제 승인 생성 응답·조회 기록에서 취득. null을 가짜 pending으로 채우지 않음 |

**G01 `POST /agent/v1/runs`:** 기존 필수 `project_id`, `workflow`, `mode`, `expected_project_revision`을 유지하고 Communication은 `workflow=intake`를 사용한다. 예상 202의 run_id/status/poll_path는 접수 결과이며 완료가 아니다.

현재 호환안은 프로젝트 이메일 문맥을 조회하고 실제 읽은 source_email_ids·페이지 범위를 결과에 노출하는 방식이다. UI에서 한 이메일을 선택해도 G01에 ID가 전달되지 않으므로 “그 한 통만 분석”으로 표시하지 않는다. **선택 이메일 식별자 확장(후보 trigger_email_id)은 공동 제안**이며 승인 전 임의 전송·필수 추가하지 않는다. B07의 단일 source_email_id는 저장 변경의 근거다. 복수 분석 대상과 구분하고 일부 페이지만 읽은 경우 전체 대화 분석으로 보고하지 않는다.

**G02 `GET /agent/v1/runs/{run_id}`:** status/stage/output_refs/errors, run/events 상세는 동봉 Contract의 검토안이다. 서버 기록을 표시하고 FE가 시간만 보고 단계 성공을 만들지 않는다. HTTP 200과 run status=failed는 함께 성립한다. 문서 output_refs는 실제 B08 결과와 연결해 B09로 재조회한다.

**G03 `POST /agent/v1/runs/{run_id}/retry`:** failed_stage와 expected_revision을 재사용하며 revision은 **run revision**이라는 제안이다. 최신 실행·오류·완료 단계를 확인하고 허용된 실패 단계만 재실행한다. 새 run_id/parent_run_id와 기존 실패 이력을 보존한다. run revision이 없으면 임의 숫자로 채워 호출하지 않는다.

**이미 성공한 B08 저장 결과는 child run에서도 재사용한다.** 성공 여부가 불확실한 네트워크 실패는 같은 논리 작업의 같은 Idempotency-Key·같은 본문으로 확인한다. 새 run이라는 이유로 성공한 저장을 새 키로 반복하지 않는다. 인증·권한·STALE_VERSION·IDEMPOTENCY_CONFLICT는 무조건 재시도하지 않는다.

## 06. 실행 상태·Polling·중단 조건

기존 enum을 유지한다. 상태 설명은 FE 표시 규칙이며 서버 상태를 추가하지 않는다.

| run status | 의미·표시 | 자동 Polling |
|---|---|---|
| queued / running | 접수 / 진행 단계·완료 결과 표시. Mock은 합성 표시 | 예산 내 계속 |
| succeeded | 합의된 run 범위 완료. 전체 승인·발송 완료와 구분 | 중단 |
| failed | 실패 코드·단계·이미 저장된 결과·다음 행동 | 중단; G03 별도 판단 |
| cancelled | 서버가 반환한 취소 상태 | 중단 |
| waiting_human | 정확한 문서·버전·해시·검증과 **실제 pending approval** 연결 | 중단·승인 화면 안내 |

질문·초안 미리보기만 생성됐다면 “검토 필요”를 표시하되 approval_id나 waiting_human을 만들지 않는다. 부분 성공은 산출물과 미완료 단계를 나눠 보여준다. 이번 HumanWait Schema는 Communication의 EMAIL 대상 제안이다. 다른 workflow의 대기 대상은 공통 enum을 유지한 채 08_PM_ORCHESTRATOR에서 확장·합의한다.

### Polling 공동 검토안

| 설정 | 제안·경계 |
|---|---|
| 간격·동시성 | **2초**, 응답 완료 후 다음 조회 예약. run별 **동시 1개** |
| 자동 대기·요청 예산 | **300초(5분) 또는 150회 중 먼저 도달하면 중단**. 150회에는 일시 오류 재시도도 포함 |
| Agent active run | **120초 별도 서버 정책 제안**. 기산점·단계 예산은 PM 협의; FE 대기 시간과 합치지 않음 |
| 일시 장애 | GET 최초 이후 최대2회, 2초·4초 지연의 추가 제안. 네트워크·503 및 조건을 충족한 429만 허용. Retry-After와 큰 지연을 택하고 전체 예산 안에서만 재조회 |
| 429·quota | 계약상 일시 rate limit만 제한 재시도. quota 초과·정책상 조회 중단은 즉시 중단 |

succeeded/failed/cancelled, waiting_human, 화면 이탈·프로젝트/사용자 변경, 401/403, quota 초과, 시간·횟수 소진 시 자동 조회를 중지한다. 이탈 시 abort하고 이전 문맥의 늦은 응답을 버린다. **조회 중지·abort는 서버 실행 취소가 아니다.** 취소 API 없이 “실행 취소 완료”라고 표시하지 않는다.

poll_path는 허용 Agent origin·run 경로인지 검증한다. 재진입은 기존 run_id 조회이며 G01 재호출이 아니다. 5분 경과는 실행 실패 확정이 아니며 수동 확인을 안내한다. 수동 조회도 권한·quota를 따르고 이 규칙을 08_PM_ORCHESTRATOR 공통 실행 규격으로 인계한다. [FE Architecture](https://docs.google.com/document/d/1rgLNsp03HE6xuF8vaYbEeZv1e1I8k692v-tNQc3fEkA/edit)

## 07. Backend 저장·문서 버전·사람 승인

### B07 요구사항 변경

필수 요청은 expected_revision, requirements, source_email_id다. 실제 GET revision과 해당 프로젝트의 근거 이메일을 사용하고 확인된 변경만 PATCH한다.

| 의도 | 처리 |
|---|---|
| 이번 분석에서 모름·미확인 | **필드 생략** → 기존 값 유지 |
| 근거로 확인된 변경 | 해당 필드와 새 값만 포함 |
| 삭제가 명시적으로 확인됨 | 해당 필드에 **null** → 기존 값 삭제 |

unknown=null 분석 결과나 전체 폼을 그대로 복사하지 않는다. missing_fields는 **Agent/FE 미전송 정책**이며 서버 반환값을 쓴다. 현재 Schema가 입력 키를 허용하고 service가 무시·재계산하는 동작을 “API가 해당 필드를 거부한다”로 설명하지 않는다. STALE_VERSION은 재조회·변경 비교·재검토하며 revision만 올려 덮어쓰지 않는다. 수정 가능 상태·참조 관계는 Backend 규칙을 따른다. [쓰기 인계](https://docs.google.com/document/d/1krDq9b2lcotmU34jooQhZfuwShWL79XK/edit)

### B08 저장·B09 조회·사람 편집

B08 필수 project_id/recipients/subject/body, 선택 related_estimate_document_id를 사용한다. DEMO 수신자는 `@example.invalid`다. 반환 document_version_id/target_id/target_version/content_hash/status를 그대로 기록한다. **Agent가 저장했다면 FE는 B08로 재등록하지 않고 결과 참조와 B09를 사용한다.** B09의 path id에는 **document_version_id**를 넣는다. target_id를 대신 넣지 않는다.

B09에는 초안과 approval_status/approval_history 조회가 구현됐다. 같은 버전 이력 요약의 현재 우선순위는 `approved > pending > rejected`이며 표시 정책은 REVIEW_REQUIRED다. **요약 승인 상태는 실행 허가 증거가 아니다.** 실행 시 정확한 승인·검증·대상 버전·해시·권한·조건의 서버 확인이 필요하다. [조회 인계](https://drive.google.com/file/d/1MJxGICFUhOjsFUq7pgpz6l7tz92PwWsf/view)

수신자·제목·본문·관련 견적 등 승인 대상 내용이 바뀌면 새 버전·재검증·재승인이 필요하다. 로컬 편집은 미저장으로 표시한다. **B10 미구현 상태에서 B08 신규 등록으로 우회하지 않는다.** 새 버전 API·충돌·승인 무효화 규칙 준비 전 편집 저장을 비활성화한다.

| 단계 | 필요한 실제 증거·현재 경계 |
|---|---|
| 미리보기 | 내용만 표시. 문서 ID·서버 해시·승인 ID 없음 |
| 저장 | B08 성공 참조. 실제 TEST 실행은 별도 |
| 조회 | B09 응답. 코드 있음, 우리 통합 NOT_TESTED |
| 검증 | 실제 validation 및 문서 연결. API 미확인, future Mock만 |
| 승인 요청 | 정확한 문서·검증에 연결된 pending approval. B21 조회와 생성은 별개 |
| 사람 승인 | approver 결정·버전·해시·조건. Agent 승인 금지; API 준비 전 비활성 |
| 모의 발송 | 실행 시 서버 검증·기록. API 준비 전 비활성, 실제 이메일 발송 금지 |

### B05 신규 문의 접수

sender 필수, DEMO `@example.invalid`, 신규 프로젝트 client_id 필수다. 기존 프로젝트에 client_id를 보내면 고객 소속이 일치해야 한다. source_message_id 중복을 확인하고 B05가 프로젝트를 생성하면 B02를 중복 호출하지 않는다. 최소 흐름에 불필요한 쓰기 도구를 한꺼번에 허용하지 않는다.

## 08. Mock 시나리오와 실제 결과의 구분

| 위치 | 목적 | 확인할 표시·상태 |
|---|---|---|
| `scenarios.normal_inquiry` | 기존 정상 문의 유지 | 확인된 요구사항·근거와 선택적 추가 질문. 희망 예산과 확정 견적 구분 |
| `scenarios.missing_shoot_date` | 기존 촬영일 누락 변형 유지 | 촬영일만 누락. 납품일·촬영 기간·수정 횟수 보존; 납품일을 촬영일로 대입하지 않음 |
| `scenarios.reply_draft_preview` | 기존 응대 초안 미리보기 유지 | 미저장·검증 미요청·승인 미요청·발송 미요청 |
| `workflow_scenarios.saved_draft` | B08 저장 결과와 B09 조회 연결 예시 | 합성 문서 참조가 일치하고 승인·발송 성공으로 확대하지 않음 |
| `workflow_scenarios.failed_run` | 실행 실패·단계·다음 행동 표시 | HTTP 조회 성공과 run 실패 구분. 기존 저장 결과·재시도 가능 여부 표시 |
| `workflow_scenarios.approval_waiting_future` | 미래 승인 대기 화면 설계 | **명확한 합성 예시**. 문서·검증·pending 승인 참조를 서로 연결하되 실제 생성 증거 아님. 실행 비활성 |

기존 scenarios의 `view_model.run=null`, `analysis_state=completed`는 준비된 분석 화면 데이터다. 실제 Agent run 성공을 뜻하지 않는다. 추가 workflow 시나리오는 정적 snapshot이며 시간 경과·HTTP 호출·DB 저장·사람 승인이 실제 수행됐음을 증명하지 않는다. future 승인 예시의 식별자는 합성 전용이며 운영 결과·실제 승인 ID로 기록하지 않는다. 라이브 응답에서 pending 기록이 없는데 이 샘플을 끼워 넣어 waiting_human을 표시하면 안 된다.

Mock 데이터는 선택한 시나리오의 허용 입력만 사용한다. **Mock 패키지 전체, 다른 시나리오·정답·오류 예시를 LLM 입력으로 보내지 않는다.** B07 Fixture는 독립 EXPECTED 예시이므로 연속 seed 실행 결과로 간주하지 않는다. Mock 분석 보기와 실제 Agent 실행 버튼은 구분하고, 미구현 mutation 버튼은 비활성화한다. API 실패 때 조용히 Mock으로 전환하지 않는다.

## 09. 오류·인증·재시도 경계

Backend 성공 요청 ID는 `meta.request_id`, 실제 Backend 오류 요청 ID는 최상위 `request_id`다. `error.code/message/details`를 보존하고 Agent 제안 오류·네트워크 오류·run 실패 결과와 구분한다. 기존 FE 초안의 오류 봉투 예시를 그대로 적용하지 않는다. [OpenAPI v0.3](https://drive.google.com/file/d/1IJM7F_VtcvuYytcYm0X479fztn7vEcna/view)

| 상황 | FE·Agent 처리 |
|---|---|
| 401/403 | 조회·자동 재시도 중단, 인증·권한 안내. 다른 토큰으로 임의 대체 금지 |
| 404 | 대상 부재와 API 미구현·잘못된 경로를 확인. 성공 결과를 새로 꾸미지 않음 |
| 409 STALE_VERSION | 최신 상태 재조회·변경 비교·재검토. revision 숫자만 올려 덮어쓰기 금지 |
| 409 IDEMPOTENCY_CONFLICT | 같은 키·다른 본문 충돌로 처리. 새 작업이라고 재해석해 무작정 실행 금지 |
| 그 밖의 409·422 | 실제 오류 코드와 details로 관계·입력·상태 조건 안내. 폼 입력 보존 |
| 429·503·일시 네트워크 오류 | 계약상 재시도 가능 조건과 Retry-After, 공통 시간·횟수 한도 적용 |
| G02 HTTP 200 + failed | 조회 성공과 업무 실패 분리. 실패 단계·이미 저장된 문서·다음 행동 표시 |
| 잘못된 Schema·알 수 없는 enum | “확인 필요” 표시, mutation 중단. 임의 기본 성공 상태로 대체 금지 |

GET에는 서버의 P2_DEMO_READ_TOKEN, Agent 쓰기에는 P2_DEMO_AGENT_TOKEN 및 P2_DEMO_AGENT_PRINCIPAL_ID 설정을 사용한다. 읽기·쓰기 토큰은 대체하지 않는다. **실제 토큰·API Key를 Frontend 코드·번들·VITE 환경변수·브라우저 저장소·URL·화면·로그·Fixture·LLM 입력에 넣지 않는다.** 브라우저는 합의된 사용자 인증과 서버 Adapter를 통해 접근한다. 현재 정식 인증, CORS, 프로젝트별 ACL이 완성됐다고 가정하지 않는다.

모든 쓰기 요청은 Idempotency-Key를 사용한다. 같은 논리 작업의 재시도는 같은 키·같은 본문이다. 요청 내용이 바뀌면 기존 키를 재사용하지 않되, 충돌 회피를 위해 자동으로 새 작업을 만들지도 않는다. 멱등성 기록과 성공 산출물은 서버가 관리하며 FE 중복 클릭 방지만으로 중복 저장 방지가 완성됐다고 보지 않는다.

## 10. 공동 협의·충돌 목록

| ID | 기존 설계·현재 상태 | v0.2 제안·확인할 결정 | 관련 담당 |
|---|---|---|---|
| FE-AI-01 | G01에 email_id 없음 | 기존 4필드로 프로젝트 문맥 분석, source_email_ids/coverage 노출. 선택적 trigger_email_id 후보는 별도 합의 | FE·AI·PM |
| FE-AI-02 | 2초/5분은 FE 제안, active 120초는 Agent 제안 | 300초/150회/동시1개 및 실패·중단·재개 정책. run 취소와 조회 중단 구분 | 08_PM_ORCHESTRATOR·FE·AI |
| FE-AI-03 | G03 expected_revision 대상이 불명확 | run revision으로 명시, child/parent 보존, 허용 실패 단계·산출물 재사용 규칙 | PM·AI·BE·FE |
| FE-AI-04 | 화면설계 UI-03-02에 “누락 null 유지”, missing_fields 입력 포함 | 생략=유지/null=삭제 정정. missing_fields 미전송 정책과 서버 재계산 설명 | FE·BE·AI |
| FE-AI-05 | UI-02-01 구안에 sender/client_id 없음 | 최신 B05 필수·조건부 필수·중복 규칙 반영 | FE·BE |
| FE-AI-06 | DraftEditor가 B08 등록 주체인 구안 | Agent가 저장했으면 FE는 결과 재사용·B09 조회. B08 재등록 금지 | FE·AI |
| FE-AI-07 | 저장 후 사람 편집 필요, B10 미구현 | 새 버전·승인 무효화·충돌 규칙과 API 준비 전 편집 저장 비활성 | FE·BE·AI |
| FE-AI-08 | v0.1은 B09/B21도 미제공으로 기록 | v0.3에서 두 조회 구현 확인으로 개정. 승인 생성·결정·검증·발송은 계속 미제공 구분 | FE·BE·AI |
| FE-AI-09 | 기존 FE 오류의 meta와 실제 Backend Failure 형식 차이 | 성공/실패 봉투별 request_id 정규화. 원본 코드·details 유지 | FE·BE |
| FE-AI-10 | 화면설계 승인 target_type에 ACTION 표기 | Backend v0.3 실제 enum AUTOMATION_ACTION과 구분·정정. UI 문구가 전송값을 바꾸지 않게 함 | FE·BE |
| FE-AI-11 | B09 approval_status가 승인 이력 요약값 | 우선순위 approved>pending>rejected의 표시 의미 검토. 실행 허가로 사용 금지 | FE·BE·PM |
| FE-AI-12 | 인증·CORS·프로젝트 ACL·서버 Adapter 경계 미완료 | 허용 origin/사용자 세션/역할/프로젝트 범위·토큰 보관 위치 합의 | FE·BE·AI |
| FE-AI-13 | Missing Information 전용 UI ID 없음 | 기존 Inbox 결과/RequirementsForm을 재사용. 새 ID 필요 시 별도 제안·검토 | FE |

이 표는 합의 요청이며 승인된 Decision Log를 대신하지 않는다. 합의되면 API Contract, OpenAPI 해당 담당본, Mock, FE/Agent 코드와 테스트를 함께 갱신한다. 기존 공통 계약과 Backend를 Agent 작업에서 임의 수정하지 않는다.

### 08_PM_ORCHESTRATOR로 인계할 공통 실행 항목

- run 상태 전이·단계 정의, 종료 조건, succeeded 범위와 부분 저장 결과 표현.
- project_id·source_email_ids·run_id·parent_run_id·project/run revision의 연결과 영속 저장 주체.
- active 120초의 기산점·단계 예산·중단 처리, FE 300초/150회 조회 예산과의 독립성.
- G03 허용 단계, 사람 재개·재시도 권한, 완료된 B07/B08 결과와 멱등성 키 재사용.
- waiting_human 진입·해제 조건과 실제 pending approval·문서·검증 참조 검증.
- Polling·오류·Retry-After·quota·인증 만료·화면 이탈·재진입 및 실제 서버 취소 API의 책임 구분.
- B38/B39 실행 이력 준비, event sequence/time/actor/request_id, output_refs, 로그 비밀정보 제거.
- 정상·누락·실패·저장·승인 대기 Mock과 실제 TEST 증거의 공통 판정·인계 방법.

## 11. Mock에서 실제 API로 전환하는 순서

1. Windows 저장소의 지침·브랜치·변경·package.json/lockfile·기존 구현·실행 증거를 확인하고 재사용한다.
2. 같은 버전의 3종 문서로 선택한 Mock만 화면에 연결한다. ID·필드·상태·오류를 검증한다.
3. Backend 코드 포함 여부·실제 URL·서버 Adapter·인증·CORS·ACL을 확인한다. main 미병합 코드를 임의 병합하지 않는다.
4. 제공되는 조회부터 연결하고 페이지·빈 데이터·오류·문서 참조를 확인한다. 준비된 Agent G01/G02로 분석 범위·run 저장·단계·결과를 검증한다.
5. 승인된 전용 TEST에서 B07/B08을 검증한다. DEV principal·승인 범위 확인 없이 쓰지 않으며 범위를 넘는 DB 변경·마이그레이션·병합은 하지 않는다.
6. Polling/G03/중복/충돌을 검증한다. B10·검증·승인·모의 발송은 구현 후 별도 연결한다.
7. 실제 명령·환경·버전·결과·증거·남은 문제를 기술 문서·일지에 남기고 Drive·팀원 재현을 확인한다.

## 12. FE 코딩 도구에 전달할 복사 지침

```text
기존 PROJECT 2 FE 개발에 Communication Agent Handover v0.2를 반영해줘.
Handover/Mock/API Contract 3종을 읽고 AGENTS.md·브랜치·변경 파일·
package.json/lockfile·Adapter·기존 구현·완료 작업부터 확인해줘.
새 프로젝트나 scaffold를 만들지 말고 정상 컴포넌트를 재사용해줘.

제품 코드 작업은 기존 Windows VS Code 저장소에서 진행해줘.
C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager
FE 범위를 유지하고 Agent/Backend/공통 계약을 임의 수정하지 마.

기존 ID와 문서 4절 매핑을 유지해줘.
Inbox SCR-02 FR-03~07 RT-02~04 UI-02-01~05,
Project SCR-03 FR-08~09 RT-06~07 UI-03-01~02,
Approval SCR-05 FR-18~20 RT-17~19 UI-05-01~04,
Log SCR-07 FR-25~27 RT-25~26 UI-07-01~03.
Missing Information 새 ID를 임의 확정하지 마.

선택한 Mock만 연결하고 전체 패키지·다른 정답을 LLM에 보내지 마.
run=null 분석 미리보기와 workflow_scenarios 합성 snapshot을 실제 실행과 구분해줘.
approval_waiting_future는 미래 합성 예시이며 실제 승인 생성 증거가 아니야.
실제 pending approval 없이 waiting_human을 표시하지 마.
미구현 mutation은 비활성화하고 실패 시 조용히 Mock으로 전환하지 마.

G01 기존 4필수필드와 workflow=intake를 유지하고 source_email_ids/coverage를 표시해줘.
선택적 trigger_email_id는 공동 제안이므로 현재 요청에 임의 전송하지 마.
G03 run revision과 project revision을 구분하고 child/parent 이력을 보존해줘.
이미 성공한 B08 결과를 재사용하고 FE에서 초안을 중복 등록하지 마.

Polling 제안은 2초·동시1개·300초 또는 총150회(재시도포함)야.
Agent active120초와 다르며 terminal/waiting_human/이탈/auth/quota/예산에서 중지해줘.
조회 중지·abort를 서버 실행 취소로 표시하지 마.

Backend a228b0e/OpenAPI v0.3의 B09/B21 조회 구현과 실제 연동 NOT_TESTED를 구분해줘.
B10·검증·승인 생성/결정·모의 발송·B38/B39는 준비 전 실행하지 마.
B09 승인 요약만으로 실행을 허가하지 마. 편집은 새 버전이 필요하고 B08로 우회하지 마.
B07 생략=유지/null=삭제, missing_fields 미전송·서버 반환값 사용을 지켜줘.
B05 sender/client_id/중복 조건과 Backend 오류의 최상위 request_id를 반영해줘.
STALE_VERSION/IDEMPOTENCY_CONFLICT/인증 실패를 무작정 재시도하지 마.
같은 논리 쓰기 재시도는 같은 키·같은 본문이야.

토큰/API Key를 FE 코드·VITE 변수·스토리지·로그·Fixture에 넣지 마.
인증·CORS·ACL 완성을 가정하지 말고 합의된 서버 Adapter를 사용해줘.
Git commit/push/merge·배포·DB·권한 변경은 실행하지 마.
실제 쓰기는 기존 승인이 확인된 전용 TEST 범위에서만 수행해줘.
실제 README/package.json의 명령과 실행 결과를 기록해줘.
변경·매핑·Mock/Backend/LLM/통합·증거·남은 문제·문서 저장을 구분해 보고해줘.
PASS/FAIL/REVIEW_REQUIRED/NOT_TESTED를 지키고 미실행을 DONE으로 표시하지 마.
```

## 13. 검증 기록·저장·완료 기준

| 항목 | 이번 상태·후속 증거 |
|---|---|
| FE 4종 원문·Backend 코드/OpenAPI/Fixture | 문서·확인 커밋 범위 대조. 화면·제품 실행 검증 아님 |
| JSON·Schema·참조 정적 검증 | PASS — Backend 형식 45개 + Agent/ViewModel 형식 22개 검증, 잘못된 Schema 입력 20개 및 승인 참조 불일치 9개 차단 확인, 16개 정적 검사 그룹. 제품 실행·통합 테스트 아님 — DB·LLM·통합 성공을 증명하지 않음 |
| Windows 코드·환경·서버·실제 LLM | NOT_TESTED |
| FE Mock 화면·B07/B08 TEST 쓰기·B09/B21 통합 | NOT_TESTED |
| Polling·G03·중복·충돌·승인·모의 발송 | NOT_TESTED |
| 공통 계약·정책 합의 | REVIEW_REQUIRED — 10절 및 PM 인계 검토 |
| Drive 파일명·본문·버전·부모 폴더·링크 | 최종 저장 뒤 재조회 결과로 확인 |
| 팀원 수신·검토·재현·전체 DONE | 미완료 — 메시지 작성과 실제 인계 구분 |

정상 저장, 생략 보존/null 삭제, 구 revision·중복 차단, 인증·참조 오류, 문서 재조회, 편집 버전, Polling 종료·Retry 재사용을 실제 검증한다. 입력·예상·실제·환경·HTTP/request_id·commit·명령·검토자를 기록한다. EXPECTED Fixture와 담당자 테스트를 우리 통합 PASS로 옮기지 않는다.

Handover·Mock은 [06_Handover](https://drive.google.com/drive/folders/1yiU0RceR8Tu4nUd_npv1aV7Ork2hDCRy), Contract는 [04_API_Contract](https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz), 당일 변경·결과는 [일일 개발일지](https://drive.google.com/drive/folders/18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se)에 기록한다. v0.1 삭제·덮어쓰기·임의 이동 및 공유 권한 변경은 하지 않는다.

강신영님·BRAINSTORM 보고에는 3종 링크, 개정·정적 검증 범위, 실제 Backend/LLM/통합 NOT_TESTED, 협의 사항과 저장 검증 결과를 포함한다. 메시지 작성과 실제 발송·수신을 구분한다. 초안 저장까지의 확인을 승인·발송 전체 PASS 또는 DONE으로 표시하지 않는다.

DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.
DEVELOP INDEPENDENTLY. LEARN TOGETHER.
