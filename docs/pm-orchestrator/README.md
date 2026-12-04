# PM Offline 실행과 인계

상태: Offline Mock PASS / 실제 통합 NOT_TESTED / 전체 IN PROGRESS.

08 worktree 루트에서 기존 05 Python 환경을 사용한다. 신규 패키지 설치 없음.

```powershell
& ..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe -B agent-service/run_pm_offline.py --communication-service ../p2-hope-ai-production-manager/agent-service
```

다른 배치에서는 Python 실행 경로와 `--communication-service`를 해당 환경에 맞게 지정한다. 05 `agent_runtime.py`, `communication_agent.py`, jsonschema가 필요하다. 기준 Communication SHA는 `9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4`. 05 모듈을 이 폴더에 복제하지 않는다.

각 실행은 새로운 `agent-service/pm_orchestrator/evidence/<시각>/`에 report.json과 tests.txt를 저장한다. Exit 0은 테스트와 모든 scenario row 통과 및 unexpected IO 0을 의미한다. 공식 fixture 변경이나 실제 서비스 접근은 없다.

상세 설계: [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
최신 결과: [v0.2 수정 및 회귀 검증](BUGFIX_VERIFICATION.md). 기존 18개 + 신규 37개 테스트, 기존 35행 시나리오 PASS. Commit 선별 목록은 [COMMIT_SCOPE.md](COMMIT_SCOPE.md)를 따른다.

공식 보고서: [v0.2 Google Docs](https://docs.google.com/document/d/1MVWEkojJ8IaBpPdnvDL6nKvhBTu8NI3kcNJzQwEdxA8). 새 문서로 저장하고 제목·본문·부모 폴더·링크를 검증했다. 이전 보고서는 보존했다.

공식 fixture는 원본이며 `b29_success_synthetic.json`만 별도 PM 합성 성공 응답이다. 7종 Producer 판정 REVIEW_REQUIRED는 유지한다. 추가 dependency 설치, commit/push/merge, DB 조작, 외부 메일 및 LLM 호출은 하지 않는다.

최신 v0.3: [완료 상태 안전 검증](FINAL_STATE_VERIFICATION.md). 기존 55 + 신규 12 테스트와 35행 PASS. 새 계획 재개 계약은 REVIEW_REQUIRED.
공식 v0.3: https://docs.google.com/document/d/1q0RsXjxDNTIdfmciHACKfZ6UrGoqffQ1F2kqsdH__rU (제목·본문·부모 폴더·링크 검증 완료).
