# DAY 06 — STEP 02–05 종합 보고

PROJECT 2 / TEAM HOPE / 2026-12-08

**환경 구축 및 데이터·실행기 준비를 수행했다. 모델 학습과 최종 평가는 실행하지 않았다.**
공식 BERT 과제 대체 또는 제품 통합 완료를 선언하지 않는다.

## Git 및 보존

- Worktree: 공식 Workspace의 `05_BERT_EXPERIMENT`.
- Branch: `experiment/ai-communication-bert`.
- HEAD: `06d50d8d7ef5ff0464dcd62c88adb4997654d4c2`.
- 대상 빈 상태, 로컬 Branch 없음, 원격 ls-remote exit2(일치 ref 없음)를 확인 후 생성.
- 공유 Git ref/worktrees metadata 외 원본 저장소 파일 쓰기 없음. 전역 Git 설정 변경 없음.
- 원본 Communication 저장소: 추적·미추적 파일 530개 SHA256 동일, 미추적 status 26개 보존.
- Integration: 시작 HEAD `8bfb76d8df687af710c3175ff078745bfd09d06f`에서 이후 다른 HEAD로
  이동하고 파일 변화가 관측됨. 이 세션은 해당 폴더에 읽기 명령만 실행했다.
  동시에 진행 중인 다른 작업으로 보이나 변경 주체를 직접 확인한 것은 아니다.
  동일성 검사 FAIL을 숨기지 않고 `protection-after.json`에 정확한 경로·HEAD·상태를 기록했다.
  어떤 기존 변경도 되돌리지 않았다.
- 기존 가상환경은 쓰기 대상이 아니었다. 무시된 외부 venv 전체 파일의 전후 해시는 수집하지 않았다.
- Commit/Push/Merge 없음. 제품 7개 Agent와 공통 API Contract 변경 없음.

## 환경

Base: Workspace `_TOOLS/PYTHON312_NUGET/tools/python.exe`, Python 3.12.10 x64.
venv: `.venv-bert`. 설치: torch2.9.1+cu128 / transformers4.57.3 /
huggingface-hub0.36.0 / accelerate1.12.0 / scikit-learn1.7.2.
공식 index에서 설치했고 `pip check`는 No broken requirements found.
전체 실제 버전은 `requirements-resolved.txt`와 `installed-packages.json`에 보존했다.

## 모델·저장 공간

- ID: distilbert/distilbert-base-multilingual-cased
- Revision: 45c032ab32cc946ad88a166f7cb282f58c753c2e
- License: Apache-2.0
- 6개 파일 크기: 544,760,865 bytes (약 519.5MiB).
- 각 SHA256, 공식 LFS 해시, metadata URL: `evidence/model-manifest.json`.
- cache에는 초기 다운로드의 49-byte blob이 추가로 남아 544,760,914 bytes.
- `.venv-bert` 실측 파일 길이 합계는 약 5.04GB (4.69GiB).
- 작업 폴더 합계, 디렉터리별 크기, C: 여유는 `evidence/disk-usage.json`에 기록.
  이는 실제 파일 길이 합계이며 NTFS 할당 클러스터 크기와는 구분한다.
- 유료 API 호출 0건. 공개 모델 로컬 실행, 별도 API 사용 비용 0원. 전기·통신 비용 미측정.

## 실제 GPU 및 Offline 결과

RTX 5070 Laptop GPU, Compute Capability12.0, PyTorch CUDA Runtime12.8, CUDA Available=True.
GPU matmul 정답 대조 PASS. 고정 Revision 파일 해시 확인 후 tokenizer/model 로딩 PASS.
한국어·영어 2개 입력에서 shape(2,6), finite logits PASS.
socket.connect/create_connection을 막고 네트워크 시도0회로 수행했다.
빈 문자열/공백/None/숫자/list/dict 6건 거절, 신규 문의 scope 거절.
WordPiece fast/slow tokenizer 4개 한영 probe의 ID 일치 PASS.
전체 135,329,286 parameters 중 head595,206개만 trainable임을 확인했다.
Smoke test peak allocated577,152,000 bytes, reserved616,562,688 bytes.
이는 추론 smoke test 메모리이며 실제 학습 peak가 아니다.

새 분류 헤드는 무작위 초기화다. 예측 라벨이나 logits를 정확도 성과로 보고하지 않았다.

## 데이터와 검수

210건, 35개 scenario family, train120/validation30/test60.
각 클래스20/5/10, 한국어·영어105건씩(각 split60/60,15/15,30/30).
고유 ID, schema, label enum, 가족/번역 그룹 교차, 동일 문장,
설정 기준 근접 문장, split export 일치, CSV 원본 binding 검사 PASS.
별도 scope 사례10건 PASS. 실제 고객 데이터와 RAW 업무 문서를 사용하지 않았다.

**정답 검수는 미완료: 원본 label_status=provisional 210건, review_status=pending 210건.**
검수 대상: `experiments/communication_bert/data/label_review.csv`.
가족 분리·어휘 검사로 탐지되지 않는 의미상 유사/번역 누출은 사람 검수 대상이다.

## 코드·검증

- standalone unittest: 입력·schema·가족/번역/근접 누출·검수 해시·검수자·분포·지표·
  threshold·설정·경로·freeze·manifest·Test봉인·실제 CLI 차단을 검사.
- 최종 37개 테스트 PASS. `evidence/tests-final.txt`가 실행 결과의 기준이다.
- train --check-only 및 evaluate --allow-final-test는 현재 CSV에서 exit2/REVIEW_REQUIRED.
  이 실패는 검수 전 실행 차단의 정상 동작이다.
- `verify_all`은 실제 학습/최종 평가를 실행하지 않는다. 전체 검증 명령과 exit code는
  `evidence/verification-summary.json`에 있다.
- 학습 루프 실행, loss 감소, 학습된 모델 저장/재로딩, 학습 peak memory,
  실제 Accuracy/Precision/Recall/Macro-F1/Confusion Matrix/Latency는 NOT_TESTED.
  이들 산출물을 만드는 코드는 준비했지만 가짜 측정치를 작성하지 않았다.

## 다음 단계와 미완료

1. 김형석의 210건 의미·라벨·누출 검수 및 CSV 승인.
2. 정정에 따른 분포가 깨지면 데이터 보완·재검수.
3. `train --check-only` 성공 확인 후 별도 학습 단계에서 `train --run-name head-seed42`.
4. Validation 결과로 모델·threshold를 확정한 뒤 `evaluate --allow-final-test` 1회.
5. LLM Only/Hybrid 비교는 동일한 고정 holdout과 비용/latency 정의를 사용하되 이번 단계에서는 미구현·미호출.

환경/GPU의 현재 기술적 blocker는 해결됐다. 학습의 필수 선행조건인 사람 검수가 남아 있다.
Integration의 동시 변경은 보존 동일성 확인의 제한으로 남으며 이 실험에서 수정하지 않는다.
Google Drive 업로드, Commit/Push/Merge, 팀 리뷰 승인 및 공식 과제 완료 선언은 수행하지 않았다.

## 문서·Evidence

- `docs/bert/IMPLEMENTATION_PLAN.md`: 사전 계획과 완료 상태
- `docs/bert/SETUP.md`: 명령/출처/문제 해결
- `docs/bert/DATASET_CARD.md`, `LABEL_REVIEW_GUIDE.md`: 데이터/검수
- `docs/bert/DECISIONS.md`: 결정과 독립 코드 리뷰 처리
- `experiments/communication_bert/README.md`: 실행 명령과 정책
- `CHANGES.md`, 루트 README: 변경·진입 안내
- `docs/bert/evidence/`: 설치, 모델 SHA, GPU, QA, 테스트, 보호, Git, 디스크 증거
