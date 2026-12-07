# Finance P0 오프라인 Runtime

2026-12-07 / HOPE / 김형석 / HUMAN × CT × CODEX

STEP 05 독립 Offline QA 73/73, 고유 Method 125/125, Subtest 103/103 및 Demo A~H·추가 3개 PASS. P0 기능 개발 Freeze를 적용한다. 실제 통합과 팀원 재현, 공식 Drive 저장 및 Git Commit은 남아 있으며 전체 프로젝트 또는 AI WBS 완료를 의미하지 않는다.

AI PROPOSES. BACKEND CALCULATES. HUMAN APPROVES.

## 실행

Finance Worktree 루트에서 실행한다. 가상환경 활성화는 필요 없다.

```powershell
& '.\agent-service\.venv\Scripts\python.exe' -I -B '.\agent-service\finance\tests\run_regression.py'
Set-Location '.\agent-service'
& '.\.venv\Scripts\python.exe' -E -s -B -m finance --scenario draft
```

CLI의 선택지는 `draft`, `revision`, `settled`, `allocation`이다. 모두 승인된 격리 합성 session이며 금융 업무를 실행하지 않는다. `fixtures/manifest.json`의 크기·파일 SHA-256·Canonical SHA-256 검증 후 실행한다. 합성 session의 새 프로세스 실행은 실제 업무의 재시작 복구가 아니다. 운영 입력이나 실고객 자료를 넣는 CLI는 제공하지 않는다.

기반 환경은 Workspace `_TOOLS/PYTHON312_NUGET/tools/python.exe`의 CPython 3.12.10 x64, Finance 전용 `.venv`, pip 25.0.1이다. 직접 의존성은 jsonschema 4.25.1 / rfc8785 0.1.4이며 전이 의존성 실제 버전은 [환경 증거](evidence/environment-20261207.json)에 기록했다. 기존 Agent의 Python을 재사용하지 않는다. Python 재설치·패키지 설치는 이 실행 명령에 포함하지 않는다.

## 문서와 증거

| 문서 | 내용 |
|---|---|
| [DEVELOPMENT_REPORT](DEVELOPMENT_REPORT.md) | 단계별 결과·개발일지·제한·보존 |
| [SOURCE_REGISTER](SOURCE_REGISTER.md) | 승인 원본·해시·출처·설치 서명 |
| [ARCHITECTURE](ARCHITECTURE.md) | 모듈과 신뢰 경계·Journal |
| [FUNCTIONAL_SPECIFICATION](FUNCTIONAL_SPECIFICATION.md) | FIN-01~12 구현 위치 |
| [CONTRACT_BOUNDARIES](CONTRACT_BOUNDARIES.md) | Tool 권한·문서 ID·금액 |
| [QA_MATRIX](QA_MATRIX.md) | 개발 테스트와 최종 73개 인증의 구분 |
| [HANDOFF](HANDOFF.md) | PM·Verification·Human·Frontend 후보 계약 |
| [DRIVE_HANDOVER](DRIVE_HANDOVER.md) | CT 저장 대상 목록·미저장 상태 |
| [CHANGES](CHANGES.md) | 실제 변경과 검사 결과 |

입출력 Schema는 승인 V0.2 JSON 블록을 의미 변경 없이 추출했다. 입력이 무효이면 정식 FinanceOutput 대신 `INVALID_INPUT` 오류 envelope를 반환한다. 외부 호출자 권한은 `Principal`로 별도 주입하며 입력 문구로 권한을 부여하지 않는다.

## 제한

인메모리 Journal만 제공한다. 영속 Receipt 가져오기, 운영 TrustAnchor, 실세계 증거 진위 확인, 실제 상대 Agent·Backend·Frontend 연동, Live LLM, 실제 발행·승인·입금·배분·프로젝트 종료는 구현하지 않았다. 재시작 이력이 불명확한 일반 Adapter는 Mutation을 차단한다. 실제 업무 exactly-once를 보장하지 않는다.

공식 Reference는 candidate 계약이고 EXPECTED는 실행 결과가 아니다. 공식 Drive 신규 문서는 저장하지 않았으며 CT 인계 대상이다. Git Stage/Commit/Push는 수행하지 않았다.

## 최종 문서 인덱스

- [FINAL_DEVELOPMENT_REPORT](FINAL_DEVELOPMENT_REPORT.md): 최종 통합 보고 및 한계.
- [FINAL_QA_REPORT](FINAL_QA_REPORT.md), [QA_MATRIX](QA_MATRIX.md): 공식 73개 판정과 증거.
- [DEMO_GUIDE](DEMO_GUIDE.md), [PERFORMANCE_BASELINE](PERFORMANCE_BASELINE.md): 재현·실행·성능.
- [SECURITY_REVIEW](SECURITY_REVIEW.md), [HANDOFF](HANDOFF.md): 보안 및 통합 조건.
- [GIT_PREPARATION](GIT_PREPARATION.md), [DRIVE_HANDOVER](DRIVE_HANDOVER.md): 파일별 후보와 CT 저장 목록.
- [DAILY_LOG](DAILY_LOG.md): 당일 변경과 의사결정.

최종 실행은 `tests/run_final.py --report-dir <새 Finance 내부 경로>`를 사용한다. 기존 `run_regression.py`는 개발 회귀용이고 최종 QA·Demo 보고서는 final runner로 생성한다. STEP 06 Git 게시 작업은 조건부 승인되었으나 Reference 게시 권한은 2026.12.07 사용자 명시 승인으로 확인했다.


## 2026.12.07 — 최종 게시 준비 및 Backend 인계

제품 경로는 `agent-service/finance/`, Python Entry Point는 `finance.workflow_engine.FinanceRuntime(adapter, principal).run(request)`다. 입력 `finance.input.v0.2`, 출력 `finance.output.v0.2`의 실제 Schema 파일은 `schemas/`에 있다. 권한은 신뢰된 `Principal`로 주입하며 요청 본문의 권한 주장을 신뢰하지 않는다. Mock Adapter와 Runtime에서 모두 검사한다.

고정 의존성 전체는 [requirements.txt](requirements.txt)에 기록했다. 기존 검증된 Finance 전용 또는 공통 CPython 3.12.10 x64 환경을 사용한다. 새로운 설치나 환경 복사는 이번 게시 준비에서 수행하지 않았다. `requirements.txt`는 기존 공식 Wheel 검증 목록의 7개 버전과 SHA-256을 그대로 옮겼으며 pip는 업그레이드하지 않는다.

팀원은 향후 게시된 정확한 Commit을 Clone한 뒤 해당 Clone 루트에서 아래 명령을 실행한다. `$PythonExe`에는 검증된 기존 환경의 Python 전체 경로를 지정한다. 다른 Worktree의 소스나 Fixture를 복사하지 않는다.

```powershell
& $PythonExe -I -B -m pip --isolated --disable-pip-version-check check
& $PythonExe -I -B '.\agent-service\finance\tests\run_final.py' --report-dir 'agent-service/finance/evidence/team-reproduction-01'
Set-Location '.\agent-service'
& $PythonExe -E -s -B -m finance --scenario draft
```

보고서 경로는 존재하지 않는 새 경로를 사용한다. 위 명령은 팀원 재현 가이드이며 Local/Remote Clone 재현 성공을 의미하지 않는다. 기존 환경의 패키지 버전은 requirements와 대조해야 한다. 환경 구축이 필요하면 기존 승인된 기반 Python과 검증된 Wheelhouse에서 해시 고정 목록으로 별도 환경을 구성한다.

Mock READ는 B04/B24/B27/B31/B32/B21, Mock Mutation은 B30/B33이다. B18/B19는 Handoff만 생성하며 실제 호출하지 않는다. B20/B25/B26/B28/B29/B34 및 기타 미허용 Tool은 Default Deny다. B35~B39는 미래 Interface다. 실제 HTTP·DB·LLM Adapter를 제공하지 않는다.

B32/B33 Path에는 `document_version_id`를 사용한다. 논리 `target_id`와 `target_version`을 혼동하지 않는다. Backend 권위 금액, 최신 문서 Tuple, Payment Snapshot을 보존한다. PM/Verification/Frontend와 Human Gate의 구조는 [HANDOFF.md](HANDOFF.md)를 따른다. 실제 Backend 및 Multi-Agent Integration은 NOT_TESTED다.

2026.12.07 김형석은 해당 팀 자료의 내부 저장 승인 권한을 확인하고, Reference 원본 5개와 파생 Fixture·DTO/Schema·QA·문서의 기존 팀 Private Repository Finance Branch 저장을 명시 승인했다. Reference Gate는 해제되었다. 외부 공개와 제3자 재배포는 승인 범위에 포함되지 않는다. Commit/Push 및 Clone의 실제 결과는 별도 후속 릴리스 기록에서 확인한다. 기존 73 QA/125 Method/103 Subtest와 Demo 결과는 STEP05의 역사적 검증이며 이번 Clone 결과로 재사용하지 않는다.

기존 문서의 승인 대기·미저장·Git 미실행 표기는 각 작성 시점의 역사적 상태다. 현재 게시 권한은 위 승인 기록이 우선하며, Git 게시 및 Clone 결과를 사전에 성공으로 간주하지 않는다. Git에서 제외한 상세 생성 원장과 환경 로그의 링크는 원본 로컬 기록용이다. Clone에서는 포함된 요약·Matrix를 확인하고 `run_final.py`로 새 상세 증거를 생성한다.
