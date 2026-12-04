# Producer Runtime V0.1 — 기술·검증·인계 보고서

2026-12-04 KST | TEAM HOPE | 김형석 × CT × Codex

## 결과와 범위

Producer 전용 오프라인 Runtime을 구현했다. 신규 Runtime **41 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, 기존 Mapper 회귀 **42 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, 최종 검증 프로세스 exit code **0**이다. 이번 결과는 실제 LLM 제작 능력이나 공동 통합 완료를 의미하지 않는다.

Worktree: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`

Branch: `feature/ai-producer-agent`

기준 HEAD: `dbe3747ad9cd898ea437eb0085feba8fc9f95f8d`

GitHub 기준: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/dbe3747ad9cd898ea437eb0085feba8fc9f95f8d

이하 경로는 위 Worktree 기준이다. 신규 파일은 아직 미추적 상태이며 기존 Commit을 변경하지 않았다.

## 구현 파일과 재사용

| 경로 | 책임 |
|---|---|
| `agent-service/producer_runtime.py` | HostContext, 4단계 실행, 조기 중단, 모델 loop, 구조·업무 검증, 순수 SavePlan 변환 |
| `agent-service/producer_runtime_tools.py` | B04/B06/B12/B13 메모리 Mock, 실제 args/응답 계약 검증, 호출 ledger |
| `agent-service/producer_runtime_policy.json` | 공식 producer-v0.1 System Prompt, PR-001~009, PS-01~09 원문 사본 |
| `agent-service/producer_runtime_fixtures.py` | ScriptedFake 응답·도구 요청 구성, Fixture Replay임을 명시 |
| `agent-service/tests/test_producer_runtime.py` | 신규 41개 Runtime 테스트 |
| `agent-service/verify_producer_runtime.py` | Runtime suite, 원본 7종 실제 trace, 별도 Mapper 회귀, 해시 증거 기록 |
| `agent-service/PRODUCER_RUNTIME_PLAN_20261204.md` | 구현 계획과 범위 결정 |
| `agent-service/PRODUCER_RUNTIME_DEVELOPMENT_LOG_20261204.md` | 개발 과정, 실패 원인·수정, TITLE/CHANGES/TEST RESULTS/LIMITATIONS |
| `agent-service/P2_AI_Producer_Runtime_김형석_20261204_v0.1.md` | 본 기술·검증·인계 보고서 |

재사용한 `agent-service/model_adapter.py`(ModelAdapter, ModelTurn, ToolCall, ScriptedFake), `agent-service/agent_runtime.py`(Principal, canonical_hash, identifier), `agent-service/communication_agent.py`(AgentError, JSON/schema 검증)는 Communication 고정 Commit `1b6b6a7a78b708c55d0826d1711cca659c908c93`와 byte 일치를 확인했다. Communication Harness 업무 로직은 복제하지 않았다.

`agent-service/producer_plan_mapper.py`를 Runtime에서 직접 재사용한다. `agent-service/producer_plan_offline.py`, `agent-service/verify_producer_plan.py`, `agent-service/tests/test_producer_plan_mapping.py`는 수정 없이 기존 42개 회귀 및 별도 합성 승인 연결 검증에 사용했다. 원본 계약·Fixture는 `agent-service/producer_references/`의 기존 4개 JSON을 재사용했다. Backend 계약 고정 Commit은 `1eb00177a11a8fde22b75410d0d1b9bd20926a42`이다.

## 공식 설계와 책임 구분

공식 Design: https://docs.google.com/document/d/153Qpcw_WW2RhL1DV5CUmLg9_Jcecisrn81i9b0k_GoE/edit

Context V0.1: https://docs.google.com/document/d/1RVXBt-L9jl0sMC9khRcfUXN0PvMZ2iByp94D8iE0WjU/edit

Context V0.2: https://docs.google.com/document/d/1_4Tvd6a_g4-GTW0dSa0J0rl7zyAaDE0dSeVp-x85QIw/edit

Context V0.3: https://docs.google.com/document/d/1R9EghQgAxvNVGEa_-C5wCU2bFWPF2DcHJZpcffBwx0g/edit

재사용 인계: https://docs.google.com/document/d/1on-ElOAK4004BZnq-3cEEAg3DWHUhTXnTPdroTOJn_U/edit

원본 Prompt를 개정하지 않고 정책 JSON에 보존했다. 모델 context에는 System Prompt, PR 규칙, Skills, schema, brief, registry 식별 메타데이터, 검증된 도구 응답을 넣는다. Fixture 전체나 expected_output을 context에 넣지 않는다. 검색 전 Registry excerpt도 제외한다. Prompt Injection 방어는 Python 도구 allowlist·scope·권한·결과 검증으로 강제한다. 실제 모델이 주입 문구를 이해하고 거부하는 능력은 검증하지 않았다.

| 내부 단계 | Skills | 모델 판단 책임 | Tool/Python 책임 |
|---|---|---|---|
| Brief & Scope Analysis | PS-01 Client Brief, PS-02 Creative Scope | 제작 의도·창작 범위 제안 | B04/B06 Host 사전 조회, scope/revision/coverage/필수 정보 검사 |
| Production Planning | PS-03 Budget, PS-04 Crew, PS-05 Equipment, PS-06 Schedule, PS-07 Post-production | 옵션·인력·장비·후반·일정 제안 | B12/B13 Mock, 출처·단가 유효성 및 수량·일수·일정 검증 |
| Risk & Validation | PS-08 Risk & Contingency | 위험·완화·예비비 제안 | 치명적 패턴 조기 중단, 위험·근거·schema 검사; 가격/예비비 금액 확정 금지 |
| Estimator Handoff | PS-09 Handoff | 미해결 조건·Producer Fee 의도 제시 | false 승인 플래그, option/item 연결, 중복 비용 검증, 기존 Mapper 변환 |

네 단계는 내부 trace이며 공개 상태/API나 별도 9개 Agent가 아니다. PS-01/02/08 일부는 결정적 Python gate, 계획의 의미 판단은 ScriptedFake 저장 응답으로 대체한다. 모든 Skill이 실제 LLM으로 독립 실행된 것은 아니다.

## 실행 흐름과 경계

`ProducerInput + HostContext → 기존 JSON Schema → principal/project/revision/snapshot/registry/digest → B04/B06 Mock → 필수 정보·안전·일정 조기 중단 또는 ScriptedFake loop → B12/B13 Mock → ProducerOutput 구조/근거/단가/일정/위험 검사 → PlanMapper.map_native → SavePlan 요청 객체`

Runtime은 원본 expected_output을 직접 읽지 않는다. Fixture 전용 모듈이 저장 응답을 ScriptedFake에 공급하며 Runtime은 이를 검사한다. P00/P02/P03/P04/P06은 실제 입력과 조회 결과에서 최소 중단 결과를 구성하므로 원본 기대 출력 전체와 byte 동일성을 주장하지 않는다. 검증 기준은 기대 decision, schema, can_submit_estimate=false, REVIEW_REQUIRED 및 실제 Runtime 출력과 SavePlan.producer_result 일치이다.

허용 도구는 B04 GET project, B06 GET emails, B12 POST rag/search, B13 GET rates 네 가지이며 모두 메모리 응답이다. project_id는 Host가 주입한다. 호출 전 args와 허용 목록을 검사하고 응답 envelope, source/chunk/excerpt, scope, 날짜별 단가를 검사한다. B12는 검색 엔진이 아니라 등록된 검색 응답 replay로서 query 관련성은 평가하지 않는다. 저장·review 생성·B29·B14는 등록하지 않았다.

로그에는 actor(host_preflight/model_requested), call_id, operation, method/path, request/response digest, backend_request_id, 성공/실패를 남긴다. 자유 텍스트 query·이메일·예외 원문은 공유 ledger에서 제외한다. 검증 전 거절 요청은 실제 실행 ledger에 넣지 않으며 결과 error code로 구분한다. 케이스 JSON의 output/save_request는 합성 실행 증거다.

오프라인 시험용 한도는 model 5회, tool 20회(Host 2회 포함), 모델 응답 2초, 실행 10초, 출력 128KiB, 입력/context 512KiB, max_output_tokens=16384이다. 공동 승인 운영값이 아니다. 재시도는 없다. 기존 context.limits, 저장된 이전 계획/사람 결정의 확장은 아직 지원하지 않고 차단한다. HostContext.from_input은 테스트 convenience이며 실제 인증 수단이 아니다.

## 원본 7종 실제 결과

| Case | 판단 | 모델 호출 | B04 | B06 | B12 | B13 | 결과 출처 |
|---|---|---:|---:|---:|---:|---:|---|
| P00-BASE | REVIEW | 0 | 1 | 1 | 0 | 0 | 결정적 필수 정보 중단 |
| P01-NORMAL | GO | 3 | 1 | 1 | 1 | 12 | Fixture Replay |
| P02-MISSING | REVIEW | 0 | 1 | 1 | 0 | 0 | 결정적 필수 정보 중단 |
| P03-NO-EVIDENCE | REVIEW | 1 | 1 | 1 | 1 | 0 | 검색 결과 없음 중단 |
| P04-SCHEDULE | REVIEW | 0 | 1 | 1 | 0 | 0 | 일정 충돌 중단 |
| P05-BUDGET | REVIEW | 3 | 1 | 1 | 1 | 12 | Fixture Replay |
| P06-RISK | NO-GO | 0 | 1 | 1 | 0 | 0 | 명시적 치명 위험 중단 |

**모든 사례**: REVIEW_REQUIRED, can_submit_estimate=false, Runtime 저장/B29/B14/사람 검토 생성 각각 **0회**. 실제 실행 ledger에 B04/B06/B12/B13 이외 operation이 없음을 별도로 assert했다. P01의 GO는 미리보기 제안이다. B13 12회는 6일 × crew/equipment 조회이며 운영 최적화 결과가 아니다.

## 실제 검증과 재현

Producer 전용 `agent-service/.venv` Python **3.12.10**, jsonschema **4.25.1**, referencing **0.37.0**, httpx2 **2.17.0**. requirements-producer.txt와 환경 패키지는 변경/설치하지 않았다. 다른 Communication .venv를 사용하지 않았다.

Worktree에서 PowerShell:

```powershell
Set-Location agent-service
.\.venv\Scripts\python.exe -B verify_producer_runtime.py
```

이 runner는 신규 Runtime suite와 7종 trace를 검증한 후 별도 프로세스로 `.venv\Scripts\python.exe -B verify_producer_plan.py`를 실행한다. 새 timestamp 디렉터리에 기록한다.

| 검증 | PASS | FAIL | ERROR | SKIP | 시간 | exit |
|---|---:|---:|---:|---:|---:|---:|
| 신규 Runtime suite | 41 | 0 | 0 | 0 | 28.028110초 | 0 |
| 기존 Mapper suite | 42 | 0 | 0 | 0 | 아래 verifier 시간에 포함 | 0 |
| Mapper verifier(7종 및 합성 승인 연결 포함) | PASS | — | — | — | 6.302094초 | 0 |
| 전체 Runtime verifier | PASS | — | — | — | 42.045028초 | 0 |

Communication 211 PASS는 DAY03 고정 Commit 검증의 기존 결과이며 이번에 반복하지 않았다. 신규 41개에 포함하지 않는다.

추가 34개는 필수 정보/치명 위험 조기 중단, 프로젝트 혼입, stale revision/snapshot/registry, 근거 없음·허위 근거·허위 단가·만료·float 버전, 일정 충돌, 비용 중복, schema/승인 변조, 금지 도구/강제 project_id/top_k/빈 query, 모델·도구 횟수와 두 timeout, 중복 call_id, 중복 JSON key, 오류 비노출, 정답 context 제외, 미검색 excerpt 제외, 입력 크기, 새로운 case/project 이름, 주입에 따른 B29 요청 차단, live adapter 차단, 잘못된 tool 응답을 포함한다. 새 project/case 이름 변형 테스트가 PASS하여 원본 Case ID 분기에 의존하지 않음을 확인했다. 개별 이름과 결과는 report.json의 runtime_tests.records에 있다.

## 실행 증거 경로

최종 Runtime:
`agent-service/evidence/producer-runtime-20261204T124310042164+0900/report.json`

동일 디렉터리의 `runtime-unittest.txt`, `P00-BASE.json`~`P06-RISK.json`, `mapper-run.stdout.txt`, `mapper-run.stderr.txt`에 테스트별 기록·도구 ledger·실제 출력·SavePlan 요청이 있다. `development-runs/`는 초기 실패/수정 후 로그, `handover-manifest.json`은 최종 파일 목록·해시·Git·패턴 보안 검사 결과다.

기존 Mapper 회귀 및 합성 승인 연결:
`agent-service/evidence/producer-plan-20261204T124345670864+0900/report.json`

해당 report의 group_b는 기존 방식의 합성 `plan_version_id=PLANV-EXAMPLE`, `plan_review_id=PLANREV-EXAMPLE` 연결이며 실제 review 생성이나 상태 전이 실행이 아니다.

## 보존·제한·인계

최종 Git status는 기존 미추적 8개 + 이번 신규 35개, 총 43개 untracked이다. 추적 변경과 staged 변경은 0개다. 신규 35개는 코드/정책/테스트/runner 6개, 문서 3개, 실행 증거·manifest 26개이다. credential 정규식 6종과 환경/DB 파일명 검사를 수행했고 발견 항목은 0개다. 이는 제한된 패턴 검사이며 완전한 보안 감사는 아니다. 최종 테스트 당시 코드·정책·테스트·runner 6개 SHA-256은 현재 파일과 모두 일치한다.

기존 추적 파일 및 보존 대상 8개를 포함한 93개 파일은 최종 실행 전후 SHA-256 동일. 추적 파일의 `git diff HEAD`는 비어 있다. 원본 Schema/Fixture 4개, 공통 재사용 3개는 Mapper verifier의 원본/고정 Commit 대조까지 통과했다. 보존 대상 8개는 기존 DAY04 Drive 영수증·인계·개발일지 3개와 기존 final-review/cache-recovery 5개이다. 삭제·덮어쓰기·stage하지 않았다. 신규 코드와 문서 및 증거만 추가했으며 전체 목록은 handover-manifest.json에 기록한다.

실제 LLM/Backend/DB/B12 RAG/사람 검토/B29/B14 연동은 NOT_TESTED. Runtime 7종과 Mapper 검증의 socket.connect 시도는 0회. 테스트 suite도 socket.connect를 차단했다. 실제 인증·운영 동시성·최신 revision 조회·재시도·운영 모델 어댑터는 미구현이다. timeout은 협조적 async 실행에 대한 제한으로 OS 격리나 임의 플러그인 sandbox가 아니다.

P06 안전 검사는 합성 이메일의 좁은 명시적 패턴이며 일반 자연어 안전 평가를 보장하지 않는다. P05 예산 판단은 저장 모델 응답이며 Python이 임의 가격 기준을 만들지 않는다. 근거 ID/출처 검증은 제안 내용 전체의 사실성 보증이 아니다. 13 Knowledge Base 승인·Backend 적재를 가정하지 않는다.

Runtime 신규 문서는 로컬 저장 완료, Drive 저장은 **NOT_SAVED**. 기존 DAY04 공식 Drive 자료는 보존했다. 공동 통합은 **REVIEW_REQUIRED**. 팀은 Prompt/Skills 및 한도, 실제 Host 권한·최신 상태 계약, Backend 도구와 정책, 위험·예산 판단 범위를 검토해야 한다. Live 모델 평가·통합 테스트와 공식 문서 저장은 다음 승인 범위에서 수행한다. Commit/Push/PR/Merge/Rebase/배포는 이번 단계에서 수행하지 않았다.
