# DAY 06 — CT AI 사전 검토 및 학습 대기 기록

기록일: 2026-12-08 (Asia/Seoul)

## 사용자 전달 AI 검토 결과

사용자가 확인한 CT의 전체 합성 데이터 210건 사전 검토 결과: 명백한 Label 오류 0건,
동일 문장 0건, Scenario Family 간 Split 교차 0건, 기존 Label 유지 권장.
이는 사용자 전달 AI 검토 결과이며 이번 점검에서 의미 검토를 재실행한 결과가 아니다.
합성 데이터의 표현 규칙성과 의미상 유사성 한계는 유지된다. 기존 검수팩의 의심 후보는
확정 누출 판정이 아니며 이 전달 내용만으로 자동 삭제하거나 사람 검수 완료 처리하지 않는다.

## 실제 파일 및 실행 게이트 확인

- `experiments/communication_bert/data/label_review.csv`: 210행 모두 `pending`.
- reviewer 입력 0행, approved_label 입력 0행.
- CSV SHA256: `bf3ed45f20735110a765d95e85fa9249834af0ad1f8b9ab4c4aafa0f6a081f9e`.
- 기존 `prepared_inputs()` 호출 결과: `REVIEW_REQUIRED:BERT-A-01-1`.
- 최신 요청은 전체 사람 검수 및 학습 승인 확보를 실행 조건으로 명시한다.
  이번 메시지는 실제 사람 검수 완료 또는 무조건적인 학습 실행 승인으로 기록하지 않는다.
- CSV와 Label은 변경하지 않았다. 학습, 최종 Test 평가 및 유료 호출을 실행하지 않았다.
- 따라서 이번 단계의 실제 학습 성능·혼동행렬·학습 시간·GPU 메모리 결과는 없다.
  기존 환경 검증과 테스트 증거는 보존하며 설치·다운로드·데이터 생성·전체 테스트는 반복하지 않았다.

## 다음 실행 조건 및 준비된 명령

김형석이 실제 검토한 행에만 검수 CSV의 `review_status=approved`, `approved_label`,
`reviewer=김형석`, 시간대가 포함된 ISO `reviewed_at`을 기록한다.
전체 210행 검수 완료 및 학습·최종 평가 일괄 실행 승인이 확인되면 아래 명령을 실행한다.
현재는 실행하지 않았다.

```powershell
& '.\.venv-bert\Scripts\python.exe' -B -m experiments.communication_bert.accelerated --run-name head-seed42 --execute-approved-training
```

기존 실행기는 검수 게이트, Dataset Manifest 고정, GPU encoder freeze 학습,
Validation 전용 checkpoint/threshold 선택, 모델 재로딩, 독립 Test 60건 평가,
Dashboard CSV/JSON 생성을 순서대로 수행한다. 상세 지표 및 증거 경로는
[일괄 실행 안내](ACCELERATED_REVIEW_AND_RUNBOOK.md)를 따른다.
Test Set은 학습·모델 선택·임계값 조정에 사용하지 않는다.

검수 자료: [전체 210건 화면](review/LABEL_REVIEW_ALL_210.html),
[검수 CSV](../../experiments/communication_bert/data/label_review.csv).
