# AI-03 PHASE 03 — Gemini 연결 준비 계획

2026-12-02 · feature/ai-communication-mock · 공동 계약 REVIEW_REQUIRED

## 범위와 재사용

기존 Phase01 Fixture replay, Phase02 System Prompt/Context Builder/Registry/Harness,
33 tests와 CLI 6사례를 보존한다. 실제 LLM 전송만 Adapter로 추가한다.
Backend는 기존 합성 B04/B06 조회 응답만 사용한다. FE 정답은 모델에 전달하지 않는다.
공통 계약·FE·BE·DB는 변경하지 않는다. B07/B08·승인·발송 실행은 없다.

## 승인 전에 완료할 작업

1. 기존 .venv Python 3.12.10에 google-genai SDK를 설치하고 버전 고정.
2. 공식 모델/SDK/가격/호출 한도 조사. Gemini 4 Hydrogen을 첫 실험 후보로 준비.
3. 수동 Function Calling Adapter: 원래 call ID와 전체 Content/서명 보존.
4. 도구 단계 후 Schema 전용 최종 호출. SDK의 자동 함수 실행·연속 호출·재시도 차단.
5. 공유 요청/비용 예약, timeout, usage 검사와 안전한 실행 증거.
6. 네트워크 없는 SDK stub 테스트 및 기존 회귀 실행.
7. README/개발일지/실행 증거에 결과와 한계를 기록.

## LIVE 실험 제안 — 아직 승인·실행하지 않음

LIVE LLM + MOCK BACKEND. A 정상, B 촬영일 누락, C 주입 지시문,
D 프로젝트 조회 실패, D 이메일 조회 실패의 5사례.
전체 최대 20 model requests, 사례당 모델 4회/도구 4회/60초,
개별 15초, 출력 상한 2048 tokens, 로컬 예약 예산 USD 3 이하.
자동 재시도/fallback/자동 continuation 없음. 사용자 승인 flag 없으면 client를 만들지 않는다.
SDK/공급자의 token 계산·timeout 후 과금은 아직 NOT_TESTED이며 로컬 예약은 공급자 청구 상한 보장이 아니다.
공식 가격과 예상 실험량을 보고한 뒤 사용자 승인을 받고 실행한다.

## 완료 판단

오프라인 구현·검증 완료와 LIVE 모델 성공을 별개로 보고한다.
키 설정 여부만 확인하며, 계정별 모델 접근·rate limit·실제 LLM 출력/토큰/비용은 승인 후 검증한다.
공식 Drive 저장 및 팀 검토는 확인 전 완료로 보고하지 않는다.
