# P2_AI_BERT_실험결과_Evidence_김형석_20261208_v1.0

2026-12-08 / TEAM HOPE / 김형석

GitHub branch: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert

Status: independent experiment complete; team review/reproduction pending. Product integration NOT performed. Instructor domain substitution approval pending.

Latest measured results: BERT Accuracy 60.00%, Macro-F1 0.5606; LLM/Hybrid Accuracy 98.33%, Macro-F1 0.9833. Historical plans below remain historical, not current pending-approval status.

# 최종 Checkpoint 및 팀 인계 — 2026-12-08

독립 비교 실험 완료. 팀 검토·교차 재현 대기. 제품 통합 완료가 아니다.

## 독립 재계산

`python -B -m experiments.communication_bert.final_checkpoint`

Python 표준 라이브러리만 사용해 저장된 CSV·API 원본 응답에서 confusion matrix,
Accuracy, Macro Precision/Recall/F1, 평균 latency, usage 비용 및 라우팅을 재계산한다.
기존 metrics/compare 함수는 재사용하지 않는다. GPU·모델·API Key·네트워크가 필요 없다.
기존 환경에서 위 명령을 실행했으며 원본 지표와 오차 1e-12 이내 일치.

| 항목 | 독립 확인 |
|---|---|
| BERT Accuracy / Macro-F1 | 0.6000 / 0.5605685336 |
| LLM Accuracy / Macro-F1 | 0.9833333333 / 0.9832915622 |
| Hybrid Accuracy / Macro-F1 | 0.9833333333 / 0.9832915622 |
| BERT / LLM 평균 latency | 5.8582667 / 1338.846965 ms |
| 정상 LLM 응답 | 60건, gpt-6.2-sol |
| usage 비용 | $0.044534, 청구서 확정액 아님 |
| Hybrid 라우팅 | BERT17 / LLM 재사용43 |
| 조건부 호출 감소 가능성 | 17/60 = 28.33%, 시뮬레이션 |

52개 테스트는 승인 전 전체 suite, 후속 15개는 test_accelerated 및
test_accelerated_integrity 재실행이다. 두 범위가 중복되므로 67개 독립 테스트 PASS로
합산하지 않는다. 원본 실행 로그와 `evidence/final-independent-verification.json` 참조.
이번 checkpoint 검증은 학습·LLM 호출·전체 suite를 반복하지 않았다.

## Git에서 재현 가능한 자료

원래 outputs는 제외한다. 소규모 원본 사본을 `docs/bert/evidence/release/results`에 보존했다.
`evidence/release/copy-manifest.json`은 원본/게시 사본 경로, byte 수, SHA256을 연결한다.
가중치·venv·cache·실제 .env는 포함하지 않는다. 모델 SHA/설정/이력은 포함하되 모델 파일은
로컬 `outputs/bert/head-seed42/best`에만 유지한다.

- [최종 Dashboard](evidence/release/results/head-seed42/comparison-handover/index.html)
- [비교 CSV](evidence/release/results/head-seed42/comparison-handover/summary.csv)
- [전체 JSON](evidence/release/results/head-seed42/comparison-handover/dashboard.json)
- [예측·오류 CSV](evidence/release/results/head-seed42/comparison-handover/predictions.csv)
- [BERT 혼동행렬](evidence/release/results/head-seed42/dashboard/confusion_matrix.svg)
- [고정 Dataset Manifest](evidence/release/results/dataset-manifests/head-seed42.json)

GitHub HTML은 원본 코드로 보일 수 있으므로 다운로드 후 브라우저에서 연다.
새 checkout에서도 표준 Python으로 final_checkpoint 명령을 실행해 수치를 재현한다.
기존 전체 tests/test_workflow.py는 pending CSV를 전제로 작성됐으므로 승인된 최종 CSV에
전체 suite를 무조건 재실행하지 않는다. 원래 PASS 범위와 현재 evidence 재계산을 구분한다.

## 담당자별 인계

| 수신 대상 | 인계 및 확인 요청 |
|---|---|
| PROJECT 2 BRAINSTORM #06 | 6-class 한국어·영어 분류 비교 결과. LLM/Hybrid 98.33%, BERT60%. 합성 60건 성능이지 제품 성능 보장이 아님 |
| 강신영 | Dashboard HTML, summary.csv 9행, per-class.csv18행, predictions.csv60행, dashboard.json. latency 실측과 conditional_simulation 분리 표시 |
| 이진욱 | dataset.jsonl210행, train120/validation30/test60, KO/EN105씩, 35 scenario family. 데이터 schema·split·사용자 일괄 승인 기록 확인 |
| 14_MULTI_AGENT_INTEGRATION | 제품 연결 보류. 향후 별도 승인·새 평가 데이터·오류 정책·API 계약 검토 필요. 여덟 번째 Agent가 아님 |
| 17_SYSTEM_QA_TEST_CASES | 기존52·후속15 중복 범위, offline 검증 및 stdlib 재계산 명령. 전체 live business E2E 증거로 사용 금지 |
| 18_PRELIMINARY_PRESENTATION | 목적: 고객 의도6종; 방법: freeze encoder+head와 GPT-6.2 Sol 및 고정 Hybrid; 성과: 비용/정확도/보류 분석; 한계: 합성·소규모·재사용 시뮬레이션 |

## 안전·제한

소켓 권한 실패 1건 후 60건 성공, 실패 예약 포함 $1.095196 < 승인 $1.25.
처음 실패의 청구는 독립 확인되지 않았다. 기존 GPT-6.1 Terra와 비교 모델은 다르다.
Hybrid는 응답 재사용 실험이며 실제 조건부 호출의 비용·latency는 미검증.
공식 BERT 가짜뉴스 탐지 과제 대체 여부는 강사 승인 전 **미확정**.
DB/Supabase·다른 Worktree·기존 Agent 코드는 변경하지 않는다.
팀 인계 자료 준비 및 공식 폴더 저장과 팀원의 실제 수령·검토 완료는 구분한다.

## 공식 저장 규칙

수업용 계정 dominickim77@gmail.com. MASTER PLAN v0.3의 영역별 폴더·이름/버전 규칙을 확인했다.
AI 문서 5개는 05_AI_Agent_Automation, DAY06 일지는 03_Daily_Development_Log에 저장한다.
기존 문서 덮어쓰기·이동·공유권한 변경 없음. Drive ID/부모/내용 검증은 publication 기록에 남긴다.


## Published artifact links

- [index.html](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/index.html)
- [summary.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/summary.csv)
- [dashboard.json](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/dashboard.json)
- [predictions.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/predictions.csv)
- [per-class.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/per-class.csv)
- [bert_only-confusion.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/bert_only-confusion.csv)
- [llm_only-confusion.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/llm_only-confusion.csv)
- [hybrid_cached_routing-confusion.csv](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert/docs/bert/evidence/release/results/head-seed42/comparison-handover/hybrid_cached_routing-confusion.csv)

## Independent recalculation evidence

```json
{
  "status": "PASS",
  "method": "Independent Python standard-library calculation; no existing metrics/compare implementation imported",
  "metrics": {
    "bert": {
      "accuracy": 0.6,
      "precision_macro": 0.5722222222222222,
      "recall_macro": 0.6,
      "macro_f1": 0.5605685336335491,
      "confusion_matrix": [
        [
          10,
          0,
          0,
          0,
          0,
          0
        ],
        [
          0,
          0,
          0,
          0,
          7,
          3
        ],
        [
          0,
          0,
          9,
          0,
          1,
          0
        ],
        [
          0,
          0,
          0,
          3,
          4,
          3
        ],
        [
          0,
          0,
          0,
          2,
          8,
          0
        ],
        [
          0,
          0,
          0,
          0,
          4,
          6
        ]
      ]
    },
    "llm": {
      "accuracy": 0.9833333333333333,
      "precision_macro": 0.9848484848484849,
      "recall_macro": 0.9833333333333334,
      "macro_f1": 0.9832915622389307,
      "confusion_matrix": [
        [
          10,
          0,
          0,
          0,
          0,
          0
        ],
        [
          0,
          10,
          0,
          0,
          0,
          0
        ],
        [
          0,
          0,
          10,
          0,
          0,
          0
        ],
        [
          0,
          0,
          0,
          10,
          0,
          0
        ],
        [
          0,
          1,
          0,
          0,
          9,
          0
        ],
        [
          0,
          0,
          0,
          0,
          0,
          10
        ]
      ]
    },
    "hybrid": {
      "accuracy": 0.9833333333333333,
      "precision_macro": 0.9848484848484849,
      "recall_macro": 0.9833333333333334,
      "macro_f1": 0.9832915622389307,
      "confusion_matrix": [
        [
          10,
          0,
          0,
          0,
          0,
          0
        ],
        [
          0,
          10,
          0,
          0,
          0,
          0
        ],
        [
          0,
          0,
          10,
          0,
          0,
          0
        ],
        [
          0,
          0,
          0,
          10,
          0,
          0
        ],
        [
          0,
          1,
          0,
          0,
          9,
          0
        ],
        [
          0,
          0,
          0,
          0,
          0,
          10
        ]
      ]
    }
  },
  "bert_mean_latency_ms": 5.858266666473355,
  "llm_mean_latency_ms": 1338.8469649999024,
  "successful_llm_responses": 60,
  "input_tokens": 17722,
  "output_tokens": 909,
  "usage_priced_usd": 0.044534,
  "hybrid_bert_count": 17,
  "hybrid_llm_reused_count": 43,
  "conditional_api_reduction_potential": 0.2833333333333333,
  "reduction_status": "SIMULATED, not measured conditional API calls",
  "bert_retrained": false,
  "paid_api_calls_this_verification": 0,
  "test_evidence": {
    "prior_full_suite": {
      "count": 52,
      "log": "docs/bert/evidence/step06-10-tests.txt",
      "scope": "dataset/schema/leakage/review gates, metrics, pipeline, workflow, accelerated and integrity tests before human approval"
    },
    "later_subset": {
      "count": 15,
      "log": "docs/bert/evidence/comparison-regression-tests.txt",
      "scope": "test_accelerated + test_accelerated_integrity; overlapping subset of earlier 52, not 15 new independent tests"
    },
    "unique_total_claim": "NOT 67"
  }
}

```
