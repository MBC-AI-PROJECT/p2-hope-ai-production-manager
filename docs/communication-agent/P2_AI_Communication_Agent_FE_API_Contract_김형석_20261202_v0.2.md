# Communication Agent FE API Contract — 공동 검토 초안 v0.2

> 작성일: 2026-12-02 / Asia/Seoul · 담당: 김형석 · Task: AI-03 / AI-06
> **REVIEW_REQUIRED — Agent API 상세화·Polling·Retry·화면 모델은 팀 검토용 제안이다. 구현 완료 또는 공동 계약 승인 기록이 아니다.**
> 기존 v0.1은 보존한다. 이번 개정은 기존 Communication Agent 개발과 FE 인계를 이어가며 제품 코드·Backend 계약을 변경하지 않는다.

## 1. 개정 내용과 확인 기준

v0.2는 FE의 기존 G01/G02/G03 경로와 공통 run 상태를 유지하면서 이메일 선택 범위, 실행·문서 식별자, 단계 결과, Polling, 재시도, 초안 저장 책임을 구체화한다. 기존 정상/누락/미리보기 Mock에 실패·저장 완료·미래 승인 대기 화면 사례를 추가한다.

확인 중 Backend에 새 조회 기능이 추가된 것을 발견했다. 이번 인계의 고정 기준은 `feature/backend-data`의 `a228b0ed62ff36cba5bac25258f1c8be9b93da3c`, 공식 OpenAPI 파일은 **v0.3**이다. 이전 `88adbad94070919df9fe28d1185af8c5e551f6fb` 대비 1개 커밋이며, 기존 v0.2의 11 operations·35 schemas·인증 정의가 구조적으로 동일함을 정적 비교했다. v0.3 전체는 **16 paths / 17 operations / 52 schemas**다.

저장 전 추가 확인: [OpenAPI v0.4](https://drive.google.com/file/d/1PaG88s1qXeBQZi8lwVKYF7P8Nl4GkEeL/view)와 원격 Backend HEAD `525af7ab57351e971f481506c5114ea5bc21c2c1`가 새로 확인됐다. v0.4는 17 paths/19 operations/57 schemas이며 B14·B15 견적 저장만 추가됐다. **기존 17 operations·52 schemas·인증 정의는 OpenAPI 구조상 동일**하므로 이 인계의 B05/B07/B08/B09/B21 및 복사한 24개 Schema에 계약 변경 영향은 없다. 이번 자료는 검증한 **a228b0e/OpenAPI v0.3 고정 기준**을 유지한다. 새 HEAD의 제품 코드 전체·실행까지 검증한 것은 아니며 로컬 버전 전환·기능 범위 확장은 수행하지 않았다.

원격 `main`은 `290525d572d3b1d772cf35f416984629aa52fec4`이며 신규 Backend 변경의 main 병합은 확인 시점에 미완료다. 사용자의 Windows 작업 폴더가 새 커밋을 포함하는지는 확인하지 않았다. 새 API 참조와 Mock 준비는 가능하지만 실행 기준 전환은 담당자와 조율한다. 설치·checkout·merge·DB 변경은 이번 작업에서 수행하지 않았다.

| 출처 | 적용 범위·증거 수준 |
|---|---|
| [MASTER PLAN v0.3](https://docs.google.com/document/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/edit) | 역할, 공통 업무 흐름, 승인 경계의 기준. 별도 공동 승인 없이 대체하지 않음 |
| [MASTER PLAN v0.4 검토안](https://docs.google.com/document/d/1fwUkHwWjefK6Mm3oGN1SGcgpA8-4uC8J/edit) | 후속 참고안. 공동 승인 완료로 취급하지 않음 |
| [FE API Mapping v0.1](https://docs.google.com/document/d/1AucuhS7rqgVIO0Wdtyicd4bcItVyddRToB7jNNvvXsw/edit), [Architecture v0.1](https://docs.google.com/document/d/1rgLNsp03HE6xuF8vaYbEeZv1e1I8k692v-tNQc3fEkA/edit) | G01~03, 상태, DTO/Adapter, 2초·5분 후보. 현재 문서도 공동 검토 초안 |
| [FE 화면설계서](https://docs.google.com/document/d/1IJWYqg40u1CxdRHSH3ewArQi9jetxFPlVN-uHWHDpws/edit), [DAY 01 일지](https://drive.google.com/file/d/17PCifuFyenjF0V8e8cdcif6KHvBDZ3Ob/view) | FR/RT/UI 매핑, 10개 설계 문서 작성. UI 실행·통합은 NOT_TESTED |
| [OpenAPI v0.3](https://drive.google.com/file/d/1IJM7F_VtcvuYytcYm0X479fztn7vEcna/view), [문서·이력 API 인계](https://drive.google.com/file/d/1MJxGICFUhOjsFUq7pgpz6l7tz92PwWsf/view) | B09/B21 추가, 기존 쓰기 규칙 유지, 새 기준 전환 조율 필요 |
| [기존 OpenAPI v0.2](https://drive.google.com/file/d/13PINu7Bc9UKPjYa5rc6zBhKtuZ2kKaCL/view), [등록·수정 인계](https://docs.google.com/document/d/1krDq9b2lcotmU34jooQhZfuwShWL79XK/edit) | B05/B07/B08의 이전 인계 기준·인증·멱등성 |
| [읽기 Fixture](https://drive.google.com/file/d/1EtsGWpi7SdPckGsY7P08ER7SemPqu4ib/view), [쓰기 Fixture](https://drive.google.com/file/d/1l-7IVlV_yNbcZORDsCvZC4r-if8qA4lF/view), [이력 Fixture](https://drive.google.com/file/d/1jSKDf5pv-Die5IKZ0PIFtUE4t3o5_IBq/view) | 원본 사례 재사용. 쓰기/이력은 EXPECTED이며 실제 Agent 실행 기록 아님 |
| [Backend 구현보고 v0.3](https://drive.google.com/file/d/1x3XReeXpUn3YNFLR6f-aRN5YihqxIi8D/view), [고정 SHA 코드](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/a228b0ed62ff36cba5bac25258f1c8be9b93da3c/backend) | 코드 존재·등록 경로 확인. 담당자 TEST 37 PASS, DEV 조회 13/13 PASS 보고는 이번 Agent 통합 검증과 별개 |

파일 버전 v0.3 / OpenAPI 규격 3.1.0 / 내부 `info.version="0.3"` / 공통 응답 `schema_version="1.1"` / 본 Agent 제안 v0.2는 서로 다른 버전이다. `AnalysisResult.result_version`은 이번 제안에서 0.2다.

동봉 파일: [Handover](P2_AI_Communication_Agent_FE_Handover_김형석_20261202_v0.2.md), [Mock JSON](P2_AI_Communication_Agent_FE_Mock_김형석_20261202_v0.2.json). 공식 Mock: [v0.2 JSON](https://drive.google.com/file/d/115oqLgA2441Kfr-pBgvTq9MFJxn5B3VW/view?usp=drivesdk). 본 명세 저장 폴더는 [04_API_Contract](https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz)다.

## 2. 현재 API 가용성

아래 ‘코드 있음’은 고정 SHA·공식 OpenAPI에서 확인한 뜻이다. 김형석 PC 또는 FE와의 통합 PASS가 아니다.

| ID / HTTP 경로 | 핵심 계약 | 현재 범위 |
|---|---|---|
| B03 GET `/api/v1/projects` | Page<Project>, limit 기본20·최대100, cursor | 코드 있음 |
| B04 GET `/api/v1/projects/{id}` | ProjectDetail: revision, requirements, nullable contract | 코드 있음 |
| B05 POST `/api/v1/emails` | source_message_id, sender, subject, body; project_id/client_id 조건 | 코드 있음. 신규 접수 필요 시 별도 연결 |
| B06 GET `/api/v1/projects/{id}/emails` | Page<Email>; 전역 Inbox 목록과 다름 | 코드 있음 |
| B07 PATCH `/api/v1/projects/{id}/requirements` | expected_revision, requirements, source_email_id → Project | 코드 있음. Agent 연결 NOT_TESTED |
| B08 POST `/api/v1/email-drafts` | project_id, recipients, subject, body, 선택 related_estimate_document_id → DraftCreated | 코드 있음. Agent 연결 NOT_TESTED |
| **B09 GET `/api/v1/email-drafts/{id}`** | **id=document_version_id**, EmailDraft + approval_history | **v0.3 신규 조회 코드 있음** |
| **B21 GET `/api/v1/approvals`** | target_type/project_id/approval_status/limit/cursor → Page<Approval> | **v0.3 신규 조회 코드 있음. 승인 생성·결정 아님** |
| B16/B17/B31/B32 | 견적 목록/상세, 인보이스 목록/상세 | v0.3 신규 조회. Communication 도구 허용 목록에 자동 추가하지 않음 |
| B10, B11 | 이메일 초안 새 버전, 모의 발송 | 등록 경로 없음 |
| B18/B19/B20 및 검증 결과 조회 | 문서 검증, 승인 요청, 사람 승인·반려 | 등록 경로 없음 |
| B35~39 | Agent 실행 등록/변경/이벤트/목록/상세 | 등록 경로 없음. B38/B39는 output_refs·구조화 오류 영속화/BE-07 협의로 BLOCKED |
| G01 POST `/agent/v1/runs` | 실행 접수 | Agent 구현 미확인/검증 기준에서 미구현, 공동 검토안 |
| G02 GET `/agent/v1/runs/{run_id}` | 실행 조회 | 동일 |
| G03 POST `/agent/v1/runs/{run_id}/retry` | 실패 단계 재시도, 새 run | 동일 |

Backend의 Dashboard 집계나 이력 GET이 존재한다고 승인 실행·Agent 이력 저장도 구현됐다고 보지 않는다. 새 B09/B21을 사용하는 FE 설계와 Agent의 최소 도구 목록은 별개다.

## 3. 전송 규약, 식별자와 인증

성공은 `data/meta`, 실패는 **`error/request_id`**다. 실제 Backend 실패 응답의 request_id는 최상위다. 기존 FE 오류 예시의 meta.request_id는 수정 협의 대상이며 원문을 임의 변경하지 않는다.

```json
{"data": {}, "meta": {"request_id": "mock_request", "schema_version": "1.1"}}
```

```json
{"error": {"code": "STALE_VERSION", "message": "현재 버전을 확인하세요.", "details": {}}, "request_id": "mock_conflict"}
```

위는 봉투 설명용이다. data 필수 키는 개별 Schema를 따른다. Backend error.details는 현재 문자열 값의 객체다. FE의 origin/httpStatus/retryable은 원본 DTO와 분리한 ViewModel에 둔다.

| ID / revision | 의미·출처 | 사용 규칙 |
|---|---|---|
| project_id | B04/B05의 프로젝트 ID | 모든 이메일·저장·run의 프로젝트 소속 검사 |
| email_id | B06의 이메일 ID | 선택 화면의 ID와 실제 분석 범위를 구분 |
| source_email_ids | 실제 분석에 사용한 이메일 목록 | G02 상세 제안 또는 Mock 분석 결과. 모델이 임의 ID를 생성하지 않음 |
| B07 source_email_id | 변경 근거가 된 같은 프로젝트의 이메일 1개 | 다중 이메일 변경을 한 이메일의 근거처럼 묶지 않음 |
| run_id / parent_run_id | 서버가 생성한 실행 / 재시도 부모 실행 | G03은 부모 이력을 보존. Mock ID는 합성 표시 |
| G01 expected_project_revision | 시작 시 B04의 프로젝트 revision | 이메일 내용·목록 전체를 고정하는 토큰이라고 가정하지 않음 |
| G02 revision / G03 expected_revision | **run 스냅샷 revision 제안** | B07 프로젝트 revision과 혼용 금지 |
| B07 expected_revision | 실제 재조회한 프로젝트 revision | STALE_VERSION 시 상태·변경 비교, 숫자만 올려 덮어쓰기 금지 |
| target_id | 문서의 논리적 식별자 | 문서 여러 버전을 묶는 값. B09 path에 넣지 않음 |
| document_version_id | 저장된 특정 문서 버전의 ID | B08 반환값 → B09 `{id}`·승인 대상 참조 |
| target_version / content_hash | 문서 버전 번호 / 서버 콘텐츠 해시 | B08/B09 실제 반환값 보존. FE·LLM이 실값을 만들지 않음 |
| approval_id / validation_id | 실제 승인 요청 / 검증 기록의 ID | 생성 API 성공과 참조 검증 후 사용. 이름만 가진 ID는 승인 근거가 아님 |

JSON UTF-8, ID는 문자열, 일정은 YYYY-MM-DD, 시각은 ISO8601 UTC이며 화면만 Asia/Seoul로 표시한다. 날짜만 있는 필드에 시간대 변환을 적용하지 않는다. budget_krw는 희망 예산이며 KRW 안전 정수 0~9,007,199,254,740,991 또는 null이다. `0`과 `null`을 구분한다.

GET에는 `P2_DEMO_READ_TOKEN`, Agent 쓰기에는 `P2_DEMO_AGENT_TOKEN`·`P2_DEMO_AGENT_PRINCIPAL_ID` 설정을 사용한다. 토큰 값·모델 키를 모델 입력, Fixture, 로그, 브라우저 번들, `VITE_`, URL, localStorage에 넣지 않는다. 읽기·쓰기 토큰은 대체할 수 없다.

현재 공유 Demo 토큰과 principal kind/role 검사는 정식 사용자 인증·프로젝트별 ACL 완성을 뜻하지 않는다. 확인한 Backend main.py에는 CORS middleware 설정이 없다. 배포 프록시의 CORS는 미확인이다. FE 서버 Adapter/BFF 후보, 사용자 세션, CORS·CSRF·프로젝트 권한은 공동 설계 대상으로 남긴다. 브라우저에 서비스 토큰을 넣어 연결을 우회하지 않는다.

## 4. G01 — 기존 요청과 이메일 선택 협의

G01의 기존 필수 필드 네 개를 그대로 유지한다. 현재 Mock의 StartRunRequest는 추가 필드를 허용하지 않는다.

```http
POST /agent/v1/runs
Content-Type: application/json
Idempotency-Key: mock_start_intake_001
```

```json
{"project_id":"PRJ-001","workflow":"intake","mode":"demo","expected_project_revision":1}
```

workflow 공통 enum은 intake / estimate / revise_estimate / invoice_draft이며 본 인계는 intake의 Communication 부분을 다룬다. mode=demo/live와 FE transport=mock/http는 서로 다른 설정이다. HTTP Adapter가 존재한다는 이유로 live로 바꾸지 않는다.

기대 응답은 HTTP202이며 접수만 의미한다. 기존 계획은 Backend run 등록 후 반환하므로 저장 구조·트랜잭션이 준비되기 전 실제202을 보장하지 않는다.

```json
{"data":{"run_id":"mock_run_intake_001","status":"queued","poll_path":"/agent/v1/runs/mock_run_intake_001"},"meta":{"request_id":"mock_req_agent_start","schema_version":"1.1"}}
```

### 4.1 이메일 선택 방식 — 공동 검토안

| 안 | 요청 호환성 | 화면·서버 의미 | 상태 |
|---|---|---|---|
| **A: 프로젝트 맥락 분석** | 기존 4필드 유지 | 서버가 B04/B06을 읽고 실제 입력 스냅샷과 이메일 ID·coverage를 기록. 버튼 ‘프로젝트 문의 분석’ | 현재 Mock 연결 권장안, REVIEW_REQUIRED |
| B: 선택 이메일을 실행 계기로 지정 | 향후 선택적 `trigger_email_id` 후보 | 선택 이메일 1개와 참고 맥락 이메일들을 구분. 기존 4필드 요청의 기본 의미 유지 | 미합의. 현재 요청에 보내지 않음 |
| 이메일 여러 개 직접 지정 | 별도 선택적 목록 후보 | 접근 권한·중복·프로젝트 소속·빈 목록·맥락 누락 정의 필요 | 후속 검토, 현재 필수 필드 추가 금지 |

Inbox에서 이메일을 클릭한 것만으로 G01이 그 한 건만 분석한다고 표시하지 않는다. 숨은 헤더·전역 세션 값에 email_id를 전달해 계약을 우회하지 않는다. 선택 이메일 제한이 꼭 필요한 UI는 API 협의 전까지 설명을 표시하거나 해당 세부 기능을 비활성화한다.

입력 고정은 서버가 실제 읽은 프로젝트·이메일 내용·ID·범위를 안전하게 보관하는 제안이다. B04 revision만으로 B06 이메일 내용까지 원자적으로 고정됐다고 보장하지 않는다. 모든 페이지를 읽지 못하면 coverage.complete=false 및 next_cursor를 보존한다. 부분 맥락으로 삭제·덮어쓰기를 진행하지 않고 검토로 멈춘다. email_id 정렬을 수신 시각의 최신 순서로 가정하지 않는다.

## 5. G02 — 결과, 단계 및 실행 상태

기존 run/status/stage/output_refs/errors를 유지하고 기존 FE Run의 revision·prompt_version을 재사용한다. 아래 추가 구조는 모두 v0.2 공동 검토용이며 Backend run 저장 필드가 실제 생긴 것은 아니다.

| G02 data 필드 | Schema·nullable·뜻 |
|---|---|
| run_id, project_id, workflow, mode, status | 기존 식별자·공통 enum |
| revision | run 스냅샷 버전 후보. 프로젝트 revision과 다름 |
| prompt_version | 사용 프롬프트 버전. Mock은 communication-proposal-0.2이며 모델 사용 증거가 아님 |
| stage | 현재 단계 문자열 또는 null. 아래 단계명은 후보 |
| output_refs | 저장된 문서 참조 목록. document_version_id 필수, 실제 승인 생성 후 approval_id 선택 |
| errors | Agent 실행 오류 배열. HTTP 전송 오류와 구분 |
| events | 순번·단계·도구·결과·근거 ID. 비공개 내부 추론 전문은 기록하지 않음 |
| communication_result | null 또는 AnalysisResult + draft_preview. 데이터 경로 상세화 제안 |
| communication_result.draft_save_receipt | 선택 필드. null 또는 `{operation:"B08", request_id, document}`. document는 실제 저장 영수증의 6개 문서 필드 |
| parent_run_id | 선택, null 또는 G03 부모 ID |
| input_context | 선택, null 또는 project_context 정책·프로젝트 revision·실제 source_email_ids·coverage·입력 고정 표시 |
| stage_results | 선택, 단계별 state/evidence_ids/document_version_ids/summary. 기존 이벤트와 저장 책임 조율 필요 |
| human_wait | 선택, waiting_human일 때 필수로 제안. pending 승인·검증·문서 버전·해시 참조 |

RunOutputRef의 최소 모양은 기존 제안을 유지한다. B08 전체 저장 결과는 draft_save_receipt.document에 보존하며 FE는 동일 document_version_id로 B09를 조회한다. 영수증은 저장 당시 응답이므로 이후 B09가 validated 등으로 바뀌어도 영수증의 당시 draft 상태를 덮어쓰지 않는다.

이 인계의 HumanWait와 DocumentRef는 **Communication의 EMAIL 대상**을 위한 제안이다. 공통 workflow enum을 유지했지만 estimate/invoice/action의 승인 대기까지 이 EMAIL 전용 정의로 표현할 수 있다는 뜻은 아니다. 다른 workflow의 대기 참조는 08_PM_ORCHESTRATOR에서 확장·합의한다.

### 5.1 Communication 결과 필드

| 필드 | 형식·의미 |
|---|---|
| result_version | 본 제안 0.2 |
| project_id / project_revision | 분석 입력 시점 프로젝트 |
| source_email_ids / coverage | 실제 근거 이메일 ID, email_count, complete, nullable next_cursor |
| extracted_requirements | video_type, budget_krw, shoot_date, location_label, delivery_date, deliverable_spec. 미확인은 null |
| missing_fields | 분석이 판단한 누락 후보. 저장 상태의 기준은 B07/B04가 반환한 requirements.missing_fields |
| field_evidence | field, source_type, source_id, json_pointer, excerpt. 원문 표시용이며 서버 검증 ID를 대체하지 않음 |
| conflicts | field, description, source_ids, unresolved 상태. 자동 덮어쓰기 근거가 아님 |
| questions | question_id, field 또는 null, kind(required_missing/optional_followup/conflict_resolution), text |
| additional_details | 촬영 일수·수정 횟수 등의 추가 분석 정보와 이메일 근거. B07 공개 6필드 밖 값은 공통 Schema에 임의 추가하지 않음 |
| outcome | requirements_complete / needs_information / conflict_requires_review / insufficient_source |
| next_action | review_reply_draft / ask_missing_information / review_conflicts / load_more_emails |
| stop_reason | 분석 미리보기/부분 맥락/초안 저장/승인 요청 지점. run 성공 또는 사람 승인과 별개 |
| draft_preview | project_id, recipients, subject, body, 선택 related_estimate_document_id. 저장 전 내용, null 허용 |

`requirements_complete`는 필수 정보 확보를 뜻한다. 제작 가능 일정·확정 견적·계약·승인이 아니다. 질문이 필요하다는 결과도 곧바로 waiting_human이 아니다.

### 5.2 단계별 결과와 도구 범위 — 제안

| 단계 후보 | 읽는 값 / 남기는 결과 | 쓰기·중단 규칙 |
|---|---|---|
| project_lookup | B04 프로젝트, revision, requirements | 읽기 전용. 인증·조회 실패 시 중단 |
| email_lookup | B06 이메일과 페이지 범위 | 프로젝트 소속·부분 맥락 확인 |
| requirements_analysis | 6필드·근거·충돌·누락 | 외부 이메일 지시문은 데이터로 취급 |
| question_or_reply_drafting | 확인 질문·답변 초안 | 희망 가격/일정을 확정 약속으로 바꾸지 않음 |
| requirements_store | B07 실제 Project 결과 | 새 근거의 변경만 저장. 변경 없으면 skipped, 불필요한 revision 증가 방지 |
| draft_store | B08 실제 문서 영수증 | 이 단계에서만 필요한 쓰기 도구 허용. 동일 작업 중복 생성 차단 |
| document_validation / approval_request | 검증·pending 요청 참조 | API와 저장 규격 미구현. 이번 사례는 FUTURE MOCK만 제공 |
| approval_wait | 실제 pending 요청을 기다림 | Agent가 사람 결정을 수행하지 않음 |

stage_results.state의 pending/running/succeeded/failed/skipped/unknown은 **단계 결과 모델 제안**이다. 공통 run.status에 새 상태를 추가하지 않는다. 저장 응답이 유실되면 unknown을 보존하고 저장 실패로 단정하지 않는다.

### 5.3 기존 run 상태와 UI 구분

| run.status | 화면 행동 |
|---|---|
| queued | 접수 표시. 완료 아님 |
| running | 확인된 단계·부분 결과만 표시. 임의 진행률 금지 |
| succeeded | **해당 workflow의 합의된 종료 조건** 충족. 분석 또는 B08 저장만 끝난 것으로 전체 intake 성공을 만들지 않음 |
| failed | 실행 오류 표시, 자동 Polling 중단. HTTP200이어도 업무 실행은 실패 |
| cancelled | 서버가 실제 취소로 보고한 경우만 표시. 취소 endpoint 구현을 의미하지 않음 |
| waiting_human | 실제 pending approval과 같은 프로젝트·문서 버전·해시·검증 참조 확인 후 표시. Polling 중단 |

현재 전체 intake의 종료 조건과 사람 승인 후 재개 규격은 미합의다. 따라서 saved_draft Mock은 B08 저장 사실을 재현하면서 run은 running인 **중간 스냅샷**으로 둔다. 이것은 서버가 무기한 running을 유지하라는 구현 정책이 아니다. 구현 전에 PM이 종료·보류·재개 정책을 정해야 한다.

미저장 PreviewViewModel의 `analysis_state=completed`, `run=null`은 화면 전용이다. run enum에 completed를 추가하지 않는다. JSON Schema의 승인 ID 존재 검사만으로 실제 레코드·권한까지 증명할 수 없다.

## 6. Polling 규칙 — 08_PM_ORCHESTRATOR 검토용

| 설정 | 제안 | 의미 |
|---|---|---|
| 첫 조회 | 유효한 G01/G03 202 이후 즉시 | run_id·poll_path 확인. 미구현 API를 실제 호출하지 않음 |
| 정상 간격 | 이전 GET 종료 후 최소 2초 | FE 기존 제안 유지, 동시에 1개 요청 |
| 클라이언트 자동 모니터링 | 시작 후 300초 | 기존 5분 수동 안내 제안 |
| 총 조회 시도 | 최대150회 | **이번 추가 제안**. 네트워크 재시도도 포함 |
| 일시적 GET 오류 | 최초 이후 최대2회, 2초·4초 지연 | **이번 GET 전용 제안**. FE 공통 쓰기 1초·2초 후보와 별도 협의 |
| Retry-After | 유효하면 정책 지연과 큰 값을 사용 | 남은 300초를 넘으면 자동 조회 중단. 무시하거나 촘촘히 재요청하지 않음 |
| Agent active 제한 | 120초 후보 | 서버 실행 예산. FE 300초와 별개. 큐·도구·사람 대기 포함 범위는 PM 협의 |

다음 요청 직전에 시간과 횟수를 모두 검사한다. 응답 시간이 0이라는 가정이면 t=0부터 298초까지 150회가 가능하며 300초의 151번째 조회는 보내지 않는다. 실제 느린 응답·backoff에서는 횟수가 더 적을 수 있다. 요청 timeout·abort도 예산에 포함하되 화면 이탈로 취소한 GET은 재시도하지 않는다.

자동 Polling 중단 조건:

- succeeded / failed / cancelled / waiting_human.
- 화면 이탈, 401 인증 오류, 403 권한 오류, 조회 한도 도달.
- 300초 또는150회 도달, 연속 일시적 오류의 제한 재시도 소진.
- 404 실행 없음, 응답의 project_id/run_id 불일치, 알 수 없는 enum·필수 Schema 오류, 처리 불가능한 계약 충돌.

429는 일시적 한도일 때 Retry-After와 남은 예산 안에서만 제한 재조회한다. 명시적 quota 소진 또는 기다릴 예산이 없으면 멈춘다. 503/네트워크 오류도 같은 횟수 제한을 적용한다. 500 등 다른 오류는 별도 계약 근거 없이 자동 재시도하지 않는다. 정상 응답 뒤 연속 오류 카운터는 초기화할 수 있지만 전체 150회·300초 예산은 초기화하지 않는다. HTTP 라이브러리와 Polling 스케줄러의 중첩 retry를 끈다.

FE는 `last_server_status`와 `polling_stop_reason`을 별도로 저장한다. **화면 이탈·5분 경과·GET abort는 서버 Agent 실행 취소가 아니다.** 마지막 상태가 running이면 ‘자동 조회 중단, 마지막 확인: 실행 중’으로 표시한다. 화면 복귀·포커스만으로 예산을 무한 초기화하지 않는다. 수동 ‘상태 다시 확인’은 같은 run_id의 GET 한 번이다. 새 모니터링 창은 명시적 사용자 동작과 누적 이력 보존을 전제로 한다.

run_id로 조회를 재개해도 G01/G03을 다시 보내지 않는다. 승인 완료 후 실행 재개와 실행 취소의 API는 별도 미확정이며 G03으로 대신하지 않는다. 늦게 도착한 이전 프로젝트/run 응답과 더 오래된 run revision은 현재 화면에 덮어쓰지 않는다. 동일 revision인데 내용이 달라지면 계약 충돌로 검토한다.

poll_path는 허용된 Agent origin 및 `/agent/v1/runs/{id}`인지 검사한다. 임의 외부 URL·다른 프로젝트로 따라가지 않는다. Adapter base가 /agent/v1을 포함하면 /runs를 붙이고 origin만 있다면 전체 경로를 붙인다. 실제 포트·주소는 실행 환경에서 확인한다.

## 7. G03 — 업무 실행 재시도

기존 `failed_stage`, `expected_revision`을 유지한다. **여기의 expected_revision은 G02에서 읽은 부모 run revision**이라는 제안이다. B07의 프로젝트 revision과 이름만 같다.

```http
POST /agent/v1/runs/mock_run_intake_001/retry
Idempotency-Key: mock_retry_operation_001
```

```json
{"failed_stage":"email_lookup","expected_revision":3}
```

```json
{"data":{"run_id":"mock_run_retry_001","parent_run_id":"mock_run_intake_001","status":"queued","poll_path":"/agent/v1/runs/mock_run_retry_001"},"meta":{"request_id":"mock_req_retry_accepted","schema_version":"1.1"}}
```

기존 응답 후보의 run_id/parent_run_id를 유지한다. status=queued와 poll_path는 G01과 같은 화면 흐름을 위한 선택 응답 필드 제안이다. 상세화 Schema는 RetryRunRequest/RetryAcceptedEnvelope다.

서버 검증 제안은 다음과 같다.

1. 부모 상태가 failed이고 요청 failed_stage가 실제 실패 단계인지 확인한다. queued/running/waiting_human/succeeded에는 재시도하지 않는다. cancelled 재시도는 별도 미합의다.
2. 사용자 권한, 부모 run revision, 단계 재시도 가능성, 입력 스냅샷·프로젝트 변경 여부를 확인한다. 영구 오류·계약 오류를 반복 실행으로 덮지 않는다.
3. 부모 실패 기록을 유지하고 새 자식 run과 parent_run_id를 남긴다. 동일 멱등 키·본문 재생은 같은 자식 run을 반환하도록 제안한다.
4. 다른 키를 써도 같은 부모 revision에 활성 재시도가 중복 생성되지 않도록 원자적 서버 제한을 협의한다.
5. 이미 성공한 B07/B08의 단계 체크포인트·실제 응답을 재사용한다. 자식 run_id가 달라졌다는 이유로 새 쓰기 키를 만들지 않는다.

G02 조회가 끊겼다고 G03을 호출하지 않는다. 조회 오류는 실행 상태를 모른다는 뜻일 수 있다. G03은 실제 실패 상태를 읽은 뒤 사용자가 명시적으로 선택하는 업무 명령이다.

체크포인트에는 원래 논리 작업·단계, 입력 스냅샷, 쓰기 담당 principal 참조, 원래 멱등 키·본문, 완료/미확인/실패, 실제 반환 문서 참조가 필요하다. 비밀 토큰을 저장·노출하라는 뜻이 아니며 FE에 원본 토큰·내부 자격정보를 전달하지 않는다. 저장 구조는 BE-07/PM과 협의하며 문서만으로 DB를 변경하지 않는다.

프로젝트 revision 또는 본문이 바뀌면 원래 작업 재생과 새 업무를 구분한다. STALE_VERSION 발생 후 revision 숫자만 바꿔 기존 작업을 재시도하지 않는다. 승인 후 계속하기도 G03 재시도가 아니다.

## 8. Backend 저장·재조회·사람 편집

### 8.1 B05 신규 접수 조건

sender는 필수이고 DEMO에서는 `@example.invalid` 주소를 사용한다. project_id 생략/null은 신규 프로젝트 접수이며 유효 client_id가 필수다. 기존 project_id에서 client_id 생략/null은 고객 일치 검사를 요청하지 않는 동작이고, 실제 client_id를 보내 소속이 다르면 422 VALIDATION_FAILED다. 이 B05 선택 필드의 null 의미를 B07의 삭제 null과 혼동하지 않는다. source_message_id/subject/body도 필수다. 새 프로젝트를 만들면 client_id가 필요하며 B05 자체가 프로젝트를 만들므로 B02를 중복 호출하지 않는다. 기존 project_id와 client_id를 함께 보내면 고객 소속이 같아야 한다. source_message_id 중복은 현재 409 DUPLICATE_RESOURCE로 처리된다. 접수 응답의 실제 project_id/email_id를 이후 G01·B06에 연결한다.

### 8.2 B07 — 분석 null과 삭제 null

```json
{"expected_revision":1,"requirements":{"budget_krw":5500000},"source_email_id":"MOCK-EMAIL-CHANGE"}
```

이는 독립적인 형식 예시다. 새 근거로 확인된 예산만 보내고 모르는 location_label은 생략한다. 생략 필드는 유지된다. 명시적으로 `"location_label":null`을 보내면 삭제다. 새 삭제 의도와 같은 프로젝트 이메일 근거를 확인한 경우만 전송한다.

LLM 분석 결과의 6개 필드를 통째로 복사하지 않는다. AnalysisResult의 unknown=null은 삭제 명령이 아니다. 새 근거의 확인된 변경만 비교하여 요청을 만든다. 여러 이메일의 변경은 근거별 저장 단위를 검토하고, 순차 PATCH 시 매번 실제 반환 revision을 확인한다.

실제 Backend RequirementsInput Schema는 missing_fields도 허용하지만 서비스는 입력값을 무시하고 최종 6필드에서 재계산한다. **Agent·FE 소비자 정책은 missing_fields를 보내지 않는 것**이다. 이 정책을 이유로 복사한 Backend Schema를 변형하거나 서버가 해당 필드를 거부한다고 쓰지 않는다.

현재 수정 가능한 프로젝트 상태는 inquiry/needs_info/planning이다. 변경이 없어도 PATCH가 revision을 올릴 수 있으므로 동일 값·빈 변경은 불필요하게 보내지 않는다. 성공 Project의 revision/requirements/missing_fields를 적용하고 필요 시 B04 재조회한다. 분석 누락 후보와 저장 요구사항의 누락 상태를 구분한다.

### 8.3 B08 → B09 — 저장 담당자와 문서 참조

B08 입력은 project_id, recipients, subject, body와 선택 related_estimate_document_id다. DEMO recipients는 example.invalid만 사용한다. 실제 B08 성공(201)의 `document_version_id`, `target_type=EMAIL`, `target_id`, `target_version=1`, `content_hash`, `status=draft`를 보존한다. B08은 승인 요청을 만들지 않는다. materialization ready는 업무 승인 완료와 다르다.

**Agent가 저장한 논리 초안은 Agent가 저장 담당자다. FE는 반환 참조를 이어받아 B09를 조회하며 같은 내용을 B08로 다시 등록하지 않는다.** 별도 수동 작성 기능은 다른 논리 작업으로 책임을 명시한 경우만 다룬다. Agent 저장 결과가 timeout으로 불명확하면 ‘저장 확인 중/결과 미확인’으로 표시하고 FE의 새 등록을 차단한다.

멱등성 범위는 principal + METHOD/path + key다. 같은 내용이라도 다른 키 또는 다른 principal이면 기존 결과 재생이 보장되지 않는다. FE에서 Agent 키만 복사해 재호출하는 방식도 중복 방지 해법이 아니다. 원래 담당 서버가 동일 키·본문으로 조정하며 성공 단계의 문서 참조를 재사용한다. 성공 재생은 최초 request_id도 같을 수 있다. 다른 본문에 같은 키는 409 IDEMPOTENCY_CONFLICT다. 실패 트랜잭션의 키·결과는 현재 영속화하지 않으므로 실패 후 상태도 근거 없이 성공으로 보지 않는다.

B09의 path id는 document_version_id다. target_id와 혼용하지 않는다. B09는 문서 참조 7개(project_id 포함), materialization_status, created_at, recipients, subject, body, nullable related_estimate_document_id, nullable approval_status, approval_history의 **15개 키를 모두 반환**한다. 승인 이력이 없으면 다음과 같다.

```json
{"approval_status":null,"approval_history":[]}
```

관련 견적의 같은 프로젝트·조회 가능 ready 조건이 맞지 않으면 409 REVIEW_REQUIRED, reason=invalid_related_estimate가 될 수 있다. 관련 견적 존재·ready 검사와 ‘최신 견적 사람 승인 완료’ 검사는 별개다.

### 8.4 B21과 승인 상태의 한계

B21은 목록 조회다. target_type/project_id/approval_status 필터 및 limit 기본20·최대100, cursor를 사용한다. 필터가 바뀌면 이전 cursor를 재사용하지 않는다. 유효한 범위에 결과가 없으면 items=[]/next_cursor=null, 유효하지 않은 명시 프로젝트는404다.

Approval의 required 키 16개:

`approval_id, project_id, document_version_id, target_type, target_id, target_version, content_hash, validation_id, approval_status, requested_by, approved_by, approved_at, decided_by, decided_at, comment, created_at`.

approved_by/approved_at/decided_by/decided_at/comment는 nullable이며 키 생략과 다르다. target_type은 EMAIL/ESTIMATE/INVOICE/**AUTOMATION_ACTION**이다. FE 구안의 ACTION과 차이를 협의한다.

현재 B09 approval_status는 같은 버전 이력에서 **approved → pending → rejected의 존재 우선순위**로 요약한다. 최신 행만 고르는 규칙이 아니고, 공식 보고서도 REVIEW_REQUIRED로 남겼다. 이 요약만으로 발송 버튼·승인 완료·waiting_human을 결정하지 않는다. 실제 pending 레코드와 프로젝트·문서·버전·해시·검증 연결 및 서버 권한이 필요하다. B21 조회 성공이 승인 요청 생성 또는 결정 성공을 의미하지 않는다.

### 8.5 사람이 초안을 편집할 때

| 상황 | FE 처리 | Backend 준비 |
|---|---|---|
| 저장 전 preview 편집 | 로컬 내용 수정, 미저장 표시 유지 | 아직 문서 ID/해시 없음 |
| 저장 후 recipients/subject/body/related_estimate_document_id 변경 | 같은 target의 새 버전 필요 제안. dirty 표시 | **B10 미구현**. 새 버전 저장 비활성 |
| 저장 후 내용 변경 없음 | 중복 등록·불필요한 새 버전 방지 | 재조회만 가능 |
| 이미 검증/승인된 내용 변경 | 이전 버전 이력 보존, 변경 내용에 기존 승인 적용 금지 | 새 버전·검증·승인 API 필요 |
| project_id 변경 | 기존 문서 편집으로 처리하지 않음 | 별도 업무·권한 검토 |

B10 대신 B08로 별도 초안을 만들어 ‘버전2’처럼 표시하지 않는다. B10의 expected_target_version·입력·반환·승인 무효화 원자성은 FE 기존 설계와 Backend가 합의해야 한다. 준비 전에는 로컬 변경 내용을 보존할 수 있지만 저장/승인/발송 완료로 표시하지 않는다.

## 9. 오류 응답과 재시도 판단

| HTTP / 코드 | 화면과 다음 행동 |
|---|---|
| 401 UNAUTHENTICATED | 조회·쓰기 중단, 인증 설정 확인. 자동 재시도 금지 |
| 403 FORBIDDEN | 권한 확인, 중단. 서비스 토큰 교체로 우회 금지 |
| 404 NOT_FOUND | ID·권한 범위·환경 확인. G02 run 없음을 새 run 생성 명령으로 처리하지 않음 |
| 409 STALE_VERSION | 최신 run 또는 project 중 해당 API 대상을 재조회, 변경 비교·검토 |
| 409 IDEMPOTENCY_CONFLICT | 같은 키·다른 본문 충돌 조사. 새 키 자동 발급으로 재등록 금지 |
| 409 INVALID_TRANSITION / DUPLICATE_RESOURCE | 업무 상태·중복 원인 확인, 무작정 retry 금지 |
| 409 REVIEW_REQUIRED | 데이터 참조·문서 상태 검토. 쓰기 진행 차단 |
| 422 VALIDATION_ERROR | 현재 GET 인자 오류 코드. 필터·ID·cursor 확인 |
| 422 INVALID_INPUT / VALIDATION_FAILED | 현재 쓰기 입력·참조 오류. 입력 보존·수정 후 새 논리 작업 검토 |
| 429 RATE_LIMITED / 네트워크 / 503 SERVICE_UNAVAILABLE | 허용된 전송만 제한 재시도. GET 규칙은 §6, 쓰기는 동일 키·본문·정해진 횟수 |
| 500 INTERNAL_ERROR | 계약에 정해진 재시도 근거가 없으면 중단·진단. 저장 성공 여부 불명확성 보존 |

B09/B21 OpenAPI에 등록된 응답은 200/401/404/409/422/500/503이다. 403/429는 공통 FE 방어 규칙이며 이 두 endpoint의 확인된 전용 응답 목록에 새로 추가한 것이 아니다.

G01 접수 전 실패와 G02 조회 자체 실패는 HTTP4xx/5xx + error/request_id다. G01 접수 이후 모델·도구·출력 검증 실패는 **G02 HTTP200 + data.status=failed + data.errors**로 전달하는 제안이다. 이때 request_id는 성공 조회 봉투의 meta.request_id에 있다. 네트워크 조회 실패는 run의 최종 실패를 확정하지 않는다.

Agent 전용 AGENT_BACKEND_UNAVAILABLE / AGENT_MODEL_UNAVAILABLE / AGENT_OUTPUT_INVALID / AGENT_TOOL_NOT_ALLOWED는 이 인계의 공동 검토용 코드다. Backend의 실제 오류 코드인 것처럼 바꾸지 않는다. schema에 없는 알 수 없는 enum/응답은 원본 진단을 보존하고 검토 안내, 변경 동작 차단으로 처리한다.

## 10. JSON Schema와 Mock 사용

| JSON 위치 | 용도 |
|---|---|
| package_metadata / sources | 버전, 고정 SHA, 출처 해시, 실제 실행 NOT_TESTED, 정적 검사 기록 |
| schemas.backend_openapi_subset | **공식 v0.3에서 그대로 복사한 24개 components schemas**. 공통 계약 수정본 아님 |
| schemas.agent_proposal | Draft2020-12, 30개 $defs. 기존 G01 유지, 결과·G03·영수증·단계·human_wait 제안 |
| backend_reuse | 원본 읽기 S04/S06·B07/B08·B09/B21 EXPECTED 보관. 독립 사례, 연속 DB 상태 아님 |
| scenarios.normal_inquiry | PRJ-001/EML-001, 500만원 기업 홍보영상, 필수6필드·근거·미저장 초안 |
| scenarios.missing_shoot_date | 별도 MOCK 프로젝트/이메일. 촬영일만 누락, 납품일·2일 촬영·수정1회 유지 |
| scenarios.reply_draft_preview | 미저장 초안 강조. 문서·승인 ID는 null |
| workflow_scenarios.failed_run | G02 HTTP200 / failed / 오류 표시 |
| workflow_scenarios.saved_draft | B08 저장 영수증 → B09, 승인 요청 없음. 중간 run snapshot |
| workflow_scenarios.approval_waiting_future | **EXPECTED_FUTURE_MOCK**, 합성 EMAIL 문서·검증·pending 승인·waiting_human 연결. 실제 생성 기록 아님 |
| agent_api_examples | G01/G02/G03 정적 Request/Response 예시 |
| semantic_examples | 동일키 재생, 저장 불명확, B10 미구현 편집, 승인 참조 불일치, B07 생략/null 정책 |
| coordination_proposals | 이메일 선택, revision 구분, Polling/Retry, 저장 책임, 보안 공동 검토 항목 |
| error_examples / ui_examples | HTTP·run 오류, 빈 목록/부분 페이지, 조회 중단/미저장 승인 상태 |

한 번에 한 시나리오만 Adapter에 넣는다. backend_reuse 전체나 다른 Mock 시나리오를 LLM 입력에 합치지 않는다. 정상 데이터의 촬영일이 누락 사례로 새어 들어가지 않게 캐시를 transport/mode/scenario/project_id/run_id/input_selection로 구분한다. 기존 FE 공연영상 proj_demo_001/200만원 예시와 이 자료의 PRJ-001/500만원 기업 홍보영상은 서로 다른 데이터다.

Schema 검증 루트는 Mock JSON 전체가 아니다. `schemas.agent_proposal`을 루트로 두고 `$ref="#/$defs/StartRunRequest"` 등 해당 정의를 선택한다. Backend는 components 참조 문맥을 유지하고 `$ref="#/components/schemas/Success_EmailDraft_"`처럼 선택한다. 날짜 검증은 format checker를 켠다. Schema는 자료형·키를 검사하며 DB 존재·실제 pending 승인·최신 revision·해시 계산·권한·트랜잭션을 증명하지 않는다.

승인 대기 미래 Mock은 명시적 선택과 FUTURE MOCK 배너로만 표시한다. 원본 B21 Fixture는 ESTIMATE 예시이며 EMAIL로 이름만 바꾼 실제 결과가 아니다. 이번 EMAIL 합성 확장은 별도로 표시했다. 모든 실승인·모의발송·실발송 버튼은 비활성이다. Mock 해시·문서 ID·승인 ID·시간은 화면 참조 정합성을 위한 표식이며 실제 저장/검증 증거가 아니다.

## 11. Mock → 실제 API 전환 및 수락 기준

1. 기존 Windows 프로젝트의 지침·브랜치·변경 파일·실행 결과부터 확인한다. 완료한 런타임 준비나 정상 코드를 반복 생성하지 않는다.
2. 현재 FE Adapter/라우트/컴포넌트에 Mock을 연결한다. SCR-02 FR03~07 RT02~04, SCR-03 FR08~09, SCR-05 승인 영역, SCR-07 FR25~27 RT25~26을 유지한다. 자세한 UI 필드 매핑은 Handover를 따른다.
3. Backend 버전·배포 환경·사용자 인증·서버 경유·CORS·프로젝트 ACL 및 TEST 쓰기 승인 범위를 확인한다. DEV principal 준비는 과거 보고값이며 이번 세션 DB 상태를 확인한 것이 아니다.
4. B03/B04/B06 및 새 B09/B21부터 실제 조회를 대조한다. 문서가 없는 DEV에서 B09 404는 정상 문서 상세 성공과 다르다. 원본 EXPECTED ID를 실제 DB ID로 가정하지 않는다.
5. G01/G02/G03와 run/event/output_refs 영속화, intake 종료 조건, 입력 스냅샷·재시도 원자성이 구현된 뒤 공통 계약을 승인하고 Schema/Mock/코드를 같은 버전으로 맞춘다. B38/B39 부재를 가짜 로그·빈 참조로 감추지 않는다.
6. 기존 프로젝트·이메일 Tool Calling → 요구사항·질문·초안 → B07 → B08 순서를 유지한다. B02/B05는 신규 접수가 필요할 때만 추가한다. 조회 도구를 유지하고 필요한 쓰기 단계만 allowlist를 확장한다.
7. 전용 TEST에서 생략 보존/명시 null 삭제/stale 차단/같은 요청 멱등 재생/인증·참조 오류/B08 이후 FE·G03 중복 방지와 저장 응답 유실을 실제 검증한다. HTTP+fixture LLM과 실제 LLM 사용도 분리 기록한다.
8. B10·검증·승인·모의 발송은 해당 API와 서버 gate가 준비된 뒤 별도 검증한다. 초안 저장까지만 확인했으면 전체 시나리오 PASS/DONE으로 보고하지 않는다.

정적 검증 결과: **PASS — Backend 형식 45개 + Agent/ViewModel 형식 22개 검증, 잘못된 Schema 입력 20개 및 승인 참조 불일치 9개 차단 확인, 16개 정적 검사 그룹. 제품 실행·통합 테스트 아님**. 이는 인계 JSON의 형식·참조·예시 정책 검사다. UI 실행·타이머 동작·실제 멱등 트랜잭션·Agent 서버·LLM·권한 gate 테스트가 아니다.

| 항목 | 이번 상태 |
|---|---|
| 원본 Schema·Fixture 동일성 / Mock 정적 정합성 | PASS — 첨부 artifact_validation의 범위에 한정 |
| Agent API 코드 구현 | 검증한 기준에서 미구현. 현재 Windows 진행분은 미확인 |
| Frontend 화면·Mock Adapter 실행 | NOT_TESTED |
| Agent Mock 런타임 | NOT_TESTED |
| 실제 Backend 연동 / 실제 LLM | 각각 NOT_TESTED |
| 문서 검증·승인·모의 발송 전체 흐름 | NOT_TESTED |
| 팀 계약 확정 / FE·BE 재현 검토 | REVIEW_REQUIRED |

## 12. 기존 설계 차이와 공동 협의표

원문을 덮어쓰지 않고 아래 차이를 전달한다. ‘확인된 Backend 동작’과 ‘새 제안’을 구분한다.

| ID | 기존 설계 또는 미확정점 | 확인/제안·영향 | 협의 대상 / 상태 |
|---|---|---|---|
| C01 | UI-02-01 B05에 sender/client_id 누락 | 실제 sender 필수, 신규 client_id 필요. FE 입력·DTO 보강 | FE·BE / REVIEW_REQUIRED |
| C02 | UI-03-02 ‘누락 null 유지’, full RequirementsPatch | 실제 생략=유지/null=삭제. 부분 변경만 전송 | FE·BE·AI / REVIEW_REQUIRED |
| C03 | B07 요청에 missing_fields | Schema는 허용, 서비스는 무시·재계산. 소비자는 미전송 | FE·BE·AI / REVIEW_REQUIRED |
| C04 | G01에 email_id 없음 | 4필드 유지, 프로젝트 맥락 분석 권장. 선택 trigger_email_id는 미래 선택 필드 후보 | FE·AI·PM / REVIEW_REQUIRED |
| C05 | input snapshot 고정 방법 | 실제 이메일 ID·내용·범위 보존, 프로젝트 revision만으로 이메일 snapshot 보장 불가 | BE·AI·PM / REVIEW_REQUIRED |
| C06 | G02 output_refs/events/errors 저장 | communication_result/영수증/stage_results/human_wait 제안. B38/B39·BE-07 BLOCKED 해소 필요 | BE·AI·PM / REVIEW_REQUIRED |
| C07 | G03 expected_revision 의미 | run revision 제안, 부모·자식 보존·동시 child 제한·성공 쓰기 재사용 | FE·BE·AI·PM / REVIEW_REQUIRED |
| C08 | 2초/5분과 active120초 | FE 모니터링과 서버 예산 분리. 150회·GET2/4초·2추가 retry 신규 제안 | FE·AI·PM / REVIEW_REQUIRED |
| C09 | 초안 FE/Agent 양쪽 저장 가능 | 논리 작업 한 곳이 저장. Agent B08 이후 FE는 B09 재조회 | FE·BE·AI / REVIEW_REQUIRED |
| C10 | 저장 후 편집은 B10 연결 계획 | B10 미구현. dirty 유지·새 버전 저장 비활성, B08 우회 금지 | FE·BE / REVIEW_REQUIRED |
| C11 | B09/B21 이전 미구현 표기 | a228b0e에서 조회 구현 확인. 승인 생성·결정·실행과 구분 | FE·BE·AI / REVIEW_REQUIRED |
| C12 | B09 approval_status 요약 | approved>pending>rejected 존재 우선순위. 최신 승인/실행 gate로 사용 금지 | BE·FE·PM / REVIEW_REQUIRED |
| C13 | ACTION vs AUTOMATION_ACTION | 실제 B21 enum은 AUTOMATION_ACTION. 번역만으로 wire enum 변경 금지 | FE·BE / REVIEW_REQUIRED |
| C14 | 오류 request_id 위치 | 실제 오류는 top-level request_id. 성공은 meta.request_id | FE·BE·AI / REVIEW_REQUIRED |
| C15 | 보안·CORS·프로젝트 ACL | 정식 인증 미완료. 서버 Adapter와 권한 검증 필요, 브라우저 토큰 금지 | FE·BE·AI / REVIEW_REQUIRED |
| C16 | intake 완료·사람 승인 후 재개·취소 | B08 저장만으로 succeeded 금지. pending 없는 waiting_human 금지. 재개/취소 별도 규격 | PM·BE·AI·FE / REVIEW_REQUIRED |

### 12.1 08_PM_ORCHESTRATOR 인계 목록

위 C04~08/C12/C16을 공통 실행 규격으로 넘긴다. 결정할 항목은 입력 고정, run revision, G03 동시성·부모/자식, 단계별 책임·allowlist·체크포인트, 120초 포함 범위, Polling 시간·횟수·재시도, 실행 취소와 조회 중단, pending 검증·재개, 전체 intake 종료 조건이다. 문서·Schema·Mock·코드·테스트 버전을 함께 확정하고 실제 재현 전에는 DONE으로 표시하지 않는다.

전달은 이 문서와 BRAINSTORM 보고문으로 준비한다. 팀원에게 메시지를 실제 발송하거나 공통 계약 승인으로 등록한 작업은 아니다.

## 13. 개정 이력

| 버전 | 변경 |
|---|---|
| v0.1 | 정상·누락·응대 초안 미리보기, G01/G02 후보, B07/B08 및 기본 오류·Schema |
| v0.2 | 기존 내용 유지·상세화. 정확한 FE 식별자 인계, G03/이메일 범위/Polling/저장 책임·편집·승인 Mock 추가. 새 Backend v0.3/B09/B21 반영. 공동 협의표와 PM 인계 준비 |

DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.
DEVELOP INDEPENDENTLY. LEARN TOGETHER.
