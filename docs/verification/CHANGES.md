# Changes
## 2026-12-04 STEP 02 V0.1
- 고정 main base에서 feature/ai-verification-agent worktree 생성.
- 표준 라이브러리 기반 독립 Runtime, Schema, Manifest pin, 합성 B18 adapter, Evidence/approval gate, ledger, CLI 구현.
- 공식 참조 사본은 지정 Backend commit에서 byte 그대로 복사. 원본은 변경하지 않음.
- 핵심 QA 및 timeout 새 키 차단, 고정 Invoice validation, Schema 결과/Manifest 변조, CLI 경계 테스트 추가.
- 최종 확인 전 기준 39 unittest 메서드 PASS. 전체 54 QA 완료를 뜻하지 않음.

## 오류 및 해결 기록
1. py launcher는 설치 Python을 찾지 못했고 기존 venv 실행은 기반 Python 접근 오류. 패키지 설치 없이 기존 Python312 직접 실행을 승인된 sandbox escalation으로 수행.
2. PowerShell stdin의 한국어 절대 경로 인코딩 문제로 reference provisioning 실패. cwd 기반 ASCII Python 스크립트로 해결.
3. 사용자 입력 256KB 제한이 큰 공식 OpenAPI에도 적용되어 실패. SHA로 검증하는 고정 참조에만 4MB 제한을 적용; 사용자 한도 유지.
4. timeout 후 새 키 재호출, 실패 Document Gate 표시, 승인 Invoice 중복 eligibility를 red 테스트로 발견하고 수정.
5. 요청 context provenance 및 장애 담당 설명을 보완.
red.txt, green-first/second/third.txt, boundaries-red.txt, trace-red.txt와 timestamp 실행 기록을 보존한다. 실패 기록을 삭제하거나 성공 기록으로 덮어쓰지 않았다.

## 최종 확인 — 2026-12-04 16:15 KST
최종 테스트: evidence/20261204T071542982640Z-report.json / tests.txt, 39 methods, failures=0, errors=0, skipped=0. Audit hook 차단 이벤트 0, 관측 외부 호출/승인 결정/업무 실행 0. source_immutable=true.
QA_MATRIX.json 파싱 및 54행 확인: 제한된 범위 PASS 26, NOT_TESTED 28. 공식 참조 사본 2개는 pinned Git object와 byte 일치.
새 Worktree HEAD는 지정 base이고 tracked diff 없음. 모든 추가 파일은 허용된 네 경로의 untracked 상태이며 stage/commit하지 않았다. git diff --check는 tracked 변경만 검사하므로 untracked 전체 lint 성공으로 해석하지 않는다.
기존 공백 폴더는 항목 0개로 보존. 기존 Communication 저장소 최종 status 조회는 CodexSandboxOffline 소유권 오류로 실패하여 해당 작업을 중단했다. safe.directory/소유권/권한 설정을 변경하지 않았다. 따라서 기존 저장소의 최종 tracked/untracked 상태 재확인은 NOT_VERIFIED다. 그 저장소 파일을 삭제/이동/수정/stage하지 않았다.
원격 최신성 미확인. 사용자 지정 고정 base 사용. 최종 문서 기록 중 Windows 명령 길이 제한이 발생했고 QA 내용을 분할 저장한 후 JSON 파싱으로 완전성을 확인했다.

## 2026-12-04 STEP 03 V0.2
변경: runtime.py, run_verification_offline.py, test_trace_cli.py, run_suite.py 및 Verification 문서.
추가: multi_target.py, pins_v02.py, fixtures/multi_target_v02.json, references/diagnostic_reference_v02.json, references/manifest_v02.json, test_multi_target.py, timestamp 실행/인계 증거.
결정: 기존 합성 Fixture/Manifest/Schema를 수정하지 않고 별도 V0.2 bank를 사용한다. 상세 facts는 pin된 참조에서만 공급한다. 독립 기대 금액과 비교하며 공식 계산 엔진을 구현하지 않는다.
기존 39개 테스트 먼저 재현 PASS. Demo D/E 미구현만 기대하던 기존 테스트는 승인된 기능 확장에 맞춰 IMPLEMENTED/실행 비활성/비PASS 검사로 강화했다. 수정 전 테스트 소스는 evidence/step02-test_trace_cli-preserved.txt에 보존. QA 원본도 step02-QA_MATRIX-preserved.*에 보존했다.
새 테스트가 발견한 오류:
1. V0.2 entry point 미구현: red 증거 072254.
2. 신규 합성 pending 필드 실수: 지급 status와 B19 approval_status를 혼용. local OpenAPI 확인 후 신규 Fixture만 수정.
3. 고객 응답 estimate version/hash 연결 누락: red 072939에서 발견 후 수정.
4. 중복 check_id의 PASS/FAIL 혼재: red 073102에서 발견 후 가장 강한 결과를 단일 집계.
실패 로그와 기존 성공 로그는 덮어쓰지 않았다.
최종 62 methods PASS, failures/errors/skipped 0. 54개 QA ID의 명시한 합성 범위 PASS이며 공식 운영 QA 전체 동등성은 주장하지 않는다.
외부 호출/승인/업무 실행 0; 여섯 Demo B18 Mock 실측 6. 모든 결과 MOCK/SYNTHETIC. Commit/Push/Merge/STEP04 없음.

## 2026-12-04 STEP 04 QA / Hardening
Baseline 62 PASS 재현 후 전용 코드 검토 및 실패 재현을 수행했다. 최종 76 methods PASS, failures/errors/skipped 0, subtest 95개 PASS.
수정: runtime.py(coverage/cache/최종 검사 표시), multi_target.py(오류 code·timeout·승인목록·pagination·Handoff·추가 출처), run_suite.py(메서드/subtest/호출 계측).
추가: test_hardening.py(H01~H14), audit_support.py, hardening_v03.json, pins_hardening.py, QA_ASSERTION_AUDIT.json, STEP04_QA_HARDENING_REPORT.md, COMMIT_PREPARATION.md 및 새 timestamp 증거.
기존 assertion/기대값과 원본 Fixture·Manifest·참조는 변경하지 않았다. 55개 보호 파일 Hash 불일치 0.
T34 세 범위를 분리했고, T18의 불충분한 장비/수량 변형을 REVIEW_REQUIRED로 정정했다. 현행 QA 53 PASS / 1 REVIEW_REQUIRED.
Secret 지정 패턴 발견 0, 위험 production import 발견 0. 실제 외부 호출/승인/업무 실행 0. 전체 관측 Mock124, Demo만 Mock6.
실패 로그를 삭제하지 않았다. Stage/Commit/Push 및 STEP05/06·실제 통합은 실행하지 않았다.

STEP04 H14: revalidation UNKNOWN remains null in Handoff; it is not false. Final 76 methods PASS / 95 subtests. No automatic retry or execution.

## 2026-12-04 STEP 04.1 — T18 closure
Baseline76 PASS를 먼저 재현했다. 기존 인력 일수 assertion을 유지하며 독립 합성 장비 변형5개를 추가했다.
장비 일수/수량 불일치는 FAIL, 정상 및 승인된 준비·반납 포함 대여기간은 PASS, 기준 부족은 REVIEW_REQUIRED다.
수정: multi_target.py의 pin된 T18 loader 및 한정 resource reference 선택/비교.
추가: t18_closure.json, equipment_t18.json, manifest_t18.json, pins_t18.py, test_t18_closure.py.
최종78 methods PASS/100 subtests PASS/failures0/errors0/skipped0. QA54 PASS, Hardening14 PASS. T18을 REVIEW_REQUIRED에서 PASS로 갱신했다.
독립 Allowlist 복사본은77 PASS/1 skip(X08 외부 원본 감사). 다른 Agent 코드를 복사하지 않았고 원격 Clone은 하지 않았다.
기존 inventory124 중 허용된 source 수정1, 나머지123 Hash 동일; 기존55 보호대상도 일치.
외부 호출/승인/업무 실행0. 계산 엔진/LLM/실제 Integration 없음. Stage/Commit/Push 없음.

## STEP06 authorization and pre-commit review
HUMAN approved selective Stage/Commit and normal Push only to feature/ai-verification-agent. Pre-commit baseline78 methods/100 subtests PASS; QA54/Hardening14 verified. STEP05 LLM explanation omitted. Only X08 skip in an isolated package is accepted. See STEP06_PRECOMMIT_REVIEW.md. Publication outcomes will be local post-commit records; no claim of Push or Drive completion is made here.

STEP06 packaging correction: core.autocrlf would alter pinned bytes in the Git index/checkout. Added agent-service/verification/.gitattributes with * -text, scoped only to Verification. Original fixture bytes and personal Git configuration are unchanged. Final candidate count58 (prior56 + review + attributes). A staged-byte reproduction is required before commit.
