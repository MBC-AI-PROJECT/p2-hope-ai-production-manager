# DAY 06 STEP 06–10 — 일괄 검수와 후속 실행

2026-12-08 / TEAM HOPE. 기존 설치와 모델 다운로드를 반복하지 않았다.

## 지금 검수할 자료

1. [전체 210건 HTML](review/LABEL_REVIEW_ALL_210.html): 클래스별 전체 문장, 언어/Split/우선순위/검색 필터.
2. [전체 210건 Markdown](review/LABEL_REVIEW_ALL_210.md): 동일 내용을 한 파일로 인쇄·열람.
3. [원본 CSV](../../experiments/communication_bert/data/label_review.csv): 실제 검수 결과 입력 대상.
4. [12쌍 후보와 우선순위 JSON](review/review-triage.json): 의미·번역 누출을 의심해 볼 AI 검토 후보.

원본 210건을 새로 생성하지 않았으며 CSV SHA256은
`bf3ed45f20735110a765d95e85fa9249834af0ad1f8b9ab4c4aafa0f6a081f9e`로 유지된다.
현재 210건 모두 pending이다. AI의 triage는 사람 검수 완료가 아니다.

각 클래스에서 P0(누출 의심 후보) → P1(조건부 승인/명시적 승인/수정 요청) → P2 순으로 본다.
후보쌍은 같은 의도 구조를 공유하지만 주제가 다른 경우도 포함한다. 실제 번역 복제인지,
의도 분류에 필요한 공통 문형인지 사람이 판단한다. 후보 외 210건도 모두 검수해야 한다.
별도 임베딩 모델이나 외부 LLM을 써서 의미 중복 검사를 했다고 주장하지 않는다.

실제로 읽은 행만 원본 CSV에 `review_status=approved`, `approved_label=<확정 label>`,
`reviewer=김형석`, `reviewed_at=<실제 ISO8601 시각+09:00>`을 입력한다.
보류·수정 사항은 review_notes에 기록하고 pending/needs_revision으로 남긴다.
단순히 자료를 받았거나 AI가 검사를 통과했다는 이유로 승인하지 않는다.
원문·split·family를 CSV에서 바꾸면 원본 해시 검사가 실패한다.
문구 수정/라벨 정정으로 분포가 깨질 경우 올바른 정답을 우선하고 데이터 보완·재검수한다.

전체 검수 완료 사실과 **학습+최종 평가 일괄 실행 승인**은 별개다.
CSV 전체를 실제 검수했다는 명시적 확인과 실행 승인 전에는 이 세션이 상태를 바꾸거나 학습하지 않는다.

## 승인 후 한 번에 진행할 BERT 명령

Worktree 루트 PowerShell:

```powershell
$env:PYTHONUTF8 = '1'
$python = '.\.venv-bert\Scripts\python.exe'
# 사람 검수와 학습·최종 평가 일괄 승인 후에만 실행
& $python -B -m experiments.communication_bert.accelerated `
    --run-name head-seed42 --execute-approved-training
```

묶음 실행 순서:

1. 210건 검수 원본/검수자/시각/유효 라벨/분포를 검증한다.
2. `outputs/bert/dataset-manifests/head-seed42.json`에 확정된 전체 데이터, source/review/config/model
   해시, split counts, 비교 prompt/config 해시를 고정한다. provisional 데이터는 고정 불가.
3. 기존 RTX 5070 GPU 학습 실행기로 Encoder Freeze + head 학습을 수행한다.
4. Validation Macro-F1 checkpoint 선택, 저장/재로딩, Validation 전용 confidence threshold 선택.
5. 고정 Test 60건 독립 평가. Test는 학습·모델 선택·threshold/prompt 튜닝에 사용하지 않는다.
6. Accuracy/Precision/Recall/Macro-F1, 혼동행렬, 한영 지표, latency/GPU memory,
   조건부→명시적 승인 오류 및 Dashboard CSV/JSON을 저장한다.

실패 시 해당 단계에서 멈추고 기존 증거를 남긴다. 자동 재학습·Test 재개방은 없다.
Test 봉인 정책은 기존과 같다. 별도 유료 API는 묶음 명령에 포함되지 않는다.
새 학습 산출물의 실제 성공은 아직 미검증이다. 현재 준비 단계 테스트만 수행했다.

예상 산출물:

```text
outputs/bert/dataset-manifests/head-seed42.json
outputs/bert/head-seed42/best/
outputs/bert/head-seed42/history.json
outputs/bert/head-seed42/manifest.json
outputs/bert/head-seed42/final-test/metrics.json
outputs/bert/head-seed42/final-test/error-analysis.csv
outputs/bert/head-seed42/dashboard/dashboard.json
outputs/bert/head-seed42/dashboard/summary.csv
outputs/bert/head-seed42/dashboard/predictions.csv
outputs/bert/head-seed42/dashboard/confusion_matrix.csv
outputs/bert/head-seed42/dashboard/confusion_matrix.html
```

Dashboard 코드가 만들어낼 실제 수치는 아직 없다. 준비 상태 예시는
`dashboard-preparation.json`이며 값은 null/NOT_RUN으로 구분한다.

## LLM Only / Hybrid 비교 준비

후보 provider OpenAI, 요청 model `gpt-6.2-sol`, reasoning low,
Responses API structured output으로 6개 label 중 하나만 받는다.
공식 모델 페이지에서 날짜 snapshot은 확인하지 못했으므로 alias를 고정하고 실제 response.model을
기록한다. 날짜 snapshot으로 모델 내부까지 고정했다고 주장하지 않는다.
확인한 저가 구형 후보들은 공식 페이지에 Deprecated로 표시되어 기본 후보로 선택하지 않았다.

prompt/config를 BERT 학습 전 Dataset Manifest에 묶는다. 정답·split·sample ID·BERT 예측을
LLM request에 넣지 않고 원문과 scope만 보낸다. 실제 API 접근 권한/모델 가용성은 아직 테스트하지 않았다.

LLM Only는 같은 Test60건 각각 1회 호출한다. Hybrid는 Validation에서 선택한 BERT threshold로
accepted된 경우 BERT를, 나머지는 해당 sample의 LLM Only 응답을 재사용한다.
같은 prompt를 사용하는 paired 비교이므로 추가 호출은 0이다. BERT 결과나 정답을 LLM에
주지 않아 Hybrid용 다른 prompt가 생기지 않는다.
Hybrid latency는 별도로 실측된 BERT/LLM 시간을 더한 값으로 기록하며 실제 순차 서비스 latency로
표시하지 않는다. LLM 확률을 얻지 않으므로 one-hot은 지표 계산용일 뿐 confidence가 아니다.

## 예상 호출·비용

2026-12-08 공식 GPT-6.2 Sol Standard 가격: 입력 $2 / 출력 $10 (각 100만 token).
예산 가정: 1건 입력800 token, 출력256 token(추론 token 포함), 자동 재시도0.
prompt는 짧지만 정확한 token 수는 서비스 usage로 확인해야 한다.

| 방식 | 호출 수 | 추정 USD |
|---|---:|---:|
| LLM Only Test60 | 60 | 0.2496 |
| LLM Only + cached Hybrid paired 비교 | 합계60 | 0.2496 |
| Hybrid 단독 가정 | 0~60 | 0~0.2496 |
| 두 방식을 별도 호출한다면 | 60~120 | 0.2496~0.4992 |

Hybrid fallback 수는 학습/Validation threshold 이후에만 알 수 있다. 비용은 견적이며 청구액이 아니다.
세금·환율·cache 할인은 제외했다. 실제 API usage 기반 비용도 당시 고정 단가의 추정치로 표시한다.
현재 API 호출0회, 실제 사용 비용0이다.

```powershell
# 네트워크 호출 없는 계획 출력
& $python -B -m experiments.communication_bert.compare --plan
```

유료 실행은 별도 승인 후에만 준비한다. 먼저 BERT 최종 평가가 완료되어야 한다.
`compare --execute-paid`만으로는 실행되지 않으며 해당 experiment hash의 승인 파일이 필요하다.
승인 파일에는 approved=true, approved_by=김형석, 실제 approved_at(시간대 포함),
experiment_sha256, max_calls=60, max_usd를 기록한다. 현재 승인 파일은 생성하지 않았다.
실행 전에 구체적인 experiment hash와 보수적 비용 예약치를 확인하여 승인을 받는다.
OPENAI_API_KEY는 환경변수에서만 읽으며 파일이나 로그에 저장하지 않는다.

```powershell
# 아래 두 명령은 별도 유료 승인 후에만 실행
& $python -B -m experiments.communication_bert.compare --run-name head-seed42 `
    --execute-paid --approval-file docs/bert/paid-approval.json

# 이미 받은 실제 응답만 오프라인으로 재집계, API 호출 없음
& $python -B -m experiments.communication_bert.compare --run-name head-seed42 --replay-cached
```

자동 재시도0, 최대60회, 호출 전 예약 기록을 저장한다. timeout/불완전 응답도 과금 가능성이
있으므로 같은 sample을 자동 재시도하지 않는다. 누락 cache는 가짜 응답으로 채우지 않는다.
비용 제한은 보수적 추정 기반 로컬 제한이며 provider의 실제 청구 상한 보장을 대신하지 않는다.
유료 batch 전체에는 원자적으로 생성하는 영구 실행 잠금을 두어 동시 중복 호출을 막는다.
성공 후에는 --replay-cached만 사용하며, 실패 후 잠금 제거·재시도는 별도 원인 검토 대상으로 남긴다.
해시 확인한 prompt/config 바이트를 한 번 읽어 전체 요청을 만들므로 도중 파일 저장이 요청에 섞이지 않는다.
최종 Test 개방 전에 frozen Dataset Manifest 및 비교 prompt/config를 재검사한다.
평가 결과 완료 표시는 manifest·metrics·prediction 해시를 묶어 저장하고 Dashboard/비교가 이를 검증한다.
유료 실행 API는 미호출 상태이며 실제 end-to-end 연결 성공은 NOT_TESTED다.

## 준비 단계 실제 검증

기존37개와 신규15개를 합쳐 **52개 테스트 PASS**. 새 테스트는 실행 승인 차단, API 승인 binding,
Hybrid 라우팅, 응답 거절/잘림/잘못된 JSON/label, 정답 메타데이터의 요청 배제, 비용 계산,
동시 유료 실행 잠금, prompt snapshot, frozen manifest, 평가 결과 무결성을 확인했다.
네트워크 진입 금지 테스트는 socket/urlopen을 실패하도록 두고 차단 동작을 확인했다.
이 테스트는 실제 서비스 호출이나 모델 학습 성공을 뜻하지 않는다.
원본37개 결과 파일과 GPU/환경 검증 증거는 그대로 보존했다. GPU 검사를 불필요하게 재실행하지 않았다.

출처:
- https://developers.openai.com/api/docs/models/gpt-6.2-sol
- https://developers.openai.com/api/docs/pricing
- https://developers.openai.com/api/docs/guides/structured-outputs

## Integration 보호 확인

기존 protection-after.json의 FAIL 기록을 그대로 보존했다.
Integration log/reflog에는 2026-12-08T12:04:23+09:00 커밋
`f4f1d1108175e0438605cd47476539c2efd5c86f`가 기록되어 있다.
제목: `feat(integration): complete human-approved estimate and seven-agent handoff`.
이 별도 작업 흐름이 HEAD 변경을 설명한다. 미커밋 파일의 작성 주체까지 Git 로그로 판정할 수는 없다.
조회 증거는 evidence/step06-integration-log-review.json. reset/checkout/stash/복원·수정은 하지 않았다.

이번 코드/문서 변경 범위는 BERT Worktree 내부다. 기존 설치와 모델 다운로드는 반복하지 않았으며
Commit/Push/Merge, DB, 유료 API 호출, 제품 연결은 수행하지 않았다.
