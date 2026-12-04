# Estimator Agent 개발일지 — 2026-12-03

작성: 김형석 × Codex / HOPE / Phase A / OFFLINE IMPLEMENTED · REVIEW_REQUIRED

후속 Commit 전 검토에서 4개 결함을 보완하고 48 PASS / CLI 6 PASS를 확인했다. 아래 초기 개발 기록은 보존하며, 최신 검증은 문서 끝의 추가 기록 및 [최종 QA 보고서](P2_AI_Estimator_Agent_최종오프라인QA_김형석_20261203_v0.1.md)를 참조한다.

## 목표·사용자 결정

사용자 MASTER DEVELOPMENT INSTRUCTION V0.2에 따라 07 Estimator를 독립 Worktree에서 오프라인 구현·테스트·문서화. 실제 HTTP/LLM/DB/RAG/승인/발송/commit/push/merge/rebase/deploy 금지. 문서는 로컬에 저장하고 Drive 업로드는 CT와 별도 진행.

## 작업 기록

1. 첨부 요청 전체와 로컬 AGENTS.md 확인. 현재 feature/ai-estimator-agent Worktree 및 clean status 확인. HEAD=290525d572d3b1d772cf35f416984629aa52fec4. 새 checkout/Worktree를 만들지 않음.
2. AI Base의 빈 agent-service 및 별도 Communication 9f08282 Git 코드·인계 문서 조사. 기존 Adapter는 B14/B15와 호환되지 않는 목적별 구현임을 확인. 타 브랜치 미커밋 파일 및 05/06/08 작업 폴더 미수정.
3. Drive reference A~I와 Backend 9d59533의 rates/policies/estimate_write/seed 소스 확인. 원본 JSON bytes 및 정책 파일 보존, manifest SHA 기록.
4. 공식 ProducerOutput의 필수 pending_review 정책 발견. 정상 입력으로 변조하지 않고 REVIEW_REQUIRED 유지. 별도 synthetic_raw_fixture만 정상 계약 테스트에 사용하기로 기록. 이는 새 팀 정책 승인이나 Producer 통합 완료가 아님.
5. 구현 계획 문서 작성. EST-T01~19 및 추가 테스트 먼저 작성. 모듈 미생성으로 import 실패 확인.
6. 원본 schema 재사용, strict int, 내부 local hash review gate, 비용 매핑, 단가·정책·일정·장비 검증, Fake B13/B14/B15 및 idempotency 구현.
7. 첫 29개 실행에서 단가 테스트의 잘못된 대상(RATE-P-01)으로 6 subTest failure 발생. 실제 선택 RATE-P-03 및 테스트별 Fake 격리로 수정 후 29 PASS.
8. 추가 실패 테스트로 요구사항/일정 불일치·timeout·서버 오류·데모 경계 확인: 38개 실행에서 3 failures, 2 errors. 기능 보완 후 38 PASS.
9. 원본 7개 Producer schema, 정책 원문 변조, 가격 적용일, source manifest 무결성 추가. EST-T15는 검토 기록만 교체한 성공 대조군도 확인.
10. 17:19:36 KST 증거 실행: 41 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 0.457687초. 이후 source manifest 검증 추가.
11. `python -m estimator.demo --output .../cli-demo.json` 실제 실행, exit 0, 6개 PASS. B14 1회/공식 B15 1회/2일 B15 1회/재검토 누락 0회/장비 불명확 0회/STALE B15 1회, 재시도 없음.
12. 17:21:24 KST 최종 증거 실행: **42 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, 0.509395초. 테스트 로그, 각 verdict, input hash, 6개 실제 Mock request/response/call counts 보존.
13. README·기술 문서·개발일지·변경 목록 작성. Git diff/check 및 기존 tracked 파일 보존 확인. VS Code에서 Estimator Worktree 열기 실행 성공.

## 실제 실행 및 증거

루트에서 기존 Python 환경의 `agent-service/verify_estimator.py` 실행. pytest 미설치, unittest 및 jsonschema 4.25.1 재사용. 신규 설치 없음. 정확한 명령은 [기술 문서](P2_AI_Estimator_Agent_기술설계및개발_김형석_20261203_v0.1.md)와 [README](../agent-service/estimator/README.md).

- [최종 report.json](../agent-service/evidence/estimator-20261203T172124606209+0900/report.json)
- [최종 unittest.txt](../agent-service/evidence/estimator-20261203T172124606209+0900/unittest.txt)
- [최종 demo.json](../agent-service/evidence/estimator-20261203T172124606209+0900/demo.json)
- [별도 CLI 결과](../agent-service/evidence/estimator-20261203T171936184071+0900/cli-demo.json)

업무 REVIEW_REQUIRED와 테스트 PASS를 구분한다. EST-T15에서 B14/B15/B29/승인 호출 모두 0, 신규 견적 0, 기존 견적 불변. 같은 변경 계획에 최신 합성 사람 검토만 제공하면 B15 1회 성공.

## 환경 문제·해결

- PowerShell 기본 encoding 한글 깨짐 → UTF-8 명시.
- Windows 명령 길이 제한 및 shell 다운로드 제한 → connector 원본 bytes를 Node 파일 API로 분할 저장. 원본 hash로 검증.
- sandbox의 Python 접근 제한 → 기존 venv 실행 권한 사용. 다른 세션 환경을 설치/수정하지 않음.
- 자동 승인 검토의 64KB 단일 Node 호출 제한 → 작은 청크로 재구성. 미해결 승인 차단 없음.
- 탐색 과정에서 생성한 `.uv-cache`는 이 Worktree 내부 절대 경로 확인 후 제거. 기존 사용자 파일 삭제 없음.

## 다음 작업 및 미완료

공식 Producer 예비비/Producer Fee 정책, 필수 비용 매핑, 사람의 옵션/계획 검토 공급 방식에 대해 Backend/Producer 공동 협의. PM 결과/오류 계약과 FE 표시 규약 검토. 실제 Backend/DB/금액 계산/모델/RAG/Producer/FE 및 팀 재현은 NOT_TESTED. 신규 KB 적재, 실제 쓰기 및 승인 권한은 부여되지 않았다.

Drive 업로드/재조회 미수행. CT와 공식 05_AI_Agent_Automation 폴더에 두 문서 및 증거를 저장하고 인계해야 한다. 코드 commit/push/PR/merge는 사람의 별도 지시 이후 진행한다. 신규 GitHub 코드 링크 없음.

사용한 개발 스킬은 조사·계획·TDD·격리 Worktree 확인·원인 분석·완료 전 검증 및 Drive 자료 읽기에 적용했다. 하위 Agent 위임, 외부 메시지 전송, 제품 LLM 실행 없음. Prompt Version estimator-v0.1 / Model UNUSED.

## 후속 기록 — 최종 오프라인 QA 및 Commit 전 검토

- 사용자 요청: 기존 구현 유지, 실제 코드·assertion·원본·파일 분류 검토, 발견 결함만 최소 수정. commit/push/merge/deploy/실제 API/DB/RAG 금지 유지.
- 17:33:36 KST 수정 전 재실행: 42 PASS, 0 FAIL/ERROR/SKIP, 0.529431초, Demo 6 PASS.
- requesting-code-review 스킬에 따라 별도 읽기 전용 검토 Agent 사용. 초기 개발 당시 위임 없음과 이번 독립 검토를 구분한다. 외부 메시지 발송은 하지 않았다.
- 실제 재현: 다른 B15 사유가 동일 hash 재사용, 양수 금액 오염 응답 수락, 데모의 다른 오류 사유/잘못된 성공 금액도 PASS, lone surrogate Unicode 예외. 추가 테스트 수정 전 실행은 6 methods 중 1 PASS, 4 methods 실패(8 failure records, subTest 포함), 1 ERROR였다.
- 최소 수정: mock_backend의 full request matching 및 저장 응답 대조, workflow의 Unicode 오류 구조화, demo의 정확한 실패 사유/성공 envelope 검사. verify_estimator의 증거 입력 hash 범위에 테스트·runner·정책·단가·Prompt·의존성 파일을 포함.
- 기존 42개 테스트 파일·공식 참고 원본 19개·기존 합성 Fixture·공식 Schema 수정 없음. test_estimator_qa.py의 6개 regression 추가.
- 독립 재검토: 48 PASS, 0.536초, 오프라인 범위의 추가 blocker 없음.
- 최종 저장 실행 17:41:19 KST: 48 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 0.566709초. CLI 별도 exit 0, 6 PASS. 입력 hash 현재 파일과 모두 일치.
- [최종 report.json](../agent-service/evidence/estimator-20261203T174119421018+0900/report.json), [CLI 결과](../agent-service/evidence/estimator-20261203T174119421018+0900/cli-demo.json).
- source/runtime에는 금액 산식, HTTP/DB/LLM 호출, review 발급 코드 추가 없음. 실제 secret 패턴 발견 없음. 공식 기획 사본 2개에 작성자의 수업용 Gmail 주소 존재, 이름/계정 경로도 있으므로 무개인정보 데이터라고 주장하지 않는다.
- 49개는 최초 Git untracked 전체 파일 수. 이전 패치 도구 작성 18개 + Node/Python/자동생성 31개가 정확히 49개. 이번 추가 QA 산출물은 별도 최종 목록으로 분류.
- 다른 Worktree HEAD는 동일했지만 06/08 status는 검토 중 변함. 이 세션은 해당 폴더를 읽기만 했으며 미커밋 파일 복사·수정·삭제·이동하지 않았다.
- 기존 파일 삭제/이동 없음. 임시 cache/debug.log는 .gitignore에 의해 제외되며 그대로 보존. 커밋 준비 READY는 오프라인 코드 스냅샷 기준이며 commit 승인 또는 전체 프로젝트 DONE이 아니다.
