# Final State Safety Verification v0.3

실행일: 2026-12-04 Asia/Seoul. 요청한 보고서 파일명의 20261203은 그대로 유지한다.
STATE REGRESSION FIX: PASS.
FINAL PRE-COMMIT REVIEW: PASS (Offline Mock 및 명시적 Commit 후보 범위). 실제 통합은 NOT_TESTED.

## 문제와 수정

수정 전: Estimator 인계 후 새 Event ID의 human_review가 handed_off를 waiting_transition으로 되돌렸다. 늦은 실패/오류 이벤트도 완료 상태를 blocked로 바꿀 수 있었다.
수정 후: 성공한 Estimator dispatch 다음에 completed_handoff checkpoint를 저장한다. project별 완료 계획 ID/version/hash, review ID, option, snapshot/revision, 입력 fingerprint, B29 request/result 참조를 보존한다.
완료 checkpoint가 있는 Run의 후속 이벤트는 _after_handoff에서 처리한다. 기존 status/plan/next_action과 배정 결과를 변경하지 않고 Run/Event Log에 이유만 추가한다.
동일 Event ID는 EVENT_DUPLICATE, 다른 ID의 과거·동일 업무 이벤트는 COMPLETED_HANDOFF_EVENT_IGNORED로 기록한다. ID 충돌·Backend 오류도 완료 상태를 보존하고 오류 사유를 기록한다.
dispatch 결과가 unknown이면 완료 checkpoint를 만들지 않는다. 기존 동일 assignment 자동 재시도 차단을 유지한다.
Backend 공식 프로젝트 상태나 요구사항을 수정하는 코드는 추가하지 않았다.

## 신규 계획과 요구사항 변경

현재 Backend snapshot의 current_plan_version_id 또는 입력 fingerprint가 완료 checkpoint와 다르면 NEW_WORK_RESUME_REVIEW_REQUIRED를 기록한다. observed plan/snapshot/fingerprint 및 resume_review_required=true를 Event Log에 남긴다.
기존 인계 완료 상태는 기존 업무에 대한 사실로 보존한다. 새 계획을 이미 완료된 것으로 처리하거나 자동 재개하지 않는다.
새 계획 ID의 시간 순서를 추측하지 않는다. 변경된 업무의 정식 재개/새 Run 계약이 미확정이므로 이 범위에서는 검토 대상으로 남긴다. 자동 재개가 가능하다고 주장하지 않는다.
완료 checkpoint가 없는 정상 신규 업무 경로는 그대로 실행하며 회귀 테스트로 확인했다. 프로젝트 전체를 영구 취소하는 상태를 만들지 않았다.
재개 계약이 합의되면 기존 완료 이력과 분리된 업무 ID/Run, 권한, version guard 및 원자적 중복 방지 규칙을 정해야 한다.

## Test-first 및 실제 결과

수정 전 신규 테스트 12개: 3 PASS, 9 FAIL, error 0. 원시 RED 증거는 precommit-local/state-v03/red-tests.txt에 보존했다.
수정 후 기존 55개(최초 18 + v0.2 37): 55/55 PASS.
신규 final-state 테스트: 12/12 PASS.
전체 PM 테스트: 67/67 PASS.
기존 PM 시나리오: 35/35 PASS.
Communication 오프라인: 85/85 PASS (11 + 5 + 22 + 25 + 22), skip 0.
고정 05 Runtime 별도 경로: 67/67 및 35/35 PASS.
예상치 못한 외부 I/O: PM, 신규 suite, 고정 Runtime, Communication 모두 0.
공식 Fixture 3종: 원본 SHA-256 모두 일치.
기존 test_pm_orchestrator.py, test_pm_regressions.py, scenarios.py 및 v0.1/v0.2 로컬 보고서: 실행 전후 SHA-256 동일.
Communication 상위 Python 파일도 회귀 실행 전후 해시 동일.

신규 검증 항목:
1. 동일 Human Review Event 재수신.
2. 다른 Event ID로 동일 Review 수신.
3. 과거 Plan Version Review.
4. 같은 ID 및 다른 ID의 B29 성공 재수신.
5. 늦은 B29 실패.
6. stale revision/snapshot.
7. 같은 Event ID의 다른 payload.
8. 새 current plan version 구분 및 검토 기록.
9. 변경된 요구사항 구분 및 검토 기록.
10. Backend 조회 예외 뒤 완료 유지.
11. unknown dispatch에 완료 checkpoint 미생성.
12. 정상 신규 업무 유지.
완료 후 검증은 status/next_action/plan 유지, Estimator 총 1회, Backend current 불변, 마지막 로그 사유를 실제 assert했다.
독립 정적 검토에서 범위 내 blocker 없음. 신규 테스트 I/O patch에 시도 카운터를 추가하라는 의견을 반영하고 일반/고정 Runtime 테스트를 다시 실행했다. 사람 팀원의 공식 승인 대체는 아니다.

## 실행 및 재현

Python 3.12.10 기존 환경 사용. 신규 패키지/Framework 설치 없음.
08 worktree에서 실행한 명령:
```powershell
& ..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe -B agent-service/run_pm_offline.py --communication-service ../p2-hope-ai-production-manager/agent-service --output docs/pm-orchestrator/precommit-local/state-v03/pm-final
& ..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe -B agent-service/run_pm_offline.py --communication-service docs/pm-orchestrator/precommit-local/pinned-05-arbitrary-name --output docs/pm-orchestrator/precommit-local/state-v03/pinned-final
```
Communication은 기존 review_checks.py를 import하고 OUT을 precommit-local/state-v03/communication으로 지정해 main()을 호출했다. asyncio 진단 로그 수준만 ERROR로 설정했으며 테스트 기대값을 바꾸지 않았다.
PM 최종 증거: precommit-local/state-v03/pm-final/20261204T091816226246+0900.
고정 Runtime 최종 증거: precommit-local/state-v03/pinned-final/20261204T091816965506+0900.
Communication 증거: precommit-local/state-v03/communication/review_checks.json 및 communication_tests.txt.
공유용 실제 결과: FINAL_STATE_EVIDENCE.json. 원시/중복/중간 실행은 삭제하지 않고 Git에서 제외한다.

고정 05 commit: 9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4.
임시 경로의 agent_runtime.py 및 communication_agent.py를 해당 commit의 git show bytes와 다시 비교해 일치 확인했다. 팀원은 같은 commit의 agent-service 경로를 --communication-service로 지정한다.
05 Runtime → communication_agent.AgentError → jsonschema/referencing 의존성은 남아 있다. jsonschema 4.25.1, referencing 0.37.0, Communication 회귀의 httpx2 2.17.0 환경을 사용했다.
새 OS/깨끗한 venv 설치 시험은 NOT_TESTED. Communication 85개는 현재 05 작업 트리의 기존 5개 suite이며 고정 commit 전체 회귀를 의미하지 않는다.
PM guard는 socket connect/connect_ex/create_connection/DNS, subprocess, sqlite를 차단한다. Communication wrapper는 httpx2 transport/DNS/create_connection/subprocess/sqlite를 차단하고 Windows asyncio 내부 socketpair를 허용한다. OS 전체 I/O sandbox 보장은 아니다.

## Fixture 원본 Hash

openapi.json: 206d488a2808245bd2744624d5d1ffcfbf65fabefa650831c1f94f586ea42380
producer_expected.json: 6023450b48f8ff1c84dfb61260e2fa045e70d3fad60367475fac706237a460cf
plan_expected.json: a9ed3b172368abb5d03745438e2fb896d6280c58835d5fd4f4c1e27290660037
최초 검증한 공식 원본 해시와 비교했다. 원격 Fixture의 이후 변경 여부를 재조회한 검사는 아니다. 합성 B29 성공 fixture와 공식 3종을 구분한다.

## Commit 준비와 변경 범위

제품 변경: agent-service/pm_orchestrator/orchestrator.py의 완료 checkpoint 및 후속 이벤트 처리.
검증 변경: agent-service/tests/test_pm_final_state.py 신규, run_pm_offline.py에 final_state suite 추가.
문서: FINAL_STATE_VERIFICATION.md/FINAL_STATE_EVIDENCE.json, COMMIT_FILES.txt, COMMIT_SCOPE.md, README.md 및 별도 공식 v0.3 보고서.
기존 v0.1/v0.2 보고서와 과거 실측 요약은 덮어쓰지 않았다.
Commit 후보는 COMMIT_FILES.txt의 명시적 23개만 사용한다. 기존 20개에 신규 test 및 정리된 검증 문서 2개를 추가했다.
제외: 원시/중복/실패 실행 증거, 임시 검토 파일, 05 Runtime 추출본, 작성자/계정 정보가 있는 공식 보고서, .env 실제 값, credential, 가상환경, 캐시, DB.
공통 .gitignore 변경은 제안만 유지한다. git add . 및 stage는 실행하지 않았다.
권장 Commit Message: feat(pm): add offline orchestration with safe terminal handoff state
브랜치 feature/ai-pm-orchestrator, HEAD 290525d572d3b1d772cf35f416984629aa52fec4, 08_PM_ORCHESTRATOR worktree 유지.
현재 tracked/staged diff 없음. 신규 구현은 untracked이므로 빈 git diff가 변경 없음이라는 뜻은 아니다.
최종 Git Status:
```text
?? agent-service/pm_orchestrator/
?? agent-service/run_pm_offline.py
?? agent-service/tests/
?? docs/pm-orchestrator/
```

## 남은 제한 및 작업 종료

이번 상태 역행 수정 범위에서 미해결 오류는 발견하지 못했다.
새 계획의 재개 계약은 REVIEW_REQUIRED. 05 Runtime 배포/버전 협의, 실제 06/07 인계 계약, 인증된 Human Review/B29 근거, 영속 Run/Event/outbox, 재시작 복구와 다중 Worker, 실제 E2E는 미구현 또는 NOT_TESTED다.
공통 API Contract나 05/06/07 파일을 수정하지 않았다. Backend 연동/DB 쓰기/외부 발송/유료 LLM 호출 없음.
이번 수정 이후 신규 기능 개발을 중단하고 Commit 준비 상태로 인계한다. Commit/Push/Merge/PR/배포는 실행하지 않았다.
