# STEP02-C.1 최종 로컬 보고서

2026-12-07 · HOPE · 김형석 · HUMAN × CT × CODEX · AI-05.
**내부 합성 Review Lifecycle 구현·검증 PASS / 사용자·CT 검토 REVIEW_REQUIRED.**
전체 프로젝트 DONE, 운영 승인, STEP02-C 나머지 Workflow 완료를 뜻하지 않는다.

## 1. 두 문제의 원인

A: Journal.commit은 analyze idempotency만 처리하며 HumanReviewRecord 저장소가 없다.
같은 업무 입력이면 원래 pending 분석을 duplicate로 반환하므로 나중에 온 Review가 반영될 수 없었다.
B: 같은 event의 새 분석에서 실제 ReviewBinding을 비교하지 않고 review_id/matched/accepted 표시의
존재로 NEG_STALE_REVIEW를 반환했다. 유효한 새 Review와 과거 Review 재사용을 구별하지 못했다.
기존 보수적 방어를 제거하지 않고 별도 Operation을 추가했다.

## 2. 계약 보완 및 Operation 분리

[Addendum V0.1](NEGOTIATOR_REVIEW_JOURNAL_CONTRACT_ADDENDUM_V0.1.md)에 별도 내부 계약을 작성했다.
Analysis는 기존 request_hash·멱등성·원본 불변성 유지, Review는 별도 identity/key 및 receipt,
current_state는 분석과 Review를 별도 projection으로 반환한다. Backend API/V0.2 Schema/원문 변경 없음.
legacy commit은 그대로 사용 가능하지만 새 Review 저장을 수행하는 API가 아니다.

## 3. Review Lifecycle

전체 Trace·Project/Revision·Context·Binding/hash·subject hash·Review ID/version·reviewer/decision·현재성을 검증한다.
accepted는 기존 review_matches까지 검사한다. 외부 합성 fixture hash allowlist 없이 accepted를 저장하지 않는다.
제품 코드는 Review를 발급하지 않는다. pending 이후 다음 version/새 ID는 append-only,
최종 accepted/rejected 변경·철회는 정책 부재로 REVIEW_REQUIRED다.
현재성은 합성 snapshot 범위이며 실제 Backend의 현재 상태를 인증하지 않는다.

## 4. Journal 및 Schema

기존 Journal에 내부 _commit 확장 연결과 commit 후 응답 손실 구분을 추가했다.
ReviewJournal에 SQL 보조 테이블 6개와 append-only·관찰 trigger를 추가했다.
분석 저장 순서 기록은 구버전 writer의 INSERT도 추적한다. current 포인터의 역행을 검출한다.
BEGIN IMMEDIATE 아래 CAS·최신성·Review INSERT를 직렬화한다.
SQL UPDATE/DELETE/REPLACE 차단, payload/receipt/metadata hash 검증, FK/UNIQUE를 적용했다.
자세한 정의·migration 순서는 [Migration 문서](step02c1_migration.md)에 있다.

## 5. 기존 데이터 호환성

R18에서 기존 DDL로 만든 DB의 7개 기존 테이블 모든 행을 migration 전후 비교해 동일함을 확인했다.
반복 migration과 foreign_key_check도 통과했다. S09에서 migration 실패 rollback을 확인했다.
legacy 분석의 Context/승인 metadata를 추정해 채우지 않는다. 원본 조회·재시도는 유지하고
현재성 근거가 없는 legacy DB의 current query/Review는 중단한다. 실운영 DB에는 적용하지 않았다.

## 6. 실제 시험

| 구분 | 실행 | PASS | FAIL | ERROR | SKIP |
|---|---:|---:|---:|---:|---:|
| Foundation | 95 | 95 | 0 | 0 | 0 |
| Negotiation Engine | 32 | 32 | 0 | 0 | 0 |
| JCS | 19 | 19 | 0 | 0 | 0 |
| R01~R18 | 18 | 18 | 0 | 0 | 0 |
| S01~S22 추가 안전성 | 22 | 22 | 0 | 0 | 0 |
| 합계 | 186 | 186 | 0 | 0 | 0 |

전체 discovery 별도 재실행 167/167 PASS, pip check PASS, 최종 실행 종료 코드 0.
R01~R18 개별 설명과 R15의 Builder 범위 제한은 [QA 추적표](step02c1_qa_traceability.md)를 따른다.
개별 test_id·출력·시각·소요시간은 [신규 실제 증거](../evidence/step02c1_results_20261207.json)에 저장했다.
기존 12월 4일 evidence와 개발 전 재개 검증을 덮어쓰지 않았다.

## 7. 문제 해결 재현

[새 Operation 재현 증거](../evidence/step02c1_reproduction_20261207_v2.json):
- A: 최초 분석 committed → 동일 Context Review committed → current accepted_for_analysis. 원분석 불변 true.
- B: 새 Context 분석 committed → 정확히 결합된 새 Review committed → current accepted_for_analysis.
- 과거 분석 재시도 duplicate 후 current는 AN1-2 유지.
- 다른 Review에 같은 key를 사용하면 NEG_REVIEW_IDEMPOTENCY_CONFLICT. 새 key에서는 정상 저장.
- 결과 analyses=2, reviews=2, handoffs=0. 권한 플래그 세 개 모두 false.

최초 추가 재현 파일 step02c1_reproduction_20261207.json은 두 다른 Review에 같은 key를 사용해
B가 정상 충돌한 진단 기록이다. 이를 성공 증거로 쓰지 않고 보존했다. v2에서 충돌 코드와
올바른 새 key의 성공 경로를 모두 assert했다. 최초 scope 문자열의 콘솔 인코딩 손실도 v2와 이 설명으로 구분한다.
기존 check_step02c_preflight.py의 legacy 재현은 여전히 duplicate/NEG_STALE_REVIEW다.
이는 방어 삭제가 아니라 새 분리 Operation으로 문제를 해결했기 때문이다.

## 8. 실제 변경 파일

기존 파일 수정 4개:
- src/negotiator/journal.py
- README.md
- ../README.md
- ../CHANGES.md

신규 파일(본 디렉터리의 상위 negotiator 기준):
- src/negotiator/review_binding.py
- src/negotiator/review_journal.py
- tests/test_review_lifecycle.py
- tools/run_review_lifecycle_tests.py
- docs/NEGOTIATOR_REVIEW_JOURNAL_CONTRACT_ADDENDUM_V0.1.md
- docs/step02c1_technical_design.md
- docs/step02c1_migration.md
- docs/step02c1_qa_traceability.md
- docs/step02c1_daily_log.md
- docs/step02c1_final_report.md
- evidence/step02c1_baseline.json
- evidence/step02c1_results_20261207.json
- evidence/step02c1_reproduction_20261207.json
- evidence/step02c1_reproduction_20261207_v2.json
- evidence/step02c1_final_preservation_20261207.json

최종 보존 증거에는 실제 변경 목록과 기존 파일 Hash 비교를 기록한다.
기존 테스트·Schema·reference·SOURCE_HANDOVER·기존 evidence·requirements는 변경하지 않는다.

## 9. 실행 및 인계

Worktree 루트 PowerShell:

```powershell
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_review_lifecycle_tests.py
```

기본 명령은 시각을 붙인 새 evidence 파일을 만든다. --output으로 기존 파일을 지정하면 중단한다.
기본 sandbox의 Python 접근 제한 시 이 실행에만 기존 방식의 제한적 권한 요청을 사용한다.
패키지 설치·환경/Windows 권한 변경은 없다. 테스트용 DB는 .local 임시 디렉터리에서 실행한다.
공식 개발일지를 읽었지만 이번 결과를 Drive에 저장하지 않았다. GitHub 코드 참조 생성·팀 재현은 미완료다.

## 10. 검토 판단과 남은 Blocker

독립 읽기 전용 코드 검토의 Important 4종을 실제 RED→GREEN으로 수정했다.
Minor 문서 불일치도 정정했다. 후속 독립 재검토나 팀 승인을 받았다고 주장하지 않는다.
구현 판단: legacy API와 새 Review API 분리, 보수적 합성 최신성, fixture hash allowlist,
Handoff 비생성. 장단점과 한계는 Addendum·기술 설계·개발일지에 기록했다.

MASTER V0.3의 65자리 감사 Hash와 운영 TrustAnchor 승인 미확보는 REVIEW_REQUIRED다.
전체 Workflow/CLI/최종 Handoff Builder/Mock PM 전달/전체 NEG QA/실제 사용자 인증은 NOT_TESTED.
legacy DB의 최신성 재등록 정책, 기존 복수 pagination·run_context_id 해석도 검토가 필요하다.
SOURCE_HANDOVER 최초 추출 지시서의 첨부 원본 바이트 동일성은 기존 NOT_TESTED를 유지한다.

**STEP02-C 나머지 작업은 사용자·CT가 이번 내부 계약과 시험 결과를 검토한 뒤 별도 지시할 수 있다.**
현재 자동 재개하지 않는다. STEP03·다른 Agent/Backend/Live LLM 호출·Git 작업을 수행하지 않았고 여기서 중단한다.
