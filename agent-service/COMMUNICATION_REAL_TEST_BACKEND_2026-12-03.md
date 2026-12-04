# Communication Agent 실제 TEST Backend 연동 — 2026-12-03

상태: 로컬 구현·자동 검증 완료, 사용자 실제 TEST DB 실행 결과 대기. 전체 DONE이 아니다.

## 범위와 실행 계획

사용자 DAY 03 요청을 기준으로 기존 Python/HTTPX2/AgentService/Harness/checkpoint를 재사용한다.
기본 Mock 서버와 기본 실제 쓰기 차단을 유지하고, 신뢰된 로컬 호스트가 제공하는 별도 TEST 정책을 Adapter와 Service 양쪽에서 확인한다.
Backend/API Contract/공유 fixture는 수정하지 않는다. commit/push/merge/PR 및 유료 LLM 호출은 금지한다.

- [x] 브랜치·HEAD·worktree와 기존 구현 확인.
- [x] Backend `6e2a09206e52d644e94633bf7590661cc103851e` detached worktree 준비.
- [x] TEST 정책 테스트 import 실패(RED) 확인 → 구현 → GREEN. 신규20개 안전성 테스트 포함.
- [x] 실제 서버/DB 검증 및 숨김 입력 실행 진입점 구현. 대화형 전체 실행은 NOT_TESTED.
- [ ] 공식 dry-run, 조건 충족 시 apply, Backend 직접 검증.
- [ ] AgentService 경유 B07/B08/B09 및 감사 로그 검증.
- [x] 전체 회귀 및 결과·한계·인계 기록.
- [ ] 공식 Drive 저장과 readback 확인.

변경 대상: `backend_adapter.py`, `agent_service.py`, 신규 TEST 정책/실행 도구/테스트, README, 일지 및 evidence.
단일 mode 값이나 FE/LLM 입력으로 쓰기를 켜지 않는다. TEST 서버의 DB·사용자·schema·principal·실행 프로세스를 독립적으로 확인하고 매 요청 전 서버 변경을 차단한다.
unknown null 삭제, stale 자동 재시도, 승인/발송은 허용하지 않는다. B08 재시도는 기존 checkpoint의 동일 본문·키를 사용한다.

## 사전 확인

- Agent: `feature/ai-communication-mock`, HEAD `9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4`, 시작 시 clean.
- 새 Backend: 공식 상위 작업 폴더의 `p2-backend-test-6e2a092`.
- 기존 `p2-backend-local-9d59533`과 다른 Agent worktree 보존.
- 새 Backend CSV 9개가 checkout 직후 diff로 표시됨. 확인한 projects.csv는 CRLF/LF 차이이며 원본 데이터 수정하지 않음. 전체 차이 검증은 별도 수행.
- 초기 샌드박스에서 Python 부재처럼 보인 오류는 접근 제한이었다. 권한 있는 실행에서 기존 Agent/Backend Python 3.12.10과 Backend 의존성 정상 확인. 재설치하지 않음.
- 권한 있는 조회에서 8000 LISTEN 없음. PostgreSQL17 서비스 Running, PostgreSQL18 실행 파일 존재.
- Backend 커밋 내 STEP04-16-C v0.1 / STEP04-16-E v0.2 문서를 읽음. v0.2의 198 PASS는 이전 담당자 세션 기록이며 이번 PC 재현 결과가 아님.
- Google Drive fetch 연결이 `Unknown tool` 오류. Drive 원본 조회/업로드는 미확인.

## 검증 구분

A Backend 직접 HTTP / B Agent Mock HTTP / C Agent 실제 TEST Backend / D 유료 LLM을 별도로 기록한다.
현재 A: PASS(원본직접HTTP1개), B: PASS(합성HTTP), C/D: NOT_TESTED. DB 비밀번호/토큰을 채팅·인수·파일에 기록하지 않는다.

## 실제 결과와 증거

| 항목 | 결과 |
|---|---|
| Agent 전체 unit | **231 PASS / 0 FAIL / 0 ERROR / 0 SKIP**,45.615초,exit0 |
| 기존 CLI/Fake/ASGI | CLI6/Fake5/ASGI2 및 준비·미승인호출차단·의존성검사 PASS |
| Backend 공식 준비 | 독립PostgreSQL17 클러스터,5 PASS,12.09초,exit0 |
| Backend 직접 HTTP | 원본 인계 test+임시schema,1 PASS,11.39초,exit0 |
| 실제 사용자 TEST public | NOT_TESTED — 사용자 로컬 실행 결과 대기 |
| 유료 LLM | 호출0,NOT_TESTED |
| Google Drive | NOT_UPLOADED — fetch/get_document Unknown tool |

[최종 전체 회귀 report](evidence/agent-service-offline-20261203T173114655874+0900/report.json),
로컬 unit231 원문 `evidence/20261203T173114+0900/unittest.txt`,
[Backend 관측 요약](evidence/real-test-backend-session-20261203/observed-results.json).
전체 검증 명령은 `agent-service/`에서 `.venv/Scripts/python.exe -B verify_agent_service.py`다.

Backend 준비 테스트의 첫 PostgreSQL18 시도는4 PASS/1 ERROR였으며 postgres.bki 부재를 확인했다.
완전한17.11 설치로 후속 실행했다. Backend requirements 설치 후 pip check 정상.
새 worktree의 CSV9개 차이는 `git diff --ignore-space-at-eol --exit-code HEAD --` exit0으로 줄끝 차이만 확인했다.
공유 설정을 바꾸거나 CSV를 재작성하지 않았다.

## 변경 파일과 결정

- `test_backend_policy.py`: 로컬 호스트 verifier, TEST origin/DB/user/public/DEMO-AGENT/HEAD/process/project 고정.
- `backend_adapter.py`: 기존 기본차단 유지, 정책 매요청 재검증, B07/PATCH와B08/POST만 실제쓰기 허용, 토큰분리·redirect/proxy차단 유지.
- `agent_service.py`: 동일 정책 객체가 필요한 별도 쓰기 경로, 기존 checkpoint 재사용, HTTP/Mock 및 성공/미확인 diagnostics 분리.
- `run_real_test_backend.py`: 숨김 입력, 공식 준비/런처, AgentService start/execute/get/retry, B08응답유실/동일본문·키 replay, B09와감사·행증가 대조, 소유서버 정리.
- `inspect_test_database.py`: 별도 Backend Python에서 TEST 읽기전용 snapshot. Agent의 DB쓰기 도구가 아님.
- `inspect_test_process.ps1`: 소유 런처 자손PID/시작시각/실행경로와 DB연결 local port 조회.
- `verify_backend_handoff_isolated.py`: 원본 Backend 테스트·fixture를 수정하지 않는 독립클러스터 실행 wrapper.
- `tests/test_test_backend_policy.py`, `tests/test_real_test_writes.py`, `tests/test_real_test_runner.py`: 신규20개.
- README/개발일지, 후속문서5종, evidence 및 Drive업로드목록.

실제 writes/검증은 완료된 항목만 주장한다. `WORKFLOW_REVIEW_REQUIRED` 경계, B07무변경 skipped,
초안미승인 상태, MemoryRunStore의 비영속성은 그대로다. 전체intake 종료나 Human Clarification을 구현하지 않았다.
API Contract/Backend/FE/다른Agent/공유fixture 변경 없음. 새로운GitHub commit/PR참조 없음(사용자 금지).

## 재현과 남은 작업

[로컬 실행 명령·입력순서·중단 후 재개 주의](COMMUNICATION_TEST_HANDOVER_2026-12-03.md).
대화형 runner의 실제 전체 실행, 실제PID/DB연결 대조, 사용자TEST public 감사 확인은 미실행이다.
Agent 경유 B07 실제변경/stale409는 원문에 새 변경이 없으면 REVIEW_REQUIRED로 남기며 승인된 격리fixture가 필요하다.
실제A 테스트의 request_id와 임시schema 이름은 원본테스트가 출력하지 않아 미수집이다.

[테스트보고서](COMMUNICATION_REAL_TEST_VALIDATION_2026-12-03.md), [증거모음](COMMUNICATION_TEST_EVIDENCE_2026-12-03.md),
[일지후속본](DAY03_TEST_BACKEND_LOG_2026-12-03.md), [Drive대상목록](evidence/real-test-backend-session-20261203/drive-upload-manifest.json).
공식계정·기존문서명/버전·최신MASTER PLAN 저장규칙·부모폴더와본문readback·팀재현은 미확인이다.
