# Controlled Timeout Profile V0.4.1 Implementation Plan
2026-12-07 · 요청 STEP05를 구현 명세로 사용. agent-service 내부만 수정. Commit/Push 없음.

Goal: 기존 V0.3/V0.4 기본30초를 보존하고 명시 --timeout-profile request-60-v041에서만 요청60초를 허용한다.
Architecture: 기존 CLI와 OptimizedAdapter 두 파일만 수정. 고정 Profile은 openai/runtime0.4/cases[1]/Batch240에 제한한다. LiveLimits 기본값과 기존 SafetyGate/원장/Schema/Fixture는 수정하지 않는다.
Tech Stack: 기존 Python3.12/unittest/asyncio/jsonschema; 새 의존성 없음.
Spec: 사용자 DAY05 STEP05 전체 명세. 구현 방식은 Codex의 최소 변경 선택이며 LIVE 승인과 별개다.

설계: --timeout-profile default(기본) 또는 request-60-v041. 특별 Profile의 LiveLimits는 request_timeout60 외 기존 값 동일. Adapter도 명시 Profile 없이는30초 초과를 차단한다. 특별 Profile은 case_id L03-01, budget10/USD3.00을 검증한다. scope에 timeout_profile과 limits를 함께 포함한다. 런타임 엔진 표기는0.4를 유지하고 Profile 이름으로 실험 패치를 식별한다. 코드 해시가 바뀌므로 기본 Profile scope도 과거와 달라지며 기존 승인 재사용 불가.
대안: 전역 기본60 변경은 요청 위반, 자유 숫자 CLI는 불필요한 조합을 허용하므로 고정 이름 선택. 기존 중복 request_end는 원본 관측 보존과 최소 변경을 위해 수정하지 않고 요청 index/counter 기준 집계 검증.

Review Focus: 오타/미지원 Profile fail closed, runtime0.3 및 Gemini에 적용 금지, 다중사례·다른사례 금지, 실수로 다른 한도 확대 금지, 이전 승인 scope 및 limits 해시 재사용 차단.

- [ ] 변경 전 파일 해시 snapshot.
- [ ] tests/test_producer_timeout_profile.py 신규 실패 테스트: prepare/default/고정범위/adapter/승인해시/deadline/timeout/예약/Mock/최종Output.
- [ ] 신규 suite RED 확인 후 producer_live_experiment.py와 producer_optimization_v04.py 최소 수정.
- [ ] 신규 suite GREEN. 제어 Clock 및 즉시 timeout Stub 사용,60초 실대기 없음.
- [ ] V0.4 기존41개 회귀, 공유 CLI에 연결되는 선택 Safety 회귀, Adapter/Mapper 관련 선택 회귀 실행. 기존251 전부 반복하지 않음.
- [ ] prepare 신규scope 및 기존30초 동작 실제 확인. 모든 approved=false, 승인파일 생성 없음.
- [ ] 최종 diff 독립 검토. 수정된 체크포인트는 uncommitted로 보존.
- [ ] 기술 보고서/실행방법/승인안/증거/일지/BRAINSTORM 작성, Drive 저장·해시 readback.
