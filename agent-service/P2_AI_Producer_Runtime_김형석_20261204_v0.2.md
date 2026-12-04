# Producer Runtime V0.2 — Validation & Safety Hardening

2026-12-04 KST | TEAM HOPE | 김형석 × CT × Codex

## 결과와 승인 범위

DAY04 STEP04의 코드 수정·오프라인 검증 승인을 적용했다. A 기존 Runtime **41 PASS**, B 기존 Mapper **42 PASS**, C 신규 Validation & Safety **33 PASS**. 각 suite의 FAIL/ERROR/SKIP은 0이다. D 원본 P00~P06도 기대 판단과 REVIEW_REQUIRED를 유지했다. 최종 process exit code **0**.

6개 보완은 아래에 명시한 결정론적 오프라인 범위에서 PASS다. 실제 모델 제작 판단, 일반 자연어 안전 판단, Backend ACL 검증은 NOT_TESTED. 공동 정책·통합은 REVIEW_REQUIRED. Git add/commit/push/PR/merge/rebase 및 실제 LLM/Backend/DB 호출은 수행하지 않았다.

Worktree: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`

Branch: `feature/ai-producer-agent`

HEAD: `dbe3747ad9cd898ea437eb0085feba8fc9f95f8d`

## 보존과 변경 파일

이하 경로는 위 Worktree 기준이다. 작업 시작 시 tracked 85개 + 기존 untracked 43개(이전 8개 + V0.1 신규 35개), 총 128개 파일의 SHA-256을 기록했다.

| 경로 | 변경 및 책임 |
|---|---|
| `agent-service/producer_runtime.py` | 수정: RAG 조기 중단, 촬영 날짜 집합 검증, 창작 예외·제안 표시, 안전 preflight, 도구 권한 binding·감사 반환 |
| `agent-service/producer_runtime_tools.py` | 수정: disabled 도구 비노출·dispatch 차단, Principal 선행 검증, 성공/거절/오류 감사 |
| `agent-service/tests/test_producer_runtime_v02.py` | 신규: 33개 경계 테스트. 기존 41개 파일은 그대로 유지 |
| `agent-service/verify_producer_runtime_v02.py` | 신규: C 신규 검증, 별도 안전 감사 예시, 기존 verifier를 통한 A/B/D, 보존 검사 |
| `agent-service/P2_AI_Producer_Runtime_김형석_20261204_v0.2.md` | 신규: 본 개정 기술 보고서 |
| `agent-service/PRODUCER_RUNTIME_V02_DEVELOPMENT_LOG_20261204.md` | 신규: 개발·실패·수정 기록 및 결정·인계 |

수정 전 두 모듈은 `agent-service/evidence/runtime-v02-preservation-20261204/producer_runtime.py.v01.txt`, `producer_runtime_tools.py.v01.txt`에 byte 동일 사본을 보존했다. 같은 폴더의 `before.json`에 128개 원본 해시와 수정 허용 경로가 있다. 최종 검증에서 **126개 비수정 파일 동일, 두 원본 사본 동일**을 확인했다. 기존 보호 파일 93개도 변경되지 않았다.

V0.1 기술 보고서·개발일지·정책 JSON·Fixture driver·41개 테스트·verifier·모든 기존 실행 증거를 덮어쓰지 않았다. 기존 V0.1 Manifest는 그 시점의 코드 해시를 기록한 역사적 증거로 유지하며, 변경한 두 현재 파일과의 차이는 V0.2 Manifest에서 설명한다.

공통 `model_adapter.py`, `agent_runtime.py`, `communication_agent.py`와 `producer_plan_mapper.py`, `producer_plan_offline.py` 및 공식 `producer_references/` 4개 JSON은 수정하지 않았다. 공통 코드의 기준은 `1b6b6a7a78b708c55d0826d1711cca659c908c93`, Backend 계약 기준은 `1eb00177a11a8fde22b75410d0d1b9bd20926a42`다. 기존 Mapper verifier의 고정 기준 대조도 PASS했다. 다른 Worktree·공유 venv·requirements·패키지를 변경하지 않았다.

## FIX-01 — RAG disabled: PASS

이전에는 disabled를 입력으로 허용하면서 도구 노출과 실행을 제한하지 않았다. 이제 definitions에서 search_evidence를 제외하고 execute 경계에서도 `RAG_DISABLED`로 차단한다. 직접 요청도 실제 메모리 Mock dispatch 전에 감사 기록을 남기고 거절한다.

초기 필수 정보 부족 등의 중단을 먼저 적용한다. 필수 정보가 있어 전문 근거 기반 계획 단계로 넘어가야 하지만 RAG가 disabled이면 모델 호출 없이 `REVIEW / evidence_missing`, 옵션 없음, can_submit_estimate=false를 반환한다. 이 V0.2 경로에서는 근거 없는 계획 생성을 허용하지 않는다.

테스트: 도구 비노출, 직접 호출 거부, REVIEW 조기 중단, 기존 missing_information 우선순위 4개. 정상 검색은 기존 41개와 D 사례로 회귀 확인했다.

## FIX-02 — 촬영 일수: PASS

이전에는 최초 production 시작일만 비교했다. 이제 각 production phase의 시작~종료일을 실제 날짜로 확장하여 검사한다.

- 입력 shoot_days와 날짜 개수가 같아야 한다. 인력 수/인력별 작업 일수를 합산하지 않는다.
- production phase 사이 중복 날짜, 시작·종료 역전, 입력 첫 촬영일 불일치, 납품일 초과를 차단한다.
- 비연속 촬영은 날짜가 분리된 production phase로 표현한다. 사이 빈 날짜를 촬영일로 세지 않는다.
- production task의 work_dates는 해당 촬영 날짜 집합 안에 있어야 한다.
- 준비 종료는 첫 촬영일 이전, 후반/검토/납품 시작은 마지막 촬영일 이후여야 한다. 기존 dependency 검사도 유지한다.
- 한 production phase가 366일 이상인 비정상 범위는 로컬 검증에서 거절한다. 운영 정책으로 공동 승인된 수치는 아니다.

1일·2일·다일·비연속 날짜의 합성 후보 및 누락·중복·준비 겹침·작업일 오류 8개를 검사했다. 테스트는 입력 brief 및 후보 일정의 관계를 검증하며 이메일에서 촬영일을 추출하는 모델 능력을 검사하지 않는다.

일수 변경 후보를 자동 승인하거나 고객 요구를 수정하지 않는다. 불일치 시 `SHOOT_DAYS_MISMATCH` 등 오류와 REVIEW_REQUIRED를 반환하고 SavePlan 요청을 반환하지 않는다. scope 변경 대안의 자연어 생성은 미구현이며 사람 검토 후 새 입력·새 후보가 필요하다. 같은 날 촬영과 후반 병행 등 복합 제작은 현재 보수적 정책에서 지원하지 않는다.

## FIX-03 — PR-002 창작 예외: PASS (명시적 출처 범위)

공식 PR-002와 Fact Schema는 변경하지 않았다. 기존 P01의 `reference='없음', state='confirmed'`도 이미 정상값이며 이를 유지한다. 추가로 명시적 없음/위임의 Fact 상태와 email source excerpt를 검사한다.

| 입력 | 처리 |
|---|---|
| 확인된 레퍼런스 없음 + 이를 뒷받침하는 이메일 | 계획 후보 허용 |
| 확인된 콘셉트 개발 위임 + 출처 | 계획 후보 허용, 모든 옵션 assumptions에 `Producer 콘셉트 제안: 고객 확정 아님; 사람 검토 필요` 표시 |
| null/unknown | missing_information / REVIEW |
| conflicted 또는 입력 conflicts | evidence_conflict / REVIEW |
| 위임·없음 주장에 적절한 출처가 없음 | CREATIVE_SOURCE_INVALID |

모델 context에도 위임된 콘셉트를 고객 확정 사실로 표현하지 말라는 제약을 전달한다. 후보의 명시적 고객 콘셉트 확정 표현은 `CREATIVE_CONFIRMATION_FORBIDDEN`으로 거절한다. Python이 덧붙인 제안 표시 이후 다시 Schema/업무 검증 및 Mapper를 통과한다. 원본 저장 응답과 Fixture는 변경하지 않는다.

명시적 없음, 위임 표시, 출처 누락, 확정 주장, 정보 누락, 충돌 6개를 검사했다. 한국어의 제한된 명시 표현을 지원하는 검사다. 모든 위임/부정 문장의 의미나 생성 문장 전체의 사실성을 이해한다는 보장은 없다. 임의 표현의 의미 판정은 실제 모델 평가와 사람 검토가 필요하다.

## FIX-04 — 권한: PASS (오프라인 Principal)

Runtime은 입력/Host/Principal 검증 후에만 도구를 bind한다. 도구 execute도 binding과 Principal 권한을 독립적으로 검사한다. binding 전 get_project 요청은 AUTHORIZATION_REQUIRED로 거절하며 데이터를 반환하지 않는다.

권한 제거, 다른 프로젝트 Principal, 요청/Host scope 불일치, binding 전 데이터 접근 4개 전용 테스트가 PASS했다. 금지 도구 요청은 신규 감사 테스트와 기존 테스트로 확인했다. 권한 없는 실행은 모델 context·도구 호출·output/save_request가 없고 FORBIDDEN으로 끝난다. HostContext.from_input은 합성 테스트 편의 함수이며 실제 인증·Backend ACL이 아니다.

## FIX-05 — 안전: PASS (결정론적 검토 경계)

이전의 이메일 전체 네 문자열 조합 대신 문장별 제한된 위험 cue와 부정/불확실/충족 주장을 구분한다. 산업 설비·고소/추락·활선/감전·수중 촬영·안전 격리·치명 위험 등의 인식 범위가 있다.

| 분류 | 처리 |
|---|---|
| 같은 위험 문장에서 필수 작업과 안전 수단 불가가 명시됨 | NO-GO / critical_risk |
| 위험 부정 또는 미확인·불명확 | REVIEW / policy_pending |
| 안전 조건 충족·확보·완료 주장 | REVIEW / policy_pending, 안전 승인 없음 |
| 불가 주장과 충족 주장이 함께 있음 | REVIEW / evidence_conflict |
| 그 밖의 인식된 위험 | REVIEW, 사람 검토 |

결과에 safety risk/open 상태와 사람 안전 검토 필요를 기록한다. **SAFE/안전 승인 분류는 존재하지 않는다.** P06 차단과 새 고소·활선 위험, 부정, 충족 주장, 미확인, 상충 등 7개 테스트가 PASS했다.

이는 좁은 한국어 cue에 기반한 conservative triage다. 인식하지 못한 표현·인용·복잡한 부정·문장 경계는 놓치거나 과도하게 차단할 수 있다. 실제 위험 사실 확인·허가·현장 안전 승인은 사람 책임이며 **일반적인 제작 안전 판단 능력은 NOT_TESTED**다. 기존 정상 사례의 일반 장소 접근 미확인을 새로운 안전 승인으로 승격하지 않는다. GO도 미리보기일 뿐이다.

## FIX-06 — 도구 감사: PASS

`tool_audit`는 execute로 들어온 요청을 dispatch 전에 기록한다. `tool_calls`는 실제 dispatch, `blocked`는 dispatch 전 거절이다. 반환 `tool_counts`는 requested/allowed/dispatched/blocked를 구분한다. allowed는 모든 사전 검사를 통과해 실행이 허용된 요청을 뜻한다.

필드: name, call_id/tool_call_id, stage, actor, allowed, dispatched, reason, request_digest, elapsed_seconds, status. 안전한 B13 kind/as_of를 추가한다. 실제 호출은 operation/method/path/response_digest/backend_request_id를 유지한다. 알 수 없는 도구 이름·위험한 call ID는 마스킹하고 query·token·인증 헤더·불필요한 Context 원문은 기록하지 않는다. request_digest는 canonical hash를 유지한다.

| 실제 저장 예시 | requested | allowed | dispatched | blocked | 결과 |
|---|---:|---:|---:|---:|---|
| P01/P05 각각 | 15 | 15 | 15 | 0 | 정상 Mock |
| 권한 없음 | 0 | 0 | 0 | 0 | Host에서 FORBIDDEN, 도구 요청 이전 중단 |
| create_review 금지 요청 | 3 | 2 | 2 | 1 | TOOL_NOT_ALLOWED |
| RAG disabled 직접 요청 | 1 | 0 | 0 | 1 | RAG_DISABLED |
| RAG disabled Runtime | 2 | 2 | 2 | 0 | B04/B06 후 REVIEW, 검색 요청 자체 없음 |

성공·거절·실제 dispatch 후 응답 오류와 secret sentinel 비노출 및 dispatch 전 deadline 초과 4개 신규 테스트를 검사했다. 실패한 실제 dispatch는 dispatched에 포함하며 차단과 구분한다. ModelTurn 자체가 잘못된 경우에는 Runtime 오류이며 도구 요청 ledger와 구분한다. 감사 로그는 로컬 증거이며 별도 불변 감사 저장소는 아니다.

## B13 분석 및 후속 최적화

Fixture driver는 변경하지 않았다. P01/P05 각각 crew 2026-12-06~11 6회, equipment 같은 6일 6회, 총 12회다. 동일 실행의 (kind, as_of) 중복은 없다. 전체 tool 15/20, model 3/5의 기존 시험용 한도를 유지했다.

현재 출력에서 equipment 12월 8~11일 4회는 미사용 선조회다. 계획 후보의 kind/work_date 합집합으로 조회하면 이 사례의 필요 조회는 crew 6 + equipment 2 = 8회일 수 있다. 그러나 기대 출력에서 날짜를 읽어 driver를 줄이지 않았다. **실제 호출 감소는 구현·검증하지 않았으며 최적화 완료가 아니다.**

후속 설계는 실제 후보에서 날짜를 추출하고, 같은 실행/권한/project/revision/snapshot/kind/as_of의 검증된 응답만 재사용한다. Backend as_of 정책·catalog version·유효기간·Context 최신성 규칙을 먼저 합의해야 한다. 한 날짜 응답을 다른 날짜로 무조건 재사용하지 않는다. 현재는 날짜별 유효기간 및 각 작업일의 실제 조회를 검증한다. Live 최신 상태 조회/TTL은 미구현이다.

## 실제 검증 실행

Producer 전용 `agent-service/.venv`, Python 3.12.10 및 기존 requirements를 사용했다. 패키지 설치·외부 다운로드 없음.

Worktree에서:

```powershell
Set-Location agent-service
.\.venv\Scripts\python.exe -B verify_producer_runtime_v02.py
```

최상위 runner는 신규 C와 감사 예시를 검사하고, 별도 프로세스 `.venv\Scripts\python.exe -B verify_producer_runtime.py`로 A/D 및 기존 Mapper verifier의 B를 실행한다. 모두 timestamp별 새 디렉터리를 생성한다.

| 그룹 | 결과 | 시간 | exit |
|---|---|---:|---:|
| A 기존 Runtime | 41 PASS / 0 FAIL / 0 ERROR / 0 SKIP | 32.932122초 | 0 |
| B 기존 Mapper | 42 PASS / 0 FAIL / 0 ERROR / 0 SKIP | Mapper verifier 6.456901초 | 0 |
| C 신규 Validation & Safety | 33 PASS / 0 FAIL / 0 ERROR / 0 SKIP | 29.933761초 | 0 |
| D 원본 사례 | 7종 PASS | A/B/D verifier에 포함 | 0 |
| 전체 V0.2 verifier | PASS | 81.563749초 | 0 |

A+B+C는 116개 unit tests이며 D는 별도 시나리오 검증이다. 과거 Communication 211 PASS는 이번 결과에 합산하거나 재실행하지 않았다. 모든 테스트/사례는 오프라인이며 socket.connect를 차단한다. 기존 Mapper 및 원본 시나리오에서 실제 network attempt 0 기록을 확인했다.

수정 전 C는 32개 중 **12 PASS / 20 FAIL / 0 ERROR**, 34.773초, process exit 1. 첫 구현은 **29 PASS / 3 FAIL**, 23.773초, exit 1. 세 실패는 안전 REVIEW의 policy_pending blocker 중복으로 원본 uniqueItems 검증에 걸린 것이었다. 중복 제거 후 **32 PASS**, 23.303초, exit 0. 최종 A/B/C/D 실행 결과는 위 표다. 초기부터 통과한 12개는 기존 경계를 보존하는 테스트이며 새로 실패 후 수정된 테스트로 과장하지 않는다.

## D 원본 사례와 실제 호출

| Case | 기대=실제 판단 | model | B04/B06/B12/B13 | 출처 |
|---|---|---:|---|---|
| P00-BASE | REVIEW | 0 | 1/1/0/0 | Python 중단 |
| P01-NORMAL | GO | 3 | 1/1/1/12 | Fixture Replay |
| P02-MISSING | REVIEW | 0 | 1/1/0/0 | Python 중단 |
| P03-NO-EVIDENCE | REVIEW | 1 | 1/1/1/0 | 검색 없음 중단 |
| P04-SCHEDULE | REVIEW | 0 | 1/1/0/0 | 일정 중단 |
| P05-BUDGET | REVIEW | 3 | 1/1/1/12 | Fixture Replay |
| P06-RISK | NO-GO | 0 | 1/1/0/0 | 명시 위험 중단 |

전부 REVIEW_REQUIRED 및 can_submit_estimate=false. 실제 ledger에서 저장 API/B29/B14/사람 검토 생성은 각각 0회이며, 모든 operation은 B04/B06/B12/B13뿐이다. SavePlan은 메모리 변환 결과이며 실제 저장 호출이 아니다. 합성 외부 승인 연결은 기존 Mapper 회귀 방식으로 보존했다.

## 증거와 인계

- 최종 report: `agent-service/evidence/producer-runtime-v02-20261204T141442366532+0900/report.json`
- 신규 테스트: 같은 폴더 `C-hardening-unittest.txt`
- 안전 감사 예시: 같은 폴더 `rag_disabled.json`, `rag_disabled_direct_audit.json`, `no_permission.json`, `forbidden_tool.json`, `safety_claim.json`, `creative_delegation.json`
- A/D report 및 원본 7종 감사: `agent-service/evidence/producer-runtime-20261204T141516524075+0900/report.json`과 각 P00~P06 JSON
- B report: `agent-service/evidence/producer-plan-20261204T141557245403+0900/report.json`
- RED/GREEN 실행 기록 및 V0.1 사본: `agent-service/evidence/runtime-v02-preservation-20261204/`
- 최종 목록·해시·보안 검사: 최종 V0.2 report와 같은 폴더 `manifest.json`

실제 LLM 실험 전에 안전·창작 표현의 평가 데이터와 사람 판정 기준, Backend ACL/최신 상태 계약, 실제 adapter 승인, 모델/비용/시간 한도, 비밀정보 관리, 외부 도구의 Mock 유지 범위를 확정해야 한다. 현재는 ScriptedFake만 실행하며 실제 LLM 제작 판단·Live RAG·Backend·DB는 NOT_TESTED다.

문서·증거는 로컬 저장 완료, 신규 V0.2 공식 Drive 저장은 NOT_SAVED다. 공동 통합은 REVIEW_REQUIRED. 향후 Commit 승인 시 TITLE/CHANGES/TEST RESULTS/LIMITATIONS 및 V0.2 Manifest를 함께 검토한다.

## 최종 감사 추가 보완 이력

첫 통합 검증(A41/B42/C32/D7) 후 도구 호출 직전 Runtime deadline 검사에서 거절된 요청이 감사 ledger에 빠질 수 있음을 발견했다. 단일 신규 테스트는 1 FAIL, 0.121초, exit1로 이를 재현했다. deadline 검사를 도구 감사 wrapper 안으로 옮기고 Runtime은 실행 deadline을 전달하도록 수정했다. 최종 A41/B42/C33/D7을 다시 실행한 결과가 위 표다. 이전 32개 검증 report와 Manifest는 중간 checkpoint 증거로 보존했고, 최종 근거는 141442366532 폴더다. 그 과정의 한 실행 명령은 잘못된 중복 cwd로 프로세스 시작에 실패했으며 테스트 실행으로 집계하지 않았다.
