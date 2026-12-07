# STEP02-C.1 QA Traceability

2026-12-07. 실제 증거: ../evidence/step02c1_results_20261207.json.
test_review_lifecycle.ReviewLifecycleTests의 각 method를 신규 1건으로 집계한다.
기존 NEG-T01~T42 번호·기대값·목적은 수정하거나 대체하지 않는다.

| ID | 실제 검증 범위 | 결과 |
|---|---|---|
| R01 | 최초 분석 current pending | PASS |
| R02 | 동일 Context 최초 Review 저장 | PASS |
| R03 | current projection에 accepted_for_analysis 및 false 권한 반영 | PASS |
| R04 | 분석 원본 전체 객체 불변 | PASS |
| R05 | 같은/다른 key의 동일 Review 재제출, 동일 receipt/1행 | PASS |
| R06 | 동일 Review ID/version 다른 내용 차단 | PASS |
| R07 | 이전 Context Review 및 새 Trace로 바꾼 옛 Binding 차단 | PASS |
| R08 | 새 분석/Context에 결합된 새 Review 저장 | PASS |
| R09 | 다른 Project/Analysis/run/request/revision 차단 | PASS |
| R10 | binding_hash·subject·정책 근거·ruleset 변조 차단 | PASS |
| R11 | 동시 중복/충돌 및 1행 보존 | PASS |
| R12 | 실제 별도 Python 프로세스 재시작 후 current 조회 | PASS |
| R13 | commit 전 저장 오류 rollback·정상 결과 차단 | PASS |
| R14 | commit 후 실제 프로세스 종료 및 duplicate 복구 | PASS |
| R15 | pending→accepted·재제출이 기존 Handoff를 생성/갱신하지 않음 | PASS |
| R16 | anchor 누락·운영 주장·승인 근거 불일치 차단 | PASS |
| R17 | allowlist 없는 자기선언 accepted 및 agent origin/잘못된 authority 차단 | PASS |
| R18 | 기존 DDL DB migration·반복 적용·기존 전체 테이블 및 원본 조회 보존 | PASS |

R15는 기존 합성 Handoff 행을 보존하고 추가 생성이 없음을 검사한다.
아직 없는 Handoff Builder/Dispatcher를 통한 proposal 생성·전달 중복 방지는 NOT_TESTED다.
R16/R17은 운영 승인 성공이나 실제 사용자 인증 성공을 의미하지 않는다.

| 추가 ID | 실제 검증 | 결과 |
|---|---|---|
| S01 | 과거 Analysis duplicate가 최신 분석/Review를 되돌리지 않음 | PASS |
| S02 | Context 변경이 lock을 먼저 얻은 경쟁에서 stale Review 차단 | PASS |
| S03 | Review key 동일·다른 내용 충돌 | PASS |
| S04 | pending 다음 version, 과거 receipt replay, final 변경/새 ID 차단 | PASS |
| S05 | 같은 시각/과거 Context 최신성 불명확 중단 | PASS |
| S06 | 새 코드의 legacy Journal writer가 현재성 무효화 | PASS |
| S07 | append-only UPDATE/DELETE 방지 | PASS |
| S08 | 실제 두 Python 프로세스 동시 제출 1회 저장 | PASS |
| S09 | migration 중 실패 시 DDL rollback 및 재시도 | PASS |
| S10 | Review commit 전 실제 프로세스 종료 및 재시도 | PASS |
| S11 | pending 뒤 새 ID 및 같은 ID의 Binding 변경 차단 | PASS |
| S12 | 두 신규 Analysis가 동일 current CAS를 경쟁할 때 하나만 확정 | PASS |
| S13 | 저장 Review payload 변조 시 조회/재생 차단 | PASS |
| S14 | 다른 내용의 첫 Review 동시 제출 충돌 | PASS |
| S15 | Review가 lock을 먼저 얻은 경쟁에서 새 Context는 pending | PASS |
| S16 | 확장 hook 없는 구버전 SQL writer 저장 감지 | PASS |
| S17 | 같은 Project 안에서 current 포인터 과거로 변경 시 차단 | PASS |
| S18 | Review commit 후 응답 예외는 acknowledgement_unknown, 재시도 복구 | PASS |
| S19 | Analysis commit 후 응답 예외도 acknowledgement_unknown | PASS |
| S20 | Schema가 허용하는 소문자 RFC3339 시각 | PASS |
| S21 | microsecond 미만 시각 역행 차단 | PASS |
| S22 | INSERT OR REPLACE로 append-only 기록 교체 금지 | PASS |

## 집계

Foundation 95/95, Engine 32/32, JCS 19/19, 신규 Review 40/40.
합계 186 PASS, FAIL/ERROR/SKIP=0/0/0.
전체 unittest discovery 167/167 별도 재실행 PASS(JCS 19건은 별도 위치).
167 재실행은 신규 186건에 추가 합산하지 않는다. pip check 종료 코드 0.
기존 저수준 preflight 두 현상은 그대로 재현되며 방어가 제거되지 않았음을 별도로 기록했다.
새 API 해결 증거는 step02c1_reproduction_20261207_v2.json이다.

## NOT_TESTED / REVIEW_REQUIRED

전체 Workflow·CLI·A~H 전체 통합 Demo·NEG-T01~T42 전체 업무 QA·최종 Handoff Builder/Mock PM 전달은 NOT_TESTED.
운영 TrustAnchor·MASTER V0.3 Hash 기준은 REVIEW_REQUIRED.
실제 사람 인증·Backend/LLM 연동·실운영 migration·팀 독립 재현은 NOT_TESTED.
