# P2_AI_BERT_LLM_Hybrid_최종비교분석_김형석_20261208_v1.0

2026-12-08 / TEAM HOPE / 김형석

GitHub branch: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert

Status: independent experiment complete; team review/reproduction pending. Product integration NOT performed. Instructor domain substitution approval pending.

Latest measured results: BERT Accuracy 60.00%, Macro-F1 0.5606; LLM/Hybrid Accuracy 98.33%, Macro-F1 0.9833. Historical plans below remain historical, not current pending-approval status.

# DAY 06 STEP 09–13 — 실제 비교 결과 및 인계

2026-12-08 / TEAM HOPE / 강신영 Frontend 및 중앙 PM 인계용. 외부 메시지 전송 없음.

## 실행 범위와 보존

사용자의 예산 상향 승인 $1.25 적용. 기존 60건 Test, BERT V1.0 checkpoint/Manifest/예측,
Validation threshold 0.50, 비교 prompt/config를 그대로 사용했다. BERT 학습·평가·설치·다운로드
반복 없음. 기존 BERT artifact 해시 일치를 확인했다.

비교 요청 및 실제 60개 response.model 모두 **gpt-6.2-sol**.
기존 Communication의 저장된 실제 live 증거는 **gpt-6.1-terra**이므로 같은 모델 실험이 아니다.
본 비교는 tool calling Agent 전체가 아닌 텍스트 6-class 분류이다.
입력은 고정 instructions와 scope/customer_text만 포함. 정답·sample_id·BERT 예측 제외.

## 실측 성능

| 방식 | Accuracy | Macro Precision | Macro Recall | Macro-F1 | 조건부→명시적 오류 |
|---|---:|---:|---:|---:|---:|
| BERT V1.0 | 60.00% | 57.22% | 60.00% | 0.5606 | 4/10 |
| LLM Only | 98.33% | 98.48% | 98.33% | 0.9833 | 0/10 |
| Hybrid 응답 재사용 | 98.33% | 98.48% | 98.33% | 0.9833 | 0/10 |

| 방식 | 한국어 Accuracy / Macro-F1 | 영어 Accuracy / Macro-F1 |
|---|---|---|
| BERT | 50.00% / 0.4289 | 70.00% / 0.6433 |
| LLM | 100.00% / 1.0000 | 96.67% / 0.9663 |
| Hybrid | 100.00% / 1.0000 | 96.67% / 0.9663 |

각 언어 30건, 각 클래스 10건. LLM/Hybrid 클래스별 F1은 question 1.0, unclear 0.9524,
revision_requested 1.0, conditional_acceptance 1.0, explicit_acceptance 0.9474, rejected 1.0.
혼동행렬·전체 클래스 Precision/Recall/support는 Dashboard 및 per-class.csv에 제공한다.

유일한 LLM/Hybrid 오류 `BERT-A-30-5`:

> I approve the generated-background approach and the disclosure wording in the proposal.

정답 explicit_acceptance → LLM/Hybrid unclear. BERT 예측은 정답이지만 confidence 0.378866으로
고정 threshold 미만이므로 LLM으로 라우팅되었다. 이 오류를 보고 threshold를 변경하지 않았다.

## API 사용량·비용·시간

- 정상 API 응답 **60건**, provider response.model 모두 gpt-6.2-sol.
- 입력 **17,722 tokens**, 출력 **909 tokens**, cached input 0, reasoning tokens 0 (응답 usage).
- [공식 가격](https://developers.openai.com/api/docs/models/gpt-6.2-sol): Standard 입력 $2 / 출력 $10
  / cached input $0.10 per million tokens. 2026-12-08 확인.
- usage × 공식 단가 **$0.044534**. 공급자 청구서 확정액이 아니라 응답 usage 기반 계산값.
- 성공 요청 wall time 평균 **1338.85 ms**, p50 **1245.43 ms**, p95 **1807.12 ms**,
  합계 **80.33초**. 네트워크 포함; 전체 개발·분석·문서화 소요시간은 아님.
- BERT 평균 **5.86 ms**는 기존 GPU 로컬 측정으로, 네트워크 포함 LLM과 측정 범위가 다르다.

첫 sandbox 요청은 URLError로 실패했다. 비인증 연결 재현에서 WinError10013 socket 권한
차단을 확인하고 sandbox 외부 연결 HTTP401로 통신 가능성을 확인했다. 인증정보를 출력하지
않고 기존 agent-service/.env의 키를 프로세스 메모리에서만 사용했다.
원래 실패 lock/ledger는 `comparison-sandbox-denied-attempt`에 보존했다.
권한 복구 후 실행은 자동 재시도가 아닌 원인 확인 후 재개이며, 추가 정상 60건만 수행했다.
로컬 시도는 실패 1 + 성공 60 = **61회**. 최초 요청의 공급자 수신·과금은 독립 확인하지
못했으므로 해당 예약 **$0.017926**도 유지했다. 보수적 총 예약 **$1.095196 < $1.25**.
정상 실행에서 timeout/refusal/JSON 오류 없음. 원본 실패 기록을 성공으로 덮어쓰지 않았다.

## Hybrid 및 REVIEW_REQUIRED

Test 개봉 전에 고정한 정책: confidence >= 0.50 BERT 사용, 그 외 LLM 응답 재사용.
**17건 BERT / 43건 LLM**, 추가 API 호출 0건. Agreement **35/60 (58.33%)**.

| 정책 | 자동 Coverage | Review Rate | Selective Accuracy |
|---|---:|---:|---:|
| BERT threshold 0.50 | 17/60 (28.33%) | 43/60 (71.67%) | 17/17 (100%) |
| LLM 유효 응답 전체 | 60/60 | 0/60 | 59/60 (98.33%) |
| 고정 Hybrid fallback | 60/60 | 0/60 | 59/60 (98.33%) |

BERT의 43건 REVIEW_REQUIRED는 Hybrid에서 LLM으로 라우팅된다. 기존 Hybrid에는 모델 불일치
자동 보류 규칙이 없다. 이를 새로 추가하거나 threshold를 재선택하지 않았다.
전량 라벨 출력은 안전성 보장이 아니며 low-confidence와 agreement를 LLM confidence로 해석하지 않는다.

**별도 조건부 호출 시뮬레이션:** 43건만 호출했다면 사용량 기반 부분합 비용 $0.032118,
평균 component 합산 latency 931.40 ms. 이는 별도로 측정한 BERT와 LLM 응답의 합성값이다.
실제 조건부 실행의 비용·latency로 보고하지 않는다. 실제 이번 실험은 LLM 60건을 모두 호출했고
Hybrid는 응답만 재사용했다. 비용·시간 절감 효과의 live benchmark는 미실행.

## Frontend / 중앙 PM 인계

루트: `outputs/bert/head-seed42/comparison-handover/`

- `index.html`: 세 방식 성능 막대, 혼동행렬, 한영 지표, 문장별 오류.
- `dashboard.json`: 모델명·실제 usage·비용·시간·라우팅·시뮬레이션 구분·전체 결과.
- `summary.csv`: 방식 × all/ko/en 9행 지표.
- `per-class.csv`: 방식 × 클래스 18행 Precision/Recall/F1/support.
- `predictions.csv`: 60행 원문·정답·세 예측·agreement·BERT confidence/보류 상태·오류.
- `*-confusion.csv`: 각 방식 6×6 혼동행렬; LABELS 순서 유지.
- `integrity.json`: 파일 해시 및 기존 BERT 산출물 보존 확인.
- 원본 응답/usage/요청 hash/latency: `outputs/bert/head-seed42/comparison/BERT-A-*.json`.
- 승인 증거: `docs/bert/evidence/comparison-paid-approval.json`.

Frontend는 `llm_latency_ms`를 실측, `conditional_simulation`을 시뮬레이션으로 별도 표기한다.
기존 comparison-preflight의 NOT_RUN 자료는 당시 역사적 상태이며 최신 결과와 혼동하지 않는다.
제품 API 연결·공통 Contract 변경은 하지 않는다.

## 한계와 다음 판단

BERT는 빠른 오프라인 추론이 가능하나 단독 정확도와 불명확 의도 분류가 낮다. LLM은 이
합성 Test에서 높은 정확도를 보였지만 네트워크·비용이 필요하다. Hybrid는 같은 정확도를
얻었으나 조건부 호출의 실서비스 시간/비용 절감은 시뮬레이션에 한정한다.
데이터는 AI 합성 210건의 사용자 일괄 승인 라벨이고 문장 규칙성·의미 유사성 한계가 있다.
60건 결과를 실제 고객 성능으로 일반화하거나 같은 Test를 사용해 정책을 최적화하지 않는다.
다른 seed·실제 고객·prompt 변형·confidence calibration은 미검증.

기존 52개 테스트 증거는 보존했으며 환경/학습 반복 없음. 실제 캐시 60건 재생 및 무결성
검증은 별도 증거에 기록했다. 비교 관련 회귀 테스트 **15개 PASS**, 60개 요청 hash/입력 필드/
응답 검증 및 예산·기존 artifact·기본 실행 차단 검사 PASS:
`docs/bert/evidence/comparison-final-verification.json`, `comparison-regression-tests.txt`.
DB/Supabase·Integration·제품 코드 변경 및 Commit/Push/Merge 없음.
공식 BERT 가짜뉴스 탐지 과제 대체 승인은 **미확정**이다.


## Published artifact links

- [index.html](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/index.html)
- [summary.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/summary.csv)
- [dashboard.json](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/dashboard.json)
- [predictions.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/predictions.csv)
- [per-class.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/per-class.csv)
- [bert_only-confusion.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/bert_only-confusion.csv)
- [llm_only-confusion.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/llm_only-confusion.csv)
- [hybrid_cached_routing-confusion.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/hybrid_cached_routing-confusion.csv)
