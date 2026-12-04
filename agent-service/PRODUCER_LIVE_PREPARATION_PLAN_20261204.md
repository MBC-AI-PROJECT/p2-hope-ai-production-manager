# Producer V0.3 구현 계획 — 2026-12-04

승인 범위: STEP06의 코드·오프라인 검증. 유료 모델·Backend·DB·B12·Git mutation 금지. 기존12개 untracked 및 모든 기존 파일 보존.

## 설계 결정

1. Communication Adapter 클래스를 그대로 복제하면 두 도구/Communication final phase 결합을 가져온다. 공통 worktree를 고치면 소유권을 침범한다. 따라서 고정1b6b6a7의 순수 schema/parser 함수를 provenance와 함께 추출 재사용하고 Producer 전용 protocol/transport 연결만 추가한다. SDK 설치 없이 기존 httpx2 REST transport와 Stub Transport를 사용한다. 공급자별 wire payload/response 처리는 한 모듈에서 담당한다.
2. producer_runtime.py를 수정하지 않는다. ProducerPreparedRuntime이 기존 _run, HostContext, 업무 검증, 도구 Mock, Mapper를 상속 재사용한다. 별도 admission과 run wrapper로 live 승인과 offline stub을 구분한다. 기존 ScriptedFake 경로 그대로 보존.
3. Approval은 operator-side 설정이며 보안 인증체계를 대체하지 않는다. mode/model/case input hash/limits hash/가격 기준일/만료에 결합. 기본 미승인, key는 승인 검사 이후만 읽고 로그·context에 넣지 않는다.
4. 공통 Budget ledger는 사례 및 전체 금액/요청 제한을 호출 전에 함께 예약한다. 알려지지 않은 비용은 환불하지 않고 중단. usage는 별도 실제 추정 누계로 기록한다. 동시 사용은 지원하지 않고 방어한다.

## 파일과 작업

- producer_provider_common.py: 고정 commit의 strict_schema, provider_schema, parse_arguments를 AST로 추출, import만 최소화. 원본 hash/provenance JSON 기록.
- producer_live_adapter.py: Limits/Pricing/Approval/Budget, Stub/HTTP transports, OpenAI Responses 및 Gemini generateContent payload/response, pending call ID 대조, 제한/오류 sanitization. provider output_schema는 ProducerOutput의 reachable defs만.
- producer_live_runtime.py: 기존 Runtime 업무 로직 재사용, 정확한 adapter/Mock 타입 검사, mode/승인 선행 검사, timeout/counters/usage 결과.
- producer_live_cases.py + producer_live_evaluation/: P00~P06 복제 없이 새 합성 input/backend/단가/검색근거8종을 schema 모양에 맞춰 작성. expected output 없이 평가기준은 별도 rubric 파일.
- tests/test_producer_live_preparation.py: 네트워크 차단, 승인/시간/호출/token/비용/usage/refusal/JSON/금지도구/출처·단가/Context유출/2provider roundtrip/Mapper 경계.
- verify_producer_live_preparation.py: 실행명령·exit·시간·개별결과·schema특성·원본hash·현재sourcehash 증거. 기존116은 변경 없음 기준 보고, 새경로가 기존 _run을 사용하므로 연동 확인용116 회귀1회 실행.
- 요청된 기술보고서, 개발일지, manifest, 사람1~5rubric. 실제 점수 없음. Drive 공식 문서화는 승인된 프로젝트 문서 보존 흐름으로 별도 저장 검증.

## 검증 순서

기존 파일 hash snapshot → 신규 테스트 작성/실패 확인 → 구현 → 신규 오프라인 검증 → 영향 범위 회귀116 → 해시/보안/문서/증거 확인. 최초 실패와 수정 후 성공 구분. 새로운 모델 판단은 NOT_TESTED.

## 집중 검토

승인 전에 HTTP 생성/dispatch0; tool call ID/opaque reasoning state 유지; 입력Token 추정보수성 및 실제usage 불일치halt; timeout 후 예약 유지; 원본schema 추가제약 재검증; 새로운 평가용 정답 Context 분리. Provider가 지원하는 JSON subset과 계정 모델 사용 가능성은 별개이며 계정 접근은 미확인으로 기록한다.
