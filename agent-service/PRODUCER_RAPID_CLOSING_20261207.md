# Producer 독립 개발 종료 · 공동 통합 인계

2026-12-07 · 김형석 · TEAM HOPE · 예비 발표 12/09

Producer 독립 개발을 종료하고 공동 통합으로 인계한다. 전체 프로젝트 DONE 또는 종단 통합 성공을 뜻하지 않는다. 이번 종료 작업은 STEP09 파일 검토·선택 Commit·Producer feature Push이며 제품 변경·전체 테스트 반복·추가 LIVE는 없다. 최종 Commit/원격 SHA와 저장 검증은 별도 RAPID_CLOSING_RECEIPT에 기록한다.

## 바로 실행

저장소 루트, 기존 Python3.12/jsonschema/referencing 환경:

```powershell
$env:PYTHONIOENCODING='utf-8'
.\agent-service\.venv\Scripts\python.exe -B agent-service/producer_offline_demo_20261207.py --output agent-service/evidence/producer-demo-NEW
```

새 출력 디렉터리만 허용한다. 다른 PC는 자신의 Python 경로를 사용한다. 새 환경 설치/팀원 PC 재현은 미검증이다. 확정 실행 증거는 `evidence/offline-demo-20261207/run-02/report.json`이다.

## 팀별 시작점

| 담당 | 즉시 사용할 자료 | 반드시 지킬 조건 |
|---|---|---|
| Communication | run-02/producer-input.json의 communication_result, brief, coverage, source_registry | 분석 결과·프로젝트 revision·출처를 함께 연결; 실제 Agent 연결 미검증 |
| Producer | 실행기, producer-original-schemas.json, producer-output.json | P01 합성 Fixture 재생. GO여도 REVIEW_REQUIRED, can_submit_estimate=false |
| PM | estimator-handoff-candidate.json, agent-run-candidate.json, *.result.json | P01에서 Estimator 배정 금지. Backend Run과 memory checkpoint 매핑은 후보 |
| Estimator | producer-output.json의 options/rate_refs/cost_items 및 인계 후보 | Native pending_review는 UNRESOLVED_POLICY. 봉투는 Estimator Context가 아니며 별도 매핑 필요 |
| Backend | save-plan-preview.json, contract-checks.json | 진단 저장·재조회·receipt/hash/version 검증 필요. 현재 저장/리뷰 ID null |
| Frontend | frontend-preview.json, PRODUCTION_PLAN_PREVIEW.md, live-failure-display.json | DEMO/FIXTURE_REPLAY 표시, LIVE 실패는 별도. 자동 fallback·승인 표시 금지 |

공통 P01: `MOCK-PRD-P01-NORMAL`, revision1, `MOCK-SNAPSHOT-P01-NORMAL`. 기존 FE 시연 `PRJ-001`과 혼합하지 않는다. B35~B39 후보의 workflow=intake, symbolic stage, sequence, expected_revision은 담당자 공동 확인 대상이다. Mock 근거를 Backend 검증 근거로 승격하거나 가상 plan/review ID를 발급하지 않는다.

## 검증 및 한계

STEP09 실제 실행: Runtime8개+과거 LIVE 실패 표시1개, 기대 동작9/9 확인. 후보 계약 형식8/8 PASS. 정상Output Schema/업무규칙/SavePlan 매핑 확인, 오류·중단은 원래 FAIL/REVIEW를 보존했다. Runtime/원본10개 해시 보존. 기존251/77/7/14 기록은 중복 합산하지 않는다. 이번 종료에서는 증거·현재 파일 무결성만 확인한다.

세 번 LIVE는 각각 TIME_LIMIT, RUNTIME_MODEL_TIMEOUT, MODEL_RESPONSE_OR_TRANSPORT_ERROR로 실패했고 최종Output은 없다. 현재 정상 계획은 Offline 합성 결과다. PM/Estimator/Communication/Backend/Frontend 실제 E2E, 팀원 재현, 공동 계약 승인, Native 정책 해결, Human Evaluation은 미완료다. 추가 LIVE나 Runtime 기능 개발 없이 공동 통합 담당자의 작업으로 분리한다.

## 공식 자료

- [STEP09 기술·통합 인계](https://docs.google.com/document/d/1yeKE1pOe4TVWVsdownILWOQ2DQqOj9xY/edit)
- [제작계획 Preview](https://docs.google.com/document/d/1eWIjrN44NdqaOpTiZAUeQVPJ9SMSzHhg/edit)
- [재현 패키지](https://drive.google.com/file/d/1o5cQbOxMaX4g4LSCTU2MR6k0Fc8AcMf6/view)
- [BRAINSTORM 전달문](https://docs.google.com/document/d/1MM4aA7OKG6E8xp0D71YSQj7CeTm7gKUN/edit)
- [STEP09 저장 검증](https://drive.google.com/file/d/12IXZ5GRwvqJJ9EvPVmrpfxRfq6aC-Pqs/view)

선택 보존 대상은 실행기, 직접 재현 의존 참조, 최종run-02 결과 및 인계문서다. ZIP·중간run-01·과거 운영 승인 스크립트·보호 저장소·다른 작업의 미추적 자료는 Stage하지 않는다. 기존 파일·Worktree를 삭제하지 않는다. 이번 사용자 명시 승인으로 Commit/Push를 수행하며 PR/Merge는 수행하지 않는다.
