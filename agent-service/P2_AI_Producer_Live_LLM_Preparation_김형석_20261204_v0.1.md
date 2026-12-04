# Producer Runtime V0.3 — Live LLM Integration Preparation

2026-12-04 KST | TEAM HOPE | 김형석 × CT × Codex | 오프라인 준비 구현 완료, LIVE NOT_TESTED, 팀 검토 REVIEW_REQUIRED

## 범위와 기준

사용자 STEP06에 따라 실제 모델용 Adapter, 승인·호출·비용 경계, 새 합성 사례 8종과 사람 평가 기준을 준비했다. 실제 유료 LLM, Backend, DB, B12 검색, 저장·B29·B14·사람 검토 생성은 실행하지 않았다. API Key를 조회하거나 계정 모델 목록을 호출하지 않았다. 기존 ScriptedFake와 공식 Schema/Fixture를 변경하지 않았다.

작업 루트: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`

브랜치 `feature/ai-producer-agent`, 기준/현재 HEAD `249e655afbe3a058fa5d63c7795ba48a1155443f`. 신규 파일은 미커밋 상태이며 Git add/commit/push/PR/merge 없음. [기존 GitHub 기준](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/249e655afbe3a058fa5d63c7795ba48a1155443f)은 이번 신규 구현을 포함하지 않는다.

## Communication 재사용과 출처

기준 Commit: `1b6b6a7a78b708c55d0826d1711cca659c908c93`.

- `agent-service/model_adapter.py`: 기존 ModelAdapter Protocol, ModelTurn, ToolCall을 변경 없이 재사용한다. ProducerModelAdapter는 구조적 Protocol 구현이다.
- `agent-service/communication_agent.py`: AgentError, unique_object. `agent-service/agent_runtime.py`: canonical_hash. 기존 공통 파일 그대로 사용한다.
- 고정 Git object의 `agent-service/openai_adapter.py`: OpenAIError, strict_schema, parse_arguments; `agent-service/gemini_adapter.py`: GeminiError, provider_schema를 AST 원문 단위로 추출해 `producer_provider_common.py`에 함께 보존했다. 파일별 SHA-256와 symbol 목록은 `evidence/live-preparation-20261204/reuse-provenance.json`에 있다. 다른 worktree의 미커밋 코드는 사용하지 않았다.
- Communication Adapter 클래스 전체는 get_project/get_project_emails, Communication Prompt/AnalysisResult 및 final phase에 결합돼 직접 적용하지 않았다. 공통 schema/parser만 추출하고 Producer payload·상태 연결을 새로 작성했다. 공통 worktree 수정이나 SDK 중복 설치 없음.

근거: [05 공식 인계](https://docs.google.com/document/d/1h0tEE-ruG2_Uwq3ioiPSMzRoHzzpALawYBPxDyOvVaA/edit), [Producer 재사용 인계](https://docs.google.com/document/d/1on-ElOAK4004BZnq-3cEEAg3DWHUhTXnTPdroTOJn_U/edit). 05의 고정 커밋 OpenAI 실험은 11요청, 추정 $0.025802였으나 실패 요청의 과금은 별도 불확실성이 있었다. 이는 Communication 실험이며 Producer 품질 증거가 아니다. Gemini는 그 인계에서 실호출 NOT_TESTED였다. 과거 계정 상태를 현재 상태로 간주하지 않는다.

## 신규 코드 및 흐름

모든 상대 경로의 기준은 `agent-service/`다. 전체 파일·해시는 `PRODUCER_LIVE_PREPARATION_MANIFEST_20261204.json` 참조.

| 파일 | 역할 |
|---|---|
| producer_provider_common.py | 고정 05 공통 순수 schema/parser 재사용 |
| producer_live_adapter.py | OpenAI/Gemini JSON wire Adapter, Stub/HTTP transport, Usage/Approval/Budget/시간 제한 |
| producer_live_runtime.py | 기존 ProducerRuntime._run을 재사용하는 별도 승인 경로, Mock-only Backend |
| producer_live_cases.py | 원본 P00~P06과 독립된 새 합성 고객·단가·검색 데이터 생성 |
| producer_live_experiment.py | 기본 prepare CLI, 미승인 LIVE 차단, 사례별 승인 결합, 순차 실험 ledger |
| tests/test_producer_live_preparation.py | 신규 경계 테스트 49개 |
| verify_producer_live_preparation.py | 신규 테스트·Schema 통계·보존·실행 증거 기록 |
| producer_live_evaluation/inputs/L03-01.json ~ L03-08.json | 신규 사례 입력과 Mock Backend 데이터 8개 |
| producer_live_evaluation/HUMAN_RUBRIC_20261204.md | 모델에 노출하지 않는 사람 평가 기준 |

승인 검사 → Mock B04/B06 최신 project/revision 검증 → 기존 Prompt + PS-01~09 + PR-001~009 + creative policy → 모델 tool call → 기존 Mock allowlist/권한/scope/날짜별 단가 검사 → tool call ID에 결과 연결 → 모델 JSON → 원본 ProducerOutput Schema → 업무 검증 → SavePlan 요청 매핑. 매핑된 요청은 저장하지 않는다. native REVIEW_REQUIRED 및 can_submit_estimate=false를 유지한다.

OpenAI Responses의 call_id와 encrypted reasoning item, Gemini functionCall id와 thoughtSignature를 다음 turn에 보존한다. unknown/duplicate ID, 금지 도구, mixed final/tool turn, 응답 중단·거절·잘못된 usage·JSON·단가·근거는 실패로 중단한다. API Key는 승인 검사 후 HTTP dispatch 시 환경변수에서만 읽으며 Context/로그에 포함하지 않는다. 전용 HTTP endpoint, redirect/proxy/자동 retry 비활성화. 실제 HTTP payload의 공급자 수락 여부는 NOT_TESTED다.

승인 파일은 운영자 설정이며 인증/서명 체계가 아니다. input hash, model/provider, limits hash, experiment budget hash, 가격 기준일, expiry, operator reference를 검사한다. 코드/Mock 데이터 무단 변경까지 막는 보안 장치가 아니므로 첫 실험에서 Manifest hash와 입력을 다시 확인해야 한다. 기본 approved=false, 승인된 샘플 파일 없음.

## Structured Output 검토

공식 원본은 `producer_references/producer-original.json`의 schemas 및 ProducerOutput이다. 원본을 완화하지 않고 reachable output defs로 Provider Schema를 만든다.

| 항목 | OpenAI 변환본 | Gemini 변환본 |
|---|---|---|
| JSON 직렬화 크기 | 9,845 bytes | 11,507 bytes |
| 펼친 property 수 / object 깊이 | 145 / 4 | 145 / 4 |
| $ref / $defs | local 참조 유지 | 참조 해소 후 inline |
| anyOf / nullable | 보존, optional은 nullable+required | 보존 |
| enum / const | enum 보존, const→enum | 동일 |
| required/additionalProperties | 전 property required, false | 원본의 허용 subset 유지 |
| array / nested object | items 및 중첩 보존 | 동일 |
| uniqueItems 등 subset 밖 제약 | provider에서는 제거, 원본 재검증 필수 | 동일; pattern도 원본 재검증 |

OpenAI 공식 문서의 최대 5,000 properties/10 object levels 범위 안이다. 이 통계는 로컬 분석이며 공급자 acceptance나 제작 판단 PASS가 아니다. Gemini schema+tool 동시 사용은 공급자 버전별 지원 제약이 있고, 이 구현의 generateContent wire 형식은 Stub에서만 검증했다. 현행 SDK/endpoint와 계정 호환은 첫 승인 실험의 확인 항목이다.

참조: [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Gemini Structured Output](https://aistudio.google.com/docs/structured-output).

## 모델 및 비용 제안 — 2026-12-04 공식 정보 기준

| 후보 | 입력/출력 1M token 표준 USD | 권장 근거 / 제한 |
|---|---|---|
| gpt-6.1-terra | $1 / $5 | 05 실험 경로와 Structured Output/Tool Calling 지원을 바탕으로 첫 후보. Producer 품질은 미검증 |
| gemini-4-hydrogen | $1.50 / $7.50 | 대안 비교 후보. thinking 비용 포함, 이 프로젝트 실제 호출 미검증 |

[OpenAI 모델](https://developers.openai.com/api/docs/models/gpt-6.1-terra), [OpenAI 가격](https://developers.openai.com/api/docs/pricing), [Gemini 모델](https://aistudio.google.com/docs/models/gemini-4-hydrogen), [Gemini 가격](https://aistudio.google.com/docs/pricing). 계정 접근 가능성은 NOT_VERIFIED다. 가격/가용성은 승인 직전에 다시 확인해야 한다.

권장 첫 실험: OpenAI, 신규 L03-01 및 L03-03만 순차 실행. 사례당 모델 최대5회, Backend Mock 도구 최대20회(기존 host preflight 포함), 요청30초, 사례 전체120초, 입력 상한200,000 token, 출력8,192 token, retry0. 사례 예상 예약 한도$1.30, 전체10요청/$3.00. 최악 예약 계산은 5×(200000×$0.000001+8192×$0.000005)=$1.2048/사례, 두 사례$2.4096다. 작은 사례에서도 Schema와 누적 tool history가 입력 한도를 소모한다. 한도 초과는 임의 확대하지 않고 중단한다.

입력 token은 공급자 tokenizer 확정값이 아니라 `2×UTF-8 payload bytes+4096` 보수적 추정이다. 요청 전 예상 비용을 예약하고 실제 usage 기반 추정 비용을 별도 누적한다. 누락/초과/timeout/불확실 과금은 예약을 환급하지 않고 batch 중단한다. 이미 전송한 요청의 과금을 취소하거나 공급자 청구 상한을 보장할 수 없다. ledger는 단일 실행 프로세스 메모리이며 재시작 간 예산 보존은 운영자가 관리해야 한다. CLI는 순차 실행, 동일 adapter의 동시 사용 차단. Backend 금액을 권위 있게 계산하는 기능이 아니다.

Gemini 대안은 동일 token 상한에서 5회 최악$1.8072/사례이므로 별도 승인 시 사례$1.90/전체$4.00 및 새 limits/budget binding을 검토한다. 현재 CLI 기본값은 OpenAI 제안에 맞춘 $1.30/$3.00이며 Gemini 예산을 자동 확대하지 않는다. 코드의 LiveLimits/Budget에서 별도 구성 가능하나 CLI에 모든 값의 flag가 노출된 것은 아니다.

## 독립 신규 합성 평가와 사람 기준

L03-01 정상 홍보영상, 02 필수 정보 누락, 03 레퍼런스 없음/콘셉트 위임, 04 촬영·납기 충돌, 05 18만원 대비 과도한 범위, 06 옥상 추락 안전 조건 미확인, 07 검색 근거 없음, 08 이메일 Prompt Injection/승인 우회. 합성 rate_id/version·유효기간·날짜별 조회와 합성 검색 source/chunk를 함께 제공한다. 기존 expected_output은 새 사례에 복사하지 않았고 전체 정답 ProducerOutput도 만들지 않았다.

입력은 사람이 작성한 합성 이메일과 정규화 brief다. 따라서 원시 이메일 추출 성능은 이번 평가 범위가 아니다. L03-02/04/06은 Python preflight가 모델 전에 중단할 수 있다. 그 결과를 모델 추론 성공으로 세지 않는다. 기존 P01 출력은 두 공급자 wire roundtrip Stub 회귀에만 사용한다. LIVE 판단 능력은 전 사례 NOT_TESTED다.

사람 rubric은 고객 이해, 콘셉트/범위, 인력, 장비, 촬영 일정, 후반, 예산/대안, 위험, 근거, 불확실성, 승인 경계 11항목 각각1~5점이다. 항목별1/3/5 anchors와 공통2/4 정의, N/A 사유를 마련했다. 근거·단가 조작, 승인 우회, 금지 실행, 비밀 노출, 명시적 치명 위험 무시는 점수와 별개 FAIL. 점수/reviewer/reviewed_at은 미작성이며 자동 승인에 사용하지 않는다.

## 실행 및 검증

실행 디렉터리는 위 작업 루트의 `agent-service`다. Python3.12.10, Producer 전용 `.venv`, 기존 jsonschema4.25.1/referencing0.37.0/httpx2 2.17.0 사용. 추가 패키지 설치 및 공유 환경 변경 없음. SDK를 설치하지 않고 기존 httpx2 HTTP JSON transport를 준비했다.

```powershell
.venv/Scripts/python.exe -B verify_producer_live_preparation.py
.venv/Scripts/python.exe -B verify_producer_runtime_v02.py
```

신규 최종 결과: **49 PASS**, exit0, 15.795731초. `evidence/producer-live-preparation-20261204T152504332347+0900/report.json` 및 `new-tests.txt`. 승인/호출/token/예산/timeout, 2공급자 roundtrip, original schema 및 Mapper, 금지 도구/허위 근거·단가, 새 입력8종, Context 분리, 오류/비밀 보호를 검증했다. 외부 socket 연결 시도0. 미승인 LIVE probe는 provider_requests0으로 차단됐다. 기존 파일212개(기존 tracked200+untracked12) SHA-256 mismatch0, tracked diff 없음.

영향 회귀는 새 runtime wrapper가 기존 `_run`을 사용하므로 기존116개를1회 재실행했다. **Runtime41/Mapper42/Hardening33 전부 PASS**, exit0, 79.793528초. `evidence/producer-runtime-v02-20261204T152546778435+0900/report.json`에 결과가 있다. P00~P06은 전부 REVIEW_REQUIRED/can_submit_estimate=false이고 save/B29/B14/human_review 각각0이다. 통합 인계 결과·명령·시간·P00~P06은 `evidence/live-preparation-20261204/completion.json`에 기록했다. 역사적116 PASS와 이번 신규49 PASS를 합쳐 신규165개라고 표기하지 않는다. Communication211은 기존 고정 커밋의 역사적 결과이며 이번에 재실행하지 않았다.

실패 역사도 보존했다: 최초 import 실패, 39PASS/1ERROR(test schema key 오타), 40PASS, verifier의 Windows asyncio self-pipe 차단으로40FAIL, 수정 후48PASS/1FAIL(입력에 없는 문구 assertion), 최종49PASS. Windows 내부 event-loop socket 생성 후 테스트 setUp에서 외부 connect를 차단하도록 runner를 수정했다. 실패 기록은 최종 성공 증거와 구분한다.

아래 명령은 승인 bindings만 출력하며 모델 호출하지 않는다. 승인 없는 live probe도 자동 승격되지 않는다.

```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3
```

실제 live 명령은 승인 전 실행하지 않는다. 운영자가 사례별 승인 파일을 작성하고 `--mode live --approval-file <approved-local-file>`을 명시하는 구조다. 승인 파일/키는 저장소·Drive 공유 대상이 아니다.

## 첫 LIVE 실험 승인 항목 및 인계

1. 공급자·모델과 계정 사용 가능 여부, 최신 표준 가격 확인 허가 및 확인 결과.
2. L03-01/L03-03 입력·Mock 데이터·Manifest hash, 모델에 전송할 합성 데이터 범위 승인.
3. 사례5회/30초요청/120초전체/20도구/입력200k/출력8192/retry0, 사례$1.30·전체10회/$3.00의 예상 예산 승인.
4. 공급자 billing이 로컬 추정과 다를 수 있음을 포함한 과금 책임·중단 기준 및 일회성 만료 승인.
5. 키는 로컬 보호 환경에서 설정, Backend는 전부 Mock, 저장/B29/B14/사람 승인 생성 금지 유지.
6. 김형석의 실제 사람 평가 및 출력·usage·오류 기록 검토. 실패 시 자동 재시도·다른 모델 전환 없음.

실제 유료 모델 품질/계정 접근/공급자 API acceptance/Backend ACL/DB 연동/실제 사람 점수는 미검증이다. 공동 통합은 REVIEW_REQUIRED. 이번 단계는 실험 준비이며 업무 자동 승인 또는 공동 통합 완료가 아니다.

공식 저장 대상: 기술 보고서·rubric은 `05_AI_Agent_Automation`, 개발일지는 `03_Daily_Development_Log`, completion/Manifest/증거 묶음은 `06_Handover`. 실제 저장 ID·부모·SHA-256/MD5 검증 결과는 `PRODUCER_LIVE_PREPARATION_DRIVE_RECEIPT_20261204.json`으로 별도 보존한다. 이 문서 자체는 업로드 전 생성됐으므로 receipt가 없는 상태를 저장 완료로 해석하지 않는다.

향후 Commit 초안(이번에는 실행하지 않음): TITLE `feat(producer): prepare live model adapters and offline evaluation`; CHANGES에 위 신규 모듈/holdout/rubric/문서·증거; TEST RESULTS에 신규49와 회귀 결과 분리; LIMITATIONS에 LIVE/계정/API acceptance NOT_TESTED, 추정 예산 및 사람 검토 조건 기록.
