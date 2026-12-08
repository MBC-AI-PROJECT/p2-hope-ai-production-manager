# Communication BERT — Task A 독립 실험

**STEP 06–10 준비:** [전체 210건 검수 화면](../../docs/bert/review/LABEL_REVIEW_ALL_210.html),
[일괄 학습·비교 실행 안내](../../docs/bert/ACCELERATED_REVIEW_AND_RUNBOOK.md).
현재 CSV는 그대로 pending이며 학습/유료 실행 승인을 대신하지 않는다.

이 폴더는 고객의 **기존 제작 제안에 대한 텍스트 응답**을 6개 의도로 분류하기 위한
오프라인 실험이다. 제품 API/DB/Communication Agent를 호출하지 않으며 8번째 Agent가 아니다.
환경 구축은 검증됐지만 모델은 아직 학습하지 않았다. 실제 고객 데이터와 유료 API를 사용하지 않는다.

## 실행 위치와 Python

모든 명령은 `05_BERT_EXPERIMENT` 루트의 PowerShell에서 실행한다.
활성화나 전역 PATH 변경 없이 독립 Python을 지정한다.

```powershell
$env:PYTHONUTF8 = '1'
$python = '.\.venv-bert\Scripts\python.exe'
& $python -m pip check
& $python -B -m experiments.communication_bert.validate_dataset
& $python -B -m unittest discover -s experiments/communication_bert/tests -v
& $python -B -m experiments.communication_bert.verify_environment
```

준비 단계 전체 재검증(학습/최종 평가 없음):

```powershell
& $python -B -m experiments.communication_bert.verify_all
```

`verify_all`은 **현재 pending CSV 상태 전용** 준비 검증이다. 사람 검수 완료 뒤에는
`REVIEW_REQUIRED`를 기대하는 준비 단계 테스트가 의도적으로 실패하므로 개별 명령을 사용한다.
단위 테스트의 가상 승인 fixture는 실제 210건의 CSV를 수정하지 않는다.

## 파일 구조

| 파일 | 책임 |
|---|---|
| `core.py` | schema/입력/누출/검수 게이트 및 해시 |
| `runtime.py` | 독립 캐시, pinned 파일 무결성, 모델 로드, encoder freeze |
| `download_model.py` | 공식 pinned 6개 파일 다운로드와 공식 해시 확인 |
| `build_dataset.py` | 수작업으로 작성한 AI 합성 scenario source에서 재현 가능한 export |
| `validate_dataset.py` | 분포, split export, review binding, 범위 사례 검증 |
| `pipeline.py` | 설정, provenance, prediction, latency, CSV, Test 잠금 |
| `metrics.py` | Accuracy/Precision/Recall/Macro-F1/혼동행렬/임계값 선택 |
| `train.py` | freeze + head 학습, Validation 선택, best 저장/재로딩 |
| `evaluate.py` | 저장된 threshold로 held-out Test 평가 |
| `verify_environment.py` | 실제 GPU + 소켓 차단 오프라인 확인 |
| `verify_all.py` | 준비 단계 검증을 기록하는 실행기 |
| `audit_workspace.py` | 기존 두 worktree 읽기 전용 해시 비교와 디스크 기록 |

## 데이터와 사람 검수

- `data/dataset.jsonl`: 전체 210건, 원본 정답은 모두 provisional.
- `data/train.jsonl`, `validation.jsonl`, `test.jsonl`: 확인용 split export.
- 학습 실행기는 canonical `dataset.jsonl`을 split별로 선택하므로 export를 임의 편집하지 않는다.
- `data/label_review.csv`: 전체 210건, UTF-8 BOM으로 Excel 호환.
- `data/scenarios.json`: 35개 시나리오 가족, 가족마다 6개 라벨 응답.
- `data/scope_cases.json`: 빈 입력/잘못된 타입/신규 제작 문의 포함 10개 별도 사례.
- `data/quality_report.json`: 자동 QA 결과. 사람의 정답 검수 결과가 아니다.

[검수 안내](../../docs/bert/LABEL_REVIEW_GUIDE.md)에 따라 김형석이 전체 CSV를 검수한다.
검수 완료 전 train/evaluate는 종료 코드 2와 `REVIEW_REQUIRED`로 막힌다.
검수 필드에 이름을 쓰는 것은 인증 시스템이 아니며 실제 검수 사실은 사람이 책임진다.

## 다음 단계: 검수 완료 후에만 실행

```powershell
# 설정·검수·분포 게이트만 확인. 아직 학습하지 않음.
& $python -B -m experiments.communication_bert.train --run-name head-seed42 --check-only

# 별도 학습 단계 승인 후 실행. 이번 작업에서는 실행하지 않음.
& $python -B -m experiments.communication_bert.train --run-name head-seed42
```

`config.json`: seed=42, batch=8, max_length=128, epochs=10, learning_rate=0.001,
weight_decay=0.01, gradient clip=1.0. Encoder 파라미터와 dropout을 고정하고
pre_classifier+classifier(595,206개 파라미터)만 학습한다. GPU 전용이며 자동 CPU 대체는 없다.

Validation Macro-F1 최고 epoch를 저장하고 동점이면 먼저 나온 epoch를 유지한다.
best 하나만 보존하며 중간 재개(resume)는 지원하지 않는다. 같은 run-name은 덮어쓰지 않는다.
실패한 실행은 증거를 보존한 채 새 이름으로 재시도한다. 전체 best 모델은 safetensors로 저장한다.

best를 실제 재로딩한 뒤 Validation에서만 confidence threshold를 선택한다.
후보는 0.50~0.95(0.05 간격), 1.0. accepted accuracy>=0.90이며 관측된
conditional_acceptance→explicit_acceptance가 0인 후보 중 coverage가 최대인 값을 택한다.
동일 coverage는 낮은 threshold를 선택한다. 후보가 없으면 `threshold=null`, 전건 abstain.
검증 표본 30건의 이 기준은 운영 안전성 보증이 아니다.

학습·검증 결과를 검토하고 선택을 확정한 후에만 다음 명령을 사용한다.

```powershell
& $python -B -m experiments.communication_bert.evaluate --run-name head-seed42 --allow-final-test
```

Test를 열기 전에 전체 검수, 입력 provenance, COMPLETE 상태, checkpoint SHA256,
threshold policy를 검사한다. 같은 Test의 내용 fingerprint는 다른 run-name에서도 재개방을 막는다.
Test가 열린 후에는 같은 holdout으로 재학습/선택을 반복하지 않는다. 실패 시에도 봉인은 유지한다.
임의로 잠금 파일을 지워 재사용하지 말고 원인을 검토하고 새 holdout을 준비한다.
이는 로컬 실험 절차를 돕는 장치이며 악의적 파일 변경을 막는 보안 경계는 아니다.

## 학습 후 산출물

`outputs/bert/<run-name>/` 아래 best safetensors/tokenizer, config/provenance manifest,
epoch history/loss/Validation metrics/GPU peak memory, validation-error-analysis.csv를 저장한다.
모든 결과가 저장된 뒤 manifest hash를 담은 COMPLETE 상태를 기록한다.

최종 `final-test/`에는 Accuracy, class별·macro Precision/Recall/F1, 6×6 confusion matrix,
한영별 지표, selective coverage/accuracy, 조건부→명시적 승인 오분류 수·비율,
warm-up 제외 batch=1 end-to-end latency 평균/p50/p95, GPU peak memory,
전체 sample별 오류 분석 CSV를 저장한다. Test threshold 조정은 하지 않는다.

## 모델·환경 재현

Model: `distilbert/distilbert-base-multilingual-cased`

Revision: `45c032ab32cc946ad88a166f7cb282f58c753c2e`, Apache-2.0.

기본 환경 및 cache는 worktree 내부이며 환경변수는 실행 프로세스에서만 적용한다.
`trust_remote_code=False`, safetensors, local_files_only=True를 사용한다.
실제 설치 목록은 [resolved dependencies](../../docs/bert/requirements-resolved.txt),
공식 출처와 설치 절차는 [SETUP](../../docs/bert/SETUP.md)을 참고한다.

모델 재확인/누락 파일 복구는 네트워크가 필요한 명시적 명령이다.

```powershell
& $python -B -m experiments.communication_bert.download_model
```

모델 파일 6개 외의 TF/ONNX/bin 가중치는 받지 않는다. 이미 있는 파일이 공식 해시와 다르면
오류로 중단한다. 모델 로드 때에도 기록된 해시를 재검사한다.

## 제한

지금 확인한 것은 GPU 실행 가능성, 데이터 구조/휴리스틱 누출 검사, 코드와 차단 장치다.
학습 loss 감소, 학습 모델 저장/재로딩, 학습된 분류 정확도, 전체 학습 VRAM 적합성,
최종 Test 성능은 NOT_TESTED다. 실제 학습 루프는 사람의 라벨 검수 후 검증해야 한다.
신규 제작 문의는 호출자가 scope를 올바르게 전달해야 하며 텍스트만으로 자동 탐지하지 않는다.
