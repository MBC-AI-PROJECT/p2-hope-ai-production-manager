# 독립 환경 구축·재현 기록

2026-12-08 / 사용자 STEP 02–05 승인 범위. 아래는 이미 수행한 절차와 재현용 명령이며
기존 환경에서 무조건 반복하지 않는다. 특히 Worktree 생성과 venv 생성은 1회 작업이다.

## Git

대상 폴더가 숨김 항목 포함 비어 있음을 확인했다. 로컬 Branch 목록과
`git ls-remote --exit-code --heads origin refs/heads/experiment/ai-communication-bert`
확인 결과 원격 일치 ref가 없어 종료 코드 2였다. fetch/pull은 하지 않았다.
Git 소유권 예외는 각 명령의 `-c safe.directory=<repo>`로만 지정했다.

```powershell
$workspace = 'C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER'
$repo = Join-Path $workspace 'p2-hope-ai-production-manager'
$target = Join-Path $workspace '05_BERT_EXPERIMENT'
# 대상 비어 있음·Branch 없음 확인 후에만 1회 실행
git -c "safe.directory=$repo" -C $repo worktree add `
  -b experiment/ai-communication-bert $target `
  06d50d8d7ef5ff0464dcd62c88adb4997654d4c2
```

원본 저장소에 필요한 공유 Git Branch ref/worktrees 메타데이터만 추가했다.
checkout/reset/stash, 기존 제품 파일 변경, 전역 Git 설정, Commit/Push/Merge는 수행하지 않았다.

## Python 및 설치

```powershell
Set-Location -LiteralPath $target
$base = Join-Path $workspace '_TOOLS\PYTHON312_NUGET\tools\python.exe'
& $base -B -c "import sys; assert sys.version_info[:3] == (3,12,10); print(sys.version)"
& $base -m venv .venv-bert
$python = '.\.venv-bert\Scripts\python.exe'
New-Item -ItemType Directory -Force temp | Out-Null
$env:TEMP = Join-Path $target 'temp'
$env:TMP = $env:TEMP
$env:PYTHONUTF8 = '1'
& $python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu128 'torch==2.9.1+cu128'
& $python -m pip install --no-cache-dir --index-url https://pypi.org/simple `
  'transformers==4.57.3' 'huggingface-hub==0.36.0' `
  'accelerate==1.12.0' 'scikit-learn==1.7.2'
& $python -m pip check
& $python -m pip freeze
```

실제 전체 해결 버전은 requirements-resolved.txt, 설치 목록은 evidence/installed-packages.json.
추가 시각화 패키지는 필요하지 않아 설치하지 않았다. sklearn/numpy는 평가 계산에 사용한다.
TensorFlow/torchvision/torchaudio도 필요하지 않아 설치하지 않았다.

## 모델

- ID: distilbert/distilbert-base-multilingual-cased
- Revision: 45c032ab32cc946ad88a166f7cb282f58c753c2e
- License: Apache-2.0, 원문 model card는 캐시에 README.md로 보존.
- 파일: config.json, model.safetensors, tokenizer.json, tokenizer_config.json, vocab.txt, README.md.
- 합계 544,760,865 bytes. 정확한 각 SHA256은 evidence/model-manifest.json.
- 최초 Hub 캐시 다운로드에서 49-byte tokenizer_config.json의 symlink 생성만 실패했다.
  받은 파일을 재사용하고 고정 Revision의 HTTPS resolve로 누락 파일을 일반 파일로 받았다.
  캐시에 최초 시도의 49-byte blob 하나가 남아 전체 논리 크기는 544,760,914 bytes다.
- 큰 가중치는 공식 LFS SHA256, 작은 파일은 공식 Git blob SHA1도 대조했다.
  매 모델 로드 시 파일 크기·SHA256을 다시 확인한다.
- trust_remote_code=False, 로컬 inference는 local_files_only=True.

```powershell
& $python -B -m experiments.communication_bert.download_model
& $python -B -m experiments.communication_bert.verify_environment
```

## 발견된 문제와 해결

1. PowerShell 5의 stderr 리다이렉션이 pip 안내를 NativeCommandError로 표시했다.
   성공 설치 로그·실제 목록·pip check를 확인하여 설치 성공을 판정했으며 wheel 재설치 없음.
2. Windows symlink 권한 부족은 일반 파일 캐시로 해결. 시스템 권한/Registry 변경 없음.
3. Transformers 4.57.3은 transformers_version 필드 없는 로컬 config를 Mistral로 오인하여
   regex 경고를 냈다. 설치 소스에서 원인을 확인했다. 본 모델은 WordPiece이므로
   `fix_mistral_regex=False`를 명시해 Mistral 전용 변경을 하지 않는다. 한영 4개 probe에서
   fast/slow tokenizer token ID 일치를 실제 확인했다. 패키지나 모델 config 파일은 수정하지 않았다.
4. 새 classifier/pre_classifier 초기화 경고는 정상이다. 아직 학습된 분류기가 아니라는 뜻이다.

## 공식 출처

- https://huggingface.co/distilbert/distilbert-base-multilingual-cased
- https://huggingface.co/distilbert/distilbert-base-multilingual-cased/tree/45c032ab32cc946ad88a166f7cb282f58c753c2e
- https://pytorch.org/get-started/previous-versions/
- https://download.pytorch.org/whl/cu128/torch/
- https://pypi.org/project/transformers/4.57.3/
- https://pypi.org/project/huggingface-hub/0.36.0/
- https://pypi.org/project/accelerate/1.12.0/
- https://pypi.org/project/scikit-learn/1.7.2/

무료 공개 모델의 로컬 실행만 사용했다. 유료 API 호출 0건. 전기·통신 비용은 측정하지 않았다.
