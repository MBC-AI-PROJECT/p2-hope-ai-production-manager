# Producer Runtime V0.1 Implementation Plan

Goal: 검증된 ProducerInput → 오프라인 Model/Mock Tool loop → ProducerOutput → 기존 SavePlan 매핑.
Spec: DAY04 STEP03 사용자 지시, Design V0.1 및 Context V0.1~0.3. 명시 구현 승인 적용.
Architecture: 기존 ModelAdapter/ScriptedFake, AgentError/validate, Principal/canonical_hash,
PlanMapper를 조합하며 공통 Harness나 제품 코드는 수정하지 않는다. 새 Python 의존성 없음.

- [x] tests/test_producer_runtime.py에 원본7종/추가입력/오류/한도/주입 테스트를 먼저 작성하고 실패 확인.
- [x] producer_runtime_tools.py: 실제 원본 args/wire schema를 검사하는 메모리 Mock 조회4종.
- [x] producer_runtime.py: host scope, 입력·근거·일정·단가 검증, 조기 중단, 모델 loop, Mapper 연결.
- [x] producer_runtime_policy.json: 공식 producer-v0.1/PR001~009/PS01~09 원문 보존.
- [x] producer_runtime_fixtures.py: 격리된 ScriptedFake replay 구성. 기대출력은 모델 응답에만 사용.
- [x] verify_producer_runtime.py: 신규 suite/원본7종 실제 trace/기존42 회귀/원본해시 증거 저장.
- [x] 기술 보고서/개발일지에 실제 결과와 한계 기록. commit/push 금지.

내부4단계: Brief & Scope(PS01~02) → Production Planning(PS03~07) →
Risk & Validation(PS08) → Estimator Handoff(PS09). 공개 workflow/status 변경 없음.
초기 B04/B06는 호스트 검증을 위한 필수 조회이며 모델 선택 호출과 trace에서 구분한다.
모델 요청은 B04/B06/B12/B13만. source_registry를 대체·승격하지 않는다.
필수 정보·명시된 안전 위험·일정 충돌 확인 시 모델/단가/검색을 더 호출하지 않는다.
P03 검색 없음은 첫 Mock 검색 후 REVIEW. P01/P05 정상/예산 후보는 명시적 Fixture Replay.
추가 합성/변형 입력으로 Case ID와 무관한 실제 gate를 검사한다.

오프라인 시험용 기본값(공동 승인값 아님): 모델5회, 도구20회(초기2 포함), 모델2초,
전체10초, 모델 출력128KiB, 요청 context512KiB, max_output_tokens16384.
실제 가격 계산 없음. 제한 자동재시도 없음. Async 취소협조 모델만 지원.
LIVE adapter는 실행하지 않는다. 실제 모델 생성 품질/권한/DB/RAG는 NOT_TESTED.

검토 초점: ID/version 혼입과 호출 전 차단, 텍스트주입과 금지도구, 모델/도구 오류 원문
비노출, 기대 정답 context 유입 금지, stale host/snapshot 및 근거·단가 출처 검사.
안전 텍스트 조기 탐지는 좁은 명시 패턴이며 일반 자연어 안전판단을 보장하지 않는다.
예산 적합성의 의미 판단은 모델 후보로 유지하며 Python이 새 가격정책을 발명하지 않는다.
