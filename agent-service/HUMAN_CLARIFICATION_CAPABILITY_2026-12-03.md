# Human Clarification 지원 범위 점검 — 2026-12-03

AI-03 / 강신영님의 Project Detail 사람 확인 요청 화면 제안 검토.
현재 코드와 v0.2 공동 검토안 기준이다. 확정된 공통 계약이나 신규 구현 완료 보고가 아니다.
브랜치 feature/ai-communication-mock 유지. 운영 코드/Prompt/Schema/기존 테스트는 수정하지 않았다.

## 결론

질문 목록과 기존 요구사항·누락·이메일 근거의 표시는 가능하다.
질문별 이유, 운영자 답변, 답변의 출처, 리허설 포함 여부/시간을 저장·반영·재개하는 기능은 **REVIEW_REQUIRED**다.
독립 공연 문의를 기존 Fake/Harness로 실제 실행했지만 고정 정규식은 “서울”과 “공연 촬영”을 추출하지 못했다.
Schema에 맞는 출력이 반환됐다는 사실을 자연어 이해 성공으로 보고하지 않는다.

## 입력과 재사용 범위

- 고객 원문: “서울 공연 촬영 견적 부탁드립니다.”
- 새 합성 project_id: MOCK-PERFORMANCE-001 / email_id: MOCK-PERFORMANCE-EMAIL-001.
- 제목은 중립적인 `[합성 문의]`, 프로젝트 제목은 `독립 합성 문의`다.
- 수신 시각은 합성 이메일 메타데이터이며 촬영일이 아니다. 날짜/예산/납품 등 사업 필드는 모두 null로 새로 작성했다.
- 기존 PRJ-001 프로젝트/이메일/FE 예상값은 복제하지 않았다. v0.2 JSON에서는 schemas만 재사용했다.
- System Prompt communication-0.1, Context Builder prepare(), ToolRegistry, Harness, FakeInquiryModel, validate()/preview()를 그대로 호출했다.
- prepare()의 허용된 시나리오 key `normal_inquiry`에 독립 입력을 연결했지만, 기존 같은 이름의 Fixture 내용은 사용하지 않았다.
  이 입력 주입은 점검 스크립트 내부 동작이며 새로운 제품 CLI나 수신 API가 아니다.
- 모델에 전달된 입력/도구 결과/출력은 새 evidence에 저장했다. 다른 프로젝트 ID/홍보영상/날짜/금액/FE view_model이 없음을 검사했다.

Phase01 Fixture 재생은 사전 view_model이 필요하며 원문 분석기가 아니다. 독립 원문과 Backend 응답만 주면 FIXTURE_INVALID다.
Context Builder의 임의 `performance_inquiry` key도 INVALID_INPUT이다. 기존 Harness는 올바른 독립 입력을 받을 수 있지만,
Fake Model은 제공된 합성 문장의 정규식만 지원한다. 실제 LLM이나 일반 자연어 분석기로 대체해 해석하지 않는다.

## 실제 실행과 결과

공식 저장소의 agent-service/ PowerShell에서 실행:

```powershell
& .venv/Scripts/python.exe -B evidence/human-clarification-20261203T1121460653644+0900/check.py
```

Python3.12.10 기존 .venv, 종료 코드0. 실제 LLM/Backend/DB/발송 요청0회.

| 확인 항목 | 실제 결과 | 판정 |
|---|---|---|
| 독립 입력·프로젝트 격리 | 다른 프로젝트/기존 예상 결과 없음 | PASS |
| Fake/Harness 실행 | Fake3회, Mock 조회2회, 구조 검증 통과 | PASS |
| 원문 내용 추출 | video_type/location_label 포함6필드 모두null | FAIL |
| 필수 누락·질문 정합성 | 6개 null→missing_fields6개→required_missing 질문6개 | PASS |
| 질문의 이유·리허설 답변 구조 | 지원 필드 없음 | REVIEW_REQUIRED |
| Schema probe9개 | 질문 표시1개 허용, 신규 필드/형식8개 거부 예상대로 확인 | PASS |
| 기존 누락 보존 | 읽기 전용 probe 전후 실제 결과 동일 | PASS |
| 사람 답변 처리/저장/재개 | 현재 경로 없음, 실행하지 않음 | NOT_TESTED |
| 실제 LLM 분석 | 실행하지 않음 | NOT_TESTED |
| 기존 전체 회귀 | 이번에는 재실행하지 않음; 이전111 PASS 증거 보존 | NOT_TESTED |

실제 Fake 출력의 extracted_requirements는 다음과 같다.

```json
{
  "video_type": null,
  "budget_krw": null,
  "shoot_date": null,
  "location_label": null,
  "delivery_date": null,
  "deliverable_spec": null
}
```

missing_fields는 위6필드, field_evidence/additional_details는 빈 배열이다.
source_email_ids는 새 합성 이메일1개를 정확히 가리키며 coverage.email_count=1/complete=true다.
질문은 촬영일의 “촬영 시작일을 알려주시겠어요?” 외에는 `video_type 정보를 알려주세요.` 같은 필드명 기반 문구다.
답변 초안도 이 질문6개와 내부 검토 안내만 포함한다. 리허설 질문은 Fake가 생성하지 않았다.
원문에서 사람은 지역 “서울”, 요청 유형 “공연 촬영”, 견적 요청을 읽을 수 있으나,
이것은 점검자의 원문 관찰이며 모델 출력이 아니다. “서울”만으로 상세 촬영장이 확정된 것도 아니다.

## 현재 필드와 FE 화면 매핑

현재 로컬 Harness 응답 접두사는 `data.analysis_result`다. 인계 Mock의 `view_model.analysis_result`와 혼동하지 않는다.
G01/G02/G03 HTTP 서버가 구현됐다는 뜻도 아니다.

| FE 표시 내용 | 현재 경로 | 지원 범위/이번 실행 |
|---|---|---|
| 이메일 원문 | B06 `data.items[].body`; 로컬 `execution.events`의 tool_result 안 이메일 | 원문 그대로 표시 가능 |
| 원문에서 추출한 요구사항 | `data.analysis_result.extracted_requirements` | 고정6필드. 이번 Fake는 모두null이므로 “추출 완료”로 표시하면 안 됨 |
| 필수 누락 | `data.analysis_result.missing_fields` | 고정6필드 enum. 이번에는6개 모두 누락으로 출력 |
| 고객 확인 질문 | `data.analysis_result.questions[]` | question_id/field/kind/text. 표시 가능; 답변 저장 필드 없음 |
| 질문별 필요한 이유 | 없음 | reason은 Schema 위반. text에 설명을 적는 것은 가능하나 구조화된 이유/실제 생성 기능과 별개 |
| 출처·근거 | `field_evidence[]`, `source_email_ids`, `coverage` | 현재 preview는 실제 이메일 ID, /subject 또는 /body, 일치하는 발췌만 허용 |
| 추가 제작 조건 | `additional_details[]` | shoot_days/included_revision_rounds의 0 이상 정수와 이메일 ID·발췌만 지원 |
| 이메일 답변 초안 | `data.draft_preview` | 미저장 초안. 생성/검토와 발송/승인은 별개 |

RequirementsForm/Customer Requirements에는 추출 제안과 근거를, Missing Information에는 누락·질문을 연결할 수 있다.
운영자 답변 입력·저장·반영 완료 표시는 아직 연결할 계약/실행 경로가 없다.
질문별 필요 이유를 Agent가 생성했다고 표시하거나 임의 answer 필드를 API에 보내지 않는다.
Evidence Schema에는 email/project가 있으나 현재 실행 검증은 email만 허용한다. operator 유형은 지원하지 않는다.

## “리허설도 촬영하나요?” / “네.” 검증

질문 자체는 아래 형태로 Schema와 현재 preview 의미 검증을 통과했다.
이는 점검자가 작성한 **표시 후보 검증**이며 Fake Model이 생성한 질문이 아니다.

```json
{
  "question_id": "AUDIT-Q-REHEARSAL-001",
  "field": null,
  "kind": "optional_followup",
  "text": "리허설도 촬영하나요?"
}
```

사용자가 제시한 기대 의미(제안 전용, 미적용):

```json
{
  "rehearsal": {
    "included": true,
    "start_time": null,
    "end_time": null
  }
}
```

포함 여부만 “네.”로 확인되고 시작/종료 시간은 계속 unknown이다. 기존 필수 누락을 이 답변으로 해결했다고 볼 수 없다.
그러나 Question은 reason/answer/대상 rehearsal 경로를 허용하지 않고 AdditionalDetail은 rehearsal key·boolean·null 시간을 허용하지 않는다.
RequirementsFields에 위 객체를 추가하는 것도 additionalProperties=false로 거부된다.
운영자 원문/작성자/시각/독립 evidence 구조와 답변 반영 함수도 없다. **지원 상태 REVIEW_REQUIRED**다.
현재 누락6개를 보존한 검증은 비파괴 Schema 점검이며 실제 답변 반영/재개 성공 검증이 아니다.
가짜 source_email_id를 생성하거나 “네.”를 새 고객 이메일로 위장하지 않았다.

## Backend/FE 협의 제안 — 구현/계약 변경 없음

1. 질문 reason, 답변 타입, 대상 필드/세부 조건의 연결 방식과 버전 관리.
2. question_id에 연결한 운영자 원문·작성자·시각·프로젝트/분석 revision 및 operator evidence의 별도 출처 모델.
3. rehearsal 포함 여부와 시작/종료 시간을 독립된 값으로 정의하고, unknown/null·미답변·부정 답변을 구별하는 규칙.
4. 답변이 관련된 조건만 갱신하고 기존 누락을 보존하는 반영 규칙, 재분석 시 근거·충돌·stale revision·멱등성 검증.
5. 답변 저장과 이후 재분석/재개의 API·권한·상태 전이. 현재 도구 allowlist는 조회2개뿐이므로 저장 도구 확대도 별도 협의.

Human Clarification은 정보 보완이고 Human Approval은 문서/행동 승인이다.
질문 또는 “네.”만으로 승인/계약 확정/발송 가능 상태를 만들지 않는다.
현재 결과는 run=null, human_approval.state=not_requested, approval_id=null이다.
실제 pending approval 없이 waiting_human을 만들지 않으며, failed parent의 재시도인 G03을 답변 후 재개로 사용하지 않는다.

## 증거와 보존

[실행 보고서](evidence/human-clarification-20261203T1121460653644+0900/report.json),
[독립 입력](evidence/human-clarification-20261203T1121460653644+0900/input.json),
[실제 Fake 출력](evidence/human-clarification-20261203T1121460653644+0900/fake-result.json),
[Schema probe](evidence/human-clarification-20261203T1121460653644+0900/schema-probes.json).
기대 의미는 별도 PROPOSAL-ONLY 파일로 보존했으며 모델에 제공하지 않았다.
기존189파일 SHA256 동일(기존 테스트10파일/111개, 이전 evidence161파일 포함).
기존 LIVE 실패/안전 진단 보완 작업을 보존했다. 추가 유료 호출·설치·DB·공통 계약·Commit/Push/Merge 변경 없음.
공식 Drive 업로드는 NOT_TESTED이며 이 문서는 로컬 검토 자료다.

근거: v0.2 Mock의 RequirementsFields/Evidence/Question/AdditionalDetail/AnalysisResult,
FE Handover Customer Requirements/Missing Information 매핑,
API Contract 분석 필드·G03 Retry/재개 미정 경계,
communication_agent.preview()의 근거·누락 검증 및 FakeInquiryModel.complete()의 정규식.
