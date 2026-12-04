# Communication Agent 실행 증거 모음 — TEST 연동 후속본

2026-12-03 · 기존 실행 증거는 보존한다. 새 유료 LLM 호출 없음.

- [Backend 관측 결과 요약](evidence/real-test-backend-session-20261203/observed-results.json): 공식 준비5개와 직접HTTP1개, 실패한PostgreSQL18 시도도 포함. 도구 출력을 근거로 작성한 요약이며 raw stdout 파일은 아니다.
- 중간 전체224개 원문(로컬 `evidence/real-test-regression-initial.txt`): 44.288초, exit0.
- [후속 전체230개 + CLI/Fake/ASGI](evidence/agent-service-offline-20261203T172819881857+0900/report.json): unit51.134초, exit0. 이후 redirect 미확인 집계 테스트1개 추가.
- 실제 C 실행 결과가 생기면 `evidence/real-test-backend-<timestamp>/report.json`에 저장한다. 현재 이 실행의 성공을 주장하지 않는다.

증거에 비밀번호·Bearer token을 저장하지 않는다. 실행 원문·report를 실제로 확인한 뒤 단계별 PASS/FAIL/REVIEW_REQUIRED/NOT_TESTED를 판정한다.
최신 최종 회귀 링크는 연동보고서에 기록한다.
