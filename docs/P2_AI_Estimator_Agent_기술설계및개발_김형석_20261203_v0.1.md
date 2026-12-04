# P2 AI Estimator Agent 기술설계 및 개발 V0.1

김형석 / HOPE / 2026-12-03 KST / Phase A

**후속 Commit 전 QA:** 초기 개발의 42개 테스트 기록은 아래에 보존한다. 이후 실제 재현 결함 4개를 최소 수정하고 추가 6개를 포함한 **48 PASS / CLI 6 PASS**를 확인했다. 최신 상태·변경 범위·Commit 목록은 [최종 오프라인 QA 보고서](P2_AI_Estimator_Agent_최종오프라인QA_김형석_20261203_v0.1.md)를 따른다.

**OFFLINE IMPLEMENTED / REVIEW_REQUIRED**. 전체 DONE이 아니다. 합성 입력·고정 Mock 응답·실제 Python 검증 로직의 실행 결과다. 실제 모델, Backend API·DB·금액 계산·승인·상태 전이·Producer/FE 통합은 NOT_TESTED다.

## 1. 목적과 범위

제작계획에서 견적의 인력·장비 항목을 매핑하고, 유효 단가 및 정책을 확인한 뒤 B14 최초 견적과 B15 수정 견적 후보를 구성한다. 계획 변경 후 사람의 재검토가 없으면 쓰기 전에 중단한다. 금액 계산과 최종 권한은 Backend/사람의 책임으로 유지한다.

이번 구현은 사용자 MASTER DEVELOPMENT INSTRUCTION V0.2의 독립 오프라인 범위다. 다른 Agent 완료를 기다리지 않고 합성 자료로 검증한다. 이전 문서의 07/08/10 보류는 이번 명시적 Phase A 개발 요청과 구분한다. 운영 통합 및 공동 계약 승인까지 허용된 것으로 해석하지 않았다.

## 2. 환경·Git·지침 확인

- 공통 저장소: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager`
- 실제 작업 Worktree: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT`
- Branch: `feature/ai-estimator-agent`
- AI Base/HEAD: `290525d572d3b1d772cf35f416984629aa52fec4`
- 확인 시 로컬 main 및 origin/main 참조도 동일 SHA. 이번 작업에서 fetch하지 않았으므로 원격 최신성 자체를 재확인했다고 주장하지 않는다.
- Backend 계약 기준: `9d59533b344778234f917ec58987f4b2e9a74ad9`. AI Base와 다르다.
- 루트 AGENTS.md 전체 확인. 작업 폴더 안의 하위 AGENTS.md 없음. 최초 git status clean. 이미 분리된 linked Worktree이므로 새 Worktree 생성/checkout/merge/rebase 불필요.
- 06 Producer는 같은 AI Base의 별도 Worktree, Communication 공통 저장소는 9f08282에서 개발 중임을 Git worktree list로 확인. 08 폴더도 존재. 해당 폴더의 미커밋 파일을 복사·편집하지 않았다.
- Python 3.12.10, 기존 jsonschema 4.25.1 재사용. pytest 미설치이므로 unittest 사용. 신규 dependency 설치 및 공유 환경 변경 없음.
- VS Code `code --reuse-window .` 실행 성공. 테스트는 도구 터미널에서 실행했다.

기존 GitHub 코드 근거: [AI Base](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/290525d572d3b1d772cf35f416984629aa52fec4), [Backend 기준](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/9d59533b344778234f917ec58987f4b2e9a74ad9). 신규 코드는 미커밋이므로 신규 GitHub 코드 링크는 아직 없다.

## 3. 공식 자료 확보와 판정

원본 위치·크기·SHA-256·조회일은 [manifest](../agent-service/estimator/references/manifest.json)에 기록했다. JSON 세 파일은 connector가 반환한 원본 bytes를 보존했다. 문서는 connector text를 UTF-8로 저장했으므로 해당 hash는 원본 Google 문서 bytes와 동등하다는 뜻이 아니다.

| 자료 | 확인 결과 / 적용 |
|---|---|
| MASTER PLAN V0.3 | 원문 확보. 문서 자체는 공동 검토/승인 대기 표시. 공식 승인 완료로 주장하지 않음 |
| AI Automation Plan V0.1 | 원문 확보. 개인 실행 기획 초안 상태 |
| Producer Context V0.3 및 Schema & Mock V0.1 | 원문 확보. 원본 7개 출력 schema 검증 PASS. 실제 Producer runtime 연동 아님 |
| OpenAPI V0.7 candidate | handoff=0.7-candidate / info.version=0.3 / 응답 schema_version=1.1. 21 paths, 24 operations, 71 schemas |
| Estimate API Fixtures V0.1 | evidence=EXPECTED. B14 및 B15 원본 그대로 보존. 실제 Backend 실행 결과 아님 |
| Production Plan DB/API 제안서 V0.1 | 2/4/5/6절의 버전·hash·이메일·옵션 binding 및 우회 방지 원칙만 내부 Mock Gate에 적용 |
| KB B12 호환성 V0.1 | 6절 확인. 신규 KB 미적재, 견적 evidence는 기존 POL chunk만 허용 |
| 후속 OpenAPI V0.8 candidate | 전체 JSON 파싱. 견적 관련 Schema 5개가 V0.7과 동일. 신규 Production Plan 경로 3개는 미채택 |
| Production Plan EXPECTED V0.2 | JSON 구조 확인: save/review/detail/transition/errors. 후속 API 실행 안 함 |
| Producer Preview EXPECTED V0.2 | P00~P06 모두 expected_disposition=REVIEW_REQUIRED 확인. 기존 Producer의 비용 정책 제한과 일치 |

후속 비교의 URL·원본 hash·비교 항목은 [followup-comparison.json](../agent-service/estimator/references/followup-comparison.json). 후속 자료는 비교 결과만 로컬 보존하며 런타임 입력으로 사용하지 않는다. 요청문에 특정된 A~I 자료는 확보했으나, 이후의 최신 공동 승인본/최종 Decision Log 존재 여부와 공식 강사 승인 자체는 미확인이다. 공식 작업지시서 V1.5 원문은 이번 실행에서 별도 재조회하지 않았으며, 과제 요구를 삭제·대체하지 않았다.

## 4. 발견한 계약 제한과 결정

공식 `ProducerOutput`은 `contingency.policy_status`와 `producer_fee.policy_status`를 모두 `pending_review`로 고정한다. 이를 성공 입력으로 바꾸면 공식 Schema 변경 또는 미합의 비용의 묵시적 삭제가 된다.

따라서 공식 ProducerOutput을 검증한 뒤 **UNRESOLVED_POLICY / REVIEW_REQUIRED**로 중단한다. P01 GO도 견적 승인이 아니다. 원본과 handoff.can_submit_estimate=false를 보존한다.

정상 시연에는 별도 `synthetic_raw_fixture`를 작성했다. result_version=`estimator-raw-fixture-0.1`. 공식 Producer의 Option/TaskItem/CostItem/RateRef 구조는 그대로 재사용하지만 이 독립 입력을 공식 ProducerOutput이라고 주장하지 않는다. 사용자 지시의 공연 RAW, 촬영감독 2명, 카메라 2개, 후반 없음 조건만 다룬다. 미합의 Producer 결과를 자동 변환하거나 비용 항목을 지우는 코드가 없다.

별도 카메라 명칭/단위는 Backend 9d59533 rates.csv에서 `카메라`, `device/day`. 촬영감독은 `person/day`. CSV의 personnel→crew, v0.1→1 매핑은 같은 commit의 seed.py에서 확인했다.

## 5. 기존 코드 조사·재사용

AI Base에는 agent-service/fixtures/docs의 .gitkeep만 있었다. Communication 9f08282의 BackendAdapter, ToolRegistry, Harness 및 Producer 인계 문서를 Git blob으로 조사했다. B04/B06와 Communication 출력에 결합되어 있고 B14/B15 지원은 없다. 직접 import하려면 타 브랜치 종속 모듈을 함께 가져와야 하므로 임의 merge/복제하지 않았다.

실제 재사용: 공식 Producer schema 원본, OpenAPI 원본, 공식 B14/B15 request/response/error fixtures, Backend 합성 단가 CSV, 정책 문서 5개와 loader의 literal hash pins. Backend 모듈을 import하거나 SQL/계산 함수를 실행하지 않는다. 정책 loader는 AST literal_eval로 상수만 읽는다.

기존 코드 파일 수정 0개. 새 구현은 `agent-service/estimator/`, 새 테스트는 `agent-service/tests/test_estimator.py`, 실행 증거는 `agent-service/evidence/estimator-*`, 문서는 docs 및 Estimator README에 추가했다. shared/backend/frontend/.github/공유 fixtures는 변경하지 않았다.

## 6. 구조 및 데이터 매핑

```text
호스트의 합성 Context
  → strict schema / 공식 Producer 정책 차단
  → 단일 옵션 및 필수 비용 매핑
  → Plan Review Gate
  → 일정·장비 조건·POL 정책 검증
  → B13 Fake 단가 응답 검증
  → 정확한 B14/B15 wire 요청
  → Fake 응답/오류 검증 → 내부 결과 + 실제 Spy 기록
```

| 정보 | 출처/실제 필드 | 검증 | 남은 사항 |
|---|---|---|---|
| 제작계획 | ProducerOutput 또는 명시적 RAW fixture | 원본 Schema 또는 독립 schema | 실제 Producer 정책 해결/통합 |
| 선택 | context.selected_option_id | 단일 문자열, 실제 옵션, review.option_id 일치 | 인증된 사람 선택 공급 |
| 인력 | options[].crew/post_production | quantity/days strict int, work_dates와 일정/일수 일치 | 실제 가용성 |
| 장비 | options[].equipment | quantity, rental days, 추가일 covered_work_dates | 실제 대여 계약 확인 |
| 비용 | options[].cost_items[].item_refs | 모든 작업과 1회씩 매핑, 유형/phase/option 일치 | location/other/contingency 등 정책 |
| 단가 | rate_ref + B13 rates | ID/version/kind/unit/as_of/유효기간/KRW/synthetic | 실제 서버 재검증 |
| 정책 | context.evidence_ids | 원본 hash와 정확한 POL allowlist, POL-01 필수 | 공식 corpus/ACL 검증 |
| 검토 | context.review | 프로젝트·계획 ID/버전·옵션·local content hash·합성 사람 기록 | Backend 인증/서명/현재성 |
| 기존 견적 | context.previous_estimate.data | 응답 schema/프로젝트, document_version_id/target_version | 실제 B16/B17 재조회 |
| 결과 | schemas/result.json | schema, MOCK 표기, can_submit_estimate=false | FE/PM 공통 결과 계약 |

필수 비용이 누락되거나 미매핑/중복/타 옵션 참조면 중단한다. Option A/B를 합산하지 않는다. 입력의 bool/float/숫자 문자열을 int로 변환하지 않는다. jsonschema 기본 integer 의미와 Python strict int를 구분하여 2.0도 거부한다. JSON 중복 키·NaN/Infinity를 거부한다.

## 7. Plan Review Gate

local SHA-256 대상은 plan_id, plan_version, 전체 plan(단 project_revision 제외), requirements, email_snapshot, equipment_confirmations다. 선택 옵션은 review.option_id로 별도 일치 검사한다. 계획·스냅샷·이메일·요구사항이 바뀌면 같은 project_revision이어도 hash가 달라져 재검토가 필요하다. 단순 상태 전이로 project_revision만 증가한 경우 동일 내용을 검토한 기록을 무조건 폐기하지 않는다.

review는 테스트 작성자가 정적으로 저장한 Fixture다. runtime에 review 생성/승인 API가 없다. decision=accepted, actor_kind=human_fixture, synthetic=true 및 식별자/hash가 일치해야 한다. AI, 조건부 수락, 다른 프로젝트·옵션·계획의 기록을 거부한다.

해시 알고리즘은 정렬 키의 UTF-8 Python JSON이며 Backend canonical hash/JCS 계약이 아니다. 합성 review_id는 실제 사람의 인증·서명·권한을 증명하지 않는다. 호스트가 최신 context를 공급한다는 내부 경계이며, 실제 Backend가 최신 계획/검토/입력을 원자적으로 확인하는 최종 Gate가 별도로 필요하다.

EST-T15는 변경된 2일 계획·정상 단가·POL·수정사유·기존 견적·장비 연장 확인을 유지하고 review만 V1로 교체한다. B14/B15/B29/승인 0회, 생성 0건, 기존 견적 불변을 assert했다. 같은 입력에서 review만 V2로 바꾼 대조군은 B15 1회 성공한다.

실제 반환 사유: “기존 제작계획 검토가 현재 계획·옵션·요구사항·이메일을 포함하지 않습니다. 촬영일 또는 인력·장비·납품 범위가 변경된 계획은 사람의 재검토가 필요합니다.” 다음 조치: “Producer 계획을 갱신하고 사람의 재검토를 요청하세요.”

## 8. Backend 계약·Mock 경계

B13 `GET /api/v1/rates?as_of=2026-12-02`는 실제 HTTP가 아닌 Fake 호출이다. Backend pricing_date()가 Asia/Seoul의 처리 날짜를 사용함을 확인했다. Mock 고정 시계는 2026-12-02이며 촬영일 12월 6~7일과 별개다. 현재 날짜를 공식 fixture 날짜인 것처럼 조용히 대체하는 운영 fallback은 없다.

B14 body는 items/fee_bps/tax_bps/evidence_ids만. B15는 여기에 expected_target_version/change_reason만 추가한다. 항목에는 rate_id/rate_version/quantity/days만. 추가 필드는 원본 schema로 거부한다. 수정 사유는 1~200자, 공백·NUL 거부. 새 계획·검토·옵션·project revision 필드 및 새로운 B29 규약을 추가하지 않았다.

DemoWriteToken은 값이 고정된 명시적 Mock 표식만 받는다. 실제 인증정보를 사용하지 않고 로그에도 토큰을 쓰지 않는다. Idempotency-Key는 원본 형식/길이 제약을 검사한다. 같은 key/body replay는 같은 응답, 다른 body는 IDEMPOTENCY_CONFLICT, 한 Fake 안의 추가 새 key 쓰기는 상태/버전 오류로 막는다. 영속성·동시성·서버 권한 구현이 아니다.

B14/B15 성공 envelope의 프로젝트/문서/target/버전/hash/pricing_date/currency/fee/tax/금액/status/materialization/meta를 보존한다. 새 버전의 document ID/hash 및 target_version 증가를 검사한다. 승인 상태를 상속하지 않는다.

공식 INVALID_INPUT/VALIDATION_FAILED/STALE_VERSION/INVALID_TRANSITION/IDEMPOTENCY_CONFLICT envelope를 보존한다. Backend core.py의 UNAUTHENTICATED/FORBIDDEN/INTERNAL_ERROR/SERVICE_UNAVAILABLE를 사용한 추가 합성 오류도 중단한다. 타임아웃/연결 실패는 BACKEND_UNAVAILABLE 내부 코드로 중단하며 B14 대체·key 변경·자동 재시도 없음. STALE_VERSION은 B15 1회 뒤 B16/B17 재확인 필요만 안내하고 실제 조회하지 않는다.

`MockBackend`는 정해진 원본/파생 request와 일치할 때만 저장 응답을 반환한다. 금액 산식이 없다. 임의 새 사례는 VALIDATION_FAILED다. 독립 2일 및 대여포함 사례는 별도 derived-responses.json이며 공식 B15 원본을 덮어쓰지 않는다.

## 9. 실제 데모 결과

모든 행은 MOCK / SYNTHETIC이며 금액은 fixture playback이다.

| 시나리오 | 업무 결과 | 실제 B14/B15 | Mock 총액 | 검증 |
|---|---|---|---:|---|
| 최초 RAW 1일 | MOCK_DRAFT_READY | 1 / 0 | 1,936,000 | PASS |
| 공식 B15 원본, 1일 유지 | MOCK_DRAFT_READY | 0 / 1 | 1,936,000 | PASS |
| 하루 추가, 최신 계획 검토·장비 연장 | MOCK_DRAFT_READY | 0 / 1 | 3,872,000 | PASS |
| 변경 후 V1만 검토 | REVIEW_REQUIRED | 0 / 0 | 없음 | PASS |
| 장비 대여 조건 불명확 | REVIEW_REQUIRED | 0 / 0 | 없음 | PASS |
| STALE_VERSION | REVIEW_REQUIRED | 0 / 1, 재시도 0 | 없음 | PASS |

추가 단위 테스트: 인력 2일/장비 1일 요금에 두 촬영일이 명시적으로 포함된 별도 fixture는 독립 일수로 정상 처리. 실제 대여 조건을 추측한 것이 아니다.

공식 B15 회귀는 Adapter 계약 테스트로만 호출하며 Workflow Gate 우회 권한이 아니다. 실제 요청 body/path, 응답 envelope, 상태, key, replay 여부, call counts는 [최종 demo.json](../agent-service/evidence/estimator-20261203T172124606209+0900/demo.json)에 전부 저장했다.

## 10. 테스트와 실행 증거

최종 전체 오프라인 실행: **42 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, 0.509395초. 실행 시각 2026-12-03 17:21:24 KST. 실행 명령/환경/HEAD/각 test verdict/input SHA는 [report.json](../agent-service/evidence/estimator-20261203T172124606209+0900/report.json), 원문 출력은 [unittest.txt](../agent-service/evidence/estimator-20261203T172124606209+0900/unittest.txt).

42는 unittest test method 수다. parameterized subTest의 여러 입력 조합과 원본 7개 schema 검증을 별도 test 수로 부풀리지 않았다. `REVIEW_REQUIRED` 업무 결과가 예상된 중단이면 테스트 판정은 PASS다.

EST-T01~19를 동일 이름에 매핑했다. 추가 검증은 비용 누락/중복/다른 옵션, 요구·일정 불일치, 같은 내용의 revision 변경, 원본 Producer 정책 중단, 금지 도구/실제 transport, 주입문 무실행, idempotency, 잘못된 응답/프로젝트/version/hash, 오류 envelope/권한/서버 장애, timeout, JSON strictness, 정책 파일 변조, 원본 hash 무결성, 단가 적용일, 6개 demo다. 테스트에서 socket.connect를 금지하여 네트워크 연결을 허용하지 않았다.

실제 실행 명령(Worktree 루트):

```powershell
$env:PYTHONIOENCODING='utf-8'
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m unittest discover -s agent-service/tests -p test_estimator.py -v
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' agent-service/verify_estimator.py
```

실제 CLI 실행(agent-service 폴더):

```powershell
& '..\..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m estimator.demo --output 'evidence/estimator-20261203T171936184071+0900/cli-demo.json'
```

CLI exit 0, 6개 PASS. 독립 [cli-demo.json](../agent-service/evidence/estimator-20261203T171936184071+0900/cli-demo.json)을 보존한다. 일반 재현 명령은 Estimator README 참조.

## 11. 문제·해결 및 AI 협업

Codex가 요구사항 조사, 테스트/코드/합성 Fixture 작성 및 문서화를 수행했다. 사용자 지시를 실행 승인으로 사용했으며, 새 운영 정책 승인·팀 합의를 생성하지 않았다. 하위 Agent/외부 메시지 전송은 사용하지 않았다. LLM 제품 호출 모델/프롬프트 결과는 없음. 역할 Prompt는 prompts/estimator_v0.1.md로 문서화했고 실제 실행은 Python이다.

- 첨부 UTF-8 텍스트를 기본 PowerShell encoding으로 읽을 때 한글 깨짐: UTF-8로 다시 읽어 요구사항 확인.
- 큰 reference를 shell 명령 인자로 전달할 때 Windows 길이 제한: Node 파일 API로 분할 보존, 원본 byte hash 검증.
- 일반 shell 네트워크 다운로드 실패: 이미 connector가 제공한 원본 bytes로 로컬 저장, 외부 서버를 호출하는 애플리케이션 코드를 만들지 않음.
- 기본 Python/기존 venv가 sandbox에서 접근되지 않음: 승인된 기존 인터프리터 실행 권한을 사용, 신규 설치 없이 재사용.
- 구현 전 테스트는 estimator.contracts 없음으로 import 실패. 초기 29개 실행에서는 단가 테스트가 선택하지 않은 RATE-P-01을 변조한 오류를 발견: 실제 선택 RATE-P-03 및 독립 Fake로 수정, 29 PASS.
- 추가 38개 실행에서는 요구사항/일정 검증 및 timeout/추가 오류/데모 미구현의 3 failures, 2 errors 확인. 실제 동작을 보완하여 38 PASS. 이후 원본·POL·적용일·manifest 검증을 추가하여 최종 42 PASS.

## 12. 한계와 인계

1. **Producer:** 원본 JSON 및 Option 구조 연결 가능하지만 필수 비용 정책이 pending이므로 실제 결과는 계속 REVIEW_REQUIRED. Backend/Producer 팀이 정책과 필수 비용 매핑을 확정해야 한다. 원본을 자동 정리해 성공시키지 않는다.
2. **PM:** `Estimator(MockBackend()).run(context, idempotency_key=...)`와 result.json을 검토하되 새 G01/G02/API 공통 계약으로 간주하지 않는다. REVIEW_REQUIRED를 사람 검토로 연결하고 실제 인증된 context/검토 레코드 공급과 durable idempotency를 합의해야 한다.
3. **Backend:** 제작계획 저장/검토·견적 연결 방식, 서버 최신성/동시성/ACL, pricing_date 재검증, B16/B17 조회 및 불명확 쓰기 복구 정책을 합의해야 한다. 신규 Production Plan API·DB migration·B29를 구현하지 않았다.
4. **Frontend:** Mock 견적 금액/식별자/검토 사유/장비 질문을 표시할 수 있으나 실제 제출·승인 버튼 권한이나 budget_fit 확정으로 사용하면 안 된다. FE 코드는 변경하지 않았다.
5. **테스트:** 실제 모델·Backend 금액 계산·DB·HTTP·RAG 적재·Producer runtime·FE·동시 실행은 NOT_TESTED. 금액 산술 정확성은 이 Agent가 계산으로 증명하지 않으며 알려진 fixture 응답 일치만 검사한다.
6. **보안:** local hash와 human_fixture 표시는 테스트 신뢰 경계다. 운영 승인 증명/인증 장치가 아니다. SDK/network 부재 및 tool allowlist는 이번 코드 실행 범위의 제한이다.

## 13. Git·문서·완료 상태

모든 추가 파일은 이 Worktree 안에 있다. 기존 tracked 파일 수정 없음. `git diff --stat`가 비어 있는 것은 새 파일들이 untracked이기 때문이며 변경이 없다는 뜻이 아니다. 상세 목록은 [changed-files.json](estimator-changed-files-20261203.json), Git 확인 결과는 [git-status.txt](estimator-git-status-20261203.txt)에 기록한다. commit/push/merge/rebase/deploy 미수행.

| 항목 | 상태 |
|---|---|
| Implementation | OFFLINE IMPLEMENTED — 합성 RAW 흐름; 공식 Producer 정책은 의도적 차단 |
| Offline Test | PASS — 42개 및 6개 CLI 시나리오 |
| Local Documentation | 작성 및 파일 저장 확인 |
| Drive Verification | NOT_TESTED / 업로드 미수행 |
| Backend Integration | NOT_TESTED |
| Producer Integration | REVIEW_REQUIRED / runtime NOT_TESTED |
| Frontend Integration | NOT_TESTED |
| Team Review / 재현 | REVIEW_REQUIRED |

공식 Drive 업로드 예정 폴더: [05_AI_Agent_Automation](https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq). 사용자 지시에 따라 이번에는 로컬 작성까지만 수행했다. CT와 업로드/재조회 후 공식 증거로 연결해야 한다.

기술 문서 절대 경로: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT\docs\P2_AI_Estimator_Agent_기술설계및개발_김형석_20261203_v0.1.md`

개발일지 절대 경로: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT\docs\P2_AI_Estimator_Agent_개발일지_김형석_20261203_v0.1.md`
