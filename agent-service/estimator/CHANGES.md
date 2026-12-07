# Estimator Agent changes

## 2026.12.07 — STEP 06 Experiment Support

- 공식 참가자 카드 입력 대조 완료. 공동 인계 메모 대조는 CT의 확인 전달에 근거하며, 이 실행 세션에서 직접 재조회하지 않았다.
- Reference 17개 SHA-256 및 Estimator 파일 34개 SHA-256 일치 확인. 두 집합은 중복되며 제품 테스트 건수가 아니다.
- CARD A/B: UNSUPPORTED. CARD C: Static Fixture Match PASS / Runtime NOT_TESTED.
- 공통 Python Launcher 및 기존 Virtual Environment 실행 문제 발견. 환경 문제의 근본 원인은 NOT_DETERMINED.
- 기존 Estimator INDEPENDENT_COMPLETE 상태 유지. 실제 Backend 통합 및 Runtime 재검증 미실행.
- 기존 제품 코드, Fixture 및 Reference 변경 없음. 이번 변경은 문서 기록만 포함한다.
- 공유 가능한 개발일지 및 검증 요약: ../../docs/estimator-step06-review-20261207.md. 참가자 정답 및 민감한 로컬 실행 로그는 제외했다.

## V0.1 — 2026-12-04 (offline)

Repository CONTRIBUTING.md and AGENTS.md require development records; the PR template has a CHANGES section. No existing CHANGELOG/CHANGES file was found. This component-local log avoids modifying shared team files.

- Implement Estimator V0.1 and the Producer input adapter with explicit structured validation.
- Validate B13 rate references; use B14 initial and B15 revised estimate Mock workflows. Backend fixture amounts remain authoritative; the Agent does not calculate financial totals.
- Add Plan Review Gate and EST-T15 protection: changed plans/options/email invalidate review; missing review blocks B14/B15/B29/approval. Preserve prior estimate content and identifiers.
- Stop on STALE_VERSION without automatic retry; block missing rates, unresolved rental days and unresolved policies.
- Preserve official OpenAPI V0.7-candidate, Backend B14/B15 fixtures and Producer schemas.
- Fix four QA defects: incomplete B15 request matching, acceptance of corrupted positive response amounts, insufficient demo assertions and unhandled Unicode input.
- Exclude private planning references from Git; provide raw Drive SHA-256 verification and deterministic reproduction of the unchanged reference snapshots.
- Separate product/references/full verification; absent originals are NOT_TESTED in product mode and FAIL in full/reference modes.
- Verify 52 full offline tests and six CLI scenarios; product scope has 51 tests. Missing and corrupted references correctly return exit 1.
- Preserve private raw evidence; publish derivatives replacing user-home path prefixes only. Record original and shared SHA-256 separately. Preserve result values, error types, traceback layout and exit codes.
- Document implementation, QA, reference provisioning, reproduction and handover.

Actual Backend API, database operations, LLM execution, RAG ingestion and Agent/Frontend integration remain **NOT_TESTED**. Offline PASS does not establish live integration or project completion.

## Shared evidence procedure

Keep raw evidence under the ignored `local-estimator-private/` directory. Never put raw traceback logs directly into the Commit allowlist. From the repository root:

```powershell
python agent-service/share_estimator_evidence.py --source local-estimator-private/step03-raw-evidence --output agent-service/evidence/<new-shared-directory>
```

The destination must not exist. `SHARED_EVIDENCE_MANIFEST.json` labels the files as derivatives and records both hashes plus replacement counts. Re-scan the complete Commit allowlist and staged bytes before publishing. The utility changes no test results and performs no network operations.

The earlier STEP02 manifests preserve historical original hashes. Three shared files now have sanitized derivatives at their existing public paths; `docs/estimator-step03-sanitization-20261204.json` maps those hashes to their private originals. The STEP03 Commit manifest is authoritative for the bytes being committed. Do not change the official reference manifest to accommodate derived evidence.

- Preserve exact Estimator file bytes through scoped Git attributes, preventing core.autocrlf from invalidating fixture and evidence hashes on checkout.
