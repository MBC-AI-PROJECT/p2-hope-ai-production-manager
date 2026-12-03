# AI-03 PHASE03 — OpenAI 전환 계획

2026-12-02 / 사용자 요청에 따른 첫 LIVE 후보 변경 / 유료 실행 승인 대기

- feature/ai-communication-mock 유지. 기존 Mock/Prompt/Context/Harness/Fake와 33 tests,
  Gemini 단계의 추가20 tests 및 과거 증거도 보존한다.
- 기존 .venv Python3.12.10 재사용. 공식 openai SDK/Responses API Adapter만 추가한다.
- gpt-6.1-terra 모델·SDK/Function Calling/Structured Output/Standard 가격을 공식 문서에서 확인한다.
- 두 조회 get_project/get_project_emails만 기존 Registry로 실행한다.
  수동 response output/history와 call_id 연결, 저장된 FE 분석 정답 제외.
- 기존 호출/시간/토큰 제한 유지. 초기 실험 로컬 예약예산 $0.50, 최대20요청/5사례 제안.
- 사용자 제공 계정 정보: Project P2-AI-PRODUCTION-MANAGER, 크레딧$5, Auto-reload OFF.
  이는 사용자 보고이며 API로 잔액/권한을 조회한 결과가 아니다.
- OPENAI_API_KEY는 사용자가 로컬 VS Code 터미널에서 hidden 입력한다. 키를 요청/출력/저장하지 않는다.
- 구현 전 오프라인 테스트 RED 확인 → Adapter 구현 → 전체 회귀/CLI6 → 문서/실행 증거.
- 유료 호출은 비용·실행 명령 보고 후 사용자 승인 전에는 하지 않는다.
  Backend 쓰기/DB/승인/발송/공통 계약/FE/BE 변경 및 Git commit/push/merge 없음.

기존 Gemini 후보 승인을 OpenAI 승인으로 간주하지 않는다. Fake/SDK mock/실제 LLM 상태를 구분하며 fallback은 없다.
공식 Drive 저장·팀 검토·실제 모델 품질은 별도 확인 대상이다.
