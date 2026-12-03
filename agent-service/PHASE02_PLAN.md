# PHASE 02 Harness 구현 계획

2026-12-02 / 사용자 PHASE 02 지시 기준. 팀 공통 계약 승인 문서가 아니다.

Goal: 기존 Mock을 보존하고 공급자 독립 Model Adapter와 두 조회 도구의 제한된 loop를 실행·검증한다.
Architecture: Context Builder가 request와 출력 Schema만 제공하고, Model Adapter가 선택한 도구를
Registry가 검증·호출한다. 최종 JSON은 기존 Schema 및 근거 검사로 검증한다.
Tech Stack: 기존 Python 3.12.10/venv/jsonschema/unittest, 표준 asyncio. 신규 설치 없음.

사용자 승인 범위: Fake Model 검증까지 자율 진행. 실제 모델 선택·유료 호출은 보고 후 사용자 결정.
기존 브랜치·Mock 11 tests/6 CLI·인계 v0.2 유지. Backend/FE/DB/공통 설정 변경 없음.

- [x] tests/test_harness.py: 정상·누락·악성 이메일·조회 실패와 제한 테스트를 먼저 작성/RED 확인.
- [x] prompts/communication_v0.1.md: 조회·출처·불확실성·권한 경계를 명시.
- [x] harness_context.py: 선택 시나리오의 B04/B06만 분리, reachable 출력 Schema와 안전한 입력 구성.
- [x] model_adapter.py: async Protocol, tool call/final 타입, Scripted Fake 및 입력 기반 데모 Fake.
- [x] communication_harness.py: Registry, call ID 결합, 호출/시간/크기 제한, fail-closed 로그와 출력 검사.
- [x] verify_harness.py: 실제 A/B/C/D 및 전체 테스트 증거 저장. verify_mock.py 기존 6개 회귀 실행.
- [x] MODEL_RESEARCH_PHASE02.md, README, 개발일지: 공식 문서 근거·비용·SDK·한도·실제 검증/한계 기록.

Review focus: 정답 유출, 다른 프로젝트/인수/도구 우회, 반복 call ID, 시간·횟수·크기 초과,
부분 맥락·출처 오류·가짜 승인·Malformed JSON. Fake의 규칙 기반 답변은 LLM 품질 검증이 아니다.
Live SDK transport는 공급자·모델 승인 후 연결하며, 이번 런타임은 live 선택 시 명시적으로 차단한다.
