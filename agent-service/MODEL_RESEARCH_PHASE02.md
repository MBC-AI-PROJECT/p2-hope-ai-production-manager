# PHASE 02 — 모델 연결 준비 조사

조사일: 2026-12-02 / Asia/Seoul. **모델 미선택, SDK 추가 설치 없음, 실제 API 호출 0회.**
표의 모델은 검토 후보이며 사용 승인·계정 접근 가능 여부를 뜻하지 않는다.

## 설치 환경

- 프로젝트 .venv: Python 3.12.10, jsonschema 4.25.1. google-genai/openai/httpx/pydantic 미설치.
- 기존 전역 Python: openai 3.49.0 확인, google-genai 미설치. 전역 패키지를 가상환경에 혼합하지 않았다.
- 현재 프로세스 GEMINI_API_KEY/GOOGLE_API_KEY/OPENAI_API_KEY: 없음. 값은 출력하지 않음.
- 새로운 의존성 설치·기존 환경 재생성·모델 호출은 하지 않았다.

## 모델 후보와 가격

표준 텍스트 요금, USD / 1,000,000 tokens. 캐시·Batch·세금·계정 크레딧 제외.

| 우선순위 | 모델 ID 후보 | 입력 / 출력 | 판단 |
|---|---|---|---|
| Gemini 우선 검토 | `gemini-4-hydrogen` | $1.50 / $7.50 | 공식 Function Calling·Structured Output 예시와 모델 페이지에서 확인. 사용자 선택 필요 |
| OpenAI 비교 | `gpt-6.1-terra` | $1.00 / $5.00 | Function Calling·Structured Outputs 지원. 기존 OpenAI SDK 계열 유지 가능성 검토 |

근거: [Gemini 모델](https://aistudio.google.com/docs/models/gemini-4-hydrogen),
[Gemini 요금](https://aistudio.google.com/docs/pricing#gemini-4-hydrogen),
[OpenAI 모델·요금](https://developers.openai.com/api/docs/models/gpt-6.1-terra).
공식 페이지의 문서 전환/갱신에 따라 ai.google.dev 링크가 aistudio.google.com으로 이동했다.
이 문서의 후보는 조회 시점 문서 기준이며 실제 계정의 모델 목록은 API로 확인하지 않았다.

이전 저비용 모델 이름을 기억만으로 고정하지 않았다. 조사한
[gpt-4.1-mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini)와
[gpt-5-mini](https://developers.openai.com/api/docs/models/gpt-5-mini)는 문서에 Deprecated 표시가 있어
이번 신규 연결의 우선 후보로 선택하지 않았다.

예시 계산(실측/상한 아님): 전체 한 실행에서 입력 합계 10,000, 출력 합계 2,000 tokens라면
Gemini 후보 $0.030, OpenAI 후보 $0.020. 매 loop의 재전송 입력·추론 토큰·Schema/도구 정의를 포함하면
사용량이 달라진다. 현재 byte 제한을 token/달러 상한으로 해석하면 안 된다.

## Function Calling / Structured Output 연결 방식

### Gemini

공식 SDK 후보는 `google-genai`다. [공식 Python SDK](https://github.com/googleapis/python-genai)는
3.x에서 기본 API v1과 HTTP client 변경을 안내한다. 실제 설치 버전은 모델 선정 뒤 고정·검증해야 한다.

[Function Calling](https://aistudio.google.com/docs/function-calling)은 function 선언과
모델의 호출 인수, 결과의 call_id 연결을 설명한다. 최신 예시는 Interactions API를 사용한다.
SDK의 GenerateContent 수동 선언 방식도 공식 README에 있으며 자동 함수 실행을 끌 수 있다.
우리 정책은 **모델이 도구를 실행하지 않고 Harness가 두 도구를 검사·실행하는 것**이다.
Live 연결 시 provider call ID, 원본 모델 메시지/생각 서명과 호출 순서를 보존해야 한다.

[Structured Output](https://aistudio.google.com/docs/structured-output)은 JSON Schema/Pydantic을 지원한다.
Interactions의 response_format JSON Schema 또는 해당 SDK 엔드포인트의 지원 형식을 확인한 뒤 사용한다.
공급자의 지원 Schema subset에 맞추는 별도 어댑터가 필요하며, FE 원본 Schema 자체는 변경하지 않는다.
도구 호출 단계와 최종 JSON 단계의 동시 지원 여부를 선정 모델에서 검증해야 한다.

### OpenAI

[공식 SDK](https://github.com/openai/openai-python)의 async 클라이언트와 Responses API가 비교 후보다.
[Function Calling](https://developers.openai.com/api/docs/guides/function-calling)의
function_call과 function_call_output은 call_id로 연결한다. strict 인수 검증을 사용해도
우리 Registry의 allowlist·프로젝트 검사는 별도로 수행한다.
[Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)는
JSON Schema를 사용하며 refusal/incomplete 응답은 정상 분석으로 취급하지 않아야 한다.
재시도·timeout·출력 토큰 상한은 SDK 기본값에 맡기지 않고 Harness와 함께 제한해야 한다.

## 공급자 호출 한도와 로컬 한도

[Gemini 한도](https://aistudio.google.com/docs/rate-limits): RPM/TPM/RPD, 프로젝트 단위,
모델·사용 tier에 따라 다름. 실제 값은 사용자의 AI Studio에서 확인해야 하며 이번에는 미확인.
Free와 Paid의 데이터 이용 조건도 다르므로 무료라는 이유로 자동 호출하지 않는다.

[OpenAI Terra 모델 한도](https://developers.openai.com/api/docs/models/gpt-6.1-terra): 문서상
Build 5,000 RPM/1,000,000 TPM, Launch 10,000/4,000,000, Grow 15,000/40,000,000.
사용자 조직의 실제 tier·잔액·모델 권한은 미확인이다. 표의 한도를 계정에 적용됐다고 주장하지 않는다.

이번 Fake Harness 기본값: 모델 4회, 조회 도구 4회, 전체 60초, 개별 await 15초,
모델 입력 65,536 bytes, 출력 32,768 bytes, 어댑터 요청 출력 상한 2,048 tokens.
자동 재시도 없음. token 상한은 어댑터 인터페이스 인자이며 실제 SDK 전달/청구 제한은 NOT_TESTED.
async cancellation에 협조하지 않는 임의 동기 SDK를 안전하게 강제 종료하는 구현은 아니다.

## 실제 호출 전 남은 승인·구현

1. 사용자가 공급자·모델 ID·최대 실험 비용·합성 데이터 외부 전송 범위를 결정.
2. 선정 SDK만 프로젝트 .venv에 버전 고정 설치. 키는 보호된 로컬 환경에서 설정(대화에 값 요청 안 함).
3. 현재 Protocol에 실제 SDK transport 구현. call ID/서명 보존, strict Schema 변환,
   timeout·취소·usage·최대 tokens·retry 비활성·refusal 처리를 SDK mock으로 먼저 검증.
4. 승인된 live 진입 경로를 추가한 후 소규모 정상·누락·주입·조회 실패를 실제 모델로 평가.

현재 `Harness`는 model.kind가 fake가 아니면 LIVE_NOT_APPROVED로 차단한다.
**공급자별 SDK transport는 아직 구현하지 않았다.** 이번 산출물은 실행 가능한 Fake Harness와
Model Adapter 인터페이스이며 실제 LLM Agent 완성이나 품질 검증 결과가 아니다.
