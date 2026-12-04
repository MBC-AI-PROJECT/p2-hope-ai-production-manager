# Commit Scope v0.3 — stage/commit 미실행

기존 3건 및 최종 상태 수정 및 Offline Mock 회귀 검증은 PASS. 실제 통합은 NOT_TESTED.
정확한 포함 파일 23개는 [COMMIT_FILES.txt](COMMIT_FILES.txt)를 따른다. 목록 밖 파일은 이번 Commit에서 제외한다. git add . 또는 디렉터리 일괄 추가를 사용하지 않는다.

## 포함 파일

- agent-service/pm_orchestrator/{__init__.py,contracts.py,adapters.py,orchestrator.py,scenarios.py}
- agent-service/pm_orchestrator/fixtures/{openapi.json,producer_expected.json,plan_expected.json,b29_success_synthetic.json}
- agent-service/run_pm_offline.py
- agent-service/tests/{test_pm_orchestrator.py,test_pm_regressions.py,test_pm_final_state.py}
- docs/pm-orchestrator/{IMPLEMENTATION_PLAN.md,README.md,PRE_COMMIT_REVIEW.md,PRE_COMMIT_EVIDENCE.json}
- docs/pm-orchestrator/{COMMIT_SCOPE.md,COMMIT_FILES.txt,BUGFIX_VERIFICATION.md,BUGFIX_EVIDENCE.json,FINAL_STATE_VERIFICATION.md,FINAL_STATE_EVIDENCE.json}

공식 3종 fixture와 기존 테스트/시나리오는 원본 유지. b29_success_synthetic.json은 별도 합성 자료다. PRE_COMMIT 문서는 수정 전 이력이며 최신 결과는 BUGFIX_VERIFICATION.md/BUGFIX_EVIDENCE.json이다.

## 제외 — 삭제하지 않고 원래 위치에 보존

- agent-service/pm_orchestrator/evidence/**: raw 실행 report/log, 중복 및 과거 실패 증거.
- docs/pm-orchestrator/precommit-local/**: 원시 실행 증거, 임시 검토 스크립트/no-index diff, 고정 05 Runtime 임시 추출본, 계정이 있는 Drive 검증 메타데이터.
- docs/pm-orchestrator/P2_AI_PM_Orchestrator_*.md: 작성자 표기가 있는 v0.1/v0.3 공식 보고서 원본. 로컬/공식 Drive에 보존하고 Git에는 비식별 요약만 포함.
- docs/pm-orchestrator/GIT_STATUS.txt 및 DRIVE_VERIFICATION.json: 이전 상태/계정 메타데이터.
- 실제 .env 값, key/token/credentials, 가상환경, 캐시, IDE 환경, DB 파일, 임시 추출본.
- 05/06/07 및 다른 Agent·Backend·Frontend·공통 계약 파일.

## 공통 .gitignore 제안 — 적용하지 않음

팀 합의 후 다음 패턴 추가를 검토한다:
```
agent-service/pm_orchestrator/evidence/
docs/pm-orchestrator/precommit-local/
docs/pm-orchestrator/P2_AI_PM_Orchestrator_*.md
docs/pm-orchestrator/GIT_STATUS.txt
docs/pm-orchestrator/DRIVE_VERIFICATION.json
```
현재 목록만으로 자동 제외되지는 않는다. 공통 .gitignore 및 .git/info/exclude는 수정하지 않았다.

## Commit 전 최종 확인

추후 명시적인 Commit 지시가 주어지면 23개 파일을 각각 지정하고 staged 목록/내용 및 secret·개인정보·절대경로 검사를 다시 확인한다. 현재 index는 비어 있다.
권장 메시지: feat(pm): add offline orchestration with safe terminal handoff state

P2 표시 상태 회귀는 해결했다. 최신 결과와 신규 업무 재개 검토 및 통합 전 과제는 FINAL_STATE_VERIFICATION.md에 기록했다. 이번 PASS는 실제 통합 승인이 아니다.

