# CHANGES — Independent BERT experiment

## 2026-12-08 — 최종 Checkpoint 및 게시 준비

- 저장된 예측·API usage·latency를 표준 라이브러리 독립 구현으로 재계산하여 전 지표 대조 PASS.
- outputs의 소규모 106개 파일을 추적 가능한 Evidence로 보존; 원본 SHA 연결 Manifest 작성.
- 기존52개와 후속15개는 중복된 시험 범위로 명시하며 67개 독립 테스트로 합산하지 않음.
- 담당자6개 대상 인계와 공식 Drive 문서 원본 준비. 사용자 승인 범위는 실험 브랜치 Commit/Push만.
- main Merge·Force Push·PR·제품 통합·추가 학습·유료 호출 없음.
- [최종 인계](docs/bert/FINAL_CHECKPOINT_HANDOVER.md).
- 실험/증거 경로만 .gitattributes -text 적용하여 checkout 줄바꿈 변환에 따른 SHA256 불일치 방지.
  기존 원본 로그 끝 빈 줄은 증거 보존을 위해 유지하며 whitespace 검토에서 별도 구분.
- 수업용 Drive 계정에서 공식 Markdown 문서5개와 DAY06 일지 v0.2 저장 완료.
  파일명·본문 UTF-8 내용·부모 폴더·링크6건 재조회 검증 PASS. 원본 이전 문서 보존.
  [공식 게시 검증 목록](docs/bert/drive-publication/verified-publication.json).

## 2026-12-08 — $1.25 승인 후 실제 비교 완료

- GPT-6.2 Sol 정상 응답 60건, LLM/Hybrid Accuracy 98.33%, Macro-F1 0.9833.
- 입력 17,722 / 출력 909 tokens, usage 기반 $0.044534. 고정 Hybrid 응답 재사용, 추가 호출 0.
- sandbox 소켓 실패 1건 보존 후 권한 복구. 실패 예약 포함 총 $1.095196으로 한도 내 유지.
- Agreement 35/60, 조건부→명시적 오류 LLM/Hybrid 0/10. 조건부 43회 비용·시간은 시뮬레이션으로 구분.
- Dashboard HTML/CSV/JSON, 클래스별 지표·혼동행렬·오류 분석·Frontend/PM 인계 작성.
- 기존 BERT artifact hash 보존; 재학습·재평가·제품 연결·Commit/Push/Merge 없음.
- [최종 보고](docs/bert/COMPARISON_FINAL_20261208.md).

## 2026-12-08 — STEP 09–13 비교 사전 검사 중단

- 최대 $1 실제 호출 승인 수신. 고정 실행기의 보수적 예약액 $1.07727로 예산 초과 중단.
- 실제 API 0회 / $0. BERT 기존 산출물 해시 보존 확인, config/Manifest 변경 없음.
- 기존 Communication live gpt-6.1-terra와 비교 gpt-6.2-sol 차이 및 공식 가격 확인.
- NOT_RUN을 명시한 CSV/JSON/HTML 상태 Dashboard 및 PM 인계 문서 작성. 비교 완료로 선언하지 않음.
- [중단 근거 및 인계](docs/bert/COMPARISON_HANDOVER_20261208.md).

## 2026-12-08 — 사용자 일괄 승인 및 실제 학습·평가

- 김형석의 명시적 사용자 일괄 승인으로 210건 기존 Label 유지 승인; 승인 방식과 원본 CSV 보존.
- 고정 Manifest로 RTX 5070 encoder freeze 학습 10 epochs, Validation에서 epoch 5/threshold 0.50 선택.
- 독립 Test 60건 Accuracy 0.6000 / Macro-F1 0.5606, 조건부→명시적 승인 오분류 4/10건.
- 학습 모델 offline 검증, 재로딩 출력 일치, 입력 오류 검사 통과. 기존 52개 테스트 증거 보존.
- Dashboard CSV/JSON/SVG 그래프와 실측 보고서 작성; 제품 연결·유료 API·Commit/Push/Merge 없음.
- 승인 기록 인코딩 오류는 gate 차단 후 학습 전에 수정. 원래 오류 로그 보존.
- [종합 결과](docs/bert/TRAINING_EVALUATION_REPORT_20261208.md).

## 2026-12-08 — CT AI 사전 검토 결과 수신 / 학습 게이트 확인

- 사용자 전달 CT AI 사전 검토 결과를 사람 검수와 구분해 기록.
- 실제 CSV 210행 모두 pending, reviewer 및 approved_label 입력 0행 확인.
- 기존 입력 검증이 `REVIEW_REQUIRED:BERT-A-01-1`로 차단함을 확인.
- CSV 변경, 학습·최종 평가 실행, 환경 재설치 및 모델 재다운로드 없음.
- 상세 기록: [CT 사전 검토 및 실행 조건](docs/bert/CT_AI_PRE_REVIEW_20261208.md).

## 2026-12-08 — STEP 06–10 accelerated preparation

- 기존 210건 CSV를 변경 없이 재사용해 클래스별 전체 HTML/Markdown 검수팩 작성.
  의미·번역 누출 의심 후보12쌍과 승인/수정 경계 우선순위 표시. 검수 상태는 모두 pending.
- 검수·실행 승인 후 Dataset Manifest 고정→freeze head 학습→Validation 선택→Test 평가→
  Dashboard CSV/JSON/혼동행렬 export의 일괄 실행기 준비. 실제 학습·평가 없음.
- LLM Only60회와 응답 재사용 Hybrid 비교 실행기 준비. 별도 유료 승인 없는 네트워크 차단,
  실패 시 자동 재시도 없음. API는 실제 호출하지 않음.
- GPT-6.2 Sol 후보 공식 단가 확인. 입력800/출력256 token 가정 paired60회 약 $0.2496.
  이는 예상치이며 실제 청구나 성능을 의미하지 않음.
- 기존 Integration FAIL 증거 보존. reflog의 12:04:23 별도 Integration commit을 읽기 확인;
  미커밋 변경의 작성 주체는 미확정. 다른 작업 파일 수정/복원 없음.
- 환경 설치·모델 다운로드·Commit/Push/Merge·제품 연결을 반복하거나 수행하지 않음.
- 독립 리뷰 지적4건을 회귀 테스트로 수정. 기존37개 포함 최종52개 테스트 PASS.
  실행기 준비의 성공이며 학습·최종 평가·유료 API 연결 성공을 의미하지 않음.

실행·검수 안내: [ACCELERATED_REVIEW_AND_RUNBOOK](docs/bert/ACCELERATED_REVIEW_AND_RUNBOOK.md).

## 2026-12-08 — DAY 06 STEP 02–05

- 사용자 승인에 따라 기준 `06d50d8d7ef5ff0464dcd62c88adb4997654d4c2`에서
  `experiment/ai-communication-bert` Worktree 생성. Commit/Push/Merge 없음.
- Workspace `_TOOLS/PYTHON312_NUGET/tools/python.exe` 3.12.10 x64로 `.venv-bert` 생성.
- torch 2.9.1+cu128, transformers 4.57.3, huggingface-hub 0.36.0,
  accelerate 1.12.0, scikit-learn 1.7.2 설치. `pip check` PASS.
- DistilBERT 고정 Revision의 safetensors·tokenizer·config·README 6개 다운로드,
  544,760,865 bytes와 SHA256/공식 LFS 또는 Git blob 해시 확인.
- Windows symlink 권한 오류를 일반 파일 다운로드로 복구. Driver/Registry/PATH 변경 없음.
- 실제 RTX 5070 Laptop GPU CUDA 12.8 연산 및 네트워크 차단 오프라인 forward PASS.
  미학습 6-class head 출력은 정확도로 평가하지 않음.
- AI 생성 합성 데이터 210건(120/30/60), 35개 scenario family, 한영 각 105건.
  전체 Label Review CSV는 pending, 원본 라벨은 provisional.
- 검수자·검수 시각·원본 해시·검수 후 분포 확인, 입력/범위/누출 검사 구현.
- Encoder Freeze 학습 및 Validation 전용 선택·threshold, 한 번만 여는 Test 평가 실행기 준비.
  학습과 최종 평가는 실행하지 않음. 실측 검증은 `docs/bert/evidence` 참조.
- 독립 리뷰 지적사항: 잘못된 검수자, 검수 후 분포, 캐시 변조, 미완료 checkpoint,
  Test 재개방, 잘못된 threshold, 누출 테스트 오탐 단언을 회귀 테스트와 함께 수정.
- Communication 원본 파일 보존 확인. Integration은 다른 진행 중 작업으로 보이는 HEAD/파일
  변화가 관측되어 전후 동일성 검사는 FAIL로 보존. 이 세션에서 해당 파일을 수정하거나 복구하지 않음.

문서: [기술 보고](docs/bert/DAY06_REPORT.md), [실행 안내](experiments/communication_bert/README.md),
[검수 안내](docs/bert/LABEL_REVIEW_GUIDE.md), [의사결정 기록](docs/bert/DECISIONS.md).
