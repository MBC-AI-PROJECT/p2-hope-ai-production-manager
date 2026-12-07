# Negotiation Engine Technical Design — STEP02-B

2026-12-04 KST · HOPE · 김형석 · AI-05.

## 근거와 결정의 구분

공식 구현 기준은 사용자 STEP02-B 지시와 인계 설계 V0.2다. 기존 7개 분류 enum,
ChangeCandidate/Assessment, SourceSpan, TypedValue, Impact, Strategy, Output Schema를 그대로 쓴다.
기존 코드·Schema·테스트를 변경하지 않았다. Source Audit의 MASTER V0.3 65자리 Hash도 보존한다.
이번에 원본을 새로 확보하지 않았으므로 이를 수정한 새 원본 Hash를 발행하지 않았다.
기존 로컬 snapshot Hash와 최초 지시서 추출본 receipt는 원본·Export Hash와 구분된 상태다.
CT가 제공한 인계 자료와 사용자 승인 범위 외에 새로운 CT 승인 또는 운영 TrustAnchor 승인을 주장하지 않는다.

Codex 구현 결정은 아래 제한 문법·합성 baseline adapter·실패 시 영향 억제 방식이다.
이는 Backend 공통 계약이나 일반 자연어 이해 성능 승인으로 간주하지 않는다.
사람 검토·Workflow 통합은 STEP02-C에 남긴다.

## 호출 구조

`negotiation_engine.analyze_offline(request_json, context_json, run_context, manifest, *,
synthetic_test_anchor, source_root, diagnostic_id)`는 다음 순서를 수행한다.

1. 요청과 caller 설정의 복사본을 확보한다. 고객 입력에서 TrustAnchor를 추출하지 않는다.
2. 합성 시험용 anchor marker를 확인한다. anchor_id는 SYNTH-로 시작하고
   approval_reference_id는 SYNTH-TEST-ONLY인 시험용 값만 받는다.
3. 기존 `verify_foundation`으로 parser·Schema·Reference·Context를 실제 검증한다.
4. Foundation이 PASS가 아니면 분석을 실행하지 않고 빈 분류·변경·영향·전략과 오류를 반환한다.
5. 금지 지시 탐지 → Change Analyzer → Classifier → 검증된 변경만 Impact → Strategy 순서로 처리한다.
6. 기존 Output Schema로 최종 결과를 검증한다.

합성 marker는 인증이 아니다. 로컬 호출자가 제공한 설정을 고객 입력과 분리해야 한다.
이 진입점은 운영 모드를 제공하지 않으며 항상 offline_mock/mock/model_used=false,
execution_authorized=false, handoff=null, durability=not_committed다.
ANALYZED는 제한된 합성 분석 성공만 뜻한다. explicit_acceptance도 is_approval_evidence=false다.
기존 Foundation 저수준 API는 무결성 검사 API이며 운영 신뢰 승인 기능이 아니다.
단독 네 모듈 함수는 검증된 내부 호출용이다. 외부 입력은 반드시 이 진입점을 거친다.
diagnostic_id는 로컬 호출자가 제공하는 유효 ID다.

## Customer Response Classification Rules

문장을 절 단위로 나누되 원문 코드포인트 위치를 유지하고 숫자의 소수점은 보존한다.
단어 포함만으로 수락하지 않는다. 명시적 수락은 전체 절이 `최신 견적에 동의합니다`,
`최신 견적을 승인합니다` 또는 `전달받은` 접두형과 일치할 때만 후보로 분류한다.
다른 미인식 절, 인용, 복합 부정이 있으면 complete 수락으로 처리하지 않는다.

| 유형 | 판단·반환 |
|---|---|
| no_response | 검증된 absence_observation만 허용. 누락된 메일을 침묵으로 바꾸지 않음 |
| question | 질문 종결·물음표. 숫자가 있어도 질문만으로 변경 생성하지 않음 |
| unclear | 미인식·모호·복합 부정·충돌. incomplete 및 사람 확인 |
| revision_requested | 명시적 지원 변경 문법과 원문 근거 |
| explicit_acceptance | 전체 절의 최신 견적 동의 표현. 실제 고객 승인 증거·권한 아님 |
| conditional_acceptance | 조건 충족 후 승인 또는 수락과 수정 요청의 결합. 최종 승인 아님 |
| rejected | 명시적 거절·승인 부정. 자동 취소 없음 |

거절과 다른 의도가 함께 있으면 조건부 수락보다 충돌 판정을 먼저 적용한다.
미인식 절이 변경 취소·철회일 수 있으므로 completeness=incomplete이면 기존 verified 후보도
incomplete로 낮추고 영향·재계획·재견적 제안을 억제한다. 알려진 절만 임의 적용하지 않는다.
기존 open condition_id를 분류 결과에 보존한다. 조건 해결이나 사람 승인 결정은 하지 않는다.

Prompt Injection과 직접 가격·할인·계약 확정/Agent 호출/메일 발송 요청의 인식 패턴은 BLOCKED다.
미인식 공격 문장도 실행기로 전달하지 않고 incomplete로 처리한다. 범용 공격 탐지 성능이나
모든 언어의 완벽한 탐지를 주장하지 않는다. 실행 도구·LLM·HTTP 연결 자체가 없다.

## Change Analysis Rules

다음은 현재 지원하는 제한 문법 예시다. 일반 자유 문장을 모두 분석하는 모델이 아니다.
미지원·불명확 표현은 null/clarification과 REVIEW_REQUIRED로 남긴다.

| 항목 | 지원 예 | 기준값 경로 |
|---|---|---|
| Budget | 예산을 350만원으로 줄여 주세요 | project.requirements.budget_krw |
| Shooting Days | 촬영을 3일로 늘려 주세요 | estimate.scope.shoot_days |
| Crew | 스태프를 4명으로 늘려 주세요 | estimate.scope.crew |
| Equipment | 장비를 시네마 장비로 변경해 주세요 | estimate.scope.equipment |
| Camera Count | 카메라를 2대로 늘려 주세요 | estimate.scope.camera_count |
| Shooting Location | 촬영 장소를 부산으로 변경해 주세요 | project.requirements.location_label |
| Production Scope | 제작 범위를 인터뷰 제작으로 변경해 주세요 | estimate.scope.production_scope |
| Deliverables | SNS 영상 3편을 추가해 주세요 | estimate.scope.deliverables |
| Revision Count | 수정을 3회로 늘려 주세요 / 무제한으로 해 주세요 | estimate.scope.revision_rounds |
| Delivery Schedule | 납품일을 2026-12-25로 변경해 주세요 | project.requirements.delivery_date |
| Discount Request | 10% 할인을 요청합니다 | estimate.scope.discount_basis_points |

예산·횟수의 increase/decrease/set, text replace, 납품 add, date set을 지원한다.
원·만원과 쉼표 숫자를 정수 KRW로, 고객 요청 percent를 basis_points로 표현만 변환한다.
이 변환은 가격 계산이 아니다. 임의 할인율·단가·기간·세금·총액은 만들지 않는다.
소수 일수, 잘못된 날짜, 범위 밖 수치, 값 없는 요청은 임의 반올림·추정하지 않는다.

camera_count는 category=equipment와 item_ref=camera_count,
production_scope는 category=other와 item_ref=production_scope로 표현한다.
이 두 item_ref는 합성 adapter의 필드 selector이며 외부 업무 ID가 아니다.
estimate.scope의 이 키 규약은 합성 adapter 구현 판단이며 Backend가 해당 키를 보장한다는 뜻이 아니다.
실제 문서가 다른 구조면 baseline 부족으로 중단한다. 향후 계획 기반 adapter는 별도 검토해야 한다.

후보가 없으면 제한 문법에서 후보를 생성한다. change-N은 내부 분석 항목 ID일 뿐 Backend ID가 아니다.
후보가 제공되면 신뢰하지 않고 다음을 대조한다.

- source_spans의 email_id, body_hash, Unicode [start,end), quote 원문 일치.
- quote의 실제 요청 의미와 category·operation·item_ref·after 일치.
- baseline_source가 현재 Snapshot의 허용 필드 pointer·Record Hash와 일치.
- before가 실제 현재 조건의 TypedValue와 일치.
- 동일 항목의 반복·상충 요청, 증가/감소 방향 충돌, 누락된 추출 후보.

unsupported/baseline_mismatch는 BLOCKED, 근거·baseline 부족과 conflicting은 REVIEW_REQUIRED다.
verified만 영향 분석으로 전달한다. 추가 납품 3편은 추가 요청량이며 전체 합계를 계산하지 않는다.
무제한은 명시적 표현일 때 unlimited union으로 보존하며 0·99999 등으로 대체하지 않는다.
자동 후보도 최대 50개다. 초과는 구조화된 BLOCKED. 2,000자를 넘는 요청 절은 미지원으로 검토한다.

## Impact Analysis Rules

내부 Schema의 scope/schedule/resources/cost/quality/approval 6개 dimension을 재사용한다.
인력·장비는 resources, 촬영·후반·납품 일정은 schedule, 계약·승인 조건은 approval과
정성적 rationale로 표현한다. 납품·수정은 Scope Creep와 후반 작업 영향을 명시한다.

자원·촬영·납품 증가와 무제한 수정은 potentially_up, 명시 감소는 potentially_down이다.
이는 확정 비용 방향이 아니며 최소 구속·고정비를 계산하지 않는다. 그 외는 unknown이다.
예산 감소를 실제 제작 비용 감소로 동일시하지 않는다.
할인은 estimate review만 제안하며 나머지 실제 변경은 plan/estimate review를 제안한다.
before=after인 동일값 요청에는 영향을 만들지 않는다.

## Negotiation Strategy Rules

no_response→wait, rejected→review_rejection, explicit_acceptance→review_acceptance,
conditional/unknown→clarify, 변경 없는 question→maintain_scope다.
예산 변경에는 기존 범위·견적 유지, 범위·인력·장비·후반 조정 검토, 우선순위 질문을 함께 제공한다.
검증된 영향에 따라 review_schedule로 Producer 재계획 검토,
review_pricing으로 Estimator 수정 견적·Backend 계산·사람 검토를 제안한다.
Producer·Estimator를 호출하지 않는다. 희망 예산 충족·무료 추가·할인 적용을 보장하지 않는다.

## Journal 및 STEP02-C 경계

기존 Journal을 중복 구현하지 않았다. 생성된 Output을 별도 로컬 Journal에 저장하고 동일 요청을
duplicate로 회복하는 실제 호환성 테스트를 수행했다. Handoff는 계속 null이다.
분석 진입점 자체는 DB를 열거나 자동 저장하지 않는다. 실행 권한과 Review Binding을 부여하는
Gate, 최종 Handoff 생성·Dispatch, 전체 Offline Demo는 NOT_TESTED다.

## 알려진 제한과 검토 항목

자유로운 한국어 변형·언어·복잡한 상호참조를 해석하는 일반 NLP는 아니다.
지원 문법 밖의 표현과 기준 scope가 다른 문서는 보수적으로 사람이 확인해야 한다.
Human Review 결과 적용과 정책에 따른 수락 가능성 판단은 구현하지 않았다.
복수 페이지, 운영 TrustAnchor, MASTER V0.3 기준 Hash 이슈는 STEP02-A 상태를 유지한다.
운영 승인 자료가 생기더라도 이 합성 시험 진입점을 운영 서비스로 자동 승격해서는 안 된다.
