# AI Producer Controlled Timeout Profile — V0.4.1
2026-12-07 KST · TEAM HOPE · 김형석 × Codex · DAY05 STEP05

## 결과와 범위
**오프라인 준비 완료 / PREPARED_NOT_EXECUTED / 세 번째 LIVE 미승인·미실행.**
제품 코드2개만 최소 수정했다. V0.3/V0.4 기본30초를 보존하고 V0.4에서 명시 Profile request-60-v041을 선택한 경우만60초를 허용한다.
최종 실제 검증: 신규20 PASS + 영향 회귀57 PASS(기존V0.4 41, 선택Safety8, 선택Preparation8), 실패0/오류0.
이는 기존251개 전체를 재실행한 결과가 아니다. 기존251 PASS와 분석7 PASS는 역사적 기록이며 이번77개와 중복 합산하지 않는다.

기준 Branch feature/ai-producer-agent / HEAD1910eaba505746a5de6357465ccecb1387feaee8 유지.
https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1910eaba505746a5de6357465ccecb1387feaee8
위 GitHub commit은 변경 전 기준이다. 이번 구현은 uncommitted worktree 변경이며 GitHub 게시본이라고 주장하지 않는다.
두 번째 LIVE 공식 보고서:
https://docs.google.com/document/d/1A-r8O9vUJ5AaZaHYAD4jSk7LPan0oSVo/edit

## 변경 파일과 설계
| 파일 | 변경 |
|---|---|
| producer_live_experiment.py | --timeout-profile 선택, 명시60초 fixed limits, OpenAI/runtime0.4/cases[1]/Batch240 검사, scope Profile 결합, Adapter로 전달 |
| producer_optimization_v04.py | 기본ceiling30 보존, 명시 Profile60 한정, 고정 한도·사례 및 gate scope 검증, 결과에 timeout_profile 표시 |
| tests/test_producer_timeout_profile.py | 신규20개 오프라인 검증 |
| evidence/timeout-profile-20261207 | RED/GREEN/최종실행/CLI/보존/검토 기록 및 분석 전용 runner |

기존 producer_live_adapter.py의 LiveLimits는 최대60초를 이미 허용하므로 변경하지 않았다. SafetyGate/영구원장 구현, ProducerRuntime, 도구, 원본Schema/Fixture/Prompt, 기존 테스트는 수정하지 않았다.
Profile의 limits는 LiveLimits 기본값에서 request_timeout만60으로 바꾼 값과 동일해야 한다. 비용·토큰·도구·사례/Batch시간은 확대하지 않는다.
V0.4.1은 이번 실험 패치의 문서 버전이다. 엔진 CLI는 --runtime-version 0.4이며 scope에는 runtime_version0.4와 timeout_profile request-60-v041이 함께 기록된다. --runtime-version0.4.1을 추가하지 않았다.
기본 Profile은 기존 결과 형식과 scope의 설정 구조를 유지하며 추가 timeout_profile 필드도 붙이지 않는다. 소스 해시가 바뀌므로 scope hash 자체는 갱신된다.

대안 검토: 전역60초 기본 변경은 요구와 충돌한다. 자유숫자 CLI는 불필요한 설정 조합을 늘린다. 고정 이름 Profile로 명시 선택 및 검증을 최소화했다.
새 모듈·외부 의존성·로그 시스템을 만들지 않았다.

## 고정 Profile 경계
| 항목 | 기존 기본 | 신규 실험 Profile |
|---|---|---|
| Runtime engine | 0.3 또는0.4 | 0.4만 |
| Profile | default / 생략 | request-60-v041 |
| Provider/model | 기존 동작 유지 | OpenAI / gpt-6.1-terra |
| 사례 | 기존 CLI 기본 L03-01,L03-03 | L03-01 단일 |
| Request / Case / Batch | 30 /120 /240초 | 60 /120 /240초 |
| 모델 / Mock Tool | 사례5 /20 | 사례5 /20 |
| Input / Output | 200000 /8192 | 동일 |
| 사례 예약 / 전체 상한 | USD1.30 /USD3.00 | 동일 |
| 전체 요청 설정 / 실질단일사례 | 10 / 사례5 | 10 / 사례5 |
| Retry |0|0|
| 실제 Backend |MOCK ONLY|MOCK ONLY|

단일사례의 실질 예약 상한은USD1.30이며 전체USD3.00을 단일사례가 사용할 수 없다. 실제 공급자 청구 상한 보증은 아니다. 사용한 과거두 실험의 예약이나 계정 Credit을 차감·합산·초기화하지 않았다.

CLI뿐 아니라 직접 OptimizedAdapter 호출도60초 선택 시 고정 LiveLimits·L03-01·예산을 검증한다. gate가 있으면 Profile marker, runtime0.4, provider/model, Batch240 및 사례목록 정확히[L03-01]을 확인한다. 이후 기존 check_adapter에서 입력해시·limits·budget을 검증한다.
잘못된 Profile 이름, Gemini/0.3, 다른/다중/빈 사례, 다른Batch,60초 초과 및 NaN/Infinity, 토큰·비용 확대는 차단된다.

## 새 승인 Scope
실제 CLI prepare로 생성된 신규 Profile scope:
`033d2c9fb226c7661f31317a561958f5b50e15f65bac8aed58f934f3738b3d2f`

실험과 사례 approved=false. 실제 승인 파일은 생성하지 않았다. prepare UUID는 검토용이며 다음 실제 승인에 재사용하지 않는다.
scope는 Profile 이름,60초 포함 limits, 사례입력/Mock Backend, 소스/Prompt hash, 기존 예산 및Batch를 결합한다. 사례 승인 limits_hash도 변경된다.
동일 코드에서 기본V0.4 scope(L03-01,L03-03):
`3db849b55868baac48b542674d456ebb90eddcd6228b5e3fba23db4fd9d3b2b7`
기본V0.3:
`66c76c0468b459d4faec0803a7eb1d234e3303a45a803898119b54729879cb57`
이전 V0.4 scope285a1da9…와 다르다. 기본 동작 보존은 과거 승인 재사용을 뜻하지 않는다.
승인 재사용 차단은 합성 in-memory approval 및 test_only 임시 저장소로 검사했다. 실제 승인·guard·원장을 읽지 않았다.
코드 raw hash가 scope에 결합되므로 Git checkout/줄바꿈 변경을 포함한 파일 bytes 변경 시 prepare를 재확인해야 한다. 위 scope는 현재 작업파일 기준이다.

현재 제품 SHA256:
- producer_live_experiment.py: c3be893cbb37752c2e7d667d7949dbfb4824f17e92e223942e80ff1290b8951d
- producer_optimization_v04.py: 58d887525e260ab28d15ae2382ce993eda98b1c01ec598e66930e15bf06670af
- 신규 test: 1414597d8e420a6987458db35a43363d236b16e68ac4a11a8ec9009ebd79c97f

## 실행 방법 — 이번에는 prepare만
agent-service 기준:
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --runtime-version 0.4 --timeout-profile request-60-v041 --cases 1 --batch-seconds 240
```
실제 결과 exit0 / PREPARED_NOT_EXECUTED / request60 / case120 / batch240 / bindings L03-01 / approvedfalse.
Profile 생략 또는 --timeout-profile default면 기존30초. --cases1을 생략해 기본[1,3]이 되면 TIMEOUT_PROFILE_SCOPE_INVALID로 중단한다.
오타request-600은 argparse exit2. prepare/live를 자동 전환하지 않는다.
테스트 재현은 agent-service에서:
```powershell
.venv/Scripts/python.exe -B evidence/timeout-profile-20261207/run_focused.py reproduce-new test_producer_timeout_profile
.venv/Scripts/python.exe -B evidence/timeout-profile-20261207/run_focused.py reproduce-v04 test_producer_optimization_v04
```
runner의 evidence label은 새 이름을 사용한다. exclusive-create로 기존 결과 덮어쓰기를 막는다. 선택16개 전체 test id는 final-targeted.json에 있다. 기존 verify_producer_optimization.py는 과거 evidence 폴더에 쓰므로 이번 재현에 사용하지 않는다.
테스트는 실제 키변수를 조회하지 않는 최소 환경, connect/connect_ex 차단 및 실제 보호 경로 open 차단을 적용한다. Windows asyncio 내부 loopback socketpair는 이벤트루프 초기화용이며 서비스 호출이 아니다. 실제 LLM/Backend HTTP는 사용하지 않는다.

## 실제 오프라인 검증
| 구분 | 결과 | 근거 |
|---|---:|---|
| 신규 Profile |20 PASS /0 FAIL /0 ERROR|final-new.json/.txt|
| 기존 V0.4 영향회귀 |41 PASS /0 FAIL /0 ERROR|final-regression-v04.json/.txt|
| 선택 Safety |8 PASS|final-targeted.json|
| 선택 Preparation/Mapper |8 PASS|final-targeted.json|
| CLI |정상3 + 차단2 확인|cli-checks.json|
| 이전 파일 보존 |439 중437동일, 승인된 제품2만변경|preservation.json|
| 과거251 전체 재실행 |NOT_TESTED|변경 영향에 맞춘57개만 재실행|

신규 테스트는30초 기본/명시60초/초과·오타 차단, 사례·버전·Provider·Batch 제한, Profile/limits scope 변화, 이전실험·사례승인 거부, 직접Adapter gate drift 차단, 무승인 상태 private 접근 전 중단, min(request,case,batch) deadline, Timeout 후 추가요청 차단/예약 유지, 합성 영구원장 usage불명 유지, Mock-only, 중복Host 차단, 복수Tool·원본Schema·Mapper 최종 roundtrip을 검증한다.
고정 Clock으로 request/case/batch deadline160/120/130 선택을 확인했다. 즉시 취소→watchdog 변환 Stub으로 timeout 경계를 검증했으며 실제60초를 기다리지 않았다. 실제 Provider60초 수락/성공은 NOT_TESTED.
P01 expected_output을 사용하는 roundtrip은 명시적 Stub 검증이며 L03-01 실제 모델의 제작계획 품질 증거가 아니다.

TDD 기록: 초기 runner는 Windows asyncio self socketpair까지 차단해 환경오류가 났다(red.*). 수정 후 red-feature에서 기능부재 실패를 확인하고 구현했다. 독립 검토의 직접Adapter scope 검사 누락도 review-red1 method/7 subcase 실패로 재현 후 수정했다. 모든 중간 실패 증거를 보존한다.
검토 전 회귀41개 통과 후 제품 guard 보완이 있어 최종41개를 다시 확인했다. 반복 횟수를 고유테스트 수에 합산하지 않는다. asyncio 느린 callback 진단은 초반 stderr에 나타났으며 최종 runner에서는 debug 진단 logging을 ERROR로 제한했다. 제품 예외나 테스트실패를 숨기는 처리와는 다르다.
신규 suite가 agent-service/temp를 준비하도록 하여 새 체크아웃에서 테스트용 폴더가 없어도 동작하도록 했다.

## 관측성 및 남은 위험
두 번째 LIVE 요청2의 실제 지연 원인은 계속 NOT_DETERMINED다.60초는 통제 실험 후보이며 원인 해결 또는 계획생성 성공을 보장하지 않는다.
기존 request_end 중복 원인은 model_turn watchdog의 emit 후 run 예외경로에서 다시 emit하는 구조다. 이번에는 제품로그와 과거증거를 수정하지 않았다. provider_requests와 유일 model_request_index로 요청수를 세고 request_end 행 수를 합산하지 않는다. 신규 timeout 테스트에서1요청에 복수종료행이 있어도 추가 요청이 없음을 확인했다.
실제 시간제한은 min(요청deadline,사례잔여,배치잔여)이다. 앞선 요청/도구가 시간을 쓰면60초보다 짧게 중단될 수 있다. 사례120초를 유지하므로5회 각각60초를 보장하지 않는다.
토큰/예약 한도·보수적 단가 coverage·최종출력 의존성검사는 그대로여서 다른 조기중단이 가능하다. 입력/출력 상한과실제요금 불확실성은 변화없다.
분산실행/관리자 변조/OS강제종료 한계는 기존과 동일하며 새로운 보장을 주장하지 않는다.
독립 code review1회 실시, 직접Adapter 경계 지적 수정 및 테스트재현성 보완. 팀원재현·최종사람리뷰·공동통합은 REVIEW_REQUIRED.

## 세 번째 LIVE 승인안 — 아직 승인 아님
- 대상: L03-01 단일 / OpenAI gpt-6.1-terra / Backend MOCK ONLY.
- 실행 선택: runtime0.4 + timeout_profile request-60-v041.
- 요청60초,사례120초,Batch240초; 모델사례5,Mock Tool20,Input200000/Output8192,retry0.
- 사례예약USD1.30,기존전체상한USD3.00,전체요청설정10(단일사례실질5).
- 위 신규 scope와 실제 코드 snapshot을 실행직전 재확인. 변경시 사람 재검토.
- 운영자 현재 Credit/신규Key 유효기간/공급자지출설정/앞선미확인Billing 확인. 키값을AI에 제공하지 않음.
- 별도 명시적 사람 승인 후에만 새UUIDv4,새승인참조,발급후15분 이내 절대만료,새일회성launchGuard 발급.
- 이전2회 승인·launchGuard·consumed·ledger/실행기록 재사용 및초기화금지. 실패시재시도·모델전환금지.
- 기존 STEP17_SECOND_LIVE_REVIEW_ONLY.ps1은 옛scope·2사례·30초를 고정하므로 이번Profile에 사용하면 안 된다. 파일을 수정하거나 실행하지 않았다.
- 세 번째 사용자실행스크립트/승인파일은 이번범위에서 생성하지 않았다. 실제LIVE 전 새Profile·단일사례·한도를 검사하는 운영자실행절차를 별도검토해야 한다.
- 향후LIVE명령은 prepare와 동일선택값에 --mode live 및 새로운 --approval-file을 사용하는 구조이나, 현재 승인파일도실행승인도없다. 지금실행하지않는다.
- 출력후개별status/usage/timeout계층/원본Schema·업무·근거검증 및Human11항목평가. exit0을성공으로보지않는다.

## 문서·인계
신규 보고서, BRAINSTORM 요약, 개발일지, 코드·테스트·diff·최종/실패증거ZIP 및manifest를 공식Drive에 저장하며 파일명/부모/크기/SHA256 readback은 별도 receipt로 기록한다.
기존 파일 snapshot439개에는 이번계획1개도 포함된다.437개동일은 이목록기준이며 전체디스크감사를뜻하지않는다.
제품코드2개는unstaged변경,신규테스트/문서는untracked. staging/commit/push/PR/merge 없음.
실제유료LLM/키조회/보호원장·guard접근/승인발급/Backend·DB·RAG/SavePlan저장/B29/B14 없음. 테스트의approved=true는메모리상합성승인과test_only임시원장에한정된다.
문서작성·오프라인검증완료와실제LIVE/프로젝트DONE는구분한다. 결과보고후STEP05중단.
