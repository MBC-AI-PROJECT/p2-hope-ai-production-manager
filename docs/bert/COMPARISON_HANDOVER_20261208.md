# STEP 09–13 비교 실험 — 호출 전 중단 및 인계

2026-12-08 / 강신영 및 중앙 PM 인계용 / 외부 전송 없음.

## 현재 결론

사용자가 실제 비교 API 실행을 최대 $1까지 승인했다. 재승인이 필요한 상태가 아니다.
다만 고정 실행기의 보수적 비용 예약액 **$1.07727**가 한도를 초과하여 사용자 지정 중단
조건에 따라 API 호출 전에 중단했다. 실제 호출 **0회**, 지출 **$0**.
모델 접근 성공/실패는 시험하지 않았으며 LLM/Hybrid 실측 결과는 없다.
현재 프로세스에는 OPENAI_API_KEY가 없지만 예산 차단이 선행되어 다른 저장소의 인증정보를
조회·복사하거나 키를 출력하지 않았다.

평균 입력 800/출력 256 tokens 가정 예상액은 $0.2496이다. 이는 상한 보장이 아니다.
실행기는 각 요청의 UTF-8 JSON byte 수 + 2048 입력 allowance 및 최대 출력 1024 tokens를
공식 단가로 합산한다. 보수적 예약액은 실제 토큰 계산이나 청구서가 아니지만 기존 예산
게이트를 우회하지 않았다. 고정 config/prompt/Manifest/threshold를 변경하지 않았다.

## 모델 및 공식 가격

기존 Communication의 실제 사용 증거:
`../p2-hope-ai-production-manager/agent-service/evidence/phase03-openai-live-20261203T121151393489+0900/report.json`.
2026-12-03 live 실행 requested_model 및 response_model은 **gpt-6.1-terra**, provider 요청 3회.
`openai_adapter.py`의 MODEL_ID도 동일하다. Gemini adapter의 `gemini-4-hydrogen` 설정 존재는
이번 확인만으로 실제 사용 증거라고 주장하지 않는다. 현재 배포 서비스의 런타임 모델은 조회하지 않았다.

고정 비교 모델은 **gpt-6.2-sol**로 기존 모델과 다르다. 기존 Communication의 tool calling
흐름을 재현하는 실험이 아니라 동일 60건의 단일 텍스트 분류 비교다.
2026-12-08 [공식 모델 페이지](https://developers.openai.com/api/docs/models/gpt-6.2-sol)에서
Standard 입력 $2.00 / 출력 $10.00 / cached input $0.10 per 1M tokens 확인.
사전 예산 계산은 cache 할인 없이 수행. 실제 response.model 및 usage는 미수집.

## Hybrid 해석

Test 개봉 전 고정 정책은 BERT confidence >= 0.50이면 BERT, 나머지는 LLM Only 응답 재사용이다.
현재 고정 BERT 라우팅으로는 17건 BERT / 43건 LLM 대상이다. LLM 응답이 없으므로
Agreement Rate, Hybrid 정확도·클래스/언어별 성능·위험 오류는 미측정이다.
기존 정책에는 disagreement 기반 REVIEW_REQUIRED가 없다. 이를 새로 추가한다면
Test 결과 확인 후 정의한 탐색적 정책으로 별도 표시해야 하며 현재 정책에 소급 적용하지 않는다.
현재 BERT selective 기준은 coverage 17/60, review 43/60, selective accuracy 17/17이다.
LLM 성공 시 전량 라벨을 반환하는 기존 Hybrid와 이 BERT 보류 정책을 혼동하지 않는다.
조건부 43회 호출은 라우팅 수 분석일 뿐 실제 API 검증이 아니다. 시뮬레이션 비용/latency를
실측값으로 채우지 않았다. 정답/ID/BERT 예측을 제외하고 scope/customer_text만 입력하는 기존
payload 구성을 확인했으며 실제 전송은 없었다.

## 인계 파일 및 미완료

- `outputs/bert/comparison-preflight/preflight.json`: 승인 범위·실험 해시·예산 중단 증거.
- `outputs/bert/comparison-preflight/summary.csv`, `dashboard.json`, `index.html`:
  BERT 실측 / LLM·Hybrid NOT_RUN을 구분. null은 0점이 아닌 미측정.
- 기존 BERT의 지표·Checkpoint 등 training-final-verification.json에 기록된 모든 artifact 해시 일치.
- 실측 3방식 비교, Agreement/Hybrid 분석, API 토큰·latency·오류·실비 보고는 미완료.
- 재개하려면 $1 이내 실행 가능성을 입증하는 더 정확한 입력 토큰 예산 산정 또는 별도
  출력 상한 변경안을 검토해야 한다. 기존 고정 실험 파일을 덮어쓰지 않고 변경 이력을 남겨야 한다.
  현재 중단 조건에 따라 이를 임의 적용해 유료 호출하지 않았다.
- 제품/Integration/DB/Supabase 변경 및 Commit/Push/Merge 없음.
- 공식 BERT 가짜뉴스 탐지 과제 대체 승인은 **미확정**.
