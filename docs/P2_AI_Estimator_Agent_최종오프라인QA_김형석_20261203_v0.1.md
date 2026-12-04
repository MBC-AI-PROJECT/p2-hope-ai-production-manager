# Estimator Agent V0.1 — 최종 오프라인 QA 및 Pre-Commit Review

HOPE / 김형석 × Codex / 2026-12-03 KST

**Commit 준비: READY — 검토한 오프라인 스냅샷 기준.** Commit 권한 부여, 운영 준비 또는 전체 DONE이 아니다. 기존 구현을 보존하고 실제 재현 결함 4개만 최소 수정했다. 기존 테스트 42 + 신규 6 = **48 PASS**, CLI **6 PASS**. commit/push/merge/deploy/실제 Backend/DB/RAG 작업은 수행하지 않았다.

## 1. Git 및 작업 환경

- Worktree: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT`
- Branch: `feature/ai-estimator-agent`
- Base 및 HEAD: `290525d572d3b1d772cf35f416984629aa52fec4`
- Backend 기준: `9d59533b344778234f917ec58987f4b2e9a74ad9`, OpenAPI V0.7-candidate.
- 최초 전체 untracked: 49개. staged 변경 0, tracked 변경 0. 모든 구현은 아직 untracked이므로 `git diff --stat`는 비어 있다. **변경이 없는 상태를 의미하지 않는다.**
- 루트 AGENTS.md 재확인, 하위 AGENTS.md 없음. 별도 Worktree 재생성/checkout/merge/rebase 없음.
- 05 역할의 Communication 공통 Worktree, 06, 08을 Git 상태 조회만 했다. 전후 HEAD 동일, Communication status 동일. 06/08 status는 검토 중 달라졌으므로 전체 상태 불변이라고 주장하지 않는다. 해당 폴더의 미커밋 파일을 읽어 복제하거나 편집하지 않았고, 이 작업의 파일 쓰기 범위는 07에 한정된다.
- 최종 상태 원문: [Git 상태](estimator-precommit-git-status-20261203.txt). 최종 전체 untracked 및 ignored 분류: [Commit 파일 목록 CSV](estimator-precommit-files-20261203.csv).

## 2. 49개와 Codex 변경 표시 18개의 차이

이전 작업의 도구 기록과 실제 파일 목록을 대조했다.

| 생성 방식 | 수 | 내역 |
|---|---:|---|
| apply_patch로 작성·편집 | 18 | 제품 Python 5, 테스트 1, requirements/검증 runner 2, Prompt 1, README/계획/기술문서/일지 4, 참고 Markdown 5 |
| Node/Python 저장 및 실행 자동생성 | 31 | 나머지 참고 파일 14, Schema 3, 합성 Fixture 5, 실행 증거 7, 파일목록/Git 상태 2 |
| Git 전체 untracked | **49** | 생성 도구와 관계없이 실제 존재하는 파일 전체 |

패치 도구 집계 18이 사용자가 본 Codex 표시와 일치한다. UI 내부 집계 로직 자체를 조회한 것은 아니지만, **실제 18+31=49개의 작성 경로를 설명할 수 있다.** 빠진 31개가 삭제되었거나 Git이 잘못 센 것이 아니다. `git status --short`의 폴더 축약 표시는 파일 전체 목록과도 다르다. 전체 수는 `git ls-files --others --exclude-standard`로 확인한다.

## 3. 최초 신규 파일 49개의 분류

| 요청 유형 | 수 | Git 권장 |
|---|---:|---|
| 제품 소스코드 — 오프라인 전용 | 5 | 포함 |
| 테스트 | 1 | 포함 |
| 합성 Fixture | 5 | 포함 |
| System Prompt 및 Schema | 4 | 포함 |
| 실행 설정/검증 도구 | 2 | 포함 |
| 기술 문서 및 실행 증거 | 13 | 포함 — 기술문서 6 + 당시 실행 증거 7 |
| 공식 참고 자료 사본/메타데이터 | 19 | 현재 재현 구조에서는 포함, 이유 아래 |
| 임시 파일/캐시 | 0 | 49에는 없음. 별도 ignored cache/log는 제외 |

이번 QA로 추가된 테스트·검증 증거·문서까지 포함한 **전체 경로별 분류와 포함/제외 추천은 CSV를 따른다.** CSV의 stage 권장은 실제 stage/commit을 수행한 기록이 아니다. `git add .` 대신 포함 목록을 검토해 선택적으로 staging해야 한다.

### 참고 자료 중복 저장 검토

19개를 같은 성격으로 취급하지 않는다.

- **실행/계약 검증에 직접 필요한 10개:** producer-source.json, openapi-v0.7.json, estimate-source.json, rates-source.csv, policy-loader-source.txt, POL-01~05.md. 오프라인 재현 시 Drive/다른 branch/Backend 서버 없이 원본 Schema·Fixture·정책 pins를 읽어야 한다. 삭제하면 실행 또는 검증이 깨진다.
- **설계·출처 감사용 7개:** master-plan.md, automation-plan.md, producer-context.md, production-plan-proposal.md, kb-compatibility.md, estimate-write-source.txt, rate-seed-source.txt. 런타임 필수는 아니며 장기적으로 공통 공식 경로/링크로 통합할 수 있다. 현재 manifest 무결성 테스트와 문서가 이 고정 사본을 함께 검증하므로 이번 최소수정 Commit에서는 함께 보존한다. 현재 테스트 의존성을 무시하고 임의 제외하면 테스트가 실패한다.
- **메타데이터 2개:** manifest.json 및 followup-comparison.json. 출처·버전·원본 hash·후속 계약 미채택 기록이므로 포함한다.

현재 AI Base는 빈 구조이며 승인된 공통 reference 패키지가 없다. 같은 파일을 새 권위 자료로 만든 것이 아니라 **기준 버전 스냅샷**을 보존한 것이다. 중복을 영구 유지해야 한다는 결론은 아니다. 후속 팀 합의에서 공통 경로를 정하고 manifest 및 테스트 참조를 같이 바꾸는 별도 정리를 권장한다. 이번 작업에서는 삭제·이동·원본 내용 변경을 하지 않았다.

## 4. 실제 코드 검토 결과

| 검토 항목 | 확인 결과 |
|---|---|
| Agent 금액 계산 | PASS. subtotal/fee/tax/total 산식 없음. 버전 증가·날짜 계산·local review hash는 금융 계산과 별개 |
| 요청과 Mock 응답 대응 | 수정 후 PASS. 전체 body/path 일치, change_reason 포함. 저장된 response 전체 대조. 미지원 입력은 VALIDATION_FAILED |
| 항상 성공하는 테스트 여부 | 아님. 정상·실패·fault injection 실행. 추가 회귀 테스트가 수정 전 실제 실패함. 임의 수량 3의 유효 body도 고정 성공으로 반환하지 않음 |
| Producer Schema 원본 | PASS. 원본 파일 byte hash 불변. 7개 원본 출력 schema 검증 유지 |
| 미확정 예비비/Producer Fee | PASS. 공식 ProducerOutput은 UNRESOLVED_POLICY. 합성 RAW fixture는 별도 source_kind/version, 원본을 정리해 우회하는 함수 없음 |
| 공식 B14/B15 Fixture | PASS. 원본 byte 불변, 공식 B15 1일/1,936,000원/버전2 회귀 유지 |
| OpenAPI | PASS. V0.7-candidate / info.version 0.3 / meta 1.1 유지. 공식 Schema 수정 없음 |
| 미합의 wire 필드 | PASS. plan/review/option/project revision 후보 필드를 schema가 거부 |
| 실제 HTTP/DB/LLM | 실행 경로 없음. 정확한 MockBackend만 허용, allow_network/model 거부. .env 읽기 없음. 테스트 socket.connect 차단 |
| 토큰 | 실제 credential 패턴 발견 없음. MOCK-ONLY-NOT-A-CREDENTIAL은 가짜 상수. API 인증 성공을 검증한 것이 아님 |
| 개인정보 | 공식 기획 사본 두 곳에 수업용 Gmail 주소, 문서에 작성자 실명, 실행 기록에 Windows 계정 경로 있음. 무개인정보라고 주장하지 않음. 실제 고객/회사 기밀 데이터는 발견하지 못함 |

보안 검사는 알려진 key/private-key 패턴 탐지와 코드 수동 검토다. 모든 가능한 비밀정보가 없다는 수학적 증명은 아니다. 원문 작성자 메타데이터를 숨기기 위해 공식 자료를 무단 변조하지 않았다. 공개 배포용 익명화가 필요하면 별도 산출물로 검토해야 하며 이번에는 commit/push 자체를 수행하지 않았다.

## 5. 발견 결함·최소 수정

| ID | 재현된 문제 | 수정 및 회귀 |
|---|---|---|
| QA-01 | B15 사유만 바꿔도 동일 fixture content_hash로 성공 | mock_backend._matching_fixture가 full body를 비교. 미지원 사유는 VALIDATION_FAILED |
| QA-02 | total_krw=1 등 schema-valid 양수 오염을 수락 | validate_saved_response로 매칭된 저장 response 전체 대조. 금액 계산은 추가하지 않음 |
| QA-03 | 다른 중단 사유 또는 잘못된 성공 금액에도 demo PASS | 정확한 reason_code, request/response, 생성 수/금지 호출, 질문/오류 envelope 확인 |
| QA-04 | lone surrogate 이메일 본문에서 UnicodeEncodeError | hash 직렬화의 Unicode/Value 오류를 INVALID_INPUT으로 변환. Mock 호출 전에 중단 |

이번 변경 파일: estimator/mock_backend.py, workflow.py, demo.py; verify_estimator.py의 입력 hash 누락 보완; tests/test_estimator_qa.py 신규; README 및 기존 기술 문서/개발일지에 QA 후속 표시; 신규 QA 문서/파일목록/증거. **기존 test_estimator.py, Schema, Fixture, 공식 reference 원본은 변경하지 않았다.**

검증 runner의 input_sha256는 기존 Python/JSON뿐 아니라 실제 참조하는 정책 Markdown·단가 CSV·Prompt·테스트·runner·requirements까지 기록하도록 보완했다. 증거를 생성한 테스트 코드 자체가 hash 목록에서 빠져 있던 감사 한계를 해결한 것이다.

읽기 전용 독립 검토 Agent가 4개 결함을 실행 재현했고, 수정 후 다시 48개 테스트를 실행하여 오프라인 범위의 추가 blocker가 없음을 보고했다. 이 검토는 팀원의 사람 검토를 대체하지 않는다.

## 6. Plan Review Gate 및 assertion

- `review_hash()`는 plan ID/버전, 전체 계획(단순 project_revision 제외), 요구사항, 이메일 snapshot, 장비 조건을 hash에 결속한다. 선택 옵션은 review.option_id로 별도 일치 검사한다.
- 이메일 추가/본문 변경, 계획/요구 변경은 기존 hash와 불일치한다. 같은 revision이라도 중단된다. revision만 달라지고 내용이 같으면 동일 검토를 무조건 무효화하지 않는 기존 설계 유지.
- `check_review()`는 합성 사람의 accepted 기록과 프로젝트/계획/버전/옵션/hash를 비교한다. runtime에 review 생성 함수/승인 API가 없다. tests의 author_review는 테스트 작성용 helper이며 제품 코드에서 import하지 않는다.
- EST-T15의 assert는 실제 MockBackend.calls를 세어 B14/B15/B29/APPROVAL 0, created=[] 및 previous_estimate 전체 equality를 확인한다. 문서 ID와 내용 모두 포함된다. 최신 review만 바꾼 대조군은 B15 1회 성공하므로 다른 오류 때문에 우연히 차단된 테스트가 아니다.
- EST-T16은 공식 B15 request/response를 deepcopy하여 Adapter 단위 회귀로 확인한다. 정상 Workflow의 Gate 우회 API가 아니다.
- STALE_VERSION assert는 B15 1회, B14 0회, 생성 0, 기존 context 불변, 원본 error envelope 및 B16/B17 재확인 안내를 확인한다. 재시도 루프가 없다.

local review hash는 Backend canonical hash, 인증, 서명, 실제 사람의 승인 증명이 아니다. 신뢰된 호스트가 최신 context를 공급해야 한다는 기존 한계는 유지한다.

## 7. 실제 회귀 실행

| 실행 | 수집/결과 | 시간 |
|---|---|---:|
| 수정 전 전체 | 42 PASS / 0 FAIL / 0 ERROR / 0 SKIP, Demo 6 PASS | 0.529431s |
| 추가 테스트 수정 전 | 6 methods: 1 PASS, 실패 methods 4(8 failure records), ERROR 1 | 0.118s |
| 최소 수정 후 전체 | 48 PASS / 0 FAIL / 0 ERROR / 0 SKIP | 0.643s |
| 독립 재검토 | 48 PASS | 0.536s |
| 최종 저장 실행 17:41:19 KST | **48 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, Demo 6 PASS | **0.566709s** |
| CLI 독립 실행 | exit 0, **6 PASS** | 0.413s (명령 도구 측정) |

실제 명령(Worktree 루트):

```powershell
$env:PYTHONIOENCODING='utf-8'
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m unittest discover -s agent-service/tests -p test_estimator_qa.py -v
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m unittest discover -s agent-service/tests -v
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' agent-service/verify_estimator.py
```

실제 CLI 명령(agent-service 폴더):

```powershell
& '..\..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m estimator.demo --output 'evidence/estimator-20261203T174119421018+0900/cli-demo.json'
```

| CLI 시나리오 | B14 | B15 | 생성 | 결과 |
|---|---:|---:|---:|---|
| 최초 견적 | 1 | 0 | 1 | Mock 1,936,000원 |
| 공식 B15 원본 회귀 | 0 | 1 | 1 | Mock 1,936,000원, version 2 |
| 하루 추가 | 0 | 1 | 1 | Mock 3,872,000원 |
| 재검토 누락 | 0 | 0 | 0 | PRODUCTION_PLAN_REVIEW_REQUIRED |
| 대여 불명확 | 0 | 0 | 0 | EQUIPMENT_REVIEW_REQUIRED |
| 오래된 버전 | 0 | 1 | 0 | STALE_VERSION, 재시도 0 |

모든 행 B29/승인 0회, 기존 견적 불변=true. 금액은 저장 Fixture playback이며 실제 계산 성공이 아니다.

최종 증거: [report.json](../agent-service/evidence/estimator-20261203T174119421018+0900/report.json), [unittest.txt](../agent-service/evidence/estimator-20261203T174119421018+0900/unittest.txt), [demo.json](../agent-service/evidence/estimator-20261203T174119421018+0900/demo.json), [cli-demo.json](../agent-service/evidence/estimator-20261203T174119421018+0900/cli-demo.json). 기록된 모든 input hash와 현재 파일을 대조하여 불일치 0개 확인.

## 8. Commit 포함/제외

**포함:** 제품 Python 5개, 테스트 2개, 합성 fixture 5개, Prompt/Schema 4개, requirements/runner 2개, reference 19개, README·기술문서·일지·계획·QA 보고서·파일 목록, 문서에서 연결하는 초기/수정 전/최종 증거. 전체 정확한 경로는 CSV의 INCLUDE 행이다.

**제외 권장:** .gitignore에 이미 포함된 __pycache__/*.pyc와 debug.log, 이번 조사용 raw baseline snapshot(다른 세션의 상세 status 포함), 최종 증거와 중복인 17:39:53 중간 실행 폴더. 파일은 삭제/이동하지 않고 로컬에 보존했다. CSV의 EXCLUDE 행은 Git에 추가하지 않는다.

초기 문서가 참조하는 17:19/17:21 증거는 과거 결과의 출처이므로 포함한다. 17:33 수정 전 재검증 자료도 QA의 전후 비교를 위해 포함한다. 중간 실행은 한 벌만 제외하며 최종 17:41 증거를 기준으로 한다. 실제 stage/commit 미수행.

## 9. 문서 인계 및 Drive 저장 목록

요청한 기존 문서의 정확한 이름과 절대 경로:

1. 기술설계·개발·검증·인계 보고서
   `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT\docs\P2_AI_Estimator_Agent_기술설계및개발_김형석_20261203_v0.1.md`
2. 개발일지
   `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT\docs\P2_AI_Estimator_Agent_개발일지_김형석_20261203_v0.1.md`
3. 실행 가이드
   `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT\agent-service\estimator\README.md`

공식 [05_AI_Agent_Automation](https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq)에 CT와 저장·재조회할 목록:

- 위 기술 문서, 개발일지, 실행 가이드
- 이 최종 QA 보고서 `P2_AI_Estimator_Agent_최종오프라인QA_김형석_20261203_v0.1.md`
- `estimator-precommit-files-20261203.csv` 및 최종 Git 상태 요약
- 최종 evidence 폴더의 report.json / unittest.txt / demo.json / cli-demo.json
- reference manifest.json(출처·버전·hash 목록). 이미 Drive에 있는 공식 원본 사본 19개를 중복 업로드할 필요는 없음.

Drive 업로드/저장 검증은 이번에 수행하지 않았다. 로컬 저장과 링크 확인만 보고한다.

## 10. 실제 연동 미검증 및 준비 판정

실제 Backend HTTP/DB/금액 산식/동시성/권한, 실제 LLM, Producer runtime, PM·Frontend 통합, RAG 적재, 팀원 재현은 NOT_TESTED. 공식 Producer의 예비비/Producer Fee·필수 비용 매핑 해결과 Backend의 최신 계획·검토 결속 계약이 필요하다.

**READY:** 이번 오프라인 기능과 선택적 Commit 목록에 대한 검토/회귀/문서화가 준비됨. 사용자 지시가 없으므로 Git commit은 하지 않는다. 팀원의 필수 PR 검토 및 Drive 저장은 추후 완료해야 한다. 전체 프로젝트 완료 상태는 계속 **OFFLINE IMPLEMENTED / REVIEW_REQUIRED**다.

## 11. 최종 파일 수 대조

최종 untracked 65개: INCLUDE 61개, EXCLUDE 4개. 별도 ignored 캐시·로그 8개도 EXCLUDE. 전체 73행의 분류·사유는 CSV에 기록했다. 최초 49개 중 수정된 기존 산출물은 코드/runner 4개 및 README/보고서/일지 3개, 합계 7개다. 최종 실행 증거의 입력 파일 SHA-256 38개는 현재 파일과 모두 일치한다.

