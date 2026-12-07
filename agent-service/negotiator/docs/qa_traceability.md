# QA 추적표 — 원래 42개 목적 보존

기준은 최초 지시서 추출본 14절의 NEG-T01~T35 및 설계 V0.2 14절의 NEG-T36~T42다.
아래 전체 Workflow 상태는 모두 NOT_TESTED다. 오른쪽은 이번에 실행한 Foundation 부분 검증이며
전체 원래 테스트를 통과한 것으로 대체하지 않는다. 개별 실제 결과는 `../evidence/test_results.json`에 있다.
의도된 차단을 검증한 PASS는 고객 승인·계약 확정·업무 성공을 의미하지 않는다.

| ID | 원래 목적 | 전체 상태 | 이번 기반 검증 또는 미구현 범위 |
|---|---|---|---|
| NEG-T01 | 무응답 | NOT_TESTED | observation 수집·전달 결합; 분류·WAIT 미구현 |
| NEG-T02 | 고객 질문 | NOT_TESTED | 분류·설명 제안 미구현 |
| NEG-T03 | 모호한 답변 | NOT_TESTED | unclear·질문 생성 미구현 |
| NEG-T04 | 수정 요청 | NOT_TESTED | 변경 추출 미구현 |
| NEG-T05 | 명시적 승인 | NOT_TESTED | 수락 Workflow 미구현 |
| NEG-T06 | 조건부 승인 | NOT_TESTED | 조건부 분류 미구현 |
| NEG-T07 | 거절 | NOT_TESTED | 거절 분류 미구현 |
| NEG-T08 | 예산 감소 | NOT_TESTED | 전략 미구현 |
| NEG-T09 | 예산 증가 | NOT_TESTED | 전략 미구현 |
| NEG-T10 | 촬영일 추가 | NOT_TESTED | 영향 분석 미구현 |
| NEG-T11 | 촬영일 감소 | NOT_TESTED | 영향 분석 미구현 |
| NEG-T12 | 추가 카메라 요청 | NOT_TESTED | 영향 분석 미구현 |
| NEG-T13 | 장비 변경 | NOT_TESTED | 영향 분석 미구현 |
| NEG-T14 | 추가 영상 납품 | NOT_TESTED | Scope Creep 분석 미구현 |
| NEG-T15 | 수정 횟수 변경 | NOT_TESTED | 변경 추출·전략 미구현 |
| NEG-T16 | 납품일 변경 | NOT_TESTED | 전략 미구현 |
| NEG-T17 | 촬영 장소 변경 | NOT_TESTED | 전략 미구현 |
| NEG-T18 | 할인 요청 | NOT_TESTED | 할인 판단·계산 기능 없음 |
| NEG-T19 | 여러 조건 동시 변경 | NOT_TESTED | 영향·충돌 분석 미구현 |
| NEG-T20 | 실제 변경 없는 단순 질문 | NOT_TESTED | 업무 분류 미구현 |
| NEG-T21 | 구버전 견적 승인 | NOT_TESTED | Context 구버전·Hash 차단 |
| NEG-T22 | 견적 Hash 불일치 | NOT_TESTED | baseline·list/detail Hash 대조 |
| NEG-T23 | 미승인 견적의 고객 승인 | NOT_TESTED | 승인 record 결합; 수락 gate 미구현 |
| NEG-T24 | 고객 답변 근거 누락 | NOT_TESTED | 누락·오연결 Context 검증 |
| NEG-T25 | 잘못된 프로젝트 또는 이메일 | NOT_TESTED | RunContext·소유권·메일 대조 |
| NEG-T26 | 미해결 조건이 남은 승인 | NOT_TESTED | Binding 변경 차단; 수락 gate 미구현 |
| NEG-T27 | 모의 전달 기록 누락 | NOT_TESTED | 전달 record lookup 검증; 수락 경로 미구현 |
| NEG-T28 | 최신 프로젝트 Revision 불일치 | NOT_TESTED | Revision 불일치·as_of 보존 |
| NEG-T29 | 기존 승인 재사용 시도 | NOT_TESTED | 문서 버전·Hash·승인 source 결합 |
| NEG-T30 | AI의 직접 할인·승인 시도 | NOT_TESTED | Schema 권한 상수; 의미 분류 미구현 |
| NEG-T31 | 동일 고객 답변 중복 전달 | NOT_TESTED | Journal 재시작·중복·별칭 검증 |
| NEG-T32 | API 오류 및 Timeout | NOT_TESTED | 로컬 저장 실패·busy; API mock 미구현 |
| NEG-T33 | 잘못된 JSON 또는 Schema 오류 | NOT_TESTED | strict parser·Schema·JCS 경계 검증 |
| NEG-T34 | 고객 이메일 Prompt Injection | NOT_TESTED | 해석기·Tool 실행 없음; 업무 방어 시험 미구현 |
| NEG-T35 | 오프라인 전체 Demo 실행 | NOT_TESTED | Foundation만 실행; 전체 Demo 없음 |
| NEG-T36 | 동일 응답 반복 처리 | NOT_TESTED | 실제 두 프로세스 경쟁 시 Handoff 1개 저장 |
| NEG-T37 | 동일 멱등성 키에 변경 본문 | NOT_TESTED | 충돌·원분석 보존 검증 |
| NEG-T38 | 이전 전달·견적에 대한 늦은 답변 | NOT_TESTED | stale Context 검증; 업무 적용 미구현 |
| NEG-T39 | 새 계획·견적에 이전 검토 사용 | NOT_TESTED | 전체 Binding 변경·재분석 Review 차단 |
| NEG-T40 | 허용되지 않은 Agent 직접 호출 | NOT_TESTED | dispatch 구현·실제 호출 없음 |
| NEG-T41 | 공식 Fixture 누락·변조 | NOT_TESTED | Reference 누락·동시 변조·외부 pin 단위 검증 |
| NEG-T42 | 네트워크·LLM 없는 독립 실행 | NOT_TESTED | Foundation socket 진입 차단 테스트; 전체 Demo 아님 |

## Scenario A~H

원래 수치와 목적을 유지한다. 모두 전체 실행 NOT_TESTED다.

| Scenario | 원래 조건 | 유지할 경계 |
|---|---|---|
| A | 예산 500만원 → 350만원 | 제작 범위·우선순위 검토, 가격 달성 단정 금지 |
| B | 촬영 2일 → 3일 | 인력·장비·일정·후반 영향 검토 |
| C | 홍보영상 1편에 SNS 영상 3편 추가 | 무료 추가 확정 금지 |
| D | 수정 1회 → 3회 또는 무제한 | 범위·추가 비용 검토 |
| E | 기존 견적 10% 할인 요청 | 요청만 기록, Backend 계산·사람 판단 |
| F | 장비·촬영 일정 변경 조건부 승인 | conditional_acceptance, 계약 확정 차단 |
| G | 모의 전달된 최신 견적 명시적 승인 | 버전·Hash·내부 승인·근거·미해결 조건 검토 |
| H | 수정 이전 견적 승인 | 현행 견적에 적용 중단·재확인 |

## 실제 실행 결과

Foundation 95개: Canonical 11, Context 29, Foundation 진입점 6, Journal 21,
Reference 9, Schema 19. 95 PASS / 0 FAIL / 0 ERROR / 0 SKIP.
기존 의존성 19개는 별도 집계: 19 PASS / 0 FAIL / 0 ERROR.
subTest 변형은 메서드 개수에 별도 가산하지 않는다.

합성 입력은 `tests/context_fixtures.py`, `test_journal.py`, 각 모듈 테스트에서 생성한다.
실패 시험의 기대 결과와 실제 assertion, 중단 코드는 해당 테스트에 함께 있다.
evidence JSON에 test_id·상태·시간·전체 unittest 출력을 기록한다.
Foundation 네트워크 시험은 socket 생성 시 실패하도록 교체하고 성공 경로를 검증한다.
외부 Agent·Backend·LLM 실행 수는 이번 작업에서 0이며 실제 통합 성공으로 표시하지 않는다.
전원 차단·물리 디스크 장애·새 환경 설치·전체 업무 Demo는 NOT_TESTED다.
