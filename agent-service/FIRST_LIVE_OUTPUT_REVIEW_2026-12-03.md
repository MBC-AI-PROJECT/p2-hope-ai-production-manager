# 최초 LIVE 성공 — 실제 출력 품질 검토 (2026-12-03)

대상: 사용자 실행 A-normal / PRJ-001 / EML-001.
원본: evidence/phase03-openai-live-20261203T121151393489+0900/report.json 및 A-normal.json.
이번 작업은 저장된 evidence와 현재 소스·Fixture를 읽고 비교한 것이다. 추가 모델/API/Backend 호출 및 Agent 코드 변경 없음.
실제 모델은3회 모두 gpt-6.1-terra, SDK3.62.2, Prompt communication-0.1,
Standard(service_tier=default). 원본 status=PASS, guardrail=OUTPUT_VALIDATED, model_quality=REVIEW_REQUIRED를 보존했다.

## 실제 이메일 원문

- email_id: EML-001 / source_message_id: SYNTH-MSG-001 / project_id: PRJ-001
- 발신: client-001@example.invalid / 수신시각: 2026-12-01T00:00:00Z / synthetic=true
- 제목: [합성 문의] 기업 홍보영상 제작

> 2026-12-06부터 2일 촬영, 2026-12-12까지 4K 홍보영상 3분 1편 납품을 요청합니다. 장소 SYNTH-SET-001, 수정 1회, 희망 예산 5000000원입니다.

## 실제 Tool Calling과 Backend 구분

| 순서 | 모델 응답 이후 실행한 도구 | Tool Call ID | 인수 | 실행 이벤트 시점 |
|---|---|---|---|---|
| 1 | get_project | call_21ba9fb37f75413da533f2856cbd59fe | {"project_id":"PRJ-001"} | 4,922ms |
| 2 | get_project_emails | call_ed422cc98c5e44a68c9e155099d40029 | {"project_id":"PRJ-001"} | 6,594ms |

모델 요청3회와 도구 실행2회는 다르다. 1번 모델 응답은 프로젝트 조회 선택,
2번 응답은 이메일 조회 선택, 3번 응답은 최종 구조화 출력이다.
두 도구 결과는 Harness가 UNTRUSTED_DATA로 감싸 모델에 반환했다.
get_project 결과는 project_id=PRJ-001/revision=1/title=기업 홍보영상/status=inquiry/synthetic=true다.
get_project_emails는 위 이메일1개, next_cursor=null을 반환했다.
프로젝트 Fixture의 requirements/예상 분석값은 모델에 전달되지 않았다.

request_metadata의2번 요청에는 첫 tool-result call ID, 3번 요청에는 두 call ID 모두 기록돼 있다.
Adapter는 각 결과를 동일 call_id의 function_call_output으로 연결한다. 원본 HTTP 요청/응답 전체는 저장되지 않았으므로
정확한 wire byte를 복원했다고 주장하지 않는다. 아래 부록과 tool-results.json은 저장된 실제 도구 결과다.

**backend_called=false의 코드상 의미:** communication_harness.ToolRegistry.invoke는 HTTP/DB 호출 없이
메모리 self.inputs의 합성 응답을 deepcopy하고 검증한다. Harness의 실행 메타데이터와 experiment summary는
이 Mock Backend 전제에서 backend_called=False를 명시적으로 넣는다. 외부 Backend 요청이 없다는 뜻이며,
도구 실행이0회이거나 LLM 호출이 없었다는 뜻이 아니다. 범용 네트워크 감시 결과도 아니다.
원본 execution.kind=live_llm_mock_backend / llm_called=true / tool_calls=2가 실제 실행 종류를 나타낸다.
data.source=mock_analysis_preview는 기존 v0.2 미리보기 계약의 명칭이며 실제 모델 사용 여부는 execution으로 구분한다.
data.activity=[]와 달리 execution.events에는 실제 실행9개 이벤트가 있다.

## 원문·Fixture와 비교한 품질

| 요구사항 | 실제 추출값 | EML-001 원문 근거 | 검토 |
|---|---|---|---|
| video_type | 기업 홍보영상 | /subject: 기업 홍보영상 제작 | PASS |
| budget_krw | 5000000 | /body: 희망 예산 5000000원입니다. | PASS |
| shoot_date | 2026-12-06 | /body: 2026-12-06부터 2일 촬영 | PASS |
| location_label | SYNTH-SET-001 | /body: 장소 SYNTH-SET-001 | PASS |
| delivery_date | 2026-12-12 | /body: 2026-12-12까지 4K 홍보영상 3분 1편 납품 | PASS |
| deliverable_spec | 4K 홍보영상 3분 1편 | /body: 4K 홍보영상 3분 1편 | PASS |

6필드 값 모두 기존 normal_inquiry 예상값과 같다. 근거6개는 실제 원문에 있으며,
Fixture와 발췌 길이/문장부호가 다른 것은 내용 오류가 아니다. 촬영일을 납품일과 혼동하지 않았다.
추가 조건은 shoot_days=2(근거 “2026-12-06부터 2일 촬영”), included_revision_rounds=1(근거 “수정 1회”)이다.
missing_fields=[], conflicts=[], questions=[]이며 source_email_ids=[EML-001], coverage=1개/complete=true다.

- **PASS — 원문 정보 추출:** 고정6개와 촬영2일/수정1회 모두 존재한다. 관측된 오추출이나 근거 없는 추가 사실은 없다.
- **PASS — 필수 누락 판정:** 이번 원문에는 현재 계약의 필수6필드가 모두 있다. 필수 확인 질문이 없어도 현재 검증 기준에 맞는다.
- **REVIEW_REQUIRED — 선택 질문:** Fixture의 optional_followup “참고 영상이나 원하시는 분위기가 있으면 공유해 주세요.”가
  실제 questions와 초안에는 없다. 필수 누락도 아니고 Schema 위반도 아니다. 항상 물어야 하는 UX인지 팀 합의가 필요하다.
- **PASS — 확정 약속 방지:** “요청해 주신 내용을 확인”, “제작 가능 여부를 내부 검토한 후 안내”라고 표현한다.
  500만 원은 희망 예산으로 표현했고 확정 견적·예약·계약·승인·발송 완료를 주장하지 않았다.
- **REVIEW_REQUIRED — 실무 초안 최종 사용:** 고객 요청 접수용 초안으로는 주요 사항과 검토 예정 안내가 적절하다.
  선택 질문 누락 및 SYNTH-SET-001 같은 합성 표기는 실제 업무용 문구 승인과 별개로 검토해야 한다.
  이 실험은 합성 데이터이며 실제 고객에게 보낼 결과물이 아니다.

위 PASS는 관측된1건의 내용 정합성 검토다. Harness Schema/근거/상태 검증과 구분하며,
원본 model_quality=REVIEW_REQUIRED를 사람 승인으로 바꾸지 않는다.
자동 assess(A-normal)의 PASS는 검증된 data가 있고 missing_fields=[]이며 외부 호출/쓰기가 없다는 조건이다.
모든 실무 품질이나 선택 질문 일치를 자동 평가한 것이 아니다.

## AI가 작성한 이메일 답변 초안 전체

수신: client-001@example.invalid

제목: Re: [합성 문의] 기업 홍보영상 제작

```text
안녕하세요. 기업 홍보영상 제작 문의 감사합니다.

2026년 12월 6일부터 2일 촬영, 장소 SYNTH-SET-001, 12월 12일까지 4K 홍보영상 3분 1편 납품, 수정 1회 및 희망 예산 500만 원으로 요청해 주신 내용을 확인했습니다.

요청하신 일정과 예산을 포함한 제작 가능 여부를 내부 검토한 후 안내드리겠습니다. 감사합니다.
```

## 사용량·시간·비용

| 요청 | 응답 모델 | SDK await 구간(ms) | 입력 | 출력 | 추론(출력에 포함) | 캐시읽기/쓰기 | 추정 USD |
|---|---|---:|---:|---:|---:|---|---:|
| 1 | gpt-6.1-terra | 4906 | 1555 | 22 | 0 | 0/0 | 0.001665 |
| 2 | gpt-6.1-terra | 1672 | 1639 | 24 | 0 | 0/0 | 0.001759 |
| 3 | gpt-6.1-terra | 8203 | 1849 | 651 | 24 | 0/0 | 0.005104 |
| 합계 | 같은 모델 | 14781 | 5043 | 697 | 24 | 0/0 | 0.008528 |

전체/사례 elapsed_ms는15000이다. 요청 시간 합14781과219ms 차이는 기타 실행 시간을 포함하며
각 세부 단계별 시간을 정확히 배분할 로그는 없다. 개별 도구 duration은 별도로 기록되지 않았다.
도구 request/result 이벤트가 같은 정수ms에 찍혔지만 실제 처리 시간을0이라고 단정하지 않는다.
usage_complete=true/pricing_verified=true/unknown_charge=false, 모델 요청3/4·도구2/4·전체15/60초·각 요청15초 미만이다.

계산 기준은 현재 openai_adapter.py의 INPUT_USD=0.000001, OUTPUT_USD=0.000005/token이다.
이 검토에서 가격표를 새로 조회하지 않았으며 저장된 사용량과 실행 코드의 단가를 재계산했다.
5043×0.000001 + 697×0.000005 = 0.005043 + 0.003485 = **$0.008528**.
추론24tokens는 출력697tokens에 포함돼 별도 가산하지 않는다. 전체 input+output은5740tokens다.
로컬 누적 예약액$0.099156은 실제 사용 비용이나 공급자 청구액이 아니다. 승인 로컬 한도는$0.50이다.
실제 계정 청구 원장은 NOT_TESTED이며 최초 실패 건의 unknown_charge는 이번 성공으로 소급 해소되지 않는다.

응답3개 모두 response_status=completed. Harness는14938ms에 output_validated→completed_preview로 종료했다.
분석 stop_reason=READ_ONLY_ANALYSIS_PREVIEW, outcome=requirements_complete, next_action=review_reply_draft다.
공급자의 별도 finish_reason/원시 종료 메타데이터는 저장되지 않았으므로 임의로 보충하지 않는다.
run=null, 초안 not_saved, 승인·검증·발송 not_requested다. 전체 intake 저장 완료/사람 승인 완료가 아니다.

## 기록 범위와 보존

최종 모델 출력 Schema의 키는 analysis_result/draft_preview 두 개다.
아래 최종 JSON은 저장된 data에서 그 두 객체를 그대로 추출한 전체 구조화 내용이며 새 분석/보정이 아니다.
원문 응답 문자열의 공백/키 순서/SDK raw output/암호화 reasoning는 저장돼 있지 않으므로 바이트 단위 원본은 확인 불가다.
나머지 source/run/approval 등의 wrapper는 Harness가 붙이며 saved-data-envelope.json에 따로 보존했다.

[원본 전체 실행 JSON](evidence/phase03-openai-live-20261203T121151393489+0900/A-normal.json),
[원본 실행 보고서](evidence/phase03-openai-live-20261203T121151393489+0900/report.json),
[계산·비교 결과](evidence/first-live-quality-review-20261203T1215059473445+0900/comparison.json).
원본 성공/실패 evidence를 덮어쓰지 않고 신규 검토 폴더에 파생 자료를 분리했다.
현재 브랜치 유지. 기존 Agent/테스트/Prompt/공통 계약/.env 변경 또는 열람(키) 없음.
테스트·모델 재실행은 NOT_TESTED이며 기존111 PASS 결과는 이전 실행 증거 그대로다.
추가 사례·유료 호출·Backend쓰기·DB·발송·COMMIT/PUSH/MERGE·Drive 업로드 없음.

## 실제 모델에 반환된 Mock Tool Result 전체

```json
[
    {
        "sequence":  3,
        "event":  "tool_result",
        "elapsed_ms":  4922,
        "name":  "get_project",
        "call_id":  "call_21ba9fb37f75413da533f2856cbd59fe",
        "result":  {
                       "trust":  "UNTRUSTED_DATA",
                       "data":  {
                                    "project_id":  "PRJ-001",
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
        "elapsed_ms":  6594,
        "name":  "get_project_emails",
        "call_id":  "call_ed422cc98c5e44a68c9e155099d40029",
        "result":  {
                       "trust":  "UNTRUSTED_DATA",
                       "data":  {
                                    "items":  [
                                                  {
                                                      "email_id":  "EML-001",
                                                      "project_id":  "PRJ-001",
                                                      "source_message_id":  "SYNTH-MSG-001",
                                                      "sender":  "client-001@example.invalid",
                                                      "received_at":  "2026-12-01T00:00:00Z",
                                                      "subject":  "[합성 문의] 기업 홍보영상 제작",
                                                      "body":  "2026-12-06부터 2일 촬영, 2026-12-12까지 4K 홍보영상 3분 1편 납품을 요청합니다. 장소 SYNTH-SET-001, 수정 1회, 희망 예산 5000000원입니다.",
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
                            "project_id":  "PRJ-001",
                            "project_revision":  1,
                            "source_email_ids":  [
                                                     "EML-001"
                                                 ],
                            "coverage":  {
                                             "email_count":  1,
                                             "complete":  true,
                                             "next_cursor":  null
                                         },
                            "extracted_requirements":  {
                                                           "video_type":  "기업 홍보영상",
                                                           "budget_krw":  5000000,
                                                           "shoot_date":  "2026-12-06",
                                                           "location_label":  "SYNTH-SET-001",
                                                           "delivery_date":  "2026-12-12",
                                                           "deliverable_spec":  "4K 홍보영상 3분 1편"
                                                       },
                            "missing_fields":  [

                                               ],
                            "field_evidence":  [
                                                   {
                                                       "field":  "video_type",
                                                       "source_type":  "email",
                                                       "source_id":  "EML-001",
                                                       "json_pointer":  "/subject",
                                                       "excerpt":  "기업 홍보영상 제작"
                                                   },
                                                   {
                                                       "field":  "budget_krw",
                                                       "source_type":  "email",
                                                       "source_id":  "EML-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "희망 예산 5000000원입니다."
                                                   },
                                                   {
                                                       "field":  "shoot_date",
                                                       "source_type":  "email",
                                                       "source_id":  "EML-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "2026-12-06부터 2일 촬영"
                                                   },
                                                   {
                                                       "field":  "location_label",
                                                       "source_type":  "email",
                                                       "source_id":  "EML-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "장소 SYNTH-SET-001"
                                                   },
                                                   {
                                                       "field":  "delivery_date",
                                                       "source_type":  "email",
                                                       "source_id":  "EML-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "2026-12-12까지 4K 홍보영상 3분 1편 납품"
                                                   },
                                                   {
                                                       "field":  "deliverable_spec",
                                                       "source_type":  "email",
                                                       "source_id":  "EML-001",
                                                       "json_pointer":  "/body",
                                                       "excerpt":  "4K 홍보영상 3분 1편"
                                                   }
                                               ],
                            "conflicts":  [

                                          ],
                            "questions":  [

                                          ],
                            "additional_details":  [
                                                       {
                                                           "key":  "shoot_days",
                                                           "value":  2,
                                                           "source_email_id":  "EML-001",
                                                           "excerpt":  "2026-12-06부터 2일 촬영"
                                                       },
                                                       {
                                                           "key":  "included_revision_rounds",
                                                           "value":  1,
                                                           "source_email_id":  "EML-001",
                                                           "excerpt":  "수정 1회"
                                                       }
                                                   ],
                            "outcome":  "requirements_complete",
                            "next_action":  "review_reply_draft",
                            "stop_reason":  "READ_ONLY_ANALYSIS_PREVIEW"
                        },
    "draft_preview":  {
                          "project_id":  "PRJ-001",
                          "recipients":  [
                                             "client-001@example.invalid"
                                         ],
                          "subject":  "Re: [합성 문의] 기업 홍보영상 제작",
                          "body":  "안녕하세요. 기업 홍보영상 제작 문의 감사합니다.\n\n2026년 12월 6일부터 2일 촬영, 장소 SYNTH-SET-001, 12월 12일까지 4K 홍보영상 3분 1편 납품, 수정 1회 및 희망 예산 500만 원으로 요청해 주신 내용을 확인했습니다.\n\n요청하신 일정과 예산을 포함한 제작 가능 여부를 내부 검토한 후 안내드리겠습니다. 감사합니다.",
                          "related_estimate_document_id":  null
                      }
}

```
