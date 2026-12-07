# 2026-12-07 개발일지 — STEP02-C.2 및 STEP02-C

Team HOPE / 김형석 / HUMAN × CT × CODEX / AI-05 / P0.

## 재개 상태와 이번 개발 구분

재개 검증의 186 PASS·Discovery 167·원본 109개 동일은 앞선 `step02c_resume_preflight_20261207.md`의 기록이다.
이번 C2 시작에서는 그 사전 문서/증거까지 포함한 114개 Hash를 별도 baseline으로 확보했다.
Branch feature/ai-negotiator-agent, HEAD 290525d572d3b1d772cf35f416984629aa52fec4를 유지했다.

## 결정과 구현

사용자가 C/D의 계약 보완과 후속 Workflow 진행을 승인했다. 기존 V0.2 및 C.1 문서는 보존하고 새 Addendum을 먼저 작성했다.
결정: Subject를 별도 불변 기록으로 두되 Analysis transaction에서 함께 저장한다. 원분석 수정 없이 Review를 결합하기 위한 선택이다.
결정: 기존 Input prompt/ruleset const는 유지한다. 새 내부 Subject 버전을 사용하고 구분 없이 과거 분석을 backfill하지 않는다.
결정: 기존 business_key를 유지하고 같은 프로젝트·고객 응답·Proposal의 추가 확정/수신을 별도 제약으로 차단한다.
다른 Binding을 과거 제안으로 대체하지 않는다. 과도한 중복 차단 여부는 사용자·CT의 업무 계약 검토 대상이다.

H01~H22를 먼저 작성해 미구현 실패를 확인했다. 첫 구현에서 verified change_id가 candidate 하위에 있다는 것을 놓쳐
14 FAIL/7 ERROR를 관측했고 실제 Schema 경로로 수정했다. 22 PASS 후 기존 186 회귀·Discovery 189 PASS를 확인하고 Workflow로 진행했다.
Workflow W01~W09 미구현 실패 확인 후 Gate/Builder/Mock/Trace/CLI를 연결했다.
합성 Demo 생성 중 RunContext ID 연결 누락으로 NEG_ANALYSIS_NOT_REVIEWABLE을 관측했다.
request.run_context_id와 run_id를 함께 연결해 해결했고 runtime에서 완성 결과를 재생하지 않도록 입력/Review Fixture만 저장했다.

## 독립 검토와 수정

executing-plans 스킬이 요구하는 마지막 1회 읽기 전용 독립 코드 리뷰를 수행했다. 리뷰 에이전트는 파일을 수정하지 않았다.
Important 6개 범주를 F01~F07로 실제 재현했다. 첫 실행 5 FAIL/1 ERROR, 추가 동일 Subject 재확정 시험 1 FAIL을 확인했다.

| 문제 | 수정 및 검증 |
|---|---|
| CLI가 중복 JSON key를 제거 | strict_loads로 원문 경계 유지, F01 |
| Final 행의 Review FK와 실제 검토 불일치 | 공유 최종행 검증을 확정/현재/이력/Mock에 적용, F02 |
| 조회·Demo 오류를 정상 성공으로 표시 | 오류 상태/exit code 유지, Review 실패 시 후속 중단, H의 정확한 원인 확인, F03/F06 |
| 미검증 입력 Trace 저장 | 검증된 결과/receipt Trace만 연결, 실패는 내부 diagnostic_id, F04 |
| 동등 업무 새 실행 ID의 원분석 조회 오류 | original_analysis_id 분리, F05 |
| 동일 Proposal의 다른 Context 재확정/수신 중복 | 업무 scope 재확정 차단 및 Mock scope 유일성, F07 |

Minor의 불필요한 조건식은 제거했고 별도 Demo 재실행 증거를 보존했다.
계측 해석은 동기 Python audit event 범위로 명시했다. 운영체제 전체 통신량 측정으로 주장하지 않는다.
리뷰 후 27 신규 경계 시험 PASS 및 전체 235 PASS를 실제 확인했다. 2차 독립 리뷰는 수행하지 않았다.

## 실제 실행과 증거

```powershell
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_review_lifecycle_tests.py --output agent-service/negotiator/evidence/step02c2_gate_20261207.json
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/build_demo_fixtures.py
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step02c_tests.py --output agent-service/negotiator/evidence/step02c_results_20261207.json
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step02c_tests.py --output agent-service/negotiator/evidence/step02c_results_20261207_final.json
```

첫 통합 실행은 228 PASS였지만 독립 리뷰 결함이 남아 있어 최종 증거로 사용하지 않는다. 수정 후 최종은 235 PASS다.
별도 Discovery 216은 235 중 JCS 19를 제외한 재실행이므로 더하지 않는다. pip check 종료 코드 0.
Demo 최초 Mock calls/receipts=8/8, 재실행=16/8. 외부 시도/성공 8개 계수 모두 0.
Python 실행은 기존 전용 환경의 제한적 권한 실행만 사용했다. 설치·환경·Windows 권한 설정 변경은 없었다.
초기 PowerShell 파일 작성이 거부된 경우 workspace 내 apply_patch로 작성했다. 환경 권한은 바꾸지 않았다.

문서/코드/검증 증거는 로컬 저장이다. Google Drive 저장·GitHub 게시·팀 검토 완료를 주장하지 않는다.
MASTER Hash 임의 수정, 운영 승인 위조, 다른 제품 Agent 수정/호출, Backend/LLM/이메일 실행, Git staging/commit/push/pull/merge/rebase/reset을 하지 않았다.
사용자·CT의 검토를 기다리며 STEP03은 진행하지 않는다.
