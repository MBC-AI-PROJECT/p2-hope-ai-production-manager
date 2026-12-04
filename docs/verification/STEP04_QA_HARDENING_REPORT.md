## 최신 상태 — STEP 04.1
T18 다섯 장비 변형을 독립 참조로 추가 검증하여 현재 QA54개 모두 PASS다. 최종78 methods/100 subtests PASS, failures/errors/skipped0. 상세는 STEP041_FINAL_CLOSURE_REPORT.md와 QA_ASSERTION_AUDIT.json을 참조한다.
아래 STEP04의 T18 REVIEW_REQUIRED는 당시의 정확한 역사적 판정이다. STEP04.1에서 기존 assertion을 유지하고 누락 범위를 보완했다.
독립 Allowlist 복사본은77 PASS/1 skip(X08 외부 Producer 원본 감사)이며 전체78 PASS와 구분한다.

# STEP 04 QA & Hardening Report
2026-12-04 / HOPE / 김형석 / HUMAN × CT × CODEX

## 결론
승인된 Verification 전용 QA·오류 수정·오프라인 회귀를 수행했다. 76 test methods PASS, failures=0, errors=0, skipped=0. Subtest 변형 95개 PASS. QA ID 54개는 53 PASS / 1 REVIEW_REQUIRED(T18) / 0 FAIL / 0 NOT_TESTED다. 운영 검증은 NOT_TESTED다.
Worktree: 10_VERIFICATION_AGENT, branch feature/ai-verification-agent, HEAD/base 290525d572d3b1d772cf35f416984629aa52fec4. Backend 참고 17b7b321f34accadadea7c224f43067bd6352c89 / OpenAPI V0.13-candidate, 운영 승인 아님.
새 Worktree/Branch, Stage/Commit/Push, API/DB/Agent 통합, LLM, 패키지 설치, WBS/Drive 변경 없음.

## Baseline과 실행
변경 전 62개 baseline PASS: evidence/20261204T074234570363Z-report.json.
최종 75개 PASS: evidence/20261204T075739385884Z-report.json 및 -tests.txt.
실행 명령:
```powershell
& 'python' -I -B agent-service/tests/verification/run_suite.py
```
테스트 실행 중 CLI main을 호출하여 Demo A~F를 모두 실행했다. 실제 외부 서비스 연결은 없다.
새 audit_support.py는 테스트 전용이다. 실제 Runtime 반환값, 메서드·subtest 판정, 호출 장부 delta를 observations.json에 연결한다. 최종 관측 Runtime 결과 261개, B18 Mock delta 합 124회. 이 수는 Demo 전용 합계와 다르다.

## 코드 검토 및 수정
| 발견 | 재현 / 원인 | 수정 / 검증 |
|---|---|---|
| V0.2 Backend 원본 오류 코드 소실 | H01/H03; 일반 내부 code만 작성 | backend_code 및 원본 응답 보존. T34 payment_snapshot_stale, HTTP UNAUTHORIZED, 미지 코드 assertion |
| V0.2 timeout의 결과 불명 처리 누락 | H04; 전용 예외 경로 없음 | UNKNOWN/REVIEW_REQUIRED, 새 key도 동일 Runtime에서 중복 Mock 차단 |
| 필수 Coverage 누락에도 PASS 가능 | H05; performed 목록 표시만 하고 전체 판정 미반영 | 필수 누락 시 REVIEW_REQUIRED, missing_checks와 NOT_TESTED 검사 표시 |
| 조기 바인딩 실패의 재검증 표시 누락 | H06; early return | revalidation REQUIRED, 호출 전 차단 |
| 승인 목록의 행을 해석하지 않고 ABSENT 표시 | H07 | 미해석 행 존재 시 UNKNOWN/REVIEW_REQUIRED, B21로 validation 상세 복원 금지 |
| Handoff 미수행 검사 누락 | H10; coverage 필드 전달 없음 | coverage/missing_checks 추가, 24개 원본 결과와 필드별 equality 검사 |
| 잘못된 합성 페이지 타입에서 예외 | H12; dict 가정 | 컨테이너·cursor·item 타입 및 scope 검사 후 불완전 판정 |
| 추가 Fixture의 출처 Hash 누락 | H13 | 독립 hardening_fixture_sha256을 내부 provenance에만 기록 |

기존 구조를 재작성하지 않았다. runtime.py / multi_target.py / 테스트 실행기의 한정 수정이다. 입력 bool/integer 구분, Enum/extra field, 고정 Manifest, 본문 정책 덮어쓰기 차단, 원본 불변, 승인/검증 분리, 실제 실행 비활성 경계를 재검토했다.
V0.2 Profile은 MappingProxyType으로 고정했다. 프로세스 코드 자체를 변경할 수 있는 공격자를 방어하는 서명/OS sandbox라고 주장하지 않는다.

## T34 세 경로
| Case | Fixture | Backend | Agent | 추가 assertion |
|---|---|---|---|---|
| A Backend 실패 | v2_h_snapshot_failed | failed / payment_snapshot_stale | FAIL | 원본 code가 issues와 Handoff에 보존 |
| B 최신 지급 참조 충돌 | v2_draft_snapshot | passed | REVIEW_REQUIRED | 실행 비활성 |
| C 승인된 불변 Invoice + 추가 지급 | v2_approved_invoice_new_payment | passed / VAL-SYNTHETIC-FIXED | PASS | 합성 승인 출처, 고정 validation, 실행 비활성 |
| C 별도 승인 연결 변조 | v2_h_approval_tampered | passed | FAIL | VER_APPROVAL_BINDING |

소스 근거: invoice_service.py:155의 payment_snapshot_stale, document_checks.py의 INVOICE handler 위임. 승인 요청 eligibility의 PAYMENT_SNAPSHOT_STALE HTTP code와 B18의 소문자 validation code를 혼동하지 않는다.
기존 STEP03 T34는 Case B만 증명했다. 기존 Fixture/기대값은 수정하지 않고 Case A 및 잘못된 승인 연결을 별도 Hardening Fixture로 추가했다.

## QA assertion 감사
QA_ASSERTION_AUDIT.json은 54개 ID마다 실제 파일·메서드·줄 번호·assertion 원문·공유 assertion helper·고정 기대값·관측 호출/차단 장부·실행 증거를 연결한다.
T18은 crew-day mismatch assertion만 있고 장비 일수/수량의 별도 변형이 부족하다. 이전 광범위 PASS를 REVIEW_REQUIRED로 정정했다. 실패한 업무 진단을 QA FAIL로 혼동하지 않는다.
T19는 독립 reference 파일의 고정 금액과 합성 관측값 비교이며 운영 금액 계산 검증이 아니다. X08은 원본 패키지 상태·7개 ID·Hash 보존이며 Producer 실행이 아니다. X10은 합성 과거 capability 시험이다.
기존 QA ID를 변경하거나 assertion을 약화하지 않았다.

## 추가 Hardening ID
| ID | 목적 | 결과 / 기존 QA 중복 |
|---|---|---|
| VER-H01 | Backend T34 원본 code 보존 | PASS / T34 보완 |
| VER-H02 | T34 B/C 및 승인 연결 변조 | PASS / T34, X09 |
| VER-H03 | HTTP·미지 오류·passed/errors 충돌 | PASS / T36, X03, X13 확장 |
| VER-H04 | V0.2 timeout 새 key 우회 | PASS / X07 확장 |
| VER-H05 | 필수 검사 미수행 | PASS / X02 확장 |
| VER-H06 | 조기 바인딩 실패 Handoff | PASS / T25 확장 |
| VER-H07 | 미해석 승인 행의 부재 오판 | PASS / X05 보완 |
| VER-H08 | bool/빈값/중첩타입/정책·실행 주입 | PASS / T04~06, T39 |
| VER-H09 | 불완전 Registry | PASS / T11~14 |
| VER-H10 | 24개 Handoff 전수 필드 비교 | PASS / 인계 검증 보강 |
| VER-H11 | AUTOMATION_ACTION 실행 차단 | PASS / T06 |
| VER-H12 | 잘못된 페이지 구조 | PASS / X05 확장 |
| VER-H13 | 추가 Fixture Hash provenance | PASS / 출처 연결 보강 |

## Demo 및 호출
A passed/PASS, B failed/FAIL, C passed/FAIL, D NOT_CALLED/REVIEW_REQUIRED, E-중복 passed/FAIL, E-Snapshot passed/REVIEW_REQUIRED, F UNKNOWN/REVIEW_REQUIRED.
Demo 각각의 입력 Fixture key, Backend 응답, Agent·Human 상태, blocking reasons, Handoff, 실측 ledger는 최종 report에 보존했다. 사람 승인 출처는 SYNTHETIC이며 결정 실행은 없다.
Demo 합계 B18 Mock 6회. 전체 테스트·Demo·Handoff에서 관측한 B18 Mock delta 124회. 실제 외부 호출·승인 요청·결정·업무 실행은 각각 0회. 모든 execution_enabled=false.
Audit hook denied event도 0건이다. 이는 관측된 Python 실행 범위이며 OS 수준 완전한 격리 보장이 아니다.

## Handoff 전수 검토
STEP03의 기존 24개 JSON을 읽고 최신 출력과 비교했다. 기존 오류 8개 조기 차단 결과에서 재검증 표시가 보완됐고, coverage/missing_checks가 추가됐다.
최신 H10은 24개 모두에서 원본 결과와 Backend·Agent·Human·provenance·checks·issues·blocking·actions equality, 미수행 검사, 실행 비활성, 권고 전용 action을 확인했다.
기존 기록은 변경하지 않았다. 차이 기록: evidence/step04-handoff-review.json.

## 원본 보호 및 보안
보호 대상 55개: STEP02 계약/Fixture/Manifest, STEP03 고정 참조, Producer 원본, 기존 실행 증거. 전후 Hash 불일치 0건. step04-protection-before.json / after.json.
Producer package REVIEW_REQUIRED와 P00~P06 원본을 유지했다. Git 소유권·safe.directory 우회 없음.
정적 import 검토에서 production HTTP/네트워크/DB/외부 프로세스 모듈 사용 0건. 지정 Secret 패턴 발견 0건, production 코드의 개인 절대 경로 0건. 환경파일·인증정보 파일은 열지 않았다.
Secret 검사는 제한된 패턴 검사다. 모든 비밀 부재를 증명하지 않는다. Raw 테스트 로그에는 로컬 경로가 있으므로 Commit 초안에서 제외한다.

## 실패 기록
074532: 신규 Hardening 연결 준비 및 Handoff 누락 실패/오류.
074602: 실제 진단 경로의 31개 실패, errors 0.
074801: malformed page 1 failure / 2 errors.
075145: 추가 Fixture provenance assertion 실패.
모두 새로운 timestamp 증거로 보존했다. 기대값을 바꿔 숨기지 않았다.
QA audit 작성 중 공유 run_case helper assertion을 직접 assertion과 함께 추적하도록 보완했다.

## 미검증 및 다음 단계
T18 장비·수량 별도 변형, 실제 Backend/Agent/DB/RAG, 운영 계약·권한, 영속/다중 Worker 멱등성은 미완료 또는 미검증이다. 선택적 LLM 설명은 P0에서 생략했으며 개발/호출하지 않았다.
STEP06 자동 진입 불가. HUMAN 검토와 별도 승인, T18 보완 또는 범위 수용, 운영 계약/통합 경계 합의가 필요하다. Commit Allowlist와 메시지는 초안만 준비했다.

## Final H14 correction
H14 reproduces UNKNOWN revalidation being displayed as false in Handoff. The correction preserves null for UNKNOWN and keeps execution_enabled=false. Red evidence: 20261204T075725832069Z; final green: 20261204T075739385884Z (76 methods, 95 subtests, 0 failures/errors/skips). Total runtime observations 262; measured Mock delta 125; Demo Mock count remains 6.
