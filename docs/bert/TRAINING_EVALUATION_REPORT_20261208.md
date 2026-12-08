# DAY 06 — 실제 BERT 학습 및 최종 평가

2026-12-08 / TEAM HOPE / run: `head-seed42`

## 승인 및 데이터

김형석의 명시적 사용자 일괄 승인으로 기존 210건 Label을 변경 없이 승인했다.
검수 방식은 `user_bulk_approval`이며 행별 독립 검수 또는 CT AI 검토를 사람 검수로
전환한 것으로 기록하지 않았다. CSV 각 행의 review_notes와
[승인 증거](evidence/user-bulk-approval.json)에 기록했다. 승인 전 CSV도 별도 보존했다.

Train 120 / Validation 30 / Test 60. 고정 Dataset Manifest:
`outputs/bert/dataset-manifests/head-seed42.json`.
SHA256 `3fc032501998c4425492ccf5c47c80f702439f286021c5a04fe478fb5732687b`.
학습 전 기존 검증 통과 후 고정했으며 Test는 학습·checkpoint 선택·threshold 조정에서 제외했다.

## 학습 및 선택

- Branch `experiment/ai-communication-bert`, 기준 HEAD `06d50d8d7ef5ff0464dcd62c88adb4997654d4c2`.
- 기존 Python 3.12.10, torch 2.9.1+cu128, transformers 4.57.3 환경 재사용.
- RTX 5070 Laptop GPU / CUDA 12.8.
- 모델 `distilbert/distilbert-base-multilingual-cased`, Apache-2.0,
  Revision `45c032ab32cc946ad88a166f7cb282f58c753c2e`.
- Encoder Freeze, 학습 가능한 head 595,206 parameters.
- Seed 42, batch 8, max length 128, 10 epochs, AdamW learning rate 0.001.
- Validation Macro-F1 최대 epoch 5 선택: **0.686899**.
- Validation에서 threshold **0.50** 선택. 해당 Validation 9/30건 수락, 정확도 100%.
- 학습 루프·Validation·best 저장·재로딩·threshold 선택 소요 **6.7097초**.
  초기 모델 로딩 및 전체 shell 작업 시간은 포함하지 않는다.
- 학습 최대 CUDA allocated **630,729,728 bytes (601.51 MiB)**.
  최대 reserved **656,408,576 bytes (626 MiB)**.
  GPU 수치는 PyTorch allocator 측정이며 GPU 전체 사용량이나 utilization 비율이 아니다.
- 저장 모델: `outputs/bert/head-seed42/best/model.safetensors`.
  SHA256 `20ec03fcd1c55dcb951de284a75fef79dea34ef8e13f2264c6306a96b08c4d16`.

## 독립 Test 실제 결과

| 대상 | N | Accuracy | Macro Precision | Macro Recall | Macro-F1 |
|---|---:|---:|---:|---:|---:|
| 전체 | 60 | 0.6000 | 0.5722 | 0.6000 | 0.5606 |
| 한국어 | 30 | 0.5000 | 0.4352 | 0.5000 | 0.4289 |
| 영어 | 30 | 0.7000 | 0.6093 | 0.7000 | 0.6433 |

전체 micro-F1 **0.6000**, weighted-F1 **0.5606**. 36건 정답, 24건 오분류.
클래스별 F1: question 1.0000, unclear 0.0000, revision_requested 0.9474,
conditional_acceptance 0.4000, explicit_acceptance 0.4706, rejected 0.5455.

조건부 승인 → 명시적 승인 **4/10건 (40%)**. 반대 방향은 **2/10건 (20%)**.
`unclear` 10건은 명시적 승인 7건, 거절 3건으로 모두 오분류했다.

대표 위험 오분류:

| ID | 문장 | 예측 confidence |
|---|---|---:|
| BERT-A-28-4 | 수어 통역 화면을 별도 버전으로도 받을 수 있다면 제안을 승인합니다. | 0.2929 |
| BERT-A-30-4 | 생성형 이미지 사용 사실을 명시하는 조건으로 해당 연출안을 수락합니다. | 0.3160 |
| BERT-A-31-4 | Please add a guardian-permission register. Only if those permissions are documented will we accept the filming proposal; this is not a go-ahead yet. | 0.3746 |
| BERT-A-34-4 | 세트 보관 비용이 추가되지 않는다면 미니어처 제작안을 승인하겠습니다. | 0.2676 |

Validation에서 고정한 threshold 0.50 적용 시 Test **17/60건 (28.33%)**만 수락하며
그 17건은 정답이다. 나머지 **43건은 보류**한다. 위 위험 오분류 4건도 모두 보류한다.
부분 수락 정확도 100%는 전체 정확도 60%와 구분하며 실제 고객에 대한 보장으로 해석하지 않는다.

Test batch 1, warm-up 1건 제외, 60건 측정 평균 **5.8583 ms**, p50 **5.7620 ms**,
p95 **7.5720 ms**. Tokenization/전송/forward/softmax 포함, 모델 로딩 제외.
최종 평가 전체 wall-clock 시간은 별도로 계측하지 않았다.
Test 최대 CUDA allocated **587,346,944 bytes (560.14 MiB)**,
reserved **622,854,144 bytes (594 MiB)**.

## 실제 검증 및 오류 기록

- 학습 및 최종 평가 완료 marker와 hash 연결 확인. Dashboard는 봉인된 예측 결과에서 생성.
- 학습된 모델로 한국어·영어 offline logits `(2, 6)`, 유한값 확인.
- socket 연결 차단 상태에서 네트워크 시도 0건, 반복 출력 및 모델 재로딩 출력 완전 일치.
- 빈 문자열·공백·None·숫자·list·dict 6종 입력 거절, 명시적 신규 제작 문의 scope 거절.
  scope 검사는 호출자가 지정한 범위에 대한 검사이며 자동 의미 판별로 주장하지 않는다.
- 최초 승인 저장 시 PowerShell stdin 인코딩으로 검수자 문자열 손상: 검증 게이트가 차단.
  Unicode escape로 복구한 후 검증 통과; 잘못된 승인 상태로 학습하지 않았다.
- 학습 시 신규 classification head 초기화 안내가 stderr에 출력되어 PowerShell 외부 세션은
  exit 1을 보고했으나, Python 일괄 실행 로그의 완료 메시지와 학습/평가 완료 artifact가 모두 존재한다.
  stderr 안내를 학습 실패로 간주하여 재실행하지 않았다.
- 기존 52개 테스트 PASS는 **이전 준비 단계 결과**로 원본 로그 보존.
  pending CSV를 전제로 한 전체 suite는 이번 승인 상태에서 반복 실행하지 않았다.
  이번 실행 검증은 [학습 모델 offline 증거](evidence/trained-offline-verification.json) 및
  [최종 artifact 검증](evidence/training-final-verification.json)에 별도 기록한다.

## 산출물

- [그래프 Dashboard](../../outputs/bert/head-seed42/dashboard/index.html)
- [혼동행렬 SVG](../../outputs/bert/head-seed42/dashboard/confusion_matrix.svg)
- [언어별 성능 SVG](../../outputs/bert/head-seed42/dashboard/language_performance.svg)
- [Validation 곡선 SVG](../../outputs/bert/head-seed42/dashboard/validation_curve.svg)
- [전체 예측 및 오분류 CSV](../../outputs/bert/head-seed42/final-test/error-analysis.csv)
- [실측 지표 JSON](../../outputs/bert/head-seed42/final-test/metrics.json)
- [Dashboard CSV](../../outputs/bert/head-seed42/dashboard/summary.csv),
  [Dashboard JSON](../../outputs/bert/head-seed42/dashboard/dashboard.json)
- [학습 이력](../../outputs/bert/head-seed42/history.json),
  [실행 Manifest](../../outputs/bert/head-seed42/manifest.json)
- 실행 로그: `docs/bert/evidence/training-evaluation-bundle-run.txt`.
- 해당 run 산출물 합계 **545,335,744 bytes** (모델 포함; 별도 문서·기존 cache 제외).

## 해석 및 제한

환경 구축 성공과 학습·평가 실행 성공을 확인했지만 제품 적용 수준의 정확도를 달성했다고
주장하지 않는다. 210건은 AI 합성 데이터이고 표현 규칙성·의미 유사성·적은 규모·한영 난이도
차이가 존재한다. 사용자 일괄 승인도 독립 전문가의 행별 검증과 동일하지 않다.
실제 고객 데이터 성능, confidence calibration, 다른 seed 안정성은 검증하지 않았다.
이번 Test 결과를 보고 같은 Test로 모델·threshold를 재선택하지 않는다.

기존 7개 Agent 및 Integration 파일·환경을 변경하지 않았다. 기존 Integration 동일성 FAIL
기록을 보존했다. 설치/모델 다운로드/유료 API/Commit/Push/Merge/제품 연결은 수행하지 않았다.
LLM Only와 Hybrid 실측은 별도 유료 호출 승인 전 미실행이며 비교 성능을 만들어 넣지 않았다.
