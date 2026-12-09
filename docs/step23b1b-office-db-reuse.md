# STEP 23-B-1-B Office TEST DB 재사용

기존 모드는 새 PostgreSQL을 시작하고 Office Backend 종료 시 정리한다.

```powershell
python -B -m scripts.run_office_candidate
```

Backend를 반복해서 재시작하려면 DB를 별도 터미널에서 소유한다. 이 명령은 **새 격리 DB**를 만든다. 시험 계정 세 개와 별도의 PostgreSQL 암호를 숨김 입력한다. 터미널에 표시된 DB 포트와 PGDATA 경로를 기록하고, 시험 데이터를 사용하는 동안 이 터미널을 유지한다.

```powershell
python -B -m scripts.run_office_candidate --database-only
```

두 번째 터미널에서 출력된 값으로 대체 후 실행한다. 8002가 이미 사용 중이면 별도 검증 포트를 사용한다. 5174의 기존 Office 프록시는 8002를 사용한다.

```powershell
python -B -m scripts.run_office_candidate --reuse --db-port <DB_PORT> --pgdata "<PGDATA>" --port 8002
```

재시작 때는 두 번째 터미널의 Backend만 Ctrl+C로 종료하고 같은 명령을 실행한다. PostgreSQL 암호를 다시 숨김 입력한다. DB 소유 터미널을 종료하거나 그곳에서 Enter를 누르면 새로 만든 시험 DB가 정리된다.

재접속은 127.0.0.1의 비기본 포트, 고정 TEST DB 이름과 p2_backend, 지정한 실제 PGDATA, Migration 0003 및 Office 조회에 필요한 스키마를 확인한다. 시작 검사는 읽기 전용이다. 재접속 모드에서 migration, seed, 계정 생성 또는 클러스터 정리를 실행하지 않는다. 기존 시험 DB는 별도 프로세스가 소유하고 호환되는 경우에만 재접속할 수 있다. 기존 일체형 실행기의 임시 DB나 김형석님 PC의 54934가 이 조건을 충족하는지는 현장에서 확인한다.

```powershell
$env:P2_RUN_DB_TESTS='1'
python -B -m pytest tests/test_office_candidate.py tests/test_office_reuse.py -q
```
