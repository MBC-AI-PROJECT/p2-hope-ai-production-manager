# Journal V0.2 — STEP02-A 독립 저장 기반

최종 통합 실행은 Foundation 95/95 PASS, 그중 Journal 21/21 PASS다.
현재 테스트는 src 경로를 직접 등록하므로 별도 PYTHONPATH 설정 없이 상위 README 명령으로 재현한다.
아래 중간 실패·성공 기록은 개발 이력이며 최종 결과를 대체하지 않는다.

2026-12-04, 구현 범위: `journal.py`, `test_journal.py`. 원문 근거는
`SOURCE_HANDOVER_20261204/01_NEGOTIATOR_DESIGN_V0.2.md` 5·10·12절이다.
원문과 기존 Agent, Backend DB, 공유 API 및 환경 설정은 변경하지 않는다.

## 목적 및 경계

합성 후보 Output과 Mock PM Handoff를 독립 SQLite 파일에 원자적으로 저장한다.
분류·협상안·Handoff 생성 업무, 실제 승인, Agent 실행, 외부 발송 기능은 없다.
테스트의 Output/Handoff는 저장 경계를 시험하는 합성 데이터이며 협상 분석의
정확성이나 사람 승인, Backend 연동 성공을 뜻하지 않는다.

Journal 호출 이전에 Context Validator가 원문·Manifest·TrustAnchor를 검증해야 한다.
Journal 단독 호출은 그 검증이나 인증을 대신하지 않는다. `run_context`는 호출자가
전달한 로컬 실행 등록 정보이며 실제 Backend 권한의 증거가 아니다.
`input.run_context_id == trace.run_id` 관계를 검사한다.

## API

```python
journal = Journal(path, busy_timeout_ms=250)
receipt = journal.commit(input_value, run_context, candidate_output,
                         attempt_id="attempt-1", diagnostic_id="diagnostic-1")
```

생성자는 기존 부모 디렉터리에 DB를 초기화하며 파일/권한 실패는 예외로 반환한다.
호출자는 생성자 실패에도 정상 Handoff를 전달해서는 안 된다.
candidate_output은 내부 저장 후보이며 외부 Output이 아니다. 후보는
`durability=not_committed`와 Handoff를 함께 가질 수 있지만 그 형태로 반환되지 않는다.
V0.2 Output Schema가 미확정 Handoff 반환을 금지하므로, 메모리 복사본을 committed
형태로 사전검증하고 실제 DB commit 성공 후에만 정상 Output으로 반환한다.
`commit`의 반환은 `CommitResult(status, result, error_code, original_analysis_id)`다.

- `committed`: DB commit 확인 후에만 `result.durability=committed`를 반환한다.
- `duplicate`: 저장된 원결과의 업무 내용을 재사용한다. 새 Trace와 diagnostic ID,
  `outcome=DUPLICATE`, `handoff=null`, 원래 세 실행 ID provenance를 반환한다.
  원래 Analysis JSON을 수정하지 않는다.
- `blocked`: 정상 Output과 구별되는 최소 진단 envelope다. `outcome=BLOCKED`,
  `trace=null`, `handoff=null`, `durability=not_committed`, `error_code`만 포함한다.
  이 envelope는 V0.2 Output으로 가장하지 않는다. 실패 시 로그 저장을 주장하지 않는다.

`get_counts()`와 `get_analysis(analysis_id)`는 테스트/검토용 읽기 API다.
Handoff는 항상 `not_dispatched`, 모든 실행 권한은 false다.

## 원자성과 관계 무결성

`BEGIN IMMEDIATE` 안에서 ID·멱등 key·Event·source message를 재확인한 후
Run, Event, Idempotency, Analysis, Handoff, Attempt를 함께 기록한다.
SQLite `foreign_keys=ON`, `synchronous=FULL`, 유한 `busy_timeout`을 사용한다.
일반 rollback journal을 사용하므로 기존 DB의 journal mode를 바꾸지 않는다.
commit 전 오류는 전체 rollback이며 정상 Handoff는 반환하지 않는다.
commit 후 응답 전 프로세스 종료는 저장된 분석을 다음 시도에서 찾아 중복 처리한다.

SQL `PRIMARY KEY`/`UNIQUE`/`NOT NULL`/`CHECK`/`FOREIGN KEY`와 입력 JSON Schema
검증을 함께 적용한다. JSON에 포함되는 필드는 진입 경계에서 엄격하게 검사한다.
RunRecord는 JSON payload와 별도 검색 열에 보관하고, Analysis의 Trace는 result 안에
동일하게 보관한다. event_aliases는 동일 source message의 여러 Event ID를 단일
Event에 연결하는 내부 보조 표다. 이것은 Backend 스키마 변경이 아니다.

실패 시도는 정상 트랜잭션과 함께 저장하지 않는다. 특히 저장 실패 시 Attempt
기록까지 성공했다고 주장하지 않는다. 정상·중복 시도만 원자적으로 기록한다.

## 멱등성 및 재분석

동일 key의 request_hash가 다르면 `NEG_IDEMPOTENCY_CONFLICT`다.
request_hash는 canonical 모듈의 고정 제외 규칙을 사용한다. `as_of`는 유지한다.
Run/request/analysis ID는 다른 실행 조합이나 요청으로 재사용할 수 없다.

동일 Event 또는 동일 source message에 대해 context/manifest/rules/prompt/as_of,
baseline, 변경 후보를 포함한 검토 대상이 같으면 다른 key여도 기존 분석으로 연결한다.
서로 다른 메일은 본문이 같아도 동일 처리하지 않는다. Event가 같은데 원본 응답이
바뀌면 `NEG_EVENT_CONFLICT`다. 동일 message의 별도 Event ID 재투입도 중복 처리한다.
원본 응답 fingerprint는 불변 메시지 필드만 포함한다. Evidence/참조 Hash 변화는
검토 대상 변화로 처리하여 새 근거에 대한 정당한 재분석을 허용한다.
동일 실행/Attempt ID까지 같은 정확한 재시도도 저장된 결과를 복구한다.

Context 등 검토 대상이 달라지면 새 Analysis/Handoff를 저장할 수 있고 원래 이력을
보존한다. 이러한 재분석에는 과거 Review를 재사용하지 못하도록 보수적으로
review_id/matched/accepted_for_analysis가 포함된 후보를 `NEG_STALE_REVIEW`로
차단한다. 새 Review의 완전한 Binding 검증·재사용 경로는 STEP02-A 범위에 없다.

내부 fingerprint와 subject/business key는 고정 `record` purpose 안에 `domain`
필드를 두어 분리한다. result는 `result` purpose를 사용한다. Backend content_hash와
혼용하지 않는다. DB의 event_pk는 로컬 Handoff business key의 식별자일 뿐 외부 ID가 아니다.

## 실제 검증 기록

전용 기존 Python을 `-B`로 실행한다. 설치나 가상환경 재생성은 수행하지 않는다.
임시 SQLite 파일은 `negotiator/.local` 하위 TemporaryDirectory에만 생성하고
각 시험 후 정리한다. 소스/원문/Backend DB에는 연결하지 않는다.

```powershell
& agent-service/.venv/Scripts/python.exe -B -m unittest discover -s agent-service/negotiator/tests -p test_journal.py -v
```

TDD RED: Journal 모듈 구현 전 10개 시험을 실제 실행했다. 10 FAIL이며
`Journal implementation required` assertion으로 구현 부재를 확인했다.
GREEN 결과는 통합 실행 후 아래에 기록한다.

실제 GREEN: Journal 17/17 PASS. 최초 통합에서는 미확정 후보를 외부 Output으로
검증하여 13개 시험이 실패했고, 내부 후보 검증 경계를 수정했다. 이후 실행 ID
재사용 fixture의 run_context_id도 일치시켰다. 정확한 재시도 시험은 별도 RED 1개를
확인한 뒤 동일 Attempt의 같은 요청은 복구하도록 수정해 GREEN을 확인했다.

전체 시험 첫 실행은 69개 중 68 PASS/1 ERROR였다. `test_canonical`의 src import
경로가 설정되지 않은 `ModuleNotFoundError`였으며 Journal 17개는 모두 PASS였다.
전체 재현 시 프로세스 한정 `$env:PYTHONPATH='agent-service/negotiator/src'`를 사용한다.
해당 경로를 지정한 전체 재실행은 78/78 PASS, 3.427초였다.
규칙 버전은 현 Schema가 V0.2 상수로 제한한다. 내부 subject key에 rules/prompt가
포함되지만 미승인 V0.3 등으로 변경한 실행은 허용하지 않으며 NOT_TESTED다.

독립 검토 후 보강: Handoff 자기순환·상호순환·누락 Step 참조·중복 Step ID를
저장 전에 차단한다. Output diagnostic_id와 Attempt의 diagnostic_id 일치를 검사한다.
중복 재생과 `get_analysis`는 저장 Output Schema와 result_hash를 다시 계산·검증하고,
Run 실행 ID, Event 별칭, provenance, Handoff payload 및 ID 관계도 대조한다.
저장 결과가 변조되면 `NEG_JOURNAL_INTEGRITY`로 차단하고 변조 내용을 반환하지 않는다.
`get_analysis` 무결성 실패는 예외이며 결과를 전달하지 않는다.

이 보강은 4개 시험 메서드(그래프 4 subcase 포함)를 먼저 추가해 RED 8 failures를
실제 확인한 뒤 구현했다. GREEN 21/21 PASS, 2.555초.
Hash와 DB 전체를 함께 변경하는 공격에 대한 외부 인증 저장소는 아니며,
Journal Hash를 TrustAnchor나 실제 권한 증명으로 간주하지 않는다.
보강 직후 동시 작업 중 전체 실행은 93개 중 Context/Foundation 27 ERROR였다.
당시 `context_validator.py:252`의 message 분기에서 미정의 observation을 참조한
`UnboundLocalError`가 원인이었고 Journal 21개는 PASS였다. 소유 담당자에게 전달했다.
최종 전체 결과는 상위 작업자의 통합 QA 기록을 따른다.

시험 범위: 재시작, 동일 key 반복/충돌, source-message 별칭, 같은 본문의 별도
메일, Event 원본 충돌, Context 재분석 및 기존 이력 보존, Review 재사용 차단,
RunContext 및 ID 재사용 충돌, JSON Schema 실패, 실제 SQLite FK 제약,
저장 오류 rollback, 유한 busy timeout, 두 subprocess 경쟁, commit 직전/직후
`os._exit(73)`에 의한 실제 프로세스 중단과 재실행이다.

실제 crash는 테스트가 `_checkpoint` 수명주기 관찰 지점을 교체해 발생시킨다.
정상 코드에는 프로세스 종료, 테스트용 장애 환경 변수, 외부 호출이 없다.
프로세스 강제 종료는 시험했지만 OS 전원 상실/물리 디스크 오류는 NOT_TESTED다.

## 완료 범위

공식 Google Drive 저장, GitHub commit/push, 팀 검토·재현은 수행하지 않았다.
이 문서는 로컬 구현/QA 인계 기록이며 전체 프로젝트 DONE 판정이 아니다.
