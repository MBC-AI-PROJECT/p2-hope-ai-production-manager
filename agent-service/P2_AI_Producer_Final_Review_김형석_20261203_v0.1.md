# Producer Implementation #01 최종 검증 및 인계

2026-12-03 Asia/Seoul · TEAM HOPE · 김형석 × CT × Codex

**최종 상태: REVIEW_REQUIRED.** 고정 기준 Communication 211개 및 Producer 재실행 42개는
모두 PASS. 별도 Communication worktree의 동시 변경을 감지했으므로 전체 코드가
변경되지 않았다는 판정은 할 수 없다. 변경된 최신 Communication 코드의 회귀는 NOT_TESTED.
제품 기능을 추가하거나 기존 제품 코드를 수정하지 않았다. 최종 검증/인계 자료만 추가했다.

## 1. 정확한 파일 목록

Producer repository root:
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`

요청한 8개는 Implementation #01에서 **직접 작성한 파일**이다. 아래는 위 root 기준의
정확한 repository-relative 경로다. 이번 검증에서 8개 모두 시작 해시와 일치했다.
Git HEAD에 없던 파일이므로 현재 모두 신규 untracked(??) 상태이며 tracked 파일 수정은 없다.

| 정확한 경로 | 역할 |
|---|---|
| agent-service/producer_plan_mapper.py | ProducerInput/Output 검증, 순수 SavePlan 매핑, 저장 연결 검증, B29 후보 생성 |
| agent-service/producer_plan_offline.py | 테스트 전용 MockTransport 저장·조회, 허용 경로 제한, 실제 호출/차단 기록 |
| agent-service/tests/test_producer_plan_mapping.py | 정상·오류·권한 경계 자동 테스트 42개 |
| agent-service/verify_producer_plan.py | 원본 대조 및 42개 실행, 사례별 요청/응답/호출 증거 저장 |
| agent-service/PRODUCER_PHASE_B_PLAN_20261203.md | 구현 범위·순서와 Decision Log |
| agent-service/PRODUCER_DEVELOPMENT_LOG_20261203.md | 구현 과정, 문제 해결, 실행 결과 및 인계 일지 |
| agent-service/P2_AI_Producer_Plan_Mapping_김형석_20261203_v0.1.md | 최초 기술 보고서 |
| agent-service/producer_references/README.md | 원본 출처·SHA-256·버전 및 보존 정책 |

8개 외 별도 분류:

- 고정 커밋 원형 재사용 3개: agent-service/communication_agent.py,
  agent-service/agent_runtime.py, agent-service/model_adapter.py.
- 원본 JSON 4개: agent-service/producer_references/producer-original.json,
  preview-expected.json, plan-expected.json, openapi-v0.8-candidate.json.
- 최초 실행 증거: agent-service/evidence/producer-plan-20261203T170521420551+0900/의
  report.json, unittest.txt 및 P00~P06 사례 JSON 7개.
- 이번 추가물: 본 최종 보고서, evidence/final-review-20261203/의 검증 스크립트·로그·보고서,
  evidence/producer-plan-20261203T171732793716+0900/의 Producer 재실행 증거.

따라서 Git 전체 신규 파일 수를 8개라고 표현하지 않는다. 전체 경로는 최종 report의
git_after.status와 security_scan.files에 기록했다.

## 2. 기존 Communication 보존 확인

지정 기준: `1b6b6a7a78b708c55d0826d1711cca659c908c93`.
Producer worktree에 재사용한 Python 3개는 이 커밋과 **bytes/SHA-256 모두 일치**.
Communication 원본을 고치지 않고 임시 디렉터리로 git show 추출하여 테스트했다.
검증 snapshot의 모든 입력 파일은 테스트 전후 해시가 동일했다.

별도 원본 worktree:
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\p2-hope-ai-production-manager`

현재 HEAD `9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4`.
17:16:49 KST 검사 시작에는 clean이었으나, 실행 후 비교한 72개 파일 중 다음 2개가 달라졌다.

- `agent-service/agent_service.py`
- `agent-service/backend_adapter.py`

동시에 아래 신규 미추적 파일도 관측했다.

- `agent-service/COMMUNICATION_REAL_TEST_BACKEND_2026-12-03.md`
- `agent-service/test_backend_policy.py`
- `agent-service/tests/test_test_backend_policy.py`

이 검증의 쓰기 대상은 Producer worktree와 임시 snapshot뿐이다. 별도 Communication
worktree에는 쓰지 않았다. 변경 주체는 확인하지 못했으며 동시 작업으로 관측된 사실만 기록한다.
변경물을 되돌리거나 덮어쓰지 않았다. 전후 해시는 report.communication_worktree_unchanged에 있다.
최초 보존 검사 assertion 실패(exit1)는 원본 report.json에 그대로 보존했다.
추가 검증은 별도 completed/report.json에 저장하고 REVIEW_REQUIRED로 판정했다.

## 3. Group A 요청·저장·조회·견적 경계

최초 실행과 이번 42개 재실행의 사례별 JSON을 모두 읽었다. SavePlan 전체를 공식
case.request와 비교하고 POST body, 저장 receipt, detail 결과 및 경로를 교차 검사했다.

| Case | Producer decision | SavePlan Schema/요청 일치 | Mock 저장/조회 | 견적 경계 | B29 | B14 | 사람 검토 생성 |
|---|---|---|---|---|---:|---:|---:|
| P00-BASE | REVIEW | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |
| P01-NORMAL | GO | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |
| P02-MISSING | REVIEW | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |
| P03-NO-EVIDENCE | REVIEW | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |
| P04-SCHEDULE | REVIEW | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |
| P05-BUDGET | REVIEW | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |
| P06-RISK | NO-GO | PASS/PASS | PASS/PASS | REVIEW_REQUIRED | 0 | 0 | 0 |

각 사례의 실제 calls 배열은 다음 두 요청뿐이다.

1. POST `/api/v1/projects/{project_id}/production-plans`
2. GET `/api/v1/production-plans/{save_response.data.plan_version_id}`

저장된 forbidden_calls 숫자를 믿는 방식이 아니라 **method/path 배열에서 다시 계산**했다.
최초 calls 전체는 final report.group_a_audit, 재실행 검사 결과는 fresh_call_ledger_audit에 있다.
원본 결과/registry 및 can_submit_estimate=false 유지. P01 GO는 사람 승인으로 취급하지 않는다.
Mock 응답은 LOCAL_SYNTHETIC_TEST_DOUBLE이며 로컬 지문 hash를 실제 Backend hash로 주장하지 않는다.
DB 저장·Backend 자격 판정 성공을 의미하지 않는다.

## 4. 별도 합성 정상 사례 연결

| 항목 | 관측값/연결 |
|---|---|
| project_id | PRJ-003 |
| save → detail → review → B29 candidate의 plan_version_id | 모두 PLANV-EXAMPLE |
| 외부 review.response.data.review_id → detail.review.review_id → candidate.plan_review_id | 모두 PLANREV-EXAMPLE |
| 선택 옵션 / 사람 결정 | A / accepted |
| content_hash | f7f41786218326c8f3fb1f9a6da5b454ac6ec15681c83bce59a9c4401790abfb |
| 공식 transition_request와 비교 | 전체 구조/값 일치 |
| 실제 실행 | Mock 저장1, Mock 상세조회1, B29/B14/검토생성0 |

후보:

```json
{"expected_revision":1,"to_status":"estimating","reason":"Synthetic review verified","plan_version_id":"PLANV-EXAMPLE","plan_review_id":"PLANREV-EXAMPLE"}
```

검토는 공식 Fixture의 외부 입력이며 Agent가 검토 요청/승인/ID를 생성하지 않았다.
ReviewReceipt에 없는 project/hash는 detail 및 저장 receipt와 연결해 확인했다.
최신 버전은 명시적인 합성 호스트 관측 입력이며 실제 최신 서버 조회는 NOT_TESTED다.
해당 입력이 없거나 다르면 후보 생성을 차단한다.

## 5. ID·승인·오류 차단 결과

다음은 최초 결과에만 의존하지 않고 이번 42개 재실행에서도 PASS를 확인했다.

| 검사 | 실제 테스트/관측 |
|---|---|
| ID 하드코딩 방지 | test_response_ids_are_extracted_not_hardcoded: PLANV-ALTERNATE/PLANREV-ALTERNATE 응답 ID가 후보에 반영 |
| 승인 우회 차단 | 검토 없음, rejected, GO만 존재, 저장 검토 없음, review_id 누락/오연결 모두 차단 |
| 버전/프로젝트 연결 | 다른 project, plan_version/plan_id/hash/snapshot/revision/latest 불일치, input_current=false 차단 |
| 미확인 정보 | 최신 버전 입력 없음, 필수 hash 누락 차단 |
| 옵션/비용 | 선택 Option A 없음 및 unresolved 정책을 일관된 save/detail에 넣어도 차단 |
| 원본 보호 | can_submit_estimate 변조, source registry 치환, 가짜 evidence ID, Mock 근거 승격 차단 |
| native와 합성 분리 | native GO를 synthetic candidate 경로로 넘기면 차단 |
| 실행 경계 | 검토/B29/B14 요청 3건은 blocked 기록만 남고 MockTransport 호출0; 외부 transport 주입 차단 |
| 구조 검증 | 추가 필드, 엄격 정수 위반, 외부 schema 참조 차단 |

이는 오프라인 구조·연결·실행 경계 테스트이며 실제 인증/Backend 권한/근거 진위를 보증하지 않는다.

## 6. 테스트 결과 구분과 실행 방법

| 구분 | 결과 | 시간 | exit |
|---|---|---|---:|
| 기존 Implementation #01 | 42 PASS / FAIL0 / ERROR0 / SKIP0 | 전체4.934742초 | 0 |
| 이번 Producer 동일 suite 재실행 | 42 PASS / FAIL0 / ERROR0 / SKIP0 | 전체5.421908초 | 0 |
| 이번 Communication 고정 커밋 회귀 | 211 PASS / FAIL0 / ERROR0 / SKIP0 | unittest38.068초, discovery 포함40.103366초 | 0 |
| 최초 최종 감사 | 테스트 후 동시 변경 보존 assertion 실패 | 48.963389초 | 1 |
| 후속 감사 완료 | 파일/Fixture/호출/보안 검사 완료, 동시 변경 REVIEW_REQUIRED 유지 | report 참조 | 0 |

42 재실행을 신규42개 테스트로 합산하지 않는다. Communication 211개도 이번 새로 만든 테스트가 아니다.
기존 18개 test_*.py 파일을 원문 그대로 실행했다. 현재 미커밋 Communication 변경 코드는 대상이 아니다.
Producer 신규 기능/테스트 변경 없음.

root에서 실행한 명령:

```powershell
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -B agent-service/evidence/final-review-20261203/review.py
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -B agent-service/evidence/final-review-20261203/finish_review.py
```

review.py는 임시 snapshot을 만들고 기존 unittest discover를 호출한다. 실제 하위 명령·파일 manifest는
report.communication_regression.command 및 communication-source-manifest.json에 기록했다.
실행 후 임시 snapshot은 제거되며, 원문은 고정 commit으로 재현 가능하다.
현재 경로의 증거를 보존해야 하므로 재현자는 이 감사 스크립트들을 새 evidence 폴더에 복사해 실행한다.
제품 재검증만은 agent-service에서 `python -B verify_producer_plan.py`를 사용하면 새 timestamp 증거가 생성된다.

네트워크/DB audit guard를 하위 Python에도 적용했고 인증 환경변수를 상속하지 않았다.
guard 로드 8개 프로세스, 외부 연결/DB import 차단 이벤트0.
Windows asyncio 내부 wakeup용 socketpair 196건은 내부 프로세스 통신이며 Backend/LLM 요청이 아니다.
일부 기존 테스트의 live/approve 문자열은 Stub·Mock 또는 미승인 차단 검사이며 유료 LIVE 실행이 아니다.

## 7. Schema/Fixture·Git·보안

공식 JSON 4개는 최초 확보 해시와 모두 일치한다. embedded Schema 포함 bytes 보존.
재실행의 references/reused_modules/source_hashes도 최초 report와 동일하다.
Backend V0.8 원본 계약의 구조 대조 역시 Producer 실행기에서 다시 PASS.
최초/재실행 schema/version 및 원본 출처는 기존 기술 보고서와 producer_references/README.md 참조.

Producer branch: `feature/ai-producer-agent`
Producer HEAD: `290525d572d3b1d772cf35f416984629aa52fec4`
tracked diff 없음, staged diff 없음. 변경/신규 파일은 agent-service 내 untracked 파일뿐이다.
`git diff --check` exit0. 이 명령은 untracked 본문 전체를 검사한다는 뜻이 아니며
별도 보안 스캔은 실제 agent-service 파일을 읽어 수행했다.

보안 검사: Python/Markdown/JSON/JSONL/TXT 파일43개 대상으로 API key 형식,
개인키 PEM, AWS access key, JWT, 자격증명 포함 DB URL 패턴 검사. 탐지0.
.env/credentials.json/token.json/개인키/로컬 DB 파일 탐지0.
발견값 원문을 출력하지 않고 경로·행·규칙만 기록하도록 구현했다.
범용 비밀정보 부재의 수학적 증명은 아니며 기존 테스트의 placeholder는 실제 credential이 아니다.
검사 파일별 SHA-256은 report.security_scan.files에 있다.

## 8. 정확한 저장 경로와 남은 인계

원 기술 보고서:
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT\agent-service\P2_AI_Producer_Plan_Mapping_김형석_20261203_v0.1.md`

최종 검증 보고서(본 문서):
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT\agent-service\P2_AI_Producer_Final_Review_김형석_20261203_v0.1.md`

최종 report.json:
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT\agent-service\evidence\final-review-20261203\completed\report.json`

Producer 재실행 report.json:
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT\agent-service\evidence\producer-plan-20261203T171732793716+0900\report.json`

최초 42개 report.json:
`C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT\agent-service\evidence\producer-plan-20261203T170521420551+0900\report.json`

Communication 실행 로그: evidence/final-review-20261203/communication-unittest.txt.
각 테스트 결과: 같은 폴더 communication-tests.json.
최초 중단 감사는 같은 폴더 report.json에 보존했으며 completed/report.json과 구분한다.

남은 사항: Communication 동시 변경 담당자 확인과 해당 변경의 별도 회귀,
팀원 재현/검토, 공식 Drive 저장(이번 미실행), 승인 후 Git 통합.
현재 결과를 실제 Backend/DB/LLM 통합이나 최신 Communication 미커밋 변경 검증으로 확대하지 않는다.
commit/push/PR/merge/배포/실제 외부 서비스 호출은 실행하지 않았다.
최종 보고 후 작업 중단. 다음 기능 개발을 시작하지 않는다.

## 9. 당일 추가 검증 일지

- 사용자 Final Review 10개 항목에 따라 기능 구현 없이 검증·인계 자료 작성.
- 고정 원본 기준 회귀/호출 기록/ID 추출/변조 차단 검사 모두 PASS 확인.
- 최종 보존 assertion이 별도 worktree의 동시 수정으로 실패한 사실을 보존하고 원인 구분.
- 제품 코드를 수정하거나 기대값을 바꾸지 않고 남은 검사를 별도 증거로 완료.
- AI 작성·검토 보조: Codex. 사람 최종 검토/승인 대기. 전체 상태 REVIEW_REQUIRED.
