# Handoff
출력 handoff_requests는 REVIEW_RECOMMENDATION이며 dispatch=false다. PM Orchestrator에 전달할 구조화된 후보일 뿐 실제 전송/배정이 아니다.
권고는 code, 설명, remediation, responsible_role, target context, blocking reasons와 provenance를 통해 해석한다.
대상 담당 후보: EMAIL Communication, ESTIMATE Estimator, INVOICE/PAYMENT Finance, PRODUCTION_PLAN Producer, CUSTOMER_RESPONSE Negotiator, CONTRACT Human, DELIVERY PM Orchestrator. Backend 장애/응답 계약은 Backend. 고객 협상/수정 조건 확장 시 Negotiator 포함.
Frontend는 Backend result, Agent diagnostic, Human approval, MOCK/SYNTHETIC provenance를 독립 표시해야 한다. 문서 PASS를 승인 배지로 표시하지 않는다. execution_enabled=false로 실행 버튼을 비활성화한다. UNKNOWN/NOT_TESTED/null을 PASS로 보정하지 않는다.
재사용된 동일 요청은 기존 결과를 반환하며 새 handoff를 중복 생성하지 않는다.

## STEP 03 진입 조건
HUMAN의 다음 단계 승인, 후보 계약/오류 taxonomy/승인 sidecar 연결 검토, 실제 계약과 내부 합성 Schema 차이 확인, 미구현 Workflow 및 QA 우선순위 합의가 필요하다.
D/E demo, T11~20/T26~35/T40, X04/05/08~12/14 확장은 별도 작업이다. 실제 연결/DB/LLM/Agent 통합은 별도 승인 없이는 여전히 금지한다.

## STEP 03 Handoff 구조 및 실제 예시
multi_target.handoff(result)는 다음 16개 필드를 독립 JSON으로 만든다:
verification_target, target_reference, backend_validation_result, diagnostic_status, human_approval_status, provenance, verification_checks, issues, evidence_refs, blocking_reasons, responsible_role_candidates, recommended_actions, revalidation_required, execution_enabled, limitations.
Backend wire Schema에 추가하지 않는다.
evidence/20261204T073159285501Z-target-handoffs.json: 8개 대상 × 정상/오류/검토 필요 = 24개 실제 Runtime 출력.
evidence/20261204T073159285501Z-handoffs.json: 여섯 Demo(Invoice 두 사례 포함)의 출력.
D: CUSTOMER_RESPONSE / REVIEW_REQUIRED / Negotiator / VER_CUSTOMER_REVIEW 및 미해결 조건 / 재검토 필요 / execution_enabled=false.
E: INVOICE / Backend passed / Agent FAIL 또는 REVIEW_REQUIRED / Finance / VER_PAYMENT_DUPLICATE 또는 VER_PAYMENT_SNAPSHOT / execution_enabled=false.
정상 결과도 담당 후보와 Human 검토 후보를 표시하며 실제 배정/전송/승인 버튼 활성화 근거가 아니다. Producer Human Review와 B20 Human Approval은 다른 상태다.

## STEP 04 진입 조건
HUMAN의 STEP 04 승인 후 범위를 확정한다. 운영 연결 전에는 공동 승인 계약, 실제 source/validation/approval 연결 및 권한 모델, B21 공식 페이지 구조, 영속 멱등성/다중 Worker 전략을 별도 검토해야 한다.
현재 자연어 주장 진단은 구조화된 고정 claim/reference 비교이며 일반 의미 추론이 아니다. 금액/단가/자원 검사는 고정 사례의 참조 비교이며 계산 엔진/전체 금융 규칙 검증이 아니다. 이러한 한계가 해소되기 전 운영 PASS로 승격하지 않는다.
본 STEP 03 종료 시 Commit/Push/실제 Integration 및 STEP 04는 수행하지 않았다.

## STEP 04 전수 감사
기존 STEP03 24개 JSON은 변경하지 않았다. 최종 24개는 20261204T075739385884Z-target-handoffs.json에 저장했다.
H10에서 각 Handoff를 실제 Runtime 반환값과 필드별 비교했다. backend 오류 code, 진단, 사람 승인/출처, provenance, checks, issues, blocking reasons, actions를 보존하며 execution_enabled=false다.
coverage와 missing_checks를 추가했다. 조기 바인딩 실패는 revalidation_required=true로 정정했다. 담당 후보·actions는 검토 권고이고 실제 배정/실행 명령은 없다.
Backend 오류 원본 보존은 T34 H01과 HTTP/미지 오류 H03에서 추가 확인했다. AUTOMATION_ACTION 미지원 H11도 통과했다.
STEP06 진입은 HUMAN 승인과 T18 미완료 범위 검토 후 결정한다. STEP05 LLM 설명은 P0 생략·미구현 상태다.

STEP04 H14: revalidation UNKNOWN remains null in Handoff; it is not false. Final 76 methods PASS / 95 subtests. No automatic retry or execution.
