# STEP 02-A 구현 계획 — V0.2 계승

날짜 2026-12-04, Task AI-05. 사용자 STEP 02-A 및 재개 지시 승인 범위. Commit 없이 수행.

기준: SOURCE_HANDOVER_20261204/01_NEGOTIATOR_DESIGN_V0.2.md. 인계 원문은 수정하거나 Commit 대상으로 포함하지 않는다. 최초 개발 지시서는 추출 텍스트이며 최초 바이트 동일성을 주장하지 않는다.

## 책임과 실행 순서

1. 감사 기준 Reference 4건 원본 SHA 대조, MASTER 로컬 snapshot 대조. 과거 승인 기록 없는 TrustAnchor를 생성하지 않는다.
2. Schema 담당: 모든 내부 객체·8종 supporting·공식 payload 대응 및 원격 조회 금지. validate(name,value), validate_backend(operation_id,payload).
3. Canonical 담당: strict_loads, canonical_hash(purpose,payload), request_hash, record_hash 및 외부 신뢰 기준 Reference 검사. 일반 JSON 정렬로 대체하지 않는다.
4. Journal 담당: 독립 sqlite 원자성·멱등성·경쟁·실패·재분석, 현재 실행 trace와 원분석 provenance 분리.
5. Context 담당: Schema 이후 ID·Revision·문서·페이지·근거·Review 결합 검증. missing은 REVIEW_REQUIRED, 변조/다른 project는 BLOCKED.
6. 각 담당 테스트를 먼저 실행하여 누락/실패 확인 후 구현·검증. 마지막 통합 테스트와 전체 검토 후 한국어 문서 기록.

각 담당은 지정 파일만 수정한다. 다른 Agent 구현과 환경은 사용하거나 변경하지 않는다. 기존 JCS 19건과 STEP 01-F 보고서를 보존한다.

## 검토 초점

- Manifest와 원본 동시 변조는 외부 pin으로 차단. 승인 ID 자동 생성 금지.
- pagination 완전성은 선언만 믿지 않고 terminal cursor 및 중복 페이지/레코드 검증.
- 원문 parse 시 중복 키, 숫자 범위, Unicode, 자원 제한; 금액과 RAG score 구분.
- Context 변경 시 동일 응답 재분석 가능하되 이전 Review 자동 재사용 불가.
- Journal Commit 이전 실패 및 Commit 이후 응답 유실 시 정상 Handoff 중복 방지.

## 미승인 사항의 처리

운영 TrustAnchor의 승인 기록은 미확보다. 실제 reference inventory와 synthetic 테스트 trust anchor를 분리한다. 실제 실행으로 승인되지 않은 manifest를 VERIFIED로 승격하지 않는다. MASTER 로컬 snapshot Hash 일치와 Drive 원본 바이트 검증은 구별한다. 고객 분류·전략·실제 Handoff 생성은 STEP 02-A 범위 밖이다.
