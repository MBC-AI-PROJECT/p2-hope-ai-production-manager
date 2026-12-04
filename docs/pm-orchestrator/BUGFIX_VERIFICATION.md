# Bug Fix & Regression Verification v0.2

2026-12-03 Asia/Seoul. **PRE-COMMIT REVIEW: PASS — 이번 3건 수정과 Offline Mock 범위.** 실제 통합은 NOT_TESTED이며 승인되지 않았다.

## 변경과 실측

| 항목 | 수정 전 | 수정 후 |
|---|---|---|
| R1 답변 연결 우회 | 대기 중 답변 없이 inquiry → Producer 1회 | 0회, blocked. 유효 답변은 중복 이벤트에서도 1회 |
| R2 B29 결과 참조 | 양쪽 result_ref=null → Estimator 1회 | null/누락/빈값/공백/잘못된 타입/다른 결과·요청은 0회, 정상은 1회 |
| R3 비정상 Event | handle(None) → AttributeError | INVALID_INPUT 구조화 오류, Run/seen/assignment/조회/상태 변화 없음 |

수정 전에 신규 테스트 37개를 작성하고 실행했다. RED 로그는 38 failure와 8 error를 보고했다. 이는 subTest 실패 개수이며 37개 테스트 메서드의 실패 수로 합산하거나 PASS 수를 역산하지 않는다. 수정 후 신규 37개가 모두 통과했다.

제품 변경은 orchestrator.py의 입력 선검사, clarification_pending 및 질문 snapshot/revision checkpoint, 답변 source_refs 연결, B29 양측 참조 식별자 검증이다. 기존 request/response/project/plan/review/hash/revision 연결 검사는 유지했다. 기존 INVALID_INPUT을 재사용하며 공통 오류 규약을 새로 확정하지 않았다. runner는 기존/신규 suite 수량을 분리한다.

## 실제 실행 결과

| 검증 | 결과 |
|---|---|
| 기존 PM 테스트 | 18/18 PASS |
| 신규 회귀 테스트 | 37/37 PASS (R1 12, R2 8, R3 17) |
| 기존 시나리오 | 35/35 PASS |
| Communication 오프라인 | 85/85 PASS (11 + 5 + 22 + 25 + 22), skip 0 |
| 별도 경로 고정 Runtime | PM 18+37/55 PASS, 시나리오 35/35 PASS |
| 예상치 못한 I/O | PM/신규 suite/Communication/pinned 모두 0 |
| 공식 Fixture | 3/3 SHA-256 일치 |
| 기존 테스트/시나리오/v0.1 보고서 | 수정 전후 SHA-256 일치 |

PM 실행 결과: precommit-local/bugfix-v02/pm/20261203T174852603231+0900.
별도 경로 실행 결과: precommit-local/bugfix-v02/pinned/20261203T174921351083+0900.
Communication: precommit-local/bugfix-v02/communication/review_checks.json 및 communication_tests.txt.
RED: precommit-local/bugfix-v02/red-tests.txt.
원시 증거와 중간 실패 실행은 삭제하지 않고 로컬에 보존하며 Git에서 제외한다. 공유 실측 데이터는 BUGFIX_EVIDENCE.json을 사용한다.

Python 3.12.10, jsonschema 4.25.1, referencing 0.37.0, httpx2 2.17.0. 설치 변경 없음.
기존 18개 테스트와 35행 scenario 원문 및 기대값을 변경하지 않았다. Communication 상위 Python source는 실행 전후 hash 동일했다.
Communication 85개는 현재 05 작업 트리의 지정 5개 suite 실행이다. 고정 commit 전체 Communication suite 결과로 확대 해석하지 않는다.

PM은 socket connect/connect_ex/create_connection/DNS, subprocess 및 sqlite 진입을 차단했다.
Communication wrapper는 httpx2 동기/비동기 transport, DNS/create_connection, subprocess, sqlite를 차단했다. Windows asyncio 내부 socketpair는 허용했다.
이 검사는 해당 실행 경로의 관측 결과이며 OS 전체 I/O 보안 격리나 실제 E2E 검증이 아니다.

## 재현 방법

08 worktree에서:
```powershell
& ..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe -B agent-service/run_pm_offline.py --communication-service ../p2-hope-ai-production-manager/agent-service --output docs/pm-orchestrator/precommit-local/bugfix-v02/pm
& ..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe -B agent-service/run_pm_offline.py --communication-service docs/pm-orchestrator/precommit-local/pinned-05-arbitrary-name --output docs/pm-orchestrator/precommit-local/bugfix-v02/pinned
```

팀원은 자신의 Python 경로와 고정 05 checkout의 agent-service 경로를 지정한다. 특정 사용자 절대 경로 의존성은 없다.
Runtime commit: 9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4.
agent_runtime.py와 communication_agent.py를 해당 commit에서 읽어 별도 임시 경로에 추출한 파일과 byte 비교했다. 두 파일 모두 일치했다. 임시 추출본은 Git 제외다.
05 Runtime → communication_agent.AgentError → jsonschema/referencing 외부 의존성은 남아 있다.
깨끗한 새 환경 설치, 다른 OS 실행은 NOT_TESTED.

Communication 재실행은 기존 review_checks.py를 import하고 OUT만 bugfix-v02/communication으로 지정해 main()을 호출했다. 검토 코드/과거 증거를 덮어쓰지 않았다.
```python
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("review_checks", "docs/pm-orchestrator/precommit-local/review_checks.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.OUT = Path("docs/pm-orchestrator/precommit-local/bugfix-v02/communication")
module.OUT.mkdir(exist_ok=True)
module.main()
```
위 코드를 기존 Python의 -B stdin으로 실행했다. review_checks.py는 임시 검토 도구로 Git 제외이며, 05 suite 자체는 05 팀 관리 코드다.

## 통합 전 과제 및 잔여 문제

- P1: 05 Runtime 패키지 소유권·배포·버전 고정 및 import 충돌 방지 협의. 공통 모듈 수정 없음.
- P1: 실제 06/07 인계 payload와 receipt 계약을 팀 승인 후 연결. 현재는 정확한 Mock 타입만 허용한다.
- P1: 인증된 Human Review의 identity/권한, 답변 저장 근거, Backend B29 요청·응답·검토 ledger 연결을 실제 서비스에서 검증. 현재 합성 binding은 인증 증명이 아니다.
- P1: 영속 Run/Event/outbox, 재시작 복구, 다중 Worker의 원자적 배정/멱등성. 현재 MemoryRunStore/RLock은 단일 프로세스 한정.
- P2: 인계 완료 뒤 새 human_review 이벤트가 handed_off를 waiting_transition으로 되돌리는 기존 표시 상태 문제. 재현 결과 Estimator는 1회 유지. 이번 3건 수정 범위 밖이므로 별도 state-transition 정책과 테스트가 필요하다. stale 후속 이벤트의 완료 상태 표시 정책도 함께 결정한다.
- P2: 실제 Backend/Frontend와 승인된 TEST 환경 E2E, clean-checkout CI 재현. 현재 모두 NOT_TESTED.
- 같은 assignment의 dispatch 결과가 unknown이면 재시도하지 않는다. 모든 다른 업무까지 전역 동결하는 정책은 구현·검증하지 않았다.

독립 정적 코드 검토에서도 이번 3건의 추가 blocker는 없었다. 이 검토는 사람 팀원의 공식 리뷰를 대체하지 않는다.
공식 candidate Fixture나 Master Plan의 승인 상태를 변경하지 않았다.

## Git 안전성

branch feature/ai-pm-orchestrator, HEAD 290525d572d3b1d772cf35f416984629aa52fec4, worktree 08_PM_ORCHESTRATOR 유지.
기존 tracked/staged diff 없음. PM 구현 및 문서는 신규 untracked 파일이므로 빈 git diff를 변경 없음으로 해석하지 않는다.
[COMMIT_SCOPE.md](COMMIT_SCOPE.md)와 [COMMIT_FILES.txt](COMMIT_FILES.txt)의 명시적 목록만 포함 후보이며 stage는 실행하지 않았다.
개인정보/작업자 계정, 로컬 절대 경로, raw/중복/과거 실패 증거, 임시 검토 파일과 Runtime 추출본, 환경/캐시/DB 파일은 제외한다.
공통 .gitignore 변경은 제안만 기록했다. 05/06/07와 공통 계약 수정, DB 쓰기, 외부 발송, 유료 LLM, commit/push/merge/PR/deploy 없음.
