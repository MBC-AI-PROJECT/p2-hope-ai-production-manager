# Source Register

확인일 2026-12-04 KST. OBSERVED_SOURCE / STORED_EXECUTION_EVIDENCE / REPORTED_STATUS / PROPOSED / NOT_VERIFIED를 구분한다.

| Source | Version/commit | 분류 | 승인 상태 |
|---|---|---|---|
| 사용자 STEP02 지시 | 2026-12-04 | REPORTED_STATUS: 독립 구현 승인 | Worktree/오프라인 구현/테스트만 승인 |
| main 고정 base | 290525d572d3b1d772cf35f416984629aa52fec4 | OBSERVED_SOURCE: local Git object | 사용자가 지정한 base; 원격 최신성 보장 안 함 |
| Backend local Git object | 17b7b321f34accadadea7c224f43067bd6352c89 | OBSERVED_SOURCE | 독립 Mock 참고 |
| OpenAPI | V0.13-candidate | OBSERVED_SOURCE: commit의 docs/openapi-v0.13-candidate.json | candidate; 운영 공동 승인 아님 |
| Invoice EXPECTED | V0.1 | OBSERVED_SOURCE: commit의 docs/invoice-workflow-expected.json | 참고; 승인 증거 없음 |
| MASTER QA 40 | V0.1 사용자 메시지의 CT 제공 목록 | REPORTED_STATUS | 전체 MASTER 원문 확보 주장하지 않음 |
| 실행 report/tests | evidence 디렉터리 timestamp | STORED_EXECUTION_EVIDENCE | SYNTHETIC 실행만 증명 |
| 추가 Workflow/QA | QA_MATRIX | PROPOSED / NOT_TESTED | 후속 승인 필요 |

OpenAPI SHA256: 3671afcaf8bcd818d7d6f969d1b34bc5041d72e99dc0edf13f98a747d762820b
Invoice EXPECTED SHA256: be030423c4391c908c43f66f686a05cebd809fdad889f0e34ec9fdc3ae6e0d2f
개별 Fixture/Registry/Schema hash 및 원문 URL은 agent-service/verification/references/manifest.json에 기록했다. 계약 사본은 local Git에서 읽었으며 Drive 문서를 최신으로 재조회했다는 뜻이 아니다.
RULE_VERSION 출처: Backend document_checks.py:16, p2-document-validation-v1. 런타임 Backend가 이를 반환/사용했는지는 NOT_VERIFIED다.
CT 원격 기준점과 local object는 구분한다. 원격 최신성은 확인하지 못하므로 사용자 지정 고정 base를 사용했다. 기존 Agent 공급 및 실제 API 지원 실행은 NOT_TESTED다.

## 최종 확인 — 2026-12-04 16:15 KST
최종 테스트: evidence/20261204T071542982640Z-report.json / tests.txt, 39 methods, failures=0, errors=0, skipped=0. Audit hook 차단 이벤트 0, 관측 외부 호출/승인 결정/업무 실행 0. source_immutable=true.
QA_MATRIX.json 파싱 및 54행 확인: 제한된 범위 PASS 26, NOT_TESTED 28. 공식 참조 사본 2개는 pinned Git object와 byte 일치.
새 Worktree HEAD는 지정 base이고 tracked diff 없음. 모든 추가 파일은 허용된 네 경로의 untracked 상태이며 stage/commit하지 않았다. git diff --check는 tracked 변경만 검사하므로 untracked 전체 lint 성공으로 해석하지 않는다.
기존 공백 폴더는 항목 0개로 보존. 기존 Communication 저장소 최종 status 조회는 CodexSandboxOffline 소유권 오류로 실패하여 해당 작업을 중단했다. safe.directory/소유권/권한 설정을 변경하지 않았다. 따라서 기존 저장소의 최종 tracked/untracked 상태 재확인은 NOT_VERIFIED다. 그 저장소 파일을 삭제/이동/수정/stage하지 않았다.
원격 최신성 미확인. 사용자 지정 고정 base 사용. 최종 문서 기록 중 Windows 명령 길이 제한이 발생했고 QA 내용을 분할 저장한 후 JSON 파싱으로 완전성을 확인했다.

## STEP 03 Source Register 보완 — 2026-12-04 KST
- OBSERVED_SOURCE: 기존 Worktree branch feature/ai-verification-agent / HEAD 290525d572d3b1d772cf35f416984629aa52fec4 확인. 새 branch/worktree 생성 없음.
- OBSERVED_SOURCE: STEP02 QA 파일 54행 중 PASS 26, NOT_TESTED 28을 실제 JSON 파싱으로 확인.
- STORED_EXECUTION_EVIDENCE: 20261204T072131278902Z baseline 39개 PASS; 20261204T073159285501Z V0.2 62개 PASS. 두 결과는 별도 보존.
- OBSERVED_SOURCE: Producer 원본 파일은 ../06_PRODUCER_AGENT/agent-service/producer_references/producer-original.json을 읽기만 했다. SHA256 a03b7e48fcf87d3eb6fc52c83e9325e6efca10b72239af0b40c7b9304b4c3f04. package_metadata.status=REVIEW_REQUIRED, scenarios P00~P06 7개. 원본 Runtime/Agent는 실행하거나 복사하지 않았다. 패키지 review 상태를 각 scenario의 별도 실행 판정으로 위조하지 않는다.
- SYNTHETIC: multi_target_v02.json 및 diagnostic_reference_v02.json은 독립 합성 자료다. 버전/파일 hash는 references/manifest_v02.json에 기록; 기존 공식 사본의 승인 상태는 계속 candidate.
- STORED_EXECUTION_EVIDENCE: 기존 Fixture/계약 JSON/pins 파일을 baseline hash와 비교한 보호 테스트 통과. Producer 원본은 테스트 전후 byte 동일.
- NOT_VERIFIED: 원격 최신성, 실제 운영 validation/권한/승인/DB 상태. 기존 저장소 소유권 오류 조회는 재시도하거나 설정을 변경하지 않았다.

## STEP 04 최신 증거
OBSERVED_SOURCE: 동일 Branch/HEAD 유지. git show/grep은 Verification Worktree의 local object에서 pinned Backend만 읽었다. 소유권 우회·remote 접근 없음.
T34 원문: backend/api/invoice_service.py:155@17b7b321f34accadadea7c224f43067bd6352c89, document_checks INVOICE 위임, approval_service.py:61의 별도 HTTP 오류.
STORED_EXECUTION_EVIDENCE: baseline 20261204T074234570363Z (62 PASS), final 20261204T075739385884Z (76 PASS, 95 subtest, skip0).
OBSERVED_SOURCE: 원본 보호 55개 Hash 불일치 0. 기존 실행 증거 포함. step04-protection-before/after.json.
QA_ASSERTION_AUDIT.json의 54개 ID는 53 PASS / T18 REVIEW_REQUIRED로 정정했다. 기존 STEP03 54 PASS 기록은 역사적 보고이며 현행 판정이 아니다.
Hardening Fixture는 SYNTHETIC, pins_hardening.py로 Hash 고정. 계약 후보를 운영 승인으로 승격하지 않았다.
NOT_VERIFIED: 실제 Backend/DB/Agent/운영 권한, 원격 최신성, 영속/다중 Worker 보장.
