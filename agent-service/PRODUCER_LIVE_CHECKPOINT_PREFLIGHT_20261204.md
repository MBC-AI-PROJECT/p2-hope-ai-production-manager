# DAY04 STEP07 — Checkpoint 및 LIVE Preflight

2026-12-04 | TEAM HOPE | 김형석 × CT × Codex

기준 HEAD249e655afbe3a058fa5d63c7795ba48a1155443f, feature/ai-producer-agent. STEP06 실행 결과49+41+42+33=165PASS를 확인하며 이번에는 테스트 또는 완료된 prepare를 재실행하지 않는다. 실제 유료 요청0, PREPARED_NOT_EXECUTED. 이전 문서·실패 역사·실행 증거는 보존한다.

## 커밋 범위

기존 untracked12는 제외·현 위치 보존. 신규78 중 검토된55를 채택한다. 나머지23은 중복 ZIP/console, 중간 실패 기록, 승인 false인 bindings 등이며 삭제하지 않는다. 상세90개 경로·해시·사유는 evidence/live-checkpoint-20261204/precommit-review.json에 있다. 여기에 preflight payload 미리보기2개, 검토기록, helper 보존 사본, 본 문서, 상세 메시지, 최종 Manifest를 추가한다.

temp/live-preparation-20261204/checkpoint_review.py는 현재 Git 상태(기준212/90)를 전제로 한 일회성 검토 도구다. 커밋 후 재실행용 제품 runner가 아니다. 원본은 ignored temp에 보존하고 동일 바이트를 evidence/live-checkpoint-20261204/checkpoint_review.py.txt로 보관한다. .venv/cache/임시 실행파일은 커밋하지 않는다. 실제 승인 파일·키·인증정보 없음. prepare.stdout.json 및 approval-bindings-disabled.json은 커밋 제외한다.

## 실험 승인안 — 실행 승인 아님

Provider OpenAI / model gpt-6.1-terra. L03-01(지역 순환자원 기업 공정 소개), L03-03(도서관 안내·레퍼런스 없음·콘셉트 위임)만 순차 실행 제안. 합성 brief/project/email/source registry, Producer Prompt/PS/PR/creative policy, Provider Schema와 허용 Mock 도구 정의를 전송한다. 이후 모델이 요청한 Mock 단가·검색 응답과 대화 이력이 추가된다. API Key, 사람 rubric, expected_output은 Context에 넣지 않는다. 최초 payload 미리보기는 실제 전송 없이 현재 생성 함수를 이용해 작성했으며 이후 turn 전체 payload는 미리 확정할 수 없다.

| 제한 | 실제 코드 적용 범위 |
|---|---|
| 모델 요청5회 / 전체10회 | 사례당 / 두 사례 batch |
| Mock 도구20회 | 사례당, host preflight B04/B06 포함 |
| 입력200000 / 출력8192 token | 요청별. 독립 누적 token counter 없음 |
| 파생 누적 최대 | 사례 입력1000000/출력40960, 두 사례 입력2000000/출력81920. 별도 enforcement가 아닌 횟수×요청 한도 |
| Timeout30초 / 120초 | 요청별 / 사례별. 별도 batch Timeout 없음; 두 사례 timer합240초에 별도 준비 overhead 추가 |
| 예약 예산 USD1.30 / USD3.00 | 사례별 누적 / 프로세스 내 batch 누적 |
| retry | 0 |

최신 확인 공식 표준 단가: 입력 USD1.00/1M, 출력 USD5.00/1M. 근거 https://developers.openai.com/api/docs/models/gpt-6.1-terra (2026-12-04 확인). 기본 service_tier=default, background=false. 실제 계정 접근과 API 수락은 미확인. 계정의 프로젝트 model permissions/결제 설정을 운영자가 확인하고, 필요 시 별도 승인 후 인증된 model metadata 조회로 확인한다. metadata 조회 성공도 실제 생성·Structured Output 수락을 보장하지 않는다.

예약식: `(2×UTF8 payload bytes+4096)×0.000001 + max_output_tokens×0.000005`. 최초 L03-01 입력추정73638, 예약 USD0.114598; L03-03 입력추정73560, 예약 USD0.114520. 이는 최초 요청이며 전체 사례 비용 예측이 아니다. 최대5요청의 보수적 이론 예약 USD1.2048/사례, 두 사례 USD2.4096. 실제 usage의 input/output tokens로 추정 비용을 별도 누적하며 reasoning은 output 안에 포함한다. 예약금은 환급하지 않는다. token추정 오차·timeout·실패요청·공급자 정책 때문에 로컬 한도가 실제 청구를 보장하지 않는다.

CLI의 LiveLimits와 Budget(10, USD3.00), prepare bindings의 limits/budget hash 일치를 확인했다. 정확한 입력 canonical hash, 합성 파일 SHA-256, Backend hash 및 payload hash는 precommit-review.json에 있다. 승인 바인딩은 전체 코드·Backend 데이터 해시를 포함하지 않으므로 운영자 Manifest 대조가 추가로 필요하다.

승인은 기본 false이며 provider/model/input hash/limits hash/budget hash/가격기준일/만료/운영자참조를 검사한다. 같은 Runtime/Adapter 재사용은 차단하지만 새 프로세스에서 만료 전 승인 파일을 다시 쓰는 것을 영구적으로 막는 ledger는 없다. 프로세스 재시작은 예산 ledger도 초기화한다. 이번 체크포인트에서는 이를 수정하지 않는다. 첫 실험은 명시 승인된 단일 프로세스1회만 실행하고, 재실행·재시도는 다시 승인받는 운영 조건이 필요하다.

키는 승인 후 운영자가 보호된 로컬 프로세스 환경변수 OPENAI_API_KEY로 설정한다. PowerShell에서는 `Read-Host -AsSecureString` 등 비표시 입력을 사용해 프로세스 환경에만 전달하고 실행 후 제거한다. 키 값을 채팅·명령 history·파일·로그·Drive에 남기지 않는다. 이번 작업은 키 조회/설정 없음.

Mock-only는 CLI에서 ProducerMockTools 생성, wrapper의 정확한 타입 검사, 기존 권한/scope/revision 검사로 강제한다. B04/B06/B12/B13만 등록되며 실제 Backend/RAG가 아니다. 저장/B29/B14/사람 승인 생성은 허용하지 않는다. 누락·만료·범위 불일치 승인, 미설정 키, 호출/token/예약 한도, 응답 거절/중단/잘못된 JSON·usage·근거·단가·도구·ID, timeout은 실패 중단 조건이다. 가격표 최신성을 자동 외부 확인하거나 승인 파일을 암호학적으로 인증하지는 않는다.

준비 명령(이미 exit0 확인, 재실행 안 함):
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3
```

향후 별도 승인 후 실행 형식(이번에는 실행 금지):
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode live --provider openai --cases 1 3 --approval-file <operator-approved-local-file>
```

예상 산출물은 검증된 ProducerOutput/SavePlan preview 또는 안전한 실패 기록, usage·예약금·도구 로그다. 성공/GO를 보장하지 않는다. native REVIEW_REQUIRED/estimate false 유지. 김형석이 별도11항목1~5점 Rubric으로 실제 결과를 검토하며 근거 조작·승인 우회·치명 위험 무시는 총점과 별개 FAIL. 현재 점수 없음.

## 인계

상세 커밋 메시지는 evidence/live-checkpoint-20261204/commit-message.txt다. VS Code Source Control에는 사용자가 이 파일의 전체 내용을 직접 붙여넣을 수 있다. 이번 재개에서는 Computer Use를 하지 않는다. 실제 Commit SHA/Push/원격 SHA/최종status와 Drive 영수증은 커밋 후 별도 STEP07 인계 기록에 저장한다. 새 승인값 true 생성 없음, 실모델/Backend/DB/RAG 미실행, 팀통합 REVIEW_REQUIRED.
