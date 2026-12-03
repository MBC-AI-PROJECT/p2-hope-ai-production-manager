# STEP 04-17-B — PostgreSQL 회귀 테스트 격리

HOPE · Backend · 2026-12-03 (KST)

## 원인과 영향

STEP 04-17의 독립 클러스터에서는 202 PASS였다. 팀 PC에서는 201 PASS / 1 FAIL / 0 SKIP (48.27초, exit 1)였다. 기존 `verify_rag.ps1`은 연동용 TEST의 비밀번호를 받아 포트 5432의 서비스에 연결했다. BE-02 fixture는 `public`에서 migration을 실행하고 각 테스트의 업무 기록만 롤백했다. 이 롤백은 사전에 존재한 데이터를 격리하지 못했다. `test_seed_twice_and_conflict_rollback`은 합성 연동 데이터 61행 중 `DEMO-AGENT`가 이미 등록된 환경에서 principal 1행을 발견했다. 빈 baseline에서 기대하는 principal 0행 assertion은 그대로 유지한다.

| 기존 경로 | 해당 테스트 |
|---|---|
| BE-02 `public` migration과 module engine | `test_seed_twice_and_conflict_rollback`, `test_document_and_rate_constraints`, `test_prj003_finance`, `test_concurrent_confirmation`. 마지막 테스트의 업무 쓰기는 별도 스키마였으나 fixture의 준비 단계는 `public`을 사용했다. |
| BE-03 조회 `public` | `test_postgres_seeded_reads`, `test_postgres_scope_finance_and_rollback`. 조회 및 seed 롤백은 사전 스키마와 업무 데이터의 영향을 받았다. |
| 기존 TEST 서비스 내 임시 스키마 | `test_be03_write_api.py`의 `database` fixture 및 이를 사용하는 HTTP/Finance/Approval/Production Plan 테스트, `test_prepare_dev.py`의 `isolated` fixture. 업무 테이블은 격리했지만 기존 서비스 계정과 스키마 생성 권한을 사용했다. |
| 이전부터 별도 클러스터 | `test_prepare_test.py`의 TEST 준비 도구 통합 테스트. 이번에는 다른 테스트와 클러스터 실행 코드를 공유한다. |

## 수정 방식

- `tests/postgres_cluster.py`는 이전 준비 도구 테스트의 방식을 재사용한다. 매 실행 시 새 데이터 디렉터리에 PostgreSQL을 만들고, 5432와 다른 임의 loopback 포트와 실행 중 생성한 암호로 접속한다. 새 클러스터의 실제 데이터 디렉터리와 서버 포트가 일치할 때만 지원 TEST DB를 만든다.
- `tests/conftest.py`는 테스트 세션에 임시 TEST를 준비한다. BE-02는 그 클러스터에서 migration을 검증하고, 조회 fixture는 그 클러스터의 baseline을 사용한다. 쓰기와 준비 도구의 기존 임시 스키마 패턴도 같은 임시 클러스터 안에서 실행한다. TEST 준비 도구 자체의 `public` migration 검증은 별도의 신규 클러스터에서 실행한다.
- pytest 실행 중에는 상속된 TEST 비밀번호를 제거하고 애플리케이션 기본 DB 엔진을 막는다. 실제 HTTP 테스트 fixture만 임시 엔진을 명시적으로 주입한다. `verify_rag.ps1`은 기존 TEST 비밀번호 입력 없이 PostgreSQL 테스트를 켠다.
- PostgreSQL 실행 파일을 찾지 못하거나 클러스터 식별이 틀리면 실행을 실패 처리한다. 종료는 이번 실행이 생성한 데이터 디렉터리의 서버에만 요청한다. 테스트 실패 뒤에도 종료하며 pytest 임시 디렉터리에는 로그가 남는다.

## 보호 검증

기존 TEST 서비스는 SQL 또는 인증 접속으로 조회하지 않는다. 보호 검증은 테스트 연결 대상의 데이터 디렉터리·포트 일치 확인, 실제 5432 리스너 프로세스의 실행 전후 비교, 앱 기본 DB 연결 차단 테스트, 그리고 예외 발생 후 임시 포트 닫힘 검사로 구성한다. 기존 TEST `public` 61행의 전후 SQL 스냅샷 비교는 **NOT_TESTED**다.

## 실행 결과

`verify_rag.ps1 -IncludePostgreSQL`을 PostgreSQL 18 기본 설치 경로 자동 탐색으로 실행했다. **205 PASS / 0 FAIL / 0 SKIP**, pytest 73.15초, exit 0이다. 기존 202개와 신규 격리 검사 3개가 모두 통과했다. 동일 유형의 Alembic `path_separator` 경고는 총 6건이다. 후보 계약 내보내기와 로컬 RAG 평가도 완료했다.

새 테스트에서 상속된 DB 자격 증명으로 앱 엔진이 생성되지 않는 경우, 잘못된 실행 파일 디렉터리가 즉시 거부되는 경우, 실행 중 예외 발생 후 임시 포트와 PID 파일이 정리되는 경우를 확인했다. 포트 5432의 기존 리스너 프로세스는 실행 전후 동일했다.

## 재현 명령

저장소 루트 PowerShell에서 실행한다.

```powershell
.\scripts\verify_rag.ps1 -IncludePostgreSQL
```

실행 파일 자동 탐색이 실패하면 아래와 같이 설치 경로를 지정한 뒤 다시 실행한다. 기존 TEST 비밀번호는 필요 없다.

```powershell
$env:P2_TEST_PG_BIN = 'C:\Program Files\PostgreSQL\18\bin'
.\scripts\verify_rag.ps1 -IncludePostgreSQL
```
