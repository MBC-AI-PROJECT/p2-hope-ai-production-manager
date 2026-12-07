# STEP 04-16-C — Communication Agent TEST 연동 환경

HOPE · Backend · 2026-12-03 (KST) · 상태: REVIEW_REQUIRED

## 목적과 기준

Communication Agent와 Frontend 담당자가 로컬 Backend HTTP API를 연동할 수 있도록 TEST 전용 준비 절차와 loopback 검증을 추가했다. DEV 및 RESTORE는 대상에서 제외한다. 기존 자동 테스트와 연동 환경은 기존 허용 DB인 `p2_production_manager_test` 안에서 분리한다. 자동 통합 테스트는 매 실행마다 임의 이름의 스키마를 만들고, 그 안에서 migration·합성 seed·principal을 준비한 뒤 해당 스키마만 정리한다. 연동용 `public` 스키마는 명시적 적용을 승인하기 전까지 변경하지 않는다.

DB 연결의 TEST 전용 제한(`backend.db.connection`)과 기존 `prepare_dev.py`의 DEV/0002 조건을 유지한다. 새 `prepare_test.py`는 TEST만 허용하며 DB명, `p2_backend`, UTC, UTF8, `public` 스키마, 테이블 목록, Alembic revision, 기존 행을 적용 전후 확인한다. 승인된 합성 baseline 및 이미 등록된 정책·principal과 정확히 일치하지 않는 업무 데이터나 Production Plan 활동이 있으면 중단한다. 변경은 하나의 DB 트랜잭션으로 처리한다.

## 준비 도구

기본 실행은 읽기 전용 dry-run이다. DB 비밀번호는 `getpass`로 입력되며 출력하지 않는다.

```powershell
.\.venv\Scripts\python.exe -B -m backend.db.prepare_test
```

현재 TEST `public`의 빈 상태를 사전 확인할 때만 아래 적용 명령을 사용한다. 본 작업에서는 TEST `public` 적용을 실행하지 않았다. 적용 전에는 팀 담당자 승인을 받고, dry-run 결과가 예상과 일치하는지 확인한다.

```powershell
.\.venv\Scripts\python.exe -B -m backend.db.prepare_test --apply --confirm 'PREPARE p2_production_manager_test'
```

적용 시 revision `0002_project_title`에서 `0003_production_plan`으로 올리고 기존 합성 seed, 정책 chunk와 `DEMO-AGENT`만 등록한다. 기존 데이터를 바꾸거나 제거하지 않는다. 반복 실행은 등록된 값과 일치하는지 검사하고 추가 행을 만들지 않는다. `DEMO-OPERATOR` 및 `DEMO-APPROVER`는 Communication Agent 쓰기 검증에 필요하지 않아 등록 대상에서 제외했다.

## HTTP 서버와 자격 증명

`scripts/run_test_backend.ps1`는 DB 비밀번호, 조회 토큰, Agent 쓰기 토큰을 매 실행마다 비공개 프롬프트로 입력한다. 토큰은 서로 달라야 하며 각각 32자 이상이어야 한다. 스크립트가 설정하는 환경은 현재 PowerShell 프로세스와 자식 Backend 프로세스에만 유지되고, 서버 종료 때 이전 값으로 복구된다. 비밀번호와 토큰을 명령행 인수, 파일, 문서, Git 또는 콘솔 출력으로 전달하지 않는다. 팀 간 토큰 전달은 승인된 비밀 저장소를 사용한다.

```powershell
.\scripts\run_test_backend.ps1
```

서버는 `127.0.0.1:8000`에만 바인딩한다. Frontend 및 Agent는 `http://127.0.0.1:8000`을 사용한다. 조회 요청에는 조회 토큰, Agent B07/B08 요청에는 Agent 쓰기 토큰을 각각 `Authorization: Bearer …`로 보낸다. 요청 재시도에는 같은 `Idempotency-Key`를 사용한다. 서버를 끝내면 프로세스 환경 변수는 복구된다.

## 격리 HTTP 검증 및 회귀

`tests/test_agent_http_handoff.py`는 임시 TEST schema fixture 위에서 Uvicorn을 loopback 임의 포트로 실행하고 HTTP 요청을 전송한다. 종료 시 임시 schema만 제거한다. DB 통합 테스트는 `P2_RUN_DB_TESTS=1` 및 비공개 TEST DB 자격 증명이 있어야 실행된다.

```powershell
.\scripts\verify_rag.ps1 -IncludePostgreSQL
```

이 명령은 DB 암호를 SecureString 프롬프트로 받고 전체 회귀 테스트, API Contract export, RAG 평가를 실행한다. 실제 실행 결과는 전체 197개 중 140 PASS, 57 SKIP, 0 FAIL (13.06초)였다. `P2_RUN_DB_TESTS`가 꺼진 실행이므로 PostgreSQL fixture를 사용하는 새 loopback HTTP test도 SKIP되었다. 따라서 아래 HTTP 결과는 `NOT_TESTED`이며 자동 검증 코드를 PASS로 간주하지 않는다. 로컬 RAG 평가도 PASS로 종료했다. 출력은 `%TEMP%\p2-rag-step49`에 생성되었다.

## 검증 항목

| 항목 | 기대 결과 | 이번 세션 |
|---|---:|---|
| B41 health | 200 | NOT_TESTED |
| B04 프로젝트 상세 | 200 | NOT_TESTED |
| B06 이메일 목록 | 200 | NOT_TESTED |
| B07 Agent 요구사항 수정 | 200 | NOT_TESTED |
| 오래된 revision 재요청 | 409 STALE_VERSION | NOT_TESTED |
| B08 Agent 초안 저장 및 동일 키 재요청 | 201, 1건 저장 | NOT_TESTED |
| B09 초안 조회 | 200 | NOT_TESTED |
| 인증 누락 및 잘못된 토큰 | 401 | NOT_TESTED |
| 조회 토큰의 쓰기 요청 | 403 | NOT_TESTED |
| 감사 로그 actor | `DEMO-AGENT` | NOT_TESTED |
| 초안 관련 승인·발송 행 | 0건 | NOT_TESTED |
| 전체 회귀 테스트 | 실행 후 기록 | NOT_TESTED |
| TEST `public` 영속 적용 | 승인 전 실행 보류 | NOT_TESTED |

정적 CLI guard 검증은 자동 회귀에 포함되어 통과했다: DEV/RESTORE 대상 및 확인 문구가 빠지거나 틀린 apply 요청 모두 DB 연결 전에 거부되었다. DB 연결을 이용한 준비 도구의 dry-run, migration, seed 및 반복 적용은 실행하지 않았다.

## 생성 파일

- `backend/db/prepare_test.py`: TEST public의 dry-run 및 확인된 적용 도구
- `scripts/run_test_backend.ps1`: 비공개 인증 입력 및 localhost Backend 실행
- `tests/test_agent_http_handoff.py`: loopback HTTP 및 Agent 쓰기 인계 검증
- 본 문서: 실행, 격리, 검증 상태와 한계

## 실제 TEST 적용 전 필요한 확인

- TEST `public` dry-run의 대상 DB, 스키마, revision, 행 수가 팀의 확인 값과 일치하는지 검토한다.
- TEST `public`에 migration·seed·principal을 영속 적용할 담당자 승인을 받는다.
- 조회/Agent 토큰을 별도 생성해 팀 비밀 저장소로 배포하고, Frontend 및 Agent가 올바른 토큰 슬롯을 쓰는지 확인한다.
- TEST 서버에서 전체 회귀와 위 loopback HTTP 테스트를 실행하고 실제 pytest 요약을 이 문서에 기록한다.
- GitHub 및 공식 Google Drive 반영은 별도 팀 검토와 승인 후 수행한다.

## 남은 문제

- 실제 DB 암호가 제공되지 않아 PostgreSQL dry-run, migration/seed, loopback HTTP, 전체 회귀 실행은 `NOT_TESTED`다.
- TEST public이 적용 전 사전 조건과 일치하는지 현재 세션에서 재확인하지 않았다. 적용 직전 dry-run으로 판정해야 한다.
- Frontend 브라우저의 cross-origin 요청은 Backend CORS 정책이 이 단계에서 확인·합의되지 않아 `REVIEW_REQUIRED`다. 승인된 Frontend localhost origin을 확인한 뒤 브라우저 연동을 검증해야 한다.
- Agent/Frontend 팀원 PC의 재현은 미확인이다.
- Git commit/push, Drive 저장, 팀 리뷰는 수행하지 않았다.
