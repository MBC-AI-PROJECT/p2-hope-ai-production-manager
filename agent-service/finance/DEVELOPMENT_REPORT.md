# Finance STEP 02-B~04 통합 개발 보고서 및 개발일지

2026-12-07 / HOPE / 김형석 / HUMAN × CT × CODEX / P0

## 판정

승인된 독립 오프라인 개발 범위는 **PASS**다. Python·패키지·Reference 확보, FIN-01~12, Journal·권한·Human Gate·후보 인계와 개발 회귀 검사를 수행했다. STEP 05의 최종 전체 QA 및 Demo 인증은 **NOT_TESTED / 사용자 승인 대기**다. 운영 연동이나 전체 프로젝트 DONE을 선언하지 않는다.

| 단계 | 실제 결과 |
|---|---|
| 02-B | 공식 NuGet 서명·무결성 검증, CPython 3.12.10 x64 독립 배치, Finance venv, 승인 Wheel 7개 검증·설치, Smoke/pip check PASS |
| 02-C | 공식 JSON 5개 크기·SHA/기존 감사 Hash 일치, 46 Operations / 150 Schemas, 기존 V0.13 객체 변경 0 |
| 02-D | 승인 입출력 Schema·의미 Guard·Principal·Mock Adapter·Reference Guard 구현 |
| 02-E | RFC8785 업무 키/Request Hash, 원키 Receipt, 요청/응답 tuple 분리, 원자 claim·timeout·restart 차단 |
| 02-F | 기반 검사와 이후 개발 회귀에 포함, 최종 실행 52 Method / 103 Subtest 각각 PASS |
| 03 | FIN-01~12 구현, 정상·오류·권한·문서 버전 개발 검사 PASS |
| 04 | PM·Verification·Human·Frontend 후보 출력 및 Schema 검사, 실제 수신 연동 NOT_TESTED |

## 목적과 결정

계약·지급·납품·Invoice·정산 근거를 검토해 사람이 판단할 수 있게 전달한다. 금액 계산 권위는 Backend, 승인 권위는 사람에게 유지한다. 영상 제작의 선금 확인, 납품 수락 후 잔금 청구, 추가 입금에 따른 승인 전 문서 개정, 승인 후 역사 청구액/현재 잔액 분리를 구현했다.

사용자 결정은 V0.2 설계 유지, NuGet Python, Mock only, 인메모리 Journal, B30/B33만 Mock Mutation, STEP 04까지 연속 개발이다. CODEX의 구현 선택은 모듈 분리, 엄격한 정수 Validator, 외부 Principal 주입, RLock claim, 고정 synthetic bundle과 Manifest, 오류 details의 보수적 표시 제거다. 어느 선택도 금융 업무 권한을 확대하지 않았다.

## 실제 환경과 출처

기반 Python: Workspace `_TOOLS/PYTHON312_NUGET/tools/python.exe`. venv: Finance `agent-service/.venv`. Python 3.12.10, 64bit, include-system-site-packages=false, pip 25.0.1. EZ 기반 Python을 실행하거나 수정하지 않았다. Windows 필수 프로필 접근 예외만 사용했다. 환경변수 변경은 필요한 작업 프로세스에만 한정했다.

NuGet signature verification 결과 isValid=true, Integrity/Trust Valid. 기존 Visual Studio NuGet 라이브러리를 사용했으며 새 NuGet/.NET 도구를 설치하지 않았다. 기존 EXE는 보존하고 실행하지 않았다. 자세한 Hash·서명·Wheel 기록은 SOURCE_REGISTER와 Workspace `_TOOLS` 증거에 있다.

jsonschema 4.25.1, rfc8785 0.1.4 및 필수 전이 5개를 공식 PyPI Wheel Hash 대조 후 설치했다. `pip check` Exit 0. 환경 Smoke 3종 PASS. pip 자동 업그레이드, 전역 패키지 설치, 다른 Agent 환경 수정은 없다.

설계 6개 최종 Hash 일치, 공식 Reference 5개 현재 Drive/과거 Register/다운로드 Hash 일치. Reference는 candidate/EXPECTED 상태를 유지한다. Backend 고정 Commit 소스는 읽기만 했으며 실제 API나 DB를 실행하지 않았다.

## 개발일지와 오류 해결

1. 설치 전 Git/문서/환경·Registry·PATH·Worktree 기준을 기록했다. Finance는 승인 Branch·HEAD, tracked 변경 없음이었다.
2. NuGet 검증 라이브러리 최초 로딩의 System.Memory assembly binding 문제를 기존 NuGet 설정의 redirect 범위와 기존 DLL만 사용해 해결했다. 검증 정책을 완화하거나 새 검증 도구를 설치하지 않았다.
3. 패키지 검증 후 안전한 압축 해제, base Python 실행, venv 생성, Wheel 검증 및 고정 오프라인 설치를 완료했다.
4. 인증된 Drive 다운로드가 sandbox 네트워크에서 실패했다. 사용자 승인된 공식 URL/Finance 저장만 제한적으로 실행해 확보했다. bearer 다운로드 URL은 문서에 저장하지 않았다.
5. 승인 Schema를 추출하고 Guard→Journal→Runtime→Handoff 순으로 구현했다. 상대 Agent·Backend 코드는 변경하지 않았다.
6. 첫 회귀의 cursor 첫 페이지 alias 순환 진단, 승인본 차단 우선순위, RFC8785 상한 테스트 진입점 실패를 수정했다. 이후 Mutation 응답 금액·Snapshot 근거·자기 승인 actor registry 경계·실제 동시 Runtime 요청 검사를 보강했다.
7. 최종 개발 회귀 v3: 52 Method PASS, 103 Subtest PASS, FAIL/ERROR/SKIP 0, runner 2.389초. 이전 결과는 덮어쓰지 않았다. Method/Subtest/반복 실행은 합산하지 않는다.
8. 개발 CLI 4종의 module entry 실행 Exit 0, Mock Mutation 수 draft=1/revision=1/settled=0/allocation=0. Demo A~H의 최종 인증으로 집계하지 않는다.

## 실행 명령 및 증거

| 작업 | 실제 방식 / Exit |
|---|---|
| Git 조회 | `git -c safe.directory=<exact path> --no-optional-locks` status/rev-parse/branch/worktree list/for-each-ref/show/ls-tree/check-ignore/ls-files; 영구 설정 변경 없음 |
| 서명 검증 | 기존 NuGet PackageSignatureVerifier + Integrity/Trust providers; 성공 프로세스 Exit 0 |
| base/venv | 검증된 python 전체 경로의 `-I -B -m venv`; Exit 0 |
| Wheel 확보 | pip isolated/no-cache/official index/only-binary download; Exit 0 |
| Wheel 설치 | pip isolated/no-cache/no-index/find-links/only-binary/require-hashes; Exit 0 |
| 의존성 검사 | `python -I -B -m pip ... check`; Exit 0 |
| 개발 회귀 | README 명령 및 `--report` 신규 파일; 최종 Exit 0 |
| CLI 개발 Smoke | module entry를 socket audit가 적용된 프로세스에서 실행; 4종 Exit 0 |

기록 파일: `evidence/environment-20261207.json`, `evidence/development-regression-20261207-v3.json`, `evidence/cli-development-20261207.json`, `evidence/preservation-20261207.json`. 초기 테스트 실패 2/오류 1은 당시 실행 결과이며 최종 성공으로 숨겨 합산하지 않았다.

## 보존과 Git

Finance Branch `feature/ai-finance-agent`, HEAD `290525d572d3b1d772cf35f416984629aa52fec4` 유지. 생성 파일은 Finance `agent-service/finance/`에만 있다. venv는 ignore 적용, 추적 파일 0개다. 설치와 Wheel 기록은 승인된 Workspace `_TOOLS` 아래다. 루트 README·AGENTS·다른 Agent·Backend/Frontend·공식 원본은 변경하지 않았다.

Worktree 경로 9개 모두 유지. 기존 Python/Agent/Backend 환경의 pyvenv.cfg·Scripts/python.exe·dist-info/METADATA 132개 Hash 동일. 사용자·시스템 PATH 및 기존 Python 3.12/3.14 사용자 Registry 동일. 전체 환경 모든 byte 또는 기존 모든 Worktree의 전체 Git Status 동일성까지 증명한 것은 아니다. 초기 전체 Status snapshot이 없어 그 비교는 NOT_TESTED다.

독립 작업 중 다른 Branch의 Commit 변화가 관측됐다:

- Estimator: c0ea9513 → ae3cf3e9, 15:14:14+09:00, `docs(estimator): record STEP06 experiment compatibility review`.
- Negotiator: 290525d5 → 7c838085, 15:14:41+09:00, `feat(negotiator): implement offline negotiation and human review workflow`.

본 세션의 실행 명령에는 Stage/Commit/Push 등 Git 변경 명령이 없다. 해당 Commit을 Finance 결과로 포함하거나 되돌리지 않았다. 따라서 “모든 기존 Branch HEAD 불변”은 사실이 아니며 별도 검토 항목으로 남긴다. Finance 자체 동시 편집은 관측되지 않았다.

## 미검증·제한 및 다음 단계

- STEP 05의 QA 73개 및 Demo A~H 최종 인증: NOT_TESTED.
- 실제 상대 Agent·Backend·Frontend 통합과 팀원 독립 재현: NOT_TESTED.
- 운영 TrustAnchor, Snapshot 알고리즘/원자 읽기, unresolved/배분 조회 계약, B35~39 공통 Run mapping: REVIEW_REQUIRED.
- 영속 Receipt import·프로세스 재시작 복구·다중 프로세스 exactly-once: 미제공. 무증거 Mutation fail-closed 유지.
- 공식 Drive 신규 문서 저장: 미저장, CT 목록 준비. 공동 계약 승인/프로젝트 DONE 아님.
- 기존 Worktree 전체 Status 전후 비교: NOT_TESTED. 타 Branch의 독립 Commit 변경은 확인·검토 대상으로 표시.
- 업무 Backend API/DB/LLM 호출 및 실제 금융 실행: 0. 테스트 socket 계측 범위 이벤트 0이며 OS 전체 차단 주장은 하지 않는다.
- Git Stage/Commit/Push: 0. STEP 05 이후 자동 진행 없음.

**STEP 04 개발 범위 종료. STEP 05 — FINAL QA & OFFLINE DEMO: AWAITING USER APPROVAL.**

## STEP 05 이후의 현재 상태

이 문서 위 본문은 STEP02~04 당시 기록이다. 당시의 STEP05 NOT_TESTED/승인 대기 표현은 역사적 상태로 보존한다. 2026-12-07 최신 통합 판정은 [FINAL_DEVELOPMENT_REPORT](FINAL_DEVELOPMENT_REPORT.md), 새 QA는 [FINAL_QA_REPORT](FINAL_QA_REPORT.md)를 따른다. 현재 73 QA/125 Method/103 Subtest 각각 PASS, Demo 8+3 PASS이며 P0 기능 개발 Freeze, STEP06 사용자 승인 대기다.
