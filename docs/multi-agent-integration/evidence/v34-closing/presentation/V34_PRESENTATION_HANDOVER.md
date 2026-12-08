# V3.4 예비발표: PM 중심 7개 역할 증거와 인계

2026-12-08 KST. 기존 증거의 문서 검토 결과이며 새 시험·Agent 실행·HTTP 요청을 수행하지 않았다. 현재 HTTP 관측 시점은 12:34 KST이다. 15:00 개발 동결 시 미반영 항목은 이월한다.

## 발표 기준

합성 프로젝트 PRJ-001은 `estimating / revision 4`, 견적 Version 1 **4,912,600원**, 견적 문서 `draft`, 별도 내부 Approval `approved`이다. 기존 사람 B20 결정은 B21 GET으로 재확인했다. 문서 draft와 내부 승인 approved는 서로 다른 상태이다. 고객 수락·계약·청구·지급·납품 수락·외부 메일 발송은 완료되지 않았다.

현재 5173 → 8010 기존 run 결과 GET은 HTTP 200 / `REVIEW_REQUIRED`이고 `diagnostic_handoff`가 없다. 내부 `last_result.flow`는 공개 HTTP 응답 또는 UI 표시 증거가 아니다. 담당자 전달용 후보 패치는 미반영이며 수정 후 브라우저 E2E·최종 캡처는 대기한다.

## 7-role evidence matrix

분류: historical evidence = 과거 실제 실행 영수증, current HTTP = 보존된 최신 HTTP 관측, local snapshot replay = 실제 조회 자료를 입력한 로컬 진단, offline fixture = 합성 시험, 미연결 = 해당 업무 실행/표시 미구현 또는 미확인. 같은 역할에 여러 분류가 함께 존재한다.

| 역할 | 확인된 증거와 분류 | 현재 인계 상태 | 발표 제한 |
|---|---|---|---|
| PM | local snapshot replay. `integration_fixture`에서 기존 private `_dispatch`와 상태 메서드 재사용. current HTTP는 외곽 진단 응답만 제공 | `waiting_review / REVIEW_REQUIRED`, 업무 API 호출 0 | 공개 post-B20 live Executor·영속 Run/Event·7 live Agent 통합 완료 아님 |
| Communication | historical evidence. 과거 B08 저장 초안 영수증을 현재 flow가 참조 | 이전 결과 재사용, 새 실행 없음 | 이메일 실제 발송 아님. 현재 flow의 새 Communication 실행 아님 |
| Producer | historical evidence. v29 `plan-save-result.json` 제작계획 저장과 사람 검토 기록 | 과거 계획 재사용 | 최신 제작계획 재실행/재검증 아님 |
| Estimator | historical evidence. v29 `estimate-execution-result.json`; current HTTP B17에서 동일 금액/버전 확인 | 4,912,600원 / Version 1 / draft | 새 견적 생성 아님. 목록의 합성 12,000,000원과 혼용 금지 |
| Verification | local snapshot replay. v30 및 v32 `diagnostic_status=PASS`, `latest_validation_proven=false` | 로컬 진단 PASS, 사람 검토 경계 유지 | 현재 최신 B18 실행/통과를 증명하지 않음. 기존 B18 자료 재사용 |
| Negotiator | local snapshot replay 인계와 별도 offline fixture 시험 | `PREPARED_READ_ONLY`, 고객수락 false, 실제 고객 응답 null | 실제 고객 협상·수락 미연결. 합성 시험을 live 업무 성공으로 표현 금지 |
| Finance | 실제 승인 스냅샷 기반 local snapshot replay 후보와 별도 offline fixture 시험 | `CANDIDATE_ONLY`, native live runtime 준비 false | 계약/입금/납품/청구/잔액 단계 BLOCKED. 실제 금융 실행 아님 |

PM/Verification/Negotiator/Finance의 내부 결과는 [v32 로컬 결과](../FLOW_EVIDENCE_SUMMARY.md) 및 [서비스 내부 결과](../FLOW_EVIDENCE_SUMMARY.md) 근거다. Communication 원영수증은 이 문서 작성에서 새 실행하거나 재확인하지 않았고 flow에 기록된 과거 영수증 참조를 사용했다.

## 전체 업무 흐름과 승인 경계

1. 과거 Communication 초안 → 요구사항 → Producer 제작계획 → 사람 계획 검토 → Estimator 견적 생성/Backend 계산 → 기존 B18 자료와 로컬 Verification 진단 → 사람 B20 내부 견적 승인.
2. 최신 확인은 B04/B17/B21 읽기 전용 GET이다. project/target/version/hash에 결합된 기존 승인을 확인했으며 B20을 재호출하지 않았다. 순차 GET은 원자적 스냅샷을 보장하지 않는다.
3. PM 로컬 진단은 조회 baseline 확인 후 저장 스냅샷을 재사용하여 Verification → Negotiator → Finance 후보를 연결한다. 업무 실행 권한을 넘겨주는 인계가 아니다.
4. Negotiator는 실제 고객 응답과 사람 검토를 기다린다. 내부 승인, 고객 침묵, 조건부 수락을 명시적 고객 수락으로 해석하지 않는다.
5. Finance는 고객수락·계약·입금·납품수락·청구 근거가 없어 진행하지 않는다. 잔액 null은 0원이 아니다. P0 실제 계약·청구·금융거래·세금계산서 발행은 수행하지 않는다.

Facade `human_approval.approved=false`는 이번 진단이 새 승인을 부여하지 않았다는 뜻이며 저장된 B20 approved를 취소하지 않는다. Verification의 `HUMAN_APPROVAL_REQUIRED`도 기존 승인 기록과 구분해 설명한다. 승인 내용 변경 시 새 버전·검증·사람 승인 경계가 필요하다.

## 약 2분 발표 스크립트

“저희는 PM을 중심으로 일곱 업무 역할을 구성했습니다. 일곱 역할이 각각 live 서버로 전체 업무를 완료했다는 의미는 아닙니다. 오늘 보여드리는 것은 합성 프로젝트의 실제 Backend 저장 기록, 읽기 전용 연결, 그리고 승인 이후 로컬 인계 진단입니다.

프로젝트는 estimating, revision 4입니다. 실제 조회 견적은 4,912,600원이며 문서 상태는 draft입니다. 별도 사람 내부 승인 기록은 approved이고, 최신 B21 조회로 같은 견적 버전과 내용에 연결된 승인을 확인했습니다. 화면의 문서 상태와 내부 승인을 구분해야 합니다.

Communication·Producer·Estimator는 과거 실행 기록을 재사용합니다. PM은 integration_fixture 모드에서 Verification, Negotiator, Finance의 읽기 전용 인계를 진단했습니다. Verification의 PASS는 로컬 진단 결과이며 최신 B18 재실행을 의미하지 않습니다. Negotiator는 인계 준비 상태이고 고객 수락은 없습니다. Finance는 후보 상태로 계약과 지급을 실행하지 않습니다.

현재 실제 8010 응답에는 단계별 Handoff 표시 필드가 아직 없습니다. 이를 보완하는 최소 패치는 담당자 검토용으로 준비했고 적용 전입니다. 기존 화면 캡처는 이전 관측 자료로 보존하며, 실제 내부 승인 확인은 별도 HTTP 증거로 설명합니다. 사람의 결정과 고객 수락 경계를 지킨 상태에서 다음 연결 작업을 인계합니다.”

## 캡처와 현재 증거의 구분

[원본 6개 캡처 및 설명](../BROWSER_BASELINE.md)은 12:30 이전 UI 상태의 역사적 증거다. 수정 완료 화면으로 소개하지 않는다.

| 캡처 | 발표 라벨 |
|---|---|
| 01 project status, 02 estimate total | 이전 브라우저 조회 증거; 최신 12:34 HTTP에서도 상태/금액 동일 |
| 03 approval boundary | 이전 UI는 실제 Approval 미조회. 최신 B21 HTTP approved가 보충 증거이며 UI 수정 성공 아님 |
| 04 review required | 이전 브라우저 진단 경계. 전체 업무 완료/실패 판정 아님 |
| 05 approvals mock, 06 agent human wait mock | UI MOCK / 합성 시연. 실제 승인·실제 Agent Handoff 증거 아님 |

원본 이미지는 덮어쓰지 않는다. 최신 HTTP 보충 자료는 [fresh-readonly-summary.json](../fresh-readonly-summary.json), [existing-8010-response-summary.json](../existing-8010-response-summary.json)이다.

## 담당자 반영 후 좁은 E2E 인계

- Frontend 강신영 담당: 제목 매핑, 해당 Reader 화면 INTEGRATION DEMO 구분, B21 승인 별도 표시, 선택적 Handoff 미제공 처리를 검토한다. 현재 협의/반영 대기.
- Agent 담당: allowlist 기반 run별 진단 투영 후보를 검토한다. 전역 last_result를 다른 run에 연결하지 않는다. 기존 run은 패치 적용만으로 새 필드를 얻지 않는다.
- Backend 담당: 기존 V0.15 환경과 승인/문서 상태를 보존한다. 이번 패치에 Backend 변경은 없다.
- 담당자 반영 후에만 [V3.4 HANDOVER](../HANDOVER.md)의 절차를 따른다. 패치 기준 hash 재비교 → 담당자 반영 → 허용된 전용 브라우저에서 제목/범위 → B17 draft·금액 및 B21 approved 별도 표시 → 기존 결과 미제공 상태 확인 순서다.
- 새 투영 필드 검증은 담당자가 허용한 읽기 전용 진단 run에 한정한다. B20·저장·발송·재승인·업무 실행 버튼은 누르지 않는다. 과거/합성 결과를 부족한 HTTP 응답에 채우지 않는다.
- 새 캡처는 별도 `v34-final-captures/`에 저장하고 주소창·프로필·북마크·내부 ID/hash/Token을 제외한다. 아직 이 디렉터리의 최종 캡처나 수정 후 E2E 성공을 주장하지 않는다.
- 15:00 freeze는 자동 적용/재시작 권한이 아니다. 미반영 항목은 이월하며 commit/push/merge/rebase/reset/migration/seed/Analytics 활성화를 하지 않는다.

Main V0.16 호환성은 기존 경로/schema 정적 비교에 한정한다. Backend 담당자 245 PASS는 별도 환경 보고이며 현재 V0.15 런타임 또는 V0.16 통합 실행 결과가 아니다. 전체 88개 QA나 기존 집중시험을 반복하거나 새 PASS 수로 합산하지 않았다.

추가 근거: [v30 로컬 검증](../FLOW_EVIDENCE_SUMMARY.md), [v31 승인 인계](../FLOW_EVIDENCE_SUMMARY.md), [v32 실제 HTTP 연결](../FLOW_EVIDENCE_SUMMARY.md). 이 문서는 로컬 발표 인계 자료이며 Drive 업로드·외부 전달 완료를 뜻하지 않는다.
