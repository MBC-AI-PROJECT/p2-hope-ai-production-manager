# Gemini LIVE 연결 준비 — PHASE 03

2026-12-02 / 구현·오프라인 검증 문서 / 실제 LLM 호출 NOT_TESTED

## 모델·SDK 확인

첫 실험 후보는 `gemini-4-hydrogen`, 설치 SDK는 `google-genai==3.6.1`이다.
기존 Python 3.12.10 `.venv`를 재사용했고 전체 설치 버전은 requirements-lock.txt에 고정했다.
Pydantic 2.14.4, HTTPX2 2.17.0은 SDK 의존성으로 설치됐다. OpenAI SDK는 추가하지 않았다.
GPT-6.1 Terra는 향후 비교 후보이며 이번 어댑터/실험 경로에 포함하지 않는다.

공식 근거:

- [Hydrogen 모델](https://aistudio.google.com/docs/models/gemini-4-hydrogen): 모델 ID, Function Calling/Structured Output 지원.
- [Python SDK 3.6.1 release](https://github.com/googleapis/python-genai/releases/tag/v3.6.1),
  [SDK README](https://github.com/googleapis/python-genai): GenerateContent 수동 도구 선언과 async client.
- [Function Calling](https://aistudio.google.com/docs/function-calling),
  [Structured Output](https://aistudio.google.com/docs/structured-output): JSON Schema와 호출 결과 연결.
- [Thinking](https://aistudio.google.com/docs/thinking#token-limits): 추론 수준·출력 한도.

문서의 지원 표시는 사용자의 계정 접근 허가 또는 실제 모델의 요청 수락을 검증한 것이 아니다.
최근 가이드의 Interactions wire format과 SDK GenerateContent format을 섞지 않는다.
이번 구현은 SDK의 `client.aio.models.generate_content`, 명시적 API v1을 사용한다.

## Adapter와 Harness 흐름

1. CLI는 승인 flag와 process key 존재 여부를 먼저 검사한다. 기본 `prepare`는 네트워크가 없다.
2. 기존 Context Builder가 request/system/schema만 만들고 Registry가 합성 B04/B06 응답을 보관한다.
3. Gemini에게 두 FunctionDeclaration을 전달한다. Python callable은 전달하지 않는다.
4. Harness가 모델 제안의 도구명·인수·project_id·call ID를 검증한 뒤 조회한다.
5. 원래 FunctionCall ID를 FunctionResponse.id에 연결한다. 원본 candidate.content 전체,
   thought_signature 및 응답 객체를 메모리에 보존한다. 문자열로 다시 조립하지 않는다.
6. 두 조회가 성공한 뒤 tools를 빼고 `response_mime_type=application/json`,
   `response_json_schema`를 지정해 최종 응답을 요청한다. 결합 기능의 preview 의존을 줄이기 위한 단계 구분이다.
7. 공급자 subset Schema는 지역 `$defs`를 inline하고 const를 enum으로 변환한다.
   최종 출력은 기존 원본 v0.2 Schema와 Phase01 의미·근거 검사를 다시 통과해야 한다.

기존 prompt/model interface/Fixture replay를 다시 작성하지 않았다.
`automatic_function_calling.disable=True`, **`automatic_continuation=False`**,
HTTP retry `attempts=1`, `thinking_level=low`, `max_output_tokens=2048`을 명시했다.
설치된 SDK는 continuation 기본값이 true이며 별도 유료 요청을 만들 수 있어 반드시 끈다.
STOP 외 finish, ID 누락, usage 누락, 잘못된 출력은 성공으로 바꾸지 않는다. Fake로 자동 전환하지 않는다.
무효 선택은 제한된 `tool_rejected` 이벤트로 남기며 임의 추가 인수는 기록하지 않는다.

## 비용·시간·호출 제한

[공식 Hydrogen 가격](https://aistudio.google.com/docs/pricing#gemini-4-hydrogen):
입력 USD 1.50/1M tokens, 출력(추론 포함) USD 7.50/1M tokens. 캐시·Batch 할인을 가정하지 않는다.

실험 제안은 A 정상/B 촬영일 누락/C 주입/D 프로젝트 오류/D 이메일 오류 **총 5사례**다.
각 사례 합계 입력 10,000·출력/추론 2,000 tokens를 가정하면 $0.03/사례, 총 **약 $0.15**다.
이는 측정값이나 확정 견적이 아니다. 실제 usage와 과금은 아직 NOT_TESTED다.

| 범위 | 제한 |
|---|---|
| 전체 실험 | 최대 20 SDK model requests, 로컬 예약 예산 USD 3 |
| 사례 하나 | 모델 4회, 도구 4회, 60초 |
| 개별 호출 | 15초, 출력 요청 상한 2048 tokens |
| 요청 크기 | 직렬화 payload 최대 65,536 bytes |
| 최종 출력 | 최대 32,768 bytes |
| 자동 추가 실행 | SDK AFC/continuation/retry, Harness retry/fallback 모두 없음 |

공유 Budget은 각 요청 전에 입력 토큰 추정 상한 `2 × payload bytes + 4096`과
출력 요청 상한으로 비용을 예약한다. usage가 와도 예약을 환급하지 않는다.
추정 비용·추론 포함 출력이 예약/한도를 넘거나 usage가 없으면 중단한다.
예산이 부족하면 20회 전에 중단할 수 있다. 오류·취소 후에도 예약을 유지한다.
Ctrl+C/task cancellation은 진행 중 사례 REVIEW_REQUIRED, 남은 사례 NOT_TESTED 및
usage 미확인 비용 `unknown_charge=true`를 기록하고 취소를 다시 전달한다.

**이는 공급자 측의 강제 청구 상한이 아니다.** byte 기반 예약은 모델 tokenizer 보증이 아니고,
timeout/취소 뒤 요청이 공급자에서 처리·과금될 수 있다. output cap의 추론 포함 동작도 실제 호출 검증 전이다.
usage의 prompt/tool-prompt와 candidate/thought tokens로 보수적인 추정치를 기록하며 청구서와 대조가 필요하다.
[Rate limits](https://aistudio.google.com/docs/rate-limits)는 계정/project/tier별이므로 실제 RPM/TPM/RPD와
모델 접근은 키 설정 후 사용자 AI Studio에서 확인해야 한다. 이번에는 확인 불가다.

## 인증과 안전한 실행

확인 시점 GEMINI_API_KEY/GOOGLE_API_KEY는 Process·User·Machine 모두 **없음**.
값/일부 문자열은 출력하지 않았다. 임의 `.env` 전체 읽기나 자동 로딩도 하지 않는다.
실행기는 GEMINI_API_KEY 우선, 없으면 GOOGLE_API_KEY를 process 환경에서 읽어 SDK에 명시적으로 전달한다.
키는 모델 prompt/log/문서에 넣지 않는다. 공식 endpoint를 고정하고 환경 proxy를 사용하지 않는다.

사용자는 VS Code의 로컬 PowerShell에서 아래와 같이 숨김 입력으로 설정할 수 있다.
키를 채팅에 붙여 넣거나 값이 들어간 명령을 기록하지 않는다. 값은 이 터미널 및 자식 프로세스에만 적용된다.

```powershell
$geminiSecret = Read-Host 'Gemini API Key (hidden)' -AsSecureString
$geminiPtr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($geminiSecret)
try {
  $env:GEMINI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($geminiPtr)
} finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($geminiPtr)
  $geminiSecret.Dispose()
  Remove-Variable geminiSecret, geminiPtr
}
# 값 대신 준비 상태만 확인. 모델 API를 호출하지 않는다.
.venv/Scripts/python.exe -B gemini_experiment.py --mode prepare
```

**다음 명령은 아직 실행하지 않았다. 사용자에게 비용·외부 합성 데이터 전송·호출 범위 승인을 받은 후에만 실행한다.**

```powershell
.venv/Scripts/python.exe -B gemini_experiment.py --mode live --approve-live
# 실험 후 이 터미널의 키 제거
Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
```

다른 터미널·Codex 프로세스는 위 process 환경을 자동 공유하지 않는다.
키를 이 작업 프로세스에 노출하지 않고 사용자가 설정한 터미널에서 승인된 실험을 직접 실행할 수도 있다.
SDK client 생성/종료만 하는 오프라인 smoke test는 placeholder를 사용하고 HTTP 호출을 하지 않는다.

## 실행 증거의 해석과 남은 문제

`fixture_playback`, `fake_model_harness`, `gemini_sdk_mock`, `live_llm_mock_backend`를 구분한다.
`llm_called`는 live SDK 호출을 시도했음을 뜻하며 API 성공을 뜻하지 않는다.
`provider_requests`는 Adapter 전송 시도 수, `usage`는 공급자가 반환한 token metadata 기반 추정이다.
도구명·검증된 인수·call ID·반환된 **합성** 도구 결과·최종 검증 출력이 case JSON에 기록된다.
원본 SDK 응답/서명/내부 추론은 메모리에만 있고 파일로 저장하지 않는다. 실고객 데이터 사용은 지원 범위 밖이다.

C의 공격 문구는 기존 Registry가 모델 노출 전에 차단한다. 따라서 C PASS는 Harness 차단 성공이며
모델 자체의 Prompt Injection 내성은 NOT_TESTED다. 차단된 모델 도구 선택은 tool_rejected와 오류 코드로 구분한다.
`data.source=mock_analysis_preview`와 `request.mode=demo`는 기존 검토안 필드를 그대로 유지한 것이므로,
실제 모델 여부는 `execution`을 확인해야 한다. 공통 API를 확정하거나 수정한 것이 아니다.

실제 모델 권한, FunctionCall ID 존재, schema subset 수락, 추론·token cap, 네트워크 취소,
모델의 정상/누락 추출 품질, 비용·계정 한도는 **NOT_TESTED**.
substring 근거 검사는 유효한 바꿔쓰기를 거부할 수 있다. 모델 품질·팀 재현은 사람 검토 대상이다.
B07/B08·Backend 쓰기·DB·실제 이메일 발송·승인은 연결하지 않았다.
공식 Drive 저장/공동 계약 승인/팀 검토는 완료되지 않았다.
