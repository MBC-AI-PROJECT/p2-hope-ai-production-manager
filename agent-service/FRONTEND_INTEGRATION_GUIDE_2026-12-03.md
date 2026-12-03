# Communication Agent FE 로컬 연동 가이드 — 2026-12-03

상태: **REVIEW_REQUIRED — 기존 FE Handover/API Contract v0.2는 공동 검토안**.
공통 계약과 FE 코드는 변경하지 않았다. 아래 서버는 **Fake Model + Mock HTTP Backend** 전용이다.
실제 LLM 결과는 별도 A/B/C/D evidence에 있고, 이 서버의 출력과 섞지 않는다.

## 정확한 실행 방법

기존 `agent-service/.venv`를 사용한다. 이번에 Uvicorn 0.55.0과 click 8.5.1을 추가했다.
현재 환경에서 설치를 반복할 필요는 없다. 서버는 터미널 전면에서 실행되며 Ctrl+C로 종료한다.

```powershell
Set-Location -LiteralPath 'C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager\agent-service'
.\.venv\Scripts\python.exe -B .\agent_server.py --scenario normal_inquiry --port 8010 --allow-origin http://localhost:5173 --allow-origin http://127.0.0.1:5173
```

- API 주소: **http://127.0.0.1:8010/agent/v1/runs**. 이것은 웹 화면 주소가 아니다. 루트 `/`, `/docs`, `/api/v1/*` 라우트는 제공하지 않는다.
- loopback 고정, 단일 process/worker, reload 없음. 서버에서 키·`.env`를 읽지 않는다.
- 공개된 오프라인 전용 placeholder `offline-user-placeholder`만 사용한다. 실제 자격증명이 아니며 실제 Backend/LLM 서비스에서 사용할 수 없다.
- 허용 Origin은 실행 인수에 정확히 등록한다. 실제 FE 포트가 다르면 그 Origin을 지정한다. wildcard는 사용하지 않는다.
- Model=FakeInquiryModel, Backend=httpx2.MockTransport. B08 저장은 이 프로세스의 합성 메모리 저장이며 실제 DB 쓰기가 아니다.
- 서버 재시작 시 run·멱등 기록·Mock 문서가 소실된다. 두 서버 프로세스의 run/문서가 서로 공유되지 않는다.

누락 사례는 별도 PowerShell에서 다음과 같이 격리해 실행한다. 정상 서버의 PRJ-001 데이터를 혼합하지 않는다.

```powershell
Set-Location -LiteralPath 'C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager\agent-service'
.\.venv\Scripts\python.exe -B .\agent_server.py --scenario missing_shoot_date --port 8011 --allow-origin http://localhost:5173 --allow-origin http://127.0.0.1:5173
```

누락 서버의 프로젝트는 `MOCK-PRJ-MISSING-001`, 이메일은 `MOCK-EML-MISSING-001`이다.
해당 서버에 `PRJ-001`을 보내면 다른 프로젝트 요청으로 거부한다.

## G01 접수 → G02 Polling

서버 터미널과 별개의 PowerShell에서 다음을 실행한다. OpenAI 키 설정이 필요 없다.

```powershell
$agentBase = 'http://127.0.0.1:8010'
$agentHeaders = @{
    Authorization = 'Bearer offline-user-placeholder'
    'Idempotency-Key' = 'fe-normal-001'
}
$agentBody = @{
    project_id = 'PRJ-001'
    workflow = 'intake'
    mode = 'demo'
    expected_project_revision = 1
} | ConvertTo-Json -Compress
$accepted = Invoke-RestMethod -Method Post -Uri "$agentBase/agent/v1/runs" -Headers $agentHeaders -ContentType 'application/json' -Body $agentBody
$snapshot = $null
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    $snapshot = Invoke-RestMethod -Method Get -Uri ($agentBase + $accepted.data.poll_path) -Headers @{ Authorization = 'Bearer offline-user-placeholder' }
    if ($snapshot.data.status -notin @('queued', 'running')) { break }
    Start-Sleep -Seconds 2
}
if ($snapshot.data.status -in @('queued', 'running')) { throw 'Local polling timed out; retain the run ID and inspect it before retrying.' }
$snapshot | ConvertTo-Json -Depth 25
```

누락 실행은 base를 `http://127.0.0.1:8011`, project_id를 `MOCK-PRJ-MISSING-001`, key를 `fe-missing-001`로 바꾼다.
새 사용자 작업에는 새 키를 사용하되, 응답 유실 재전송에는 **동일 키·동일 본문**을 사용한다.
G01에 임의 email_id/trigger_email_id/운영자 답변을 추가하지 않는다. 현재 선택 정책은 프로젝트 이메일 문맥이며 실제 source_email_ids/coverage를 표시한다.

HTTP202는 접수다. 이 실행기의 lifespan worker가 자동으로 기존 `service.execute(run_id)`를 호출한다.
G02 HTTP200이어도 `data.status=failed`일 수 있다. 정상·누락 둘 다 현재 지원 단계 끝에서
`document_validation / WORKFLOW_REVIEW_REQUIRED`로 종료하며, 분석과 Mock 저장 영수증은 남는다.
이는 전체 intake 성공이나 사람 승인 대기가 아니다. FE는 결과와 지원되지 않은 다음 단계를 함께 표시한다.

## G03과 오류 처리

| 상황 | HTTP / 코드 | FE 처리 |
|---|---|---|
| 인증 없음/오류 | 401 / UNAUTHENTICATED | 사용자 세션/연결 설정 확인, 무한 retry 금지 |
| 다른 프로젝트/owner | 403 / FORBIDDEN 등 | 데이터 대체 금지 |
| 잘못된 입력/미지원 live mode | 422 / INVALID_INPUT 또는 MODE_NOT_SUPPORTED | 요청 수정, Fake 자동 전환 금지 |
| 키 같고 본문 다름 | 409 / IDEMPOTENCY_CONFLICT | 원래 요청 확인 |
| project/run revision 충돌 | 409 / STALE_VERSION | 최신 값 확인 및 변경 비교; revision만 올려 재전송 금지 |
| 현재 검토 중단에서 G03 | 409 / RETRY_NOT_ALLOWED | 검토/미구현 안내. 답변 후 재개로 우회 금지 |
| run 자체 실패 | G02 HTTP200 / data.status=failed | data.errors·stage_results를 표시 |

G03은 `/agent/v1/runs/{run_id}/retry`, JSON은 `failed_stage`와 `expected_revision` 두 필드다.
여기서 revision은 **부모 run revision**이며 프로젝트 revision과 다르다. 새로운 child run을 접수할 수 있는 실패만 허용한다.
현재 정상·누락의 WORKFLOW_REVIEW_REQUIRED는 재시도 대상이 아니다. 질문에 대한 답변 저장·재개 API는 아직 없다.
HTTP 오류는 `error/request_id`, 성공 envelope는 `data/meta`로 읽는다.

## 실제 응답 필드와 Project Detail 화면 매핑

G02의 `data.communication_result`를 `result`로 둔다.

| 화면 | 현재 경로 | 의미와 제한 |
|---|---|---|
| 원문에서 확인한 요구사항 | `result.analysis_result.extracted_requirements` | 6개 필드. null을 미확인으로 표시 |
| 필수 누락 | `result.analysis_result.missing_fields` | 누락 판정; 질문 개수와 동일하지 않음 |
| 확인 질문 | `result.analysis_result.questions[]` | question_id/field/kind/text. 질문별 reason/answer 필드는 없음 |
| 출처/근거 | `result.analysis_result.field_evidence[]` | field/source_type/source_id/json_pointer/excerpt |
| 실제 분석 범위 | `source_email_ids`, `coverage`, `data.input_context` | 선택한 화면 이메일 한 통만 분석했다고 가정하지 않음 |
| 추가 제작 조건 | `result.analysis_result.additional_details[]` | Schema상 촬영일수·수정횟수. 로컬 Fake는 빈 배열, 기존 LIVE A/B는 각각 2개 |
| 누락 대응/다음 행동 | `outcome`, `next_action`, `stop_reason` | AnalysisResult 내부 경로. run 전체 성공과 별개 |
| 이메일 초안 | `result.draft_preview.subject/body/recipients` | 사용자 검토용, 발송/가격 확정/승인 완료가 아님 |
| 저장 참조 | `result.draft_save_receipt.document`, `data.output_refs` | Mock receipt는 Mock 표시. FE에서 B08 중복 등록 금지 |
| 진행/오류 | `data.status/stage/errors/events/stage_results` | 서버의 실제 기록 표시 |

로컬 서버의 B09는 Agent 내부 Mock HTTP 호출이다. FE에서 실제 Backend로 MOCK-DOC ID를 보내지 않는다.
현재 FE는 G02의 draft_preview/receipt를 표시할 수 있다. 실제 Backend 연결 후에는 B08 반환 **document_version_id**로 B09를 조회한다.
target_id를 B09 path에 넣지 않으며 B08로 편집 저장을 우회하지 않는다.

## 기존 FE Handover v0.2와 차이

| v0.2 문서/Fixture | 현재 실제 구현 및 실행 |
|---|---|
| G01/G02/G03은 공동 제안, 구현 미확인 | 로컬 ASGI + foreground 실행기 있음. 계약 승인은 여전히 REVIEW_REQUIRED |
| Backend 영속 run 등록 전제 | MemoryRunStore만 구현. 재시작 복구/다중 worker 미구현 |
| saved_draft/waiting_human 등의 화면 예시 | 현재 지원 단계 종료는 failed/WORKFLOW_REVIEW_REQUIRED. 실제 pending approval 없이 human_wait/approval_id를 생성하지 않음 |
| 저장된 예상 분석 결과 | 로컬 서버는 Fake의 원문 규칙 분석. 실제 LIVE A/B 출력과 별도 |
| 추가 제작 조건 2개 예상 | Fake는 미추출. 실제 LIVE A/B만 shoot_days=2, included_revision_rounds=1 검토 완료 |
| 선택 질문 포함 예시 | LIVE A-normal questions=[]이며 필수 누락/Schema 위반이 아님. 정책 공동 검토 |
| Human Clarification 화면 제안 | 질문 표시 가능. 질문별 이유·운영자 답변·operator evidence·재개는 미구현/REVIEW_REQUIRED |

리허설 포함 여부와 시작/종료 시간은 별도 정보다. 현재 Schema가 이를 표현하지 못하므로 임의 신규 필드나 fake source_email_id로 저장하지 않는다.
Human Clarification과 Human Approval을 구분한다. G03을 답변 후 재개로 사용하지 않는다.

## 실행 예시 및 검증 증거

기존 보존된 ASGI 실행의 완전한 JSON 예시는 다음 파일에서 확인한다. 실제 Fake+Mock 실행 결과이며 LIVE 결과가 아니다.

- 정상: `evidence/agent-service-demo-20261203T145434794101+0900/report.json`의 request/g01/g02.
- 누락: `evidence/agent-service-demo-20261203T145436058290+0900/report.json`의 request/g01/g02.
- 오류: 위 파일의 g03_review_rejected(http_status=409, response.error.code=RETRY_NOT_ALLOWED).
- 새로운 socket 기반 실행 결과·응답 예시·서버 종료 증거는 [통합 인계 보고](INTEGRATION_HANDOVER_2026-12-03.md)에 연결한다.

최초 실제 socket 검증의 완전한 응답 예시:

- [정상 G02](evidence/agent-server-20261203T152953573820+0900/normal_inquiry/g02.json)
- [촬영일 누락 G02](evidence/agent-server-20261203T152953573820+0900/missing_shoot_date/g02.json)
- [401·403·422·409 오류](evidence/agent-server-20261203T152953573820+0900/normal_inquiry/errors.json)
- [CORS preflight](evidence/agent-server-20261203T152953573820+0900/normal_inquiry/cors_preflight.json)

worker 종료 경합 수정 후 최종 응답도 별도로 보존했다:
[정상](evidence/agent-server-20261203T153522218612+0900/normal_inquiry/g02.json),
[누락](evidence/agent-server-20261203T153522218612+0900/missing_shoot_date/g02.json),
[오류](evidence/agent-server-20261203T153522218612+0900/normal_inquiry/errors.json).
두 실제 socket 사례 각20 checks PASS, 서버unit11 및 전체211 PASS다.

누락 사례의 실제 질문은 `question_id=fake_question_shoot_date`, `field=shoot_date`,
`kind=required_missing`, `text="촬영 시작일을 알려주시겠어요?"`다. LIVE B의 생성 문장과 동일하다고 주장하지 않는다.
`saved_draft_not_reposted_by_fe`라는 검증 항목은 Agent replay 후 Mock B08이 한 번뿐임을 검사한 것이다.
실제 FE 코드를 실행하여 FE의 중복 등록을 검증한 것은 아니다.

worker가 예기치 않게 종료되면 이 로컬 host는 HTTP503으로 중단한다. 메모리 내 접수 작업을 다른 실행기로 몰래 넘기지 않는다.
서비스 로그/상태를 검토한 뒤 사람이 서버를 종료·재시작해야 하며, 이때 기존 run/문서/멱등 기록은 복구되지 않는다.
이는 운영용 장애 복구·durable queue 구현이 아니다.

재현 명령은 `.\.venv\Scripts\python.exe -B .\verify_agent_server.py`다. 임시 loopback 포트에서 검증 후 서버를 종료한다.
실제 Frontend 앱/브라우저 재현은 **NOT_TESTED**이며 FE 담당자 확인이 남아 있다.

서버 실행 방식은 [Uvicorn 공식 deployment](https://uvicorn.dev/deployment/) 및
[lifespan](https://uvicorn.dev/concepts/lifespan/), 버전은 [PyPI](https://pypi.org/project/uvicorn/0.55.0/)를 확인했다.
