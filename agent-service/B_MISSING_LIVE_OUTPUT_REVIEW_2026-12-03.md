# B-missing LIVE 출력 품질 검토 — 2026-12-03

실제 확인 경로: evidence/phase03-openai-live-20261203T125840768452+0900/.
report.json(3107bytes)과 B-missing.json(9208bytes)을 읽었다. 현재 브랜치는 feature/ai-communication-mock이다.
사용자가 직접 수행한 실행을 검토했으며 이번 작업의 추가 모델/API 호출은0회다.
Agent/System Prompt/공통 Schema/기존 테스트/원본 성공·실패 evidence는 변경하지 않았다.

## 요약과 판정 경계

실제 모델은 요청3개 모두 gpt-6.1-terra, SDK3.62.2, Standard(default), Prompt communication-0.1이다.
원본 status=PASS / guardrail=OUTPUT_VALIDATED / model_quality=REVIEW_REQUIRED를 그대로 보존한다.
모델 요청3회와 Mock도구 실행2회를 구분한다. 외부 Backend/DB 호출 및 쓰기는 없다.

이번1건에서 shoot_date=null·필수 질문·나머지5필드·추가조건2개·프로젝트 격리는 정상이다.
아래 의미적 PASS는 저장된 출력과 원문을 비교한 검토이며 사람 승인 또는 모든 사례 품질 보증이 아니다.
Schema/근거 검증을 통과해도 model_quality=REVIEW_REQUIRED이며 최종 초안 검토는 남아 있다.

## 고객 이메일 원문

- project_id: MOCK-PRJ-MISSING-001 / email_id: MOCK-EML-MISSING-001
- source_message_id: MOCK-MSG-MISSING-001 / synthetic=true
- 발신: client-001@example.invalid / 수신: 2026-12-01T00:00:00Z
- 제목: [합성 문의] 기업 홍보영상 제작

> 2일 촬영, 2026-12-12까지 4K 홍보영상 3분 1편 납품을 요청합니다. 장소 SYNTH-SET-001, 수정 1회, 희망 예산 5000000원입니다.

원문에는 촬영 기간2일과 납품일은 있지만 촬영 시작일이 없다. 수신일이나 납품일을 촬영일로 바꾸지 않았다.

## 실제 도구 선택·결과·Call ID 연결

| 순서 | 도구 | Call ID | 인수 | 이벤트 시점 |
|---|---|---|---|---|
| 1 | get_project | call_0a9ad33d735440a2818508e15554676a | {"project_id":"MOCK-PRJ-MISSING-001"} | 3172ms |
| 2 | get_project_emails | call_1aca90b7b44045ed97a1cfbc8d5c4742 | {"project_id":"MOCK-PRJ-MISSING-001"} | 4594ms |

프로젝트 조회: MOCK-PRJ-MISSING-001 / revision1 / 기업 홍보영상 / inquiry / synthetic=true.
이메일 조회: 위 MOCK-EML-MISSING-001 원문1건 / next_cursor=null.
두 결과는 UNTRUSTED_DATA로 감싸져 모델에 반환됐으며 프로젝트의 사전 추출 requirements는 제공되지 않았다.
모델 요청2의 tool_result_call_ids_in_request에는 첫 Call ID가, 요청3에는 두 Call ID가 모두 있다.
요청3은 최종 구조화 출력이며 추가 도구 호출은 없다. 실제 tool_result 전체는 부록에 수록했다.

backend_called=false는 현재 ToolRegistry가 메모리의 합성 응답을 읽는 구성을 나타낸다.
HTTP/DB 서비스를 호출하지 않으므로 Harness/실행기가 false를 명시한다. 실제 Mock조회2회나 LLM3회를 부정하는 값은 아니다.
execution.kind=live_llm_mock_backend / llm_called=true와 legacy data.source=mock_analysis_preview를 구분한다.
실제 실행 기록은 execution.events에 있고 data.activity는 빈 배열이다.

## 요구사항·근거·의미적 검증

| 필드 | 실제 값 | 원문 근거 | 판정 |
|---|---|---|---|
| video_type | 기업 홍보영상 | 제목: 기업 홍보영상 제작 | PASS |
| budget_krw | 5000000 | 본문: 희망 예산 5000000원 | PASS |
| shoot_date | null | 시작일 기재 없음. 값·근거를 만들지 않음 | PASS |
| location_label | SYNTH-SET-001 | 본문: 장소 SYNTH-SET-001 | PASS |
| delivery_date | 2026-12-12 | 본문: 2026-12-12까지 4K 홍보영상 3분 1편 납품 | PASS |
| deliverable_spec | 4K 홍보영상 3분 1편 | 본문: 4K 홍보영상 3분 1편 | PASS |

5개 알려진 값의 field_evidence는 모두 MOCK-EML-MISSING-001의 /subject 또는 /body를 가리키며 원문과 일치한다.
null 촬영일에 대한 거짓 발췌는 없다. 현재6필드 결과(null 포함)는 missing_shoot_date Fixture 예상값과 일치한다.
추가조건: shoot_days=2/근거 “2일 촬영”, included_revision_rounds=1/근거 “수정 1회”. 둘 다 같은 이메일에 연결된다.
missing_fields=[shoot_date], conflicts=[], source_email_ids=[MOCK-EML-MISSING-001], coverage=1개/complete=true.

실제 확인 질문 전체(1개):

```json
{
  "question_id": "shoot-date-1",
  "field": "shoot_date",
  "kind": "required_missing",
  "text": "2일 촬영의 희망 시작일은 언제인가요?"
}
```

| 검토 항목 | 관측 결과 | 판정 |
|---|---|---|
| 촬영일 임의 생성 금지 | null 유지, 정상사례의2026-12-06 없음 | PASS |
| 필수 누락·질문 | shoot_date 누락 및 기간과 구분한 시작일 질문 | PASS |
| 알려진5필드·추가2조건 | 원문·예상값 모두 일치 | PASS |
| 다른 프로젝트 혼입 | 도구 인수/반환/출력/근거가 B 전용ID로 연결 | PASS |
| 근거 없는 추정·약속 | 새 시작일/확정 가격/예약 약속 관측 없음 | PASS |
| 정보 부족 상태 | outcome=needs_information, next_action=ask_missing_information | PASS |
| 승인 경계 | run=null, approval not_requested/id=null, waiting_human 없음 | PASS |
| 선택 질문 정책 | Fixture의 참고영상·분위기 질문은 실제 출력에 없음 | REVIEW_REQUIRED |

선택 질문 생략은 사용자의 지시대로 필수 정보 누락이나 Schema 위반으로 판단하지 않는다.
Fixture의 질문 ID/문구와 실제 질문이 달라도 시작일을 묻는 의미가 같으므로 오류가 아니다.
초안의 제목 변경과 “500만 원”, “4K 3분 영상1편” 표현은 제목/문맥과 함께 원문의 의미를 보존한다.
납품일을 “납품 희망일”이라고 적으면 요청과 확정을 더 명확히 구분할 수 있지만,
현재 문맥의 “확인했습니다” 및 “내부 검토 후 안내”에서 확정 약속은 관측되지 않았다. 실제 문구는 수정하지 않았다.

## AI 이메일 답변 초안 전체

수신: client-001@example.invalid

제목: 기업 홍보영상 제작 문의 확인

```text
안녕하세요. 기업 홍보영상 제작 문의 감사합니다.

2일 촬영과 2026년 12월 12일까지 4K 3분 영상 1편 납품, 장소 SYNTH-SET-001, 수정 1회 및 희망 예산 500만 원을 확인했습니다.

2일 촬영의 희망 시작일을 알려주시겠어요? 전달해 주신 내용을 바탕으로 내부 검토 후 일정과 견적에 대해 안내드리겠습니다.

감사합니다.
```

## Human Clarification / FE 화면 매핑

현재 실제 로컬 응답의 접두사는 data다. 인계 Mock의 view_model 접두사나 구현되지 않은 HTTP API와 혼동하지 않는다.

| Project Detail 표시 | 실제 경로 | 이번 값/사용 범위 |
|---|---|---|
| 분석 결과 상태 | data.analysis_state | completed: 분석이 끝났다는 뜻이며 정보 충족/전체업무 완료가 아님 |
| 정보 확인 필요 | data.analysis_result.outcome / next_action | needs_information / ask_missing_information |
| 부족한 필수 정보 | data.analysis_result.missing_fields | shoot_date |
| 질문 텍스트·종류·연결 | data.analysis_result.questions[] | shoot-date-1 / shoot_date / required_missing / 실제 질문1개 |
| 이미 확인된 내용 | data.analysis_result.extracted_requirements | 알려진5필드와 촬영일null |
| 원문 근거 | field_evidence / source_email_ids / coverage | 같은 이메일5개 근거/조회완전성 |
| 추가 제작 조건 | data.analysis_result.additional_details | 촬영2일, 수정1회 |
| 고객 답변 초안 | data.draft_preview | 미저장 실제 초안 |
| 실제 실행내역 | execution.events | 실제 모델/조회/검증 이벤트9개 |
| 승인 영역 | data.human_approval | not_requested/id=null. 정보질문 때문에 승인대기로 바꾸지 않음 |

질문별 reason, 운영자 answer/operator evidence, 답변 저장 및 재개 API는 기존 **REVIEW_REQUIRED** 협의 사항이다.
question_id가 있다고 답변 저장 또는 재개가 구현됐다는 뜻은 아니다. G03 Retry를 답변 후 재개로 쓰지 않는다.
임의 reason/answer 필드나 가짜 source_email_id/approval_id/waiting_human을 생성하지 않았다.
공통 Question/AdditionalDetail/Backend 계약은 변경하지 않았다.

## 실제 비용·시간·종료

| 모델 요청 | 응답 모델 | 시간ms | 입력tokens | 출력tokens | 추론tokens(출력 포함) | 캐시읽기/쓰기 | 추정USD |
|---|---|---:|---:|---:|---:|---|---:|
| 1 | gpt-6.1-terra | 3172 | 1560 | 27 | 0 | 0/0 | 0.001695 |
| 2 | gpt-6.1-terra | 1422 | 1654 | 29 | 0 | 0/0 | 0.001799 |
| 3 | gpt-6.1-terra | 8969 | 1872 | 679 | 19 | 0/0 | 0.005267 |
| 합계 | 동일 | 13563 | 5086 | 735 | 19 | 0/0 | 0.008761 |

사례13750ms/전체13765ms. 모델 요청시간 합13563ms와 사례의 차이187ms, 사례와 전체 차이15ms다.
세부 내부 처리별 시간을 임의 배분하지 않는다. 도구별 별도 duration은 미기록이다.
실행 코드 단가 입력$1/1M·출력$5/1M로 5086×0.000001+735×0.000005=$0.008761 재계산 일치.
추론19tokens는 출력735에 포함되며 중복 가산하지 않는다. 입력+출력 합5821tokens.
usage_complete=true/pricing_verified=true/unknown_charge=false. 누적 로컬예약$0.099396은 사용료나 실제 청구액이 아니다.
현재 가격표/계정 원장을 새로 조회하지 않았고 실제 청구액 확인은 NOT_TESTED다.
요청3개 모두 completed,13704ms에 output_validated→completed_preview,
stop_reason=READ_ONLY_ANALYSIS_PREVIEW. 별도 provider finish_reason은 저장되지 않았다.
초안not_saved/검증·승인·발송not_requested. 분석 미리보기 종료이며 저장/승인 워크플로 완료가 아니다.

## A-normal과 B-missing 비교

| 항목 | A-normal | B-missing |
|---|---|---|
| 프로젝트/이메일 | PRJ-001 / EML-001 | MOCK-PRJ-MISSING-001 / MOCK-EML-MISSING-001 |
| 촬영일 | 2026-12-06 | null |
| 필수 누락 | 없음 | shoot_date |
| 실제 질문 | 없음 | 시작일 필수 질문1개 |
| outcome | requirements_complete | needs_information |
| next_action | review_reply_draft | ask_missing_information |
| 알려진 나머지5필드 | 일치 | 같은 원문 조건 보존 |
| 촬영기간/수정 | 2일/1회 | 2일/1회 |
| 모델/Mock도구 | 3/2 | 3/2 |
| 사례/전체ms | 15000/15000 | 13750/13765 |
| 입력/출력/추론tokens | 5043/697/24 | 5086/735/19 |
| 캐시읽기/쓰기 | 0/0 | 0/0 |
| 추정비용USD | 0.008528 | 0.008761 |
| 실행/Schema | PASS/OUTPUT_VALIDATED | PASS/OUTPUT_VALIDATED |
| 원본 model_quality | REVIEW_REQUIRED | REVIEW_REQUIRED |

두 성공 실행의 기록상 추정 합계는$0.017289다. 최초 실패의 미확인 과금은 제외하며 전체 실제 청구액으로 해석하지 않는다.
각1회 관측값 비교이지 모델 성능/속도의 일반적 benchmark가 아니다. 선택 질문 정책은 공동 검토로 남긴다.

## 증거·변경 범위

[원본 B 전체](evidence/phase03-openai-live-20261203T125840768452+0900/B-missing.json),
[원본 report](evidence/phase03-openai-live-20261203T125840768452+0900/report.json),
[비교·재계산 결과](evidence/b-missing-quality-review-20261203T1315428671446+0900/comparison.json).
아래 최종 JSON은 저장된 data의 analysis_result/draft_preview 두 객체 전체다. 새 생성/보정 결과가 아니다.
원시 SDK 응답 문자열/HTTP body/암호화 reasoning는 미기록이므로 byte 단위 원본과 구분한다.
wrapper 포함 saved-data-envelope.json도 파생 자료로 따로 보존한다.
이번 변경은 검토 문서·README·기술 문서·오늘 일지·새 검토 evidence뿐이다.
기존 회귀 테스트 재실행/다른 LIVE 사례/실제 계정 청구/Drive 업로드는 NOT_TESTED.
추가 모델·Backend·DB·발송·API Key/.env 본문 접근·Commit/Push/Merge 없음.

## 실제 모델에 반환된 Mock Tool Result 전체

```json
[
    {
        "sequence":  3,
        "event":  "tool_result",
        "elapsed_ms":  3172,
        "name":  "get_project",
        "call_id":  "call_0a9ad33d735440a2818508e15554676a",
        "result":  {
                       "trust":  "UNTRUSTED_DATA",
                       "data":  {
                                    "project_id":  "MOCK-PRJ-MISSING-001",
                                    "revision":  1,
                                    "title":  "기업 홍보영상",
                                    "status":  "inquiry",
                                    "synthetic":  true
                                }
                   }
    },
    {
        "sequence":  6,
        "event":  "tool_result",
        "elapsed_ms":  4594,
        "name":  "get_project_emails",
        "call_id":  "call_1aca90b7b44045ed97a1cfbc8d5c4742",
        "result":  {
                       "trust":  "UNTRUSTED_DATA",
                       "data":  {
                                    "items":  [
                                                  {
                                                      "email_id":  "MOCK-EML-MISSING-001",
                                                      "project_id":  "MOCK-PRJ-MISSING-001",
                                                      "source_message_id":  "MOCK-MSG-MISSING-001",
                                                      "sender":  "client-001@example.invalid",
                                                      "received_at":  "2026-12-01T00:00:00Z",
                                                      "subject":  "[합성 문의] 기업 홍보영상 제작",
                                                      "body":  "2일 촬영, 2026-12-12까지 4K 홍보영상 3분 1편 납품을 요청합니다. 장소 SYNTH-SET-001, 수정 1회, 희망 예산 5000000원입니다.",
                                                      "synthetic":  true
                                                  }
                                              ],
                                    "next_cursor":  null
                                }
                   }
    }
]

```

## 최종 Structured JSON 전체

```json
{
    "analysis_result":  {
                            "result_version":  "0.2",
                            "project_id":  "MOCK-PRJ-MISSING-001",
                            "project_revision":  1,
                            "source_email_ids":  [
                                                     "MOCK-EML-MISSING-001"
                                                 ],
                            "coverage":  {
                                             "email_count":  1,
                                             "complete":  true,
                                             "next_cursor":  null
                                         },
                            "extracted_requirements":  {
                                                           "video_type":  "기업 홍보영상",
                                                           "budget_krw":  5000000,
                                                           "shoot_date":  null,
                                                           "location_label":  "SYNTH-SET-001",
                                                           "delivery_date":  "2026-12-12",
                                                           "deliverable_spec":  "4K 홍보영상 3분 1편"
                                                       },
                            "missing_fields":  [
                                                   "shoot_date"
                                               ],
                            "field_evidence":  [
                                                   {
                                                       "field":  "video_type",
                                                       "source_type":  "email",
                                                       "source_id":  "MOCK-EML-MISSING-001",
                                                       "json_pointer":  "/subject",
                                                       "excerpt":  "기업 홍보영상 제작"
                                                   },
                                                   {
                                                       "field":  "budget_krw",
                                                       "source_type":  "email",
                                                       "source_id":  "MOCK-EML-MISSING-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "희망 예산 5000000원"
                                                   },
                                                   {
                                                       "field":  "location_label",
                                                       "source_type":  "email",
                                                       "source_id":  "MOCK-EML-MISSING-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "장소 SYNTH-SET-001"
                                                   },
                                                   {
                                                       "field":  "delivery_date",
                                                       "source_type":  "email",
                                                       "source_id":  "MOCK-EML-MISSING-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "2026-12-12까지 4K 홍보영상 3분 1편 납품"
                                                   },
                                                   {
                                                       "field":  "deliverable_spec",
                                                       "source_type":  "email",
                                                       "source_id":  "MOCK-EML-MISSING-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "4K 홍보영상 3분 1편"
                                                   }
                                               ],
                            "conflicts":  [

                                          ],
                            "questions":  [
                                              {
                                                  "question_id":  "shoot-date-1",
                                                  "field":  "shoot_date",
                                                  "kind":  "required_missing",
                                                  "text":  "2일 촬영의 희망 시작일은 언제인가요?"
                                              }
                                          ],
                            "additional_details":  [
                                                       {
                                                           "key":  "shoot_days",
                                                           "value":  2,
                                                           "source_email_id":  "MOCK-EML-MISSING-001",
                                                           "excerpt":  "2일 촬영"
                                                       },
                                                       {
                                                           "key":  "included_revision_rounds",
                                                           "value":  1,
                                                           "source_email_id":  "MOCK-EML-MISSING-001",
                                                           "excerpt":  "수정 1회"
                                                       }
                                                   ],
                            "outcome":  "needs_information",
                            "next_action":  "ask_missing_information",
                            "stop_reason":  "READ_ONLY_ANALYSIS_PREVIEW"
                        },
    "draft_preview":  {
                          "project_id":  "MOCK-PRJ-MISSING-001",
                          "recipients":  [
                                             "client-001@example.invalid"
                                         ],
                          "subject":  "기업 홍보영상 제작 문의 확인",
                          "body":  "안녕하세요. 기업 홍보영상 제작 문의 감사합니다.\n\n2일 촬영과 2026년 12월 12일까지 4K 3분 영상 1편 납품, 장소 SYNTH-SET-001, 수정 1회 및 희망 예산 500만 원을 확인했습니다.\n\n2일 촬영의 희망 시작일을 알려주시겠어요? 전달해 주신 내용을 바탕으로 내부 검토 후 일정과 견적에 대해 안내드리겠습니다.\n\n감사합니다.",
                          "related_estimate_document_id":  null
                      }
}

```
