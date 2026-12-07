# STEP 08-A 신규 배치 적재 가이드

기존 데이터에 고객 → 프로젝트 → 단가 순으로 새 행을 추가한다. 같은 기본 키의 저장 값 전체가 같으면 건너뛰고, 다른 값이 하나라도 있으면 배치 전체를 중단한다. 단가 기본 키는 `id + version`이다. 사전 검증은 읽기 전용이며, 적용에서는 세 테이블의 쓰기 경합을 잠금으로 제어하고 단일 트랜잭션에서 기존 seed의 삽입·대조 로직을 사용한다. 기존 seed 데이터와 실행 경로는 그대로다.

## 패키지 만들기

- `manifest.json`에 `batch_id`, `source_id`, `source_type`, `synthetic`, ISO `reference_date`, `review_status`, `load_candidate_records`, `row_counts`, 파일 경로별 SHA-256인 `files`를 기록한다. 신규 패키지에는 승인된 `id_prefix`도 명시한다. STEP 08 원본에 없는 접두사는 승인된 CLI 값으로 확인한다.
- `reference/source_registry.csv`에 해당 출처 ID·유형·기준일·합성 여부와 `terms_or_scope`를 기록한다. 자료 URL·제공자·이용 조건·검수 결과는 패키지에 보관한다. DB의 세 업무 테이블에 출처 전용 컬럼이 없으므로, 원본 매니페스트와 실행 결과의 SHA-256을 함께 보관한다.
- 후보는 `load_candidate/clients.json`, `projects.json`, `rates.json`에 각각 JSON 배열로 넣는다. CSV, 품질·참고 자료, 견적·지급·청구 시나리오는 해시 확인 범위에만 포함된다.
- 고객은 `id, display_name, email, synthetic`을 갖는다. 이메일은 null 또는 합성 주소다. 프로젝트는 `id, client_id, project_family_id, status, revision, title, synthetic, requirements_json`을 갖고 `inquiry`, revision 1에서 시작한다. 요구사항은 기존 API 필드와 선택적인 `shoot_start, shoot_end, shoot_days, included_revision_rounds`를 쓴다.
- 단가는 `id, version, kind, name, unit, unit_price_krw, valid_from, valid_until, currency, synthetic`을 갖는다. `version`은 양의 정수, 금액은 KRW 정수, 날짜는 YYYY-MM-DD, 유형은 `crew` 또는 `equipment`다. 프로젝트의 고객은 패키지에 포함하거나 대상 DB에 존재하는 합성 고객을 참조해야 한다. 신규 고객·프로젝트·단가와 프로젝트 그룹 ID에 승인된 배치 접두사를 사용한다.
- 현재 적용 대상은 합성 레코드다. 공개·승인 원천은 실제 출처·이용 조건·비식별 검수·권한 및 기존 조회의 합성 필터 적용을 공동 검토한다. 비합성 행을 합성으로 표시하거나 장소·운송·식비·외주 정액 비용을 인력/장비 단가로 변환하지 않는다.

## 실행

준비된 독립 PostgreSQL 클러스터의 데이터 디렉터리와 루프백 포트를 사용한다. DB 이름은 `p2_production_manager_test`, 스키마는 `public`, 마이그레이션은 `0003_production_plan`이어야 한다. 포트 5432는 거절하며 실행 시 입력한 비밀번호는 표시하지 않는다. `.env`나 Supabase 접속 설정은 불러오지 않는다.

```powershell
# 실제로 준비한 임시 클러스터 값으로 바꾼다.
$testPort = 55432
$testData = '<임시 PostgreSQL pgdata 절대 경로>'
$importArgs = @('data/imports/step08', '--batch-id', 'P208-20261207-V01',
                '--id-prefix', 'P208-', '--port', $testPort, '--data-directory', $testData)
.\.venv\Scripts\python.exe -B -m backend.db.import_batch @importArgs
# dry-run의 planned_insert를 확인한 뒤 적용
.\.venv\Scripts\python.exe -B -m backend.db.import_batch @importArgs --apply
```

직접 클러스터를 준비하지 않고 공식 파일로 재현하려면 저장소 루트에서 아래 검증을 실행한다. 테스트가 임시 클러스터를 만들고 기존 10/10/20 기준 데이터, dry-run, 최초 삽입, 재실행, 충돌·FK·입력 실패와 실제 DB 오류 롤백, B03/B04/B13을 확인한다. 테스트 세션이 종료되면 클러스터도 종료된다. 패키지 환경변수를 제거하면 자체 생성한 테스트 패키지로 실행한다.

```powershell
$env:P2_RUN_DB_TESTS = '1'
$env:P2_IMPORT_TEST_PACKAGE = 'data/imports/step08'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q tests/test_import_batch.py
Remove-Item Env:P2_IMPORT_TEST_PACKAGE, Env:P2_RUN_DB_TESTS
```

공동 Supabase 반영 전에는 승인 배치·해시, 보호 행과 현재 건수, Agent 테스트 프로젝트 범위, 권한, 실패 시 대응 방안과 목록·단가 노출 범위를 팀에서 확인한다. 이 CLI는 격리 LOCAL TEST 전용이며 hosted 실행은 별도 승인과 대상 검증 경로가 필요하다. 공동 DB용 seed나 마이그레이션을 배치 적재 절차로 사용하지 않는다.

[STEP 08 DB 매핑 및 인계](https://drive.google.com/file/d/16s8xROM842l7zHJuwa00PRR33wDWOs67/view)
