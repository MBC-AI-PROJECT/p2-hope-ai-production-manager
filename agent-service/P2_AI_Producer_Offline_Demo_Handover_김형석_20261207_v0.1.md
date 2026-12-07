# Producer Offline Demo 및 Agent 통합 인계

2026-12-07 KST · PROJECT 2 / TEAM HOPE · 김형석 · DAY05 STEP09 · 예비 발표 2026-12-09

## 결과와 개발 상태

**단독 Producer Offline Demo 준비·실행 검증 완료. 공동 통합은 REVIEW_REQUIRED / NOT_TESTED.** 기존 P01-NORMAL과 중단 사례를 재사용하여 정상 ProducerOutput, SavePlan Preview, Estimator 인계 후보, Frontend 표시 자료를 생성했다. Runtime·원본 Schema·공동 API는 수정하지 않았다. 새 파일 `producer_offline_demo_20261207.py`는 발표·증거 생성용 실행기이며 서비스나 새 Runtime이 아니다.

최종 실행은 `evidence/offline-demo-20261207/run-02`다. 시나리오9/9 기대 동작 확인, 후보 계약 형식8/8 PASS, 기존 소스/원본10개 SHA256 보존. 이 결과를 기존 전체251 PASS, V0.4.1 신규20+영향회귀57=77 PASS, Timeout 분석7 PASS, 세 번째 LIVE 분석14 PASS에 합산하지 않는다. 이전 수치는 역사적 검증이며 이번에 전체 suite를 재실행하지 않았다.

Branch `feature/ai-producer-agent`, HEAD `5f976c0c52762feac77c19e925d17dc9adca2fa0` 유지. [기준 코드](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/5f976c0c52762feac77c19e925d17dc9adca2fa0). 이번 실행기·증거·문서는 미커밋 산출물이다. 기존 미추적 파일을 보존했다.

### LIVE 이력과 데모 출처

| 실행 | 실제 결과 | 최종 ProducerOutput |
|---|---|---|
| V0.3 | FAIL / TIME_LIMIT | 미확보 |
| V0.4 | FAIL / RUNTIME_MODEL_TIMEOUT | 미확보 |
| V0.4.1 | FAIL / MODEL_RESPONSE_OR_TRANSPORT_ERROR | 미확보 |

실제 모델 API 연결, 복수 Tool Calling, B04/B06 중복 억제는 관측됐다. Tool Backend는 memory_mock이며 실제 Backend 호출 성공과 구별한다. V0.4.1 요청2는46.093초에 HTTP200/Usage 이후 종료했고 상세 원인은 미확정이다. [세 번째 공식 보고서](https://docs.google.com/document/d/1qCriVfWFRke99RVoNQxbSWG6J_mYNIt-/edit).

이번 정상 출처는 `mode=demo`, `response_origin=FIXTURE_REPLAY`, `live_generation=NOT_TESTED`다. 저장된 응답을 실제 검증 로직에 통과시킨 결과이며 LIVE 생성 능력의 증거가 아니다. LIVE 실패 기록은 별도 `historical_live_record` 자료로 표시하고 자동 Demo 대체를 하지 않는다.

## 공식 계약·담당 Agent 문서 검토

2026-12-07 수업용 Drive의 API Contract, AI 전문영역, Backend, Frontend, Handover 및 Decision 폴더를 직접 조회했다. 아래는 이번 조회에서 확인된 기준이며 공동 승인 완료를 뜻하지 않는다. 원문 읽기 사본은 references에 저장했다.

| 대상 | 공식 근거 | 현재 적용 판단 |
|---|---|---|
| API | [04_API_Contract](https://drive.google.com/drive/folders/1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz), [V0.14 candidate](https://drive.google.com/file/d/1kxwhH6qyS6G8qZUvpTXzc--CsNLQe1Zx/view) | 최신 후보46 operations/150 schemas. 전체 공동 승인 근거 미확보 |
| Communication | [통합 인계 V0.2](https://docs.google.com/document/d/1h0tEE-ruG2_Uwq3ioiPSMzRoHzzpALawYBPxDyOvVaA/edit) | 분석 결과·coverage·source 연결 필요. 이번 P01은 해당 결과의 합성 입력을 수신하며 Communication 실행은 하지 않음 |
| Producer | [STEP08](https://docs.google.com/document/d/1qCriVfWFRke99RVoNQxbSWG6J_mYNIt-/edit), 로컬 Runtime/Mapper | native preview + REVIEW_REQUIRED 유지 |
| Estimator | [README](https://docs.google.com/document/d/1BY3qK4KoErH3aji9-NGwKbvlC_KSbq0T/edit), [12/04 인계](https://docs.google.com/document/d/1RCyuMqe1SHGUpeETGX4R7tdPel-oX0It/edit) | native 정책 pending_review는 UNRESOLVED_POLICY. 독립 RAW 정상 Fixture는 Producer LIVE/Native 승인 결과가 아님 |
| PM | [독립 개발 종료 인계](https://docs.google.com/document/d/1f0GufGNbwS6gFhh1CHC2wdkMXBAf7jqo/edit) | P00~P06은 Estimator 배정0. 별도 합성 승인+B29 확인에서만 배정. 실제 Agent 통합 NOT_TESTED |
| Backend Plan | [Production Plan V0.2](https://docs.google.com/document/d/1LSqy992PirU9ryXCAlGYi4gzGMKqRmlD/edit) | Native7종 진단 저장/조회 가능, 긍정 승인409 REVIEW_REQUIRED. Native 견적 활성화는 미합의 |
| Backend Run | [B35~B39](https://docs.google.com/document/d/1ecKXe1yEkKTcUTn0w9i8mPas8Lo319A4/edit) | 영속 Run·event·검증된 output_refs 후보. PM memory checkpoint와 같은 원장이 아님 |
| Backend 최신 조회 | [12/07 조회 인계](https://drive.google.com/file/d/1RV9GjXmkUnwhUsRAy1Ld6bv0FYBuk0o_/view) | B41/B03/B04 준비 보고. PRJ-001 revision1이며 P01의 Mock ID와 다름 |
| Frontend | [12/07 작업 계획](https://docs.google.com/document/d/14VbUOEY8ufDRL7_B_EPlL9LqbsfHyDKX/edit) | Projects 조회 우선, C13/CHECKPOINT A PARTIALLY_BLOCKED. Producer 화면/Agent E2E 완료 아님 |
| 승인 구분 | [DecisionReview V0.3](https://docs.google.com/document/d/1uMHbzuc346n9sf7j3Kc0loUY0na34-xK/edit) | 담당자 기록, 공동 승인 아님. v0.7 공동 개발 기준과 최종 계약 확정은 구분 |

V0.14 원격 metadata SHA256=`b36d4c26c9ceb114c58d84c567874668a314f32b9e02144cebce0ff3b6f30710`. 커넥터가 제공한 JSON을 파싱해 저장한 `openapi-v0.14-candidate.readback.json`은 재직렬화본이므로 원격 원본 byte hash와 다르다. 기존 DAY05 V0.14 사본과 JSON 구조·값이 동일함을 확인했다.

이번 Python 객체 비교에서 V0.8↔V0.14의 SavePlan/PlanReceipt/PlanDetail/ReviewPlan/ReviewReceipt/SearchRequest/SearchResponse/Rate 8개 정의가 동일했다. 과거 `schema-comparison.json`의 일부 false와 구분해 최신 `contract-checks.json`을 사용한다. 전체 API 동일성 또는 모든 API의 실행 호환성을 주장하지 않는다. 생성 SavePlan과 Run 후보8건은 V0.14 JSON Schema 정적 검증 PASS다. 실제 인증·업무검증·DB 저장은 별개다.

## 정상 시나리오 선정과 사람이 보는 계획

공동 Demo **후보**로 기존 P01-NORMAL을 선정했다. 새로운 정상 출력이나 가격을 만들지 않았다. 합성 Communication 분석이 포함된 입력과 저장된 expected_output을 사용한다. 팀 전체 시나리오로 채택됐다고 주장하지 않는다.

| 항목 | 값 |
|---|---|
| Project / revision | MOCK-PRD-P01-NORMAL / 1 |
| Snapshot | MOCK-SNAPSHOT-P01-NORMAL |
| 목적 | 신규 기업 서비스 소개 |
| 결과물 | 4K 홍보영상3분1편 |
| Option A | 단일 카메라 집중형. 직원 인터뷰·시설 B-roll, 촬영감독/보조/조명/동시녹음 |
| Option B | 2카메라 인터뷰 커버리지형. A 역할에 추가 카메라 오퍼레이터 |
| 장비 | 카메라·렌즈·조명·동시녹음 세트, 삼각대, 데이터 백업 저장장치; 옵션별 수량은 원본 출력 참조 |
| 준비 | 12/03–12/05 대본·촬영계획·장소 점검 |
| 촬영 | 12/06–12/07, 단일 장소2일 |
| 후반 | 12/08–12/10 편집·색보정·음향·기본 자막 |
| 검토/납품 | 12/11 고객 검토·수정1회, 12/12 납품 제안 |
| 위험 | 검토·수정 하루 집중, 인력/장비 가용성 및 장소 준비 미확인 |
| 비용 | 합계 미계산, 예비비/Producer Fee 금액null, 정책 pending_review |

날짜는 원본 고정 합성 데이터이며 발표일12/09에 맞춰 이동하지 않는다. `GO`는 계획 초안 검토 가능을 뜻한다. `REVIEW_REQUIRED`, `preview_only`, `can_submit_estimate=false`, `budget_fit=unknown`, `availability=unverified`를 함께 표시한다. 상세 표는 `run-02/PRODUCTION_PLAN_PREVIEW.md`에 있다.

정상 실행: Host B04/B06 각1 → B12 1 → B13 12(6개 as_of × crew/equipment) → Fake 최종 응답 → 원본 Schema/업무 검증 → SavePlan Preview → Handoff 후보. Fake model turn3, 실제 LLM0, Mock15. B13 조회가 LIVE의2회와 다른 것은 P01의 촬영·후반 작업일별 snapshot을 검증하기 때문이다.

근거 ID `MOCK-CHUNK-P01-NORMAL`, source_refs `REF-PROJECT/REF-EMAIL/REF-KB`. 단가 참조에는 RATE-P-03/04/05/07/08/09, MOCK-RATE-E-01~06, version1과 as_of/unit이 포함된다. 이 ID들은 합성 출처이며 Backend의 검증된 레코드 ID로 임의 승격하지 않는다. 전체 RateRef와 작업일은 producer-output.json에서 함께 전달한다.

## 실행 진입점과 패키지

저장소 루트에서 기존 Python3.12 환경을 사용한다. 새 의존성은 설치하지 않았다. 실행기의 직접 검증 의존성은 기존 jsonschema/referencing이다. `requirements-producer.txt`는 기존 관측 버전 기록이며 clean 설치를 이번에 검증하지 않았다.

```powershell
$env:PYTHONIOENCODING='utf-8'
.\agent-service\.venv\Scripts\python.exe -B agent-service/producer_offline_demo_20261207.py --output agent-service/evidence/offline-demo-reproduce-NEW
```

출력은 반드시 존재하지 않는 새 디렉터리여야 한다. 기존 증거 덮어쓰기/삭제 없이 새 이름으로 재현한다. 다른 PC는 자신의 Python 인터프리터로 동일 스크립트를 실행한다. 제품 코드에는 개인 경로를 넣지 않았다. ZIP에는 runner, 필요 소스 snapshot, 원본 Schema/Fixture, 후보 API readback, LIVE 실패 공유본, 최종 결과와 문서를 경로 유지해 포함한다. ZIP 자체의 새 환경 실행은 NOT_TESTED다.

직접 Python API: `ProducerRuntime(scripted_plan(case), ProducerMockTools(case['input'],case['backend'])).run(case['input'], HostContext.from_input(case['input']))`. `load_case(1)`은 원본P01을 deepcopy한다. `HostContext.from_input`은 Mock 편의 기능이며 실제 인증 수단이 아니다.

| 파일 | 용도 |
|---|---|
| producer-original-schemas.json | 원본 schemas 객체 추출, $defs/ProducerInput·ProducerOutput; 새 공식 Schema 아님 |
| producer-input.json | 검증된 정상 입력. Communication 결과·brief·project·email·registry·rates 포함 |
| normal.fixture.json | 원본P01 Input/Mock Backend/저장 Fake 응답과 재현 정보 |
| producer-output.json | 실제 Offline Runtime이 검증한 정상 출력 |
| save-plan-preview.json | 실제 Mapper 생성 요청 body; 서버에 전송하지 않음 |
| estimator-handoff-candidate.json | 검토용 참조 봉투. Estimator 내부 Context를 대체하지 않음 |
| frontend-preview.json / PRODUCTION_PLAN_PREVIEW.md | UI 연결용 자료 / 사람이 읽는 계획 |
| agent-run-candidate.json | B35~B37 요청 형태 예시. Backend run/event ID 미발급 |
| *.fixture.json / *.result.json | 정상·중단·오류 입력과 실제 결과 |
| live-failure-display.json | 과거 LIVE 실패 표시 전용, 자동 fallback=false |
| report.json / contract-checks.json / manifest.json | 실행결과·계약형식·파일 해시 |

Input 필수 필드: context, project, emails, email_coverage, communication_result, brief, source_registry, knowledge_result, rate_snapshots, previous_plans, human_decisions, conflicts. Context의 project_id/revision/snapshot/mode와 Host를 일치시킨다. source excerpt, coverage, project requirements와 Communication extracted_requirements도 기존 Runtime이 대조한다. source_registry는 Host가 바인딩하며 다른 프로젝트 자료로 교체하지 않는다.

Output은 원본 $defs/ProducerOutput을 따른다. result_version/project_id/project_revision/snapshot_id, production_purpose/summary, options, missing_information/clarification_questions/conflicts/global_risks, contingency/producer_fee, decision/reason, handoff, proposed_next_step/stop_reason, source_refs/evidence_ids/rate_refs를 보존한다. 실제 서버 run_id를 원본 Output에 추가하지 않고 외부 실행 봉투에서 연결해야 한다.

## SavePlan·PM·Estimator 연결 조건

SavePlan Preview 매핑은 `expected_project_revision=1`, `expected_plan_version=0`, `producer_result=<Output>`, 원본 `source_registry`, `snapshot_id`, `source_refs=[]`, `source_email_ids=[]`이다. Native 경로에서는 source_registry를 통해 출처를 보존하는 기존 계약을 재사용한다. 경로 후보는 POST `/api/v1/projects/{id}/production-plans` (`candidateProductionPlanSave`). 요청 body가 있어도 저장 완료가 아니다.

plan_id/plan_version_id/저장version/content_hash/review_id는 **null**이다. 현재 expected_plan_version=0은 초기 저장 전제이지 이미 저장된 version0이 아니다. Backend가 실제 생성한 PlanReceipt와 PlanDetail을 다시 조회해 project/revision/snapshot/producer_result/registry 및 version/hash를 일치 확인해야 한다. native Preview는 현재 긍정 승인 경로가 막혀 있으므로 사람 검토를 붙였다는 이유만으로 estimating으로 넘어갈 수 없다.

PM은 P01 GO를 보고 Estimator를 배정하면 안 된다. 현재 handoff blockers7개는 contingency_policy_pending, producer_fee_policy_pending, option_storage_pending, budget_calculation_not_run, human_availability_review, mock_evidence_not_live, required_cost_mapping_missing이다. 공동 계약이 마련되면 최신 저장 계획/version/hash, 사람 선택 option 및 같은 plan_version의 review, 최신 project revision/snapshot, B29 요청·응답·result_ref를 담당 Host가 확인해야 한다. 조건을 충족한 것처럼 합성 review ID를 생성하지 않았다.

Estimator가 현재 지원하는 독립 RAW 정상 데모는 별개 흐름이다. 본 `estimator-handoff-candidate.json`은 공식 API나 Estimator Context가 아니며 그대로 `Estimator.run`에 넣는다고 실행되지 않는다. 김형석의 Estimator 담당 작업에서 내부 context와 Producer Preview의 매핑·정책 차단을 재현해야 한다. Producer는 금액 계산·B14·DB 직접 수정·견적 제출을 하지 않았다.

## B35~B39 실행·이벤트 연결 후보

| API | 연결 제안 / 실제 상태 |
|---|---|
| B35 POST /agent-runs | workflow enum에는 producer가 없다. intake 실행의 Producer 단계로 매핑하는 후보. mode=demo, prompt_version=producer-v0.1. 서버 반환 run_id 사용; 현재 null |
| B36 POST /agent-runs/{id}/events | running 이후1부터 연속 sequence, symbolic stage/event/result_code만 전달. 현재 Runtime의 공백 포함 stage는 직접 보내지 않음 |
| B37 PATCH /agent-runs/{id} | 서버 최신 expected_revision 필요. 예시2는 queued rev1→running rev2 가정이며 실제 조회값을 대체하지 않음. 정상 Preview는 waiting_human 후보, 실행 오류는 failed 후보 |
| B38 GET /agent-runs | 프로젝트·상태별 조회, cursor 범위 유지. 조회가 실행·재시도를 만들면 안 됨 |
| B39 GET /agent-runs/{id} | 실제 저장 영수증과 대조된 output_refs만 표시. 로컬 Preview 경로를 verified output_refs로 보내지 않음 |

stage 후보: BRIEF_SCOPE_ANALYSIS → PRODUCTION_PLANNING → RISK_VALIDATION → ESTIMATOR_HANDOFF_PREVIEW. 이 코드는 Backend 정식 채택 전 협의 대상이다. `status=PASS`(검증 성공), `decision=GO`(제작 제안), `disposition=REVIEW_REQUIRED`(업무 경계), Backend Run 상태는 서로 다른 의미다. Runtime ENTER 이벤트를 업무 승인/완료로 바꾸지 않는다.

B36에는 raw prompt/response/추론/고객 본문/Key를 넣지 않는다. Mock evidence_ids는 Backend 등록·검토 근거가 아니므로 후보 예시의 evidence_ids=[]로 두었다. 저장 결과 연결은 Backend 후보 `Idempotency-Key: run:<run_id>:<operation-key>`와 실제 업무 쓰기 영수증으로 검증된다. 이번에는 사용하지 않았고 공동 채택도 미확정이다.

Backend terminal 뒤 이벤트 금지와 PM 완료 checkpoint 뒤 지연 이벤트 기록 정책은 충돌 조정 대상이다. waiting_human 재개/취소, retry와 parent, 소유권·revision·sequence 동시성 역시 담당자 합의가 필요하다. B35 live는 현재501 FEATURE_DISABLED라고 Backend 문서가 보고한다. 과거 LIVE 실험 UUID를 Backend run_id로 재사용하지 않는다.

## 실제 검증 결과

| 사례 | Runtime | 사유 | 기대 동작 검증 |
|---|---|---|---|
| 정상P01 | PASS / GO | plan_preview_ready | PASS |
| 필수 누락P02 | PASS / REVIEW | missing_information | PASS — 안전 중단 출력 |
| 근거 부족P03 | PASS / REVIEW | evidence_missing | PASS — 단가 조회 전에 중단 |
| 단가 ID 불일치 | FAIL | RATE_INVALID | PASS — 의도된 거부 |
| 일정 충돌P04 | PASS / REVIEW | schedule_conflict | PASS — Fake 모델 이전 중단 |
| can_submit_estimate 변조 | FAIL | VALIDATION_FAILED | PASS — 출력/Preview 미생성 |
| 구버전 Host revision | FAIL | STALE_REVISION | PASS — Tool/모델0 |
| Snapshot 불일치 | FAIL | SNAPSHOT_MISMATCH | PASS — Tool/모델0 |
| 과거 LIVE 실패 표시 | 원본 FAIL 보존 | MODEL_RESPONSE_OR_TRANSPORT_ERROR | PASS — 데이터 매핑만, 브라우저 NOT_TESTED |

9개는8개 실제 Offline Runtime 실행+1개 과거 결과 표시검사다. 거부를 기대한 사례의 Runtime FAIL을 PASS로 바꾸지 않았다. 후보 계약8개 형식검사는 별도 집계다. 원본 Schema·업무 검증 PASS는 정상/중단 Output에 대한 기존 검증기를 실행한 결과이며 Backend 전체 업무 검증 또는 공식 사실검증 대체가 아니다.

실제 LLM/Backend HTTP/DB 저장/B29/B14/사람 검토 생성/Estimator 배정0. 네트워크 connect·DNS·subprocess, .env/보호저장소 읽기는 데모 실행기에서 차단했다. Windows 이벤트루프 내부 socketpair 초기화는 차단 설치 전에 수행된다. 이는 테스트 실행 경계이며 OS 전체 보안 보장은 아니다.

중간 실패 보존: 첫 시도는 Windows asyncio 내부 socketpair까지 차단해 초기화 실패(제품 실행 전). 두 번째는8개 Runtime 및 자료 생성 후 tzdata 부재로 최종 report 기록 실패(run-01 보존). 실행기에서 guard 설치 시점과 KST 고정 오프셋만 보완해 최종 run-02 exit0을 확보했다. 새 의존성·제품 수정 없음.

## Frontend 및 발표 인계

Frontend 필드: `frontend-preview.json.plan.options[]`의 title/scope/tradeoff, crew/equipment, schedule, post_production, evidence/rate/source refs, risks/assumptions를 표시한다. `runtime_status`, `disposition`, `mode`, `response_origin`, `backend_saved=false`, `can_submit_estimate=false`를 별도 배지로 유지한다. 비용은 “미계산”, plan/review ID는 “미저장/미발급”이다. 선택 UI가 있어도 선택을 저장된 사람 승인으로 간주하지 않는다.

LIVE 실패 패널은 `live-failure-display.json`만 읽고 계획영역을 비운다. Demo 버튼은 사용자가 명시적으로 선택하는 별도 흐름이어야 한다. 서버 실패를 정상 Fixture로 덮지 않는다. 실제 Frontend 코드/화면/PM/Estimator 실행은 이번에 변경·검증하지 않았다.

발표 순서(약3분): ① DEMO 배지·합성 문의와 Communication 결과 ② P01 Option A/B와 촬영/후반 일정 ③ Schema/업무검증과 Preview ④ 비용·승인 미확정으로 인계 차단 ⑤ 누락/단가오류 사례 ⑥ 세 번 LIVE 실패 표와 별도 실패 패널.

발표 문구: “지금 보시는 정상 계획은 기존 합성 Fixture를 재생하고 실제 Producer 검증 코드로 확인한 Offline Demo입니다. 실제 LIVE는 세 번 모두 최종 계획을 확보하지 못했습니다. 계획이 GO여도 비용 정책·근거·버전·사람 승인 조건이 해결되기 전에는 견적으로 진행하지 않습니다.”

## 담당자별 협의와 종료

| 담당 | 필요한 협업 / 미완료 |
|---|---|
| 김형석 Communication | 합성 분석 결과→Producer brief/context/registry 어댑터 확인. P01 합성 입력과 실제 Communication 실행결과의 차이 검증 |
| 김형석 PM | B35 Run과 memory checkpoint 매핑, 지연 이벤트·재개정책, 중복 배정 차단, Preview에서 Estimator0회 확인 |
| 김형석 Estimator | native pending 정책 차단 유지, 독립 RAW Demo 분리, Handoff Context 매핑 및 선택/검토 연결 검증 |
| 이진욱 Backend | candidate 공동 채택, P01 합성 project/근거 범위·ID 준비, TEST의 진단 저장/재조회, Run ownership/sequence/receipt 연결, 실제 계산/승인 규칙 확인 |
| 강신영 Frontend | PRJ-001과 P01 ID 혼합 금지, 출처/상태 배지·미저장 표시, 실패 시 자동fallback 금지, 실제 화면 재현 |
| 공동 | 12/09 발표 시나리오와 담당 경계 합의, 팀원 PC 재현, 검토 기록 및 공식 과제 요건 확인 |

P01을 기존 PRJ-001에 임의 덮어쓰거나 source ID만 치환하면 안 된다. 새로운 공통 Fixture/공식 Schema/API 변경은 소유자 협의로 분리한다. 이번 문서 및 BRAINSTORM 전달문은 준비 자료이며 팀 메시지를 발송하거나 공동 WBS를 변경하지 않았다.

공식 저장은05_AI_Agent_Automation(기술보고서)과06_Handover(계획Preview/전달문/ZIP/receipt)를 사용한다. 파일명·부모·내용·SHA256 검증은 별도 PRODUCER_STEP09_DRIVE_RECEIPT_20261207.json에 기록한다. 제품/다른Worktree/승인·guard·원장·Key 변경, Commit/Push/PR/Merge 없음. 인계 자료 보고 후 추가 개발을 중단한다. 프로젝트 전체 DONE가 아니다.
