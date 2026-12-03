# Producer Plan Mapping — Phase B #01

TEAM HOPE · 김형석 × CT × Codex · 2026-12-03 (Asia/Seoul)

**결과: 신규 오프라인 42 PASS / 0 FAIL / 0 ERROR / 0 SKIP, exit 0.**
구현 및 오프라인 검증 완료. 공동 계약/팀 재현/공식 Drive 저장은 남아 있으므로 프로젝트 전체 DONE 아님.
사용자 Phase B #01 요청문을 구현 기준으로 사용했다. 실제 LLM/Backend/DB 호출 없음.

## A. 환경과 원본 확인

- Repository/worktree root: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`
- Git common repository: 인접 `p2-hope-ai-production-manager`의 연결 worktree.
- Branch: `feature/ai-producer-agent`.
- HEAD: `290525d572d3b1d772cf35f416984629aa52fec4`.
- 시작 상태 clean, agent-service에는 `.gitkeep`만 존재했다.
- 다른 worktree: Communication `feature/ai-communication-mock` / 9f08282,
  Estimator `feature/ai-estimator-agent` / 290525d, Backend detached 9d59533.
  별도 Codex 세션의 실행 여부는 확인하지 못했다. 다른 worktree의 파일은 변경하지 않았다.
- Communication 기준 commit `1b6b6a7a78b708c55d0826d1711cca659c908c93` 로컬 존재 확인.
- Backend 기준 commit `1eb00177a11a8fde22b75410d0d1b9bd20926a42` 로컬 존재 확인.
- 브랜치 생성/전환, checkout/reset/stash/merge/rebase, commit/push/PR 미실행.
- 기존 공식 workspace `.venv` Python 3.12.10, jsonschema 4.25.1, httpx2 2.17.0,
  referencing 0.37.0 재사용. 설치/의존성/환경 파일 변경 없음.
- sandbox 계정의 Python 원본 경로 접근 문제로 첫 실행 exit 1. 동일 가상환경의
  오프라인 실행만 escalation으로 해결했다. 프로젝트 소스는 EZ 경로에 저장하지 않았다.

OpenAPI V0.8 Candidate / OpenAPI 3.1.0 / info.version 0.3 / envelope 1.1.
Drive 원본 SHA-256: `206d488a2808245bd2744624d5d1ffcfbf65fabefa650831c1f94f586ea42380`.
고정 commit SHA-256: `52b146ac9651303a974dfa418fabad966390d32547a48a121cdd0da03ec403ff`.
bytes는 다르지만 파싱한 JSON 구조/값은 일치한다. 원본을 정규화하여 덮어쓰지 않았다.
Fixture 출처·전체 해시는 [원본 목록](producer_references/README.md), 실행 비교는 report.json에 있다.

실제 조회·관련 절 검토한 인계/설계 문서:

- [05 통합 인계 V0.2](https://docs.google.com/document/d/1h0tEE-ruG2_Uwq3ioiPSMzRoHzzpALawYBPxDyOvVaA/edit)
- [Producer 재사용 인계 V0.2](https://docs.google.com/document/d/1on-ElOAK4004BZnq-3cEEAg3DWHUhTXnTPdroTOJn_U/edit)
- [Producer Design V0.1](https://docs.google.com/document/d/153Qpcw_WW2RhL1DV5CUmLg9_Jcecisrn81i9b0k_GoE/edit)
- [Context V0.1](https://docs.google.com/document/d/1RVXBt-L9jl0sMC9khRcfUXN0PvMZ2iByp94D8iE0WjU/edit)
- [Context V0.2](https://docs.google.com/document/d/1_4Tvd6a_g4-GTW0dSa0J0rl7zyAaDE0dSeVp-x85QIw/edit)
- [Context V0.3](https://docs.google.com/document/d/1R9EghQgAxvNVGEa_-C5wCU2bFWPF2DcHJZpcffBwx0g/edit)

Git 고정 원본의 PRODUCER_MODULE_HANDOVER, BACKEND_SERVICE_INTEGRATION, README와
model_adapter, agent_runtime, communication_agent, backend_adapter를 확인했다.
Backend producer_compat, plan_schemas, plan_service, transition_service,
tests/test_production_plan.py 및 지정 JSON 3종을 읽었다. Backend 코드를 import/실행하지 않았다.

## B. 구현 및 책임 경계

| 파일 | 구현/재사용 |
|---|---|
| producer_plan_mapper.py | 순수 native Mapper, 원본 Schema 검증, 저장 응답 연결 검증, 합성 B29 후보 구성 |
| producer_plan_offline.py | 테스트 전용 MockTransport save/detail 실행과 실제 호출/차단 기록 |
| tests/test_producer_plan_mapping.py | 신규 정상·실패 테스트 42개 |
| verify_producer_plan.py | 원본/고정 commit 대조, 신규 suite 실행 및 사례별 JSON 증거 저장 |
| producer_references/*.json | 공식 원본 4개 bytes 보존 |
| communication_agent.py | 05 기준 commit 원본 재사용: read_json/validate, 외부 schema 참조 차단 |
| agent_runtime.py | 같은 원본 재사용: canonical_hash를 로컬 테스트 지문에만 사용 |
| model_adapter.py | 같은 원본 그대로 재사용. ModelAdapter/ModelTurn/ToolCall/ScriptedFake 경계 확인, 이번 실행 호출 없음 |
| PRODUCER_PHASE_B_PLAN_20261203.md | 작업 범위, 구현 순서와 Decision Log |
| PRODUCER_DEVELOPMENT_LOG_20261203.md | 실제 개발/검증 일지 |

재사용한 Python 3개는 **같은 상대 경로, 고정 commit과 bytes 일치**다. 공통 모듈을
별도 이름으로 재구현하지 않았다. Principal.require는 호스트 권한 검사, MemoryRunStore는
메모리 저장 전용이라 순수 Mapper에는 불필요하여 사용하지 않았다. BackendAdapter는
B04~B09/Communication 계약 전용이므로 수정·상속하지 않았다. 기존 httpx2.MockTransport 사용.

`PlanMapper.map_native()` 입력: 원본 ProducerInput, ProducerOutput, 검증된 project_id/revision,
expected_plan_version, source_registry, snapshot_id. 반환: SavePlan 7개 필드.
원본 output/registry를 deepcopy로 보존한다. source_refs/source_email_ids는 공식 7종대로 빈 배열.
원본 이메일 참조/registry는 유지한다. project/revision/snapshot 대조, 엄격한 정수,
등록된 source/evidence ID 및 demo/mock provenance를 검사한다.
handoff.can_submit_estimate=false, blockers/missing/conflicts/risks/정책을 보존한다.
Mapper는 명시적 demo/mock만 지원한다. LIVE Context는 지원하지 않으며 자동 전환하지 않는다.
초기 테스트는 plan version 0이며 함수는 호출자가 검증하여 제공한 기존 version도 그대로 전달한다.

Producer는 업무 계획과 판단을 반환한다. PM/Harness는 인증, 실제 저장/조회,
Idempotency-Key, 최신 프로젝트/계획 상태와 외부 검토를 관리한다.
Mapper는 HTTP/DB/인증/키 발급/승인/상태 전이를 하지 않는다.
`transition_candidate()`는 PM/Harness가 사용할 로컬 후보 검사이며 승인이나 Backend 자격 판정의 대체가 아니다.
공통 API/enum/schema/금액 계산/공유 Fixture 변경 없음. 07/08/10 전체 구현 없음.

## C. Group A — 원본 7종

각 사례를 독립 MockTransport 세션으로 실행했다. 원본 input/expected_output을 Mapper에 넣고
공식 case.request 전체와 비교했다. 기대 request를 반환값으로 사용하는 구현 없음.

| Case | Producer | SavePlan Schema | 공식 요청 일치 | Mock 저장/조회 | 로컬 견적 경계 | B29 | B14 | 사람 검토 생성 | 결과 |
|---|---|---|---|---|---|---:|---:|---:|---|
| P00-BASE | REVIEW | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |
| P01-NORMAL | GO | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |
| P02-MISSING | REVIEW | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |
| P03-NO-EVIDENCE | REVIEW | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |
| P04-SCHEDULE | REVIEW | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |
| P05-BUDGET | REVIEW | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |
| P06-RISK | NO-GO | PASS | PASS | PASS | REVIEW_REQUIRED | 0 | 0 | 0 | PASS |

매 사례의 호출 기록은 POST production-plans 1회, 반환된 plan_version_id를 사용하는 GET 1회다.
plan_id/plan_version_id/version/content_hash, input revision/current/snapshot과 원본 결과/registry 보존을 확인했다.
B29/B14/검토 호출 횟수는 실제 MockTransport.calls에서 계산했다.
P01 GO는 미리보기 가능 판단이며 사람 승인/견적 진행 허가가 아니다.

**중요한 증거 구분:** 공식 native Preview에는 save/detail 응답이 없다. 테스트가 만든
LOCAL_SYNTHETIC_TEST_DOUBLE 응답을 사용했다. 해당 hash는 요청의 로컬 canonical 지문이며
Backend content_hash 알고리즘/DB 저장 성공을 검증한 것이 아니다. Backend diagnostics를
재구현하지 않았으며 로컬 fail-closed 경계가 REVIEW_REQUIRED를 유지하는 것을 확인했다.

## D. Group B — 별도 합성 검토

공식 p0-synthetic-candidate Fixture를 원본 7종과 분리해 사용했다.
SavePlan 및 save/detail/review 응답은 V0.8 Schema 검증 PASS.

- Project PRJ-003 / revision 1 / expected_plan_version 0 / snapshot SYNTH-SNAPSHOT.
- 저장 응답: PLAN-EXAMPLE / PLANV-EXAMPLE / version 1.
- content_hash: `f7f41786218326c8f3fb1f9a6da5b454ac6ec15681c83bce59a9c4401790abfb`.
- 외부 Fixture 검토 응답: review_id PLANREV-EXAMPLE / plan_version_id PLANV-EXAMPLE /
  selected_option_id A / decision accepted.
- detail.review의 같은 검토 ID·버전·옵션·결정 및 reviewer/reason/date를 확인했다.
- review 응답에는 project/hash가 없으므로 detail의 project 및 저장 receipt/hash로 연결을 검사했다.
  응답에 없는 필드를 추가하여 검증하지 않는다.
- 합성 not_required 정책은 원본 7종에 적용하지 않는다.
- 최신 계획 버전은 **명시적인 합성 호스트 관측 입력**이다. API 응답에 latest 필드를 발명하지 않았다.
  실제 최신 계획 조회는 NOT_TESTED. latest 입력이 없거나 다르면 후보 생성 차단.

실제 생성된 요청 후보(공식 transition_request와 전체 일치):

```json
{
  "expected_revision": 1,
  "to_status": "estimating",
  "reason": "Synthetic review verified",
  "plan_version_id": "PLANV-EXAMPLE",
  "plan_review_id": "PLANREV-EXAMPLE"
}
```

plan_review_id는 review.response.data.review_id에서 추출한다. 별도 테스트에서 응답 ID를
PLANV-ALTERNATE/PLANREV-ALTERNATE로 바꾸어 그 값이 후보에 반영되는 것을 검증했다.
모델/Agent가 검토 요청이나 review_id를 생성하지 않았다. B29 전송/B14 생성 없음.

오류 검사 결과(각 항목 PASS = 예상대로 차단):

| 조건 | 결과 |
|---|---|
| 검토 응답 없음 / GO만 있고 저장된 검토 없음 | PASS |
| rejected / 버전 불일치 / review_id 누락·잘못된 연결 | PASS |
| 타 프로젝트 detail / review 응답의 허용되지 않은 project 필드 | PASS |
| hash 불일치·누락 / plan_id 불일치 / snapshot 불일치 | PASS |
| project revision 변경 / 최신 계획 불일치·정보 없음 / input_current=false | PASS |
| 선택 Option 없음 / 일관된 저장 데이터에서도 Option A 없음 | PASS |
| unresolved 비용 정책 / 일관된 저장 데이터에서도 unresolved | PASS |
| can_submit_estimate 변조 / 저장 ProducerOutput 변조 | PASS |
| Mock provenance를 Backend 검증 근거로 승격 / source/evidence ID 치환 | PASS |
| native GO를 합성 후보 경로로 투입 | PASS |
| 알 수 없는 필드 / 비정수 revision/version / 외부 schema 참조 | PASS |
| 사람 검토·B29·B14 경로 요청 / 외부 transport 주입 | PASS |

Mock 경계는 정확한 save/detail method+path만 허용한다. 금지 요청 3건을 시도한 테스트에서
blocked 3건, 실제 MockTransport 호출 0건을 확인했다. 실제 서버 ACL 테스트가 아니다.

## E. 실행 증거 및 재현

2026-12-03 17:05:21.420551+09:00 시작.
전체 검증 4.934742초, unittest 3.340초. 신규 42 PASS / 실패0 / 오류0 / SKIP0, exit 0.
05의 과거 211개 등 기존 검증 결과와 합산하지 않았다.

작업 폴더 `06_PRODUCER_AGENT/agent-service`에서 실행:

```powershell
& '..\..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -B verify_producer_plan.py
```

다른 환경에서는 jsonschema 4.25.1/httpx2 2.17.0이 있는 승인된 Python으로
`python -B verify_producer_plan.py` 실행. 이 작업에서는 설치하지 않았다.
재현에는 두 고정 commit 객체와 저장된 원본 4개가 필요하다. 매 실행은 새 timestamp 폴더에 기록한다.

- [report.json](evidence/producer-plan-20261203T170521420551+0900/report.json)
- [unittest.txt](evidence/producer-plan-20261203T170521420551+0900/unittest.txt)
- 같은 폴더의 P00-BASE.json~P06-RISK.json: 실제 요청·Mock save/detail·호출 기록.
- report.group_b: 실제 Mock save/detail, 외부 검토 응답, 생성 후보 및 호출 기록.
- report.references/reused_modules/source_hashes: 원본/재사용/구현 파일 해시.
- socket.connect 네트워크 차단 활성화. 관측 연결 시도 0회. SDK/DB 코드 실행 없음.

과정: 구현 전 신규 모듈 부재로 unittest import 실패(exit1) → 구현 후 37 PASS(3.427초) →
정확한 실패 원인을 확인하는 옵션/비용·외부 schema·근거·기존 version 검사 보강 후 최종42 PASS.
공식 기대값/원본 Fixture 수정 없음.

## F. 미완료와 실사용 제한

실제 Backend/DB 저장·조회, LLM 생성, B12 RAG, 사람 검토 연동, B29/B14는 모두 NOT_TESTED.
Backend 유효 근거/단가/정책/권한/최신성 재검증 및 금융 계산은 이번 Mock 검증으로 보장하지 않는다.
이 코드는 전체 Demo Mode가 아니다. DB를 대역으로 치환한 통합 Demo 완료로 보고하지 않는다.
오프라인 후보 생성 뒤 실제 전송은 별도 승인·호스트 구현·Backend 재검증이 필요하다.
이미 신뢰할 수 없는 입력 전체가 함께 변조된 경우 암호학적 진위를 증명하는 기능은 없다.
호스트의 검증된 context/revision/latest-state와 인증된 조회 응답이 실사용 전제다.

## G. 문서 및 인계

로컬 기술 문서·일지·Decision Log·실행 증거 저장 완료.
공식 Drive 저장 **NOT_SAVED**, 저장 후 검증 **NOT_TESTED**. 기존 공식 문서는 변경하지 않았다.
새 코드 GitHub 참조는 commit/push 미실행으로 아직 없음. 재사용 기준은
[Communication commit](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1b6b6a7a78b708c55d0826d1711cca659c908c93),
[Backend commit](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1eb00177a11a8fde22b75410d0d1b9bd20926a42).
후속: 팀원 독립 재현·검토, 후보 계약 공동 채택 확인, 공식 Drive 문서/증거 보존,
승인 후 feature branch 통합/commit/PR. 본 작업에서 승인 상태를 변경하지 않았다.

AI 사용: Codex가 사용자 Phase B 요청문과 위 원본을 바탕으로 코드·테스트·문서를 작성.
제품 LLM 모델/Prompt 실행 없음. Producer Prompt producer-v0.1은 원본 메타데이터로만 보존.
최종 인간 검토자는 미확정/대기. 사용자 지시를 코드 변경 권한으로 적용했으며 공동 계약 승인으로 확장하지 않았다.
