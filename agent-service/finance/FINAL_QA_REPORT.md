# Finance 최종 QA 보고서

2026-12-07 / HOPE / 김형석 / STEP 05 / 독립 Offline Mock 범위 PASS

최종 실행 증거는 [final-03/summary.json](evidence/step05/final-03/summary.json)이다. 이전 STEP04 수치와 STEP05 1차 실행을 합산하지 않는다.

| 구분 | 실제 결과 |
|---|---:|
| FIN-T01~T50 | 50/50 PASS |
| FIN-H01~H15 | 15/15 PASS |
| FIN-ID01~ID08 | 8/8 PASS |
| 공식 시나리오 | 73/73 PASS |
| 전체 고유 Test Method | 125 PASS |
| Subtest | 103 PASS |
| FAIL / ERROR / SKIP | 0 / 0 / 0 |
| 전체 QA 경과 시간 | 8.647152초 |
| pip check | Exit 0 |
| Reference | 5/5, 46 Operations / 150 Schemas, 기존 변경 0 |

73개는 각각 `FinalMatrix.test_FIN_*` Method로 실행한다. 나머지 52개는 기존 회귀 Method다. 기존 회귀의 Subtest 103개는 별도 계층이며 125 또는 73과 더하지 않는다. 공식 요구사항 원문 행은 [qa_requirements.json](tests/qa_requirements.json)에 보존했다.

[QA_MATRIX](QA_MATRIX.md)는 73개 개별 결과와 호출 횟수를 연결한다. [qa-73.json](evidence/step05/final-03/qa-73.json)의 각 시나리오는 원문 요구사항, 입력, fixture Hash, Test Method, parameter, Given/When/Then, 기대/관측 Assertion, 출력 전체, Mock 호출 원장, 프로세스 검증을 포함한다. 같은 Method 안의 변형은 각 Assertion과 runs 항목으로 확인한다. 테스트 통과는 오류 입력이 업무 PASS가 되었다는 뜻이 아니다. 기대한 BLOCKED/UNKNOWN/REVIEW_REQUIRED도 QA PASS에 해당한다.

## 집중 검증 및 수정

- 논리 ID·구버전 ID·혼합 버전·Hash·scope 오류는 자동 치환하지 않고 차단한다. 잘못된 문서 참조에는 새 Handoff도 만들지 않는다.
- Request Hash에 요청 문서의 전체 tuple을 포함했다. 과거에는 같은 path/reason에 위조 Hash를 넣은 Replay가 통과할 수 있었으나 FIN-ID07로 재현·수정했다. 업무 Key와 원래 Idempotency Key는 보존한다.
- 승인본은 불변이며 과거 청구액 1,436,000과 현재 잔액 0을 구분한다. Backend 금액을 계산 결과로 덮어쓰지 않는다.
- 결과 유실은 실제 Mock 효과 적용 뒤 Timeout을 발생시켜 검증했다. 원장 OUTCOME_UNKNOWN 이후 자동 재호출은 0이다.
- 공식 오류 proof를 받아 배분 검토에 사용하되 B34를 Dispatch하지 않는다. 오류 code/status/원문 Hash를 보존한다.
- 확정된 409 거부의 호출 원장을 FAILED_KNOWN으로 정정하고 Assertion을 추가했다. 5xx/Timeout은 불명확 결과로 유지한다.
- ThreadPool 경쟁에서 첫 Mutation을 대기시키고 두 번째 요청이 IN_PROGRESS이며 Mutation 1건인지 확인했다. 기존 Receipt/Audit 복사본 변조가 원본을 바꾸지 않는다.
- FIN-T48/FIN-ID08/F-ID는 `restart_probe.py`의 서로 다른 실제 PID로 유실 전·재시작·최신 문서 발견을 실행했다. fresh session 근거 없는 재시작 Mutation은 각각 0이다.

## 실행과 제한

Finance 루트에서 아래 명령을 실행한다. 증거 경로는 존재하지 않는 새 이름이어야 한다.

```powershell
& '.\agent-service\.venv\Scripts\python.exe' -I -B '.\agent-service\finance\tests\run_final.py' --report-dir 'agent-service/finance/evidence/step05/team-reproduction-01'
```

최종 프로세스 Exit 0. `git diff --check` Exit 0이며 미추적 Python/Markdown에도 별도 trailing whitespace 검사를 수행했다. 신규 원문 Hash 변경 없음. 네트워크 socket/SQLite audit 계측 이벤트 0이며 OS 전체 네트워크 차단 시험이 아니다. 실제 Backend·Agent 통합, 업무 DB, LLM, 실제 승인·입금·발행은 수행하지 않았다.
