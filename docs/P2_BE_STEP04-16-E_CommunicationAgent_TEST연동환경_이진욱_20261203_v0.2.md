# STEP 04-16-E — Communication Agent TEST 연동 환경 v0.2

HOPE · Backend · 2026-12-03 (KST)

## 변경 사항

- `backend/db/prepare_test.py`는 현재 없는 등록 대상 ID만 센다. 기존 `DEMO-OPERATOR`와 `DEMO-APPROVER`가 모두 있어도 `DEMO-AGENT`가 없으면 등록 예정은 1건이다. DB명과 `public` 제한은 그대로 적용된다.
- `scripts/run_test_backend.ps1`는 Operator와 Approver의 토큰 및 principal ID 환경변수 4개를 실행 전에 보관하고 Uvicorn 시작 직전에 제거한다. 정상 종료와 예외에서 기존 값을 복구하고, 원래 없던 환경변수는 제거한다. DB 암호와 두 토큰은 비공개로 입력하며 서버 주소는 `127.0.0.1:8000`이다.
- `tests/test_prepare_test.py`는 기존 CLI 안전성 테스트 4개와 새 PostgreSQL 통합 테스트 1개를 포함한다. 새 테스트는 임시 클러스터의 `public` 스키마에 `0002_project_title`을 적용하고 선택 principal 2개를 넣는다. dry-run에서 Agent 1건을 확인하는 시점부터 실제 `0003_production_plan` 적용, 합성 seed와 Agent 등록, 기존 행 보존, 반복 적용 시 신규 등록 0건까지 검증한다. 쓰기 이후 예외를 주입해 migration과 업무 데이터가 같은 트랜잭션에서 롤백되는지도 확인한다.

## 사용자가 실행한 STEP 04-16-C 검증

| 검증 | 사용자 보고 결과 |
|---|---|
| 기존 TEST `public` dry-run | PASS, exit 0, revision `0002_project_title`, 기존 행 0 |
| 등록 예정 | client 10, project 10, email 10, rate 20, source 5, chunk 5, principal 1 |
| PostgreSQL 포함 전체 회귀 | 197 PASS, 0 FAIL, 0 SKIP, 38.10초, 기존 Alembic 경고 2건, exit 0 |

## 이번 세션에서 실행한 검증

| 검증 | 관측 결과 |
|---|---|
| PostgreSQL 포함 전체 회귀 | 198 PASS, 0 FAIL, 0 SKIP, 45.52초, exit 0. 기존 Alembic 경고 2건과 동일 종류의 새 테스트 경고 3건 |
| 실제 loopback HTTP | 기존 B41/B04/B06/B07/B08/B09 시나리오 PASS. 인증, 오래된 revision, 멱등성, 감사 로그, 승인·발송 행 미발생 포함 |
| 새 준비 도구 검증 | 독립 임시 PostgreSQL에서 실제 migration·seed·Agent 등록, 기존 행 보존, 반복 적용과 실패 시 롤백 PASS |
| PowerShell 런처 | 구문 검사와 모의 실행 PASS. Operator·Approver 환경변수 제거 및 정상·예외 종료 시 값 복구 확인 |
| 기존 TEST `public` 영속 적용 및 사용자 토큰을 사용한 런처 기동 | NOT_TESTED |
| 팀원 PC 및 Frontend 브라우저 재현 | NOT_TESTED. 브라우저 CORS 정책은 REVIEW_REQUIRED |

전체 회귀는 기존 PostgreSQL 서비스와 다른 loopback 포트의 임시 클러스터로 연결했다. 새 준비 도구 테스트는 자체 임시 클러스터를 별도로 생성했다. 두 클러스터 모두 기존 허용 TEST DB 이름을 사용했고 검증 후 서버를 중지했다. DEV, RESTORE, 기존 TEST `public`에는 연결하지 않았다.

## 재현 명령

저장소 루트 PowerShell에서 PostgreSQL 설치 경로에 맞춰 `P2_TEST_PG_BIN`을 지정한다. 새 준비 도구 검증은 임시 암호를 자체 생성하므로 기존 TEST 자격 증명이 필요 없다.

```powershell
$env:P2_TEST_PG_BIN = 'C:\Program Files\PostgreSQL\18\bin'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --tb=short -q tests/test_prepare_test.py
```

팀 PC의 기존 TEST 서버에서 기존 회귀까지 재현하려면 위 환경변수를 설정한 상태에서 다음 명령을 사용한다. 기존 테스트용 암호는 비공개 프롬프트로 입력한다. 기존 테스트는 테스트별 임시 스키마 또는 롤백 트랜잭션을 사용하고 새 준비 도구 테스트는 독립 임시 클러스터에서 실행된다.

```powershell
.\scripts\verify_rag.ps1 -IncludePostgreSQL
```

기존 TEST `public`의 준비 상태를 확인하려면 `.\.venv\Scripts\python.exe -B -m backend.db.prepare_test`를 실행한다. 영속 적용은 이 단계에서 보류한다. 팀 승인으로 연동 데이터가 준비된 뒤 실행할 Backend 명령은 `.\scripts\run_test_backend.ps1`이다. 팀 인계 절차는 STEP 04-16-C v0.1 문서도 참조한다.
