# Finance Agent 최종 통합 개발 보고서

2026-12-07 / TEAM HOPE / 김형석 / HUMAN × CT × CODEX / P0 / STEP 05

독립 결정적 Offline 구현, 공식 QA 73개 및 Demo A~H·추가 3개 검증을 완료하고 P0 기능 개발 Freeze를 적용한다. 실제 Backend 또는 Multi-Agent Integration 성공, 전체 프로젝트 DONE은 아니다. STEP 06 Git Commit 및 팀원 재현은 사용자 승인 대기다.

## 업무 목적과 책임

영상 제작은 계약 총액과 선금 조건 검토, 입금 확인, 납품 수락, 잔금 청구, 추가 입금에 따른 문서 개정, 지급 배분 검토, 미수금·종료 조건 확인이 연결된다. Finance는 근거의 누락·충돌을 찾고 사람에게 검토 후보를 제공한다. Backend가 금액과 문서 버전의 권위 원본이며 사람이 승인한다. AI는 청구액 확정, 실제 Invoice 발행·발송, 입금 등록·확인·배분, 프로젝트 종료를 수행하지 않는다.

## 개발 과정과 의사결정

| 단계 | 사실·결정·근거 |
|---|---|
| STEP00 | 사용자 제공 감사 기준과 로컬 Workspace 분리 원칙을 적용했다. 과거 모든 감사 명령을 이번에 재실행한 것은 아니다. |
| STEP01 | V0.1 설계를 보존하고 V0.2 정정을 적용했다. target_id는 논리 식별자, B32/B33/B18/B34 path는 document_version_id, expected_target_version은 같은 tuple의 버전이다. 공식 Correction Report와 SOURCE_REGISTER 참조. |
| STEP02-A | Finance 경로에 있던 문서 6개를 보존 폴더로 이동한 기존 결과를 이어받았다. 이번에는 보존 Hash 6/6을 재검증했다. Branch/HEAD는 승인된 Base다. |
| STEP02-B | EZ 기반 환경 재사용과 Windows 설치 충돌을 피하기 위해 사용자가 NuGet 독립 환경을 승인했다. 기존 EXE·Authenticode/OpenPGP 관련 기록은 보존한다. 이번 STEP05는 EXE 재실행이나 OpenPGP 검증 성공을 새로 주장하지 않는다. 실제 설치 근거는 NuGet 공식 signature Integrity/Trust Valid 기록이다. |
| STEP02-C | 공식 Reference 5개 및 원본 Hash를 확보했다. 이번 재검증 46 Operations / 150 Schemas, V0.13 기존 계약 변경 0. EXPECTED는 기대 예제다. |
| STEP02-D~F | Schema·scope·권한·evidence·Mock·인메모리 Journal 기반 및 회귀를 구현했다. |
| STEP03 | FIN-01~12의 계약·입금·납품·문서·미수·배분·종료 검토를 구현했다. |
| STEP04 | PM/Verification/Human/Frontend 구조화 후보와 한국어 요약을 구현했다. 실제 수신 통합은 하지 않았다. |
| STEP05 | 승인 QA 73개 개별 Oracle, 실제 별도 프로세스 재시작, Demo 반복/성능/보안/문서/Git 후보를 검증했다. |

사용자는 설계 V0.2, 개발 범위, NuGet 설치, Mock 전용, In-memory Journal 및 이번 최종 QA를 승인했다. CT는 정정·검토 지침과 공식 문서 기준을 제공했다. CODEX는 모듈 배치, 엄격한 Validator, RLock claim, 테스트 기록 방식과 승인 범위 내 오류 수정을 수행했다. 미합의 운영 계약을 공동 승인으로 표시하지 않는다. Windows/설치 세부 실제 과정과 당시 실행 로그는 [기존 개발 보고서](DEVELOPMENT_REPORT.md)와 [출처 기록](SOURCE_REGISTER.md)에 연결한다.

## 구현과 변경

제품 경로는 `agent-service/finance/`다. [ARCHITECTURE](ARCHITECTURE.md)의 모듈 책임, [FUNCTIONAL_SPECIFICATION](FUNCTIONAL_SPECIFICATION.md)의 FIN-01~12별 입력/출력·메서드·QA, [CONTRACT_BOUNDARIES](CONTRACT_BOUNDARIES.md)의 권한·DTO·금액 규칙이 상세 기준이다. 입력/출력은 `schemas/input.json`, `schemas/output.json`이며 버전은 finance.input.v0.2 / finance.output.v0.2다.

이번 제품 보완은 journal.py, mock_adapter.py, workflow_engine.py, output_mapper.py에 한정된다. 전체 요청 tuple을 Hash에 포함해 위조 Hash Replay를 막고, 잘못된 문서 참조에 새 Handoff를 만들지 않도록 했다. 효과 적용 후 Timeout fault와 수신된 배분 오류 근거 처리를 추가했다. 확정 오류와 불명확 결과의 호출 원장 상태를 분리했다. 신규 기능 권한이나 실제 금융 실행 경로는 추가하지 않았다.

테스트는 tests/final_cases.py, final_support.py, test_final_matrix.py, restart_probe.py, final_demo.py, run_final.py 및 원문 요구사항 qa_requirements.json에 있다. 원래 실패 Assertion을 삭제하거나 공식 원문 기대값을 바꾸지 않았다. 원래 실행 증거도 보존했다.

## 최종 실제 검증

공식 QA 73/73 PASS, 고유 Method 125/125 PASS, Subtest 103/103 PASS, FAIL/ERROR/SKIP 0이다. 서로 다른 집계를 합산하지 않는다. Demo A~H 8/8 및 추가 D-ID/F-ID/G-ID 3/3 PASS다. 최초 Mock Mutation 4건, 동일 세션 반복 4회 추가 Mutation 각각 0건, 금지 Tool Dispatch 0건이다. 실제 별도 프로세스에서 결과 유실 후 fresh session 근거 없는 Mutation을 차단했다.

근거와 개별 판정: [FINAL_QA_REPORT](FINAL_QA_REPORT.md), [QA_MATRIX](QA_MATRIX.md), [DEMO_GUIDE](DEMO_GUIDE.md), [PERFORMANCE_BASELINE](PERFORMANCE_BASELINE.md). 원본 최종 실행은 evidence/step05/final-03이며 final-01/02는 보완 전 이력이다. 마지막에는 Demo 증거의 실행 함수 표기를 실제 DemoSession.scenario로 정정한 뒤 전체를 다시 실행했다. 성능은 단일 머신 합성 실행이고 실제 Backend 성능 또는 수동 업무 절감률이 아니다.

보존 문서 6/6, Reference 5/5, 기존 환경 핵심 파일 132/132 Hash 동일. pip check Exit 0, venv 추적 0, Git diff --check Exit 0. 제품 업무 API/DB/LLM 호출 0, 실제 승인/발행/입금/상태 변경 0. 보안 범위와 제한은 [SECURITY_REVIEW](SECURITY_REVIEW.md)에 명시했다.

## 팀 인계 및 재현

Finance 루트에서 README/FINAL_QA_REPORT의 검증된 venv 전체 경로 명령으로 실행한다. report-dir는 새 경로를 사용해 이전 증거를 보존한다. 환경 설치는 재현 명령에 포함하지 않으며 외부 패키지를 자동 설치하지 않는다. 팀원 독립 재현은 아직 NOT_TESTED다.

[HANDOFF](HANDOFF.md)에 Entry Point, Schema, workflow, Tool Allowlist, 문서 tuple, Receipt, Human Gate와 공동 결정 목록이 있다. [DRIVE_HANDOVER](DRIVE_HANDOVER.md)는 CT용 파일명·크기·Hash·목적지 목록이며 실제 업로드는 NOT_UPLOADED다. [GIT_PREPARATION](GIT_PREPARATION.md)은 모든 변경 파일을 분류한 목록과 영어 Commit 초안이다. Stage/Commit/Push는 모두 0이다.

## Known Issues 및 남은 조건

- OpenAPI V0.14-candidate는 고정 Mock 기준이며 공동 운영 계약 최종 승인 아님.
- 실제 Backend/PM/Verification/Frontend/Multi-Agent Integration은 NOT_TESTED.
- In-memory Journal은 프로세스 간 영속성·Exactly-once를 보장하지 않는다. 검증 Receipt import도 미구현이며 재시작 후 근거 없는 Mutation을 차단한다.
- B35~39 공통 Run Mapping, 운영 TrustAnchor, Payment Evidence 실제 진위 확인, Snapshot 원자 읽기 계약은 미합의다.
- Allocation 상세 정책과 미해결 고객 조건 조회 계약을 공동 보완해야 한다.
- 팀원 독립 재현·검토, 공식 Drive 실제 저장·Readback, Git Commit·Push는 미완료다.
- 고정 Python 3.12.10 환경은 이후 보안 수정판의 수정 사항을 포함하지 않는다. 이번 작업에서 Python 변경이나 신규 취약점 전수 검사는 하지 않았다.
- 기존 모든 Worktree Status의 시작 snapshot이 없어 전체 전후 동일성은 NOT_TESTED다. 핵심 환경 Hash 보존과 Finance 자체 Branch/HEAD는 검증했다.
- 공식 Reference의 외부 재배포 이용 조건은 미확인으로 Git 분류 F다.

STEP05 독립 개발·QA·Demo·문서 작업 완료. Git 준비는 검토 가능한 후보 목록까지 완료했으며 공개/Commit 승인 완료를 의미하지 않는다. STEP06 및 실제 통합은 자동 시작하지 않는다.
