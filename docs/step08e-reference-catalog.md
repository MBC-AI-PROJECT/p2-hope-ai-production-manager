# STEP 08-E 공개 참조 카탈로그 후보

08-D 공개 자료 293건을 대상으로 한다. 08-B 가격 23건과 08-D 업무 지식 4건은 후보 목록에서 제외했다. 시설 가격 관측 10건은 참고 자료이며 운영 단가 승인 건수는 0건이다.

## 저장과 조회

`reference_data.reference_item`은 ID, 분류, 이름, 데이터셋, 배치, 수집일·기준일, 검수 상태, 합성 여부를 별도 열에 둔다. `details`와 `attribution`은 JSONB다. `source_id`는 기존 `public.source.id`를 참조한다. 분류별 세부 정보는 JSONB에 저장하며 Lensfun과 O*NET을 데이터셋으로 구분한다. Lensfun 추출·중복 제거와 CC BY-SA 3.0, O*NET 31.0·USDOL/ETA·CC BY 4.0 및 한국어 라벨 추가 고지를 응답에 포함한다. 등록되는 출처는 정책 코퍼스에 연결하지 않는다.

| 후보 경로 | 지원 범위 |
| --- | --- |
| `GET /api/v1/reference-items` | `category`, 이름 부분 검색 `q`, `limit` 1–100, 같은 분류와 검색에서만 쓰는 `cursor`. 응답 `data.items`, `data.next_cursor`, `meta` |
| `GET /api/v1/reference-items/{id}` | 단일 항목의 `data`와 `meta`. 출처 URL·라이선스·조건·고지, 구조화 상세와 가격 관측값 포함. 없는 ID 404 |

Reader Bearer 인증이 필요하다. 신규 경로는 `P2_REFERENCE_CATALOG=1`일 때만 등록한다. 기존 B01–B41과 제작계획 OpenAPI, B12 코퍼스와 B13/B14 운영 단가는 그대로 유지한다.

Frontend는 `category=equipment_model&q=canon`처럼 조회한 다음 동일 검색에서 `next_cursor`를 이어서 사용한다. Agent도 동일 GET과 Reader 토큰으로 조회한다. 시설 가격에는 출처·조건·VAT·관측일을 함께 표시한다. `details.observation_date`는 수집일이고 `price_valid_from/price_valid_until`이 null이면 적용일은 미확정이다. 이 배치에는 단일 관측값만 있어 `price_min_krw/price_max_krw`는 null이다.

## 격리 LOCAL 검증과 OpenAPI 생성

```powershell
$env:P2_RUN_DB_TESTS = '1'
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_reference_catalog.py
Remove-Item Env:P2_RUN_DB_TESTS
$out = Join-Path $env:TEMP 'p2-reference-openapi'
.\.venv\Scripts\python.exe -B -m backend.api.export_contract $out --reference-catalog
```

`openapi-v0.15-candidate.json`에 신규 조회 경로가 포함된다. 기존 v0.14 출력도 같은 폴더에 생성된다. 테스트는 독립 PostgreSQL에 기존 기준 데이터를 준비하고, 적용·조회 후 클러스터를 종료한다. 패키지 또는 후보 파일이 없다면 실제 배치 테스트는 스킵된다.

준비된 별도 로컬 TEST 클러스터에서는 아래 인자로 직접 실행할 수 있다. 5432는 거절하며 실제 포트·데이터 디렉터리와 `public` 스키마를 확인한다.

```powershell
$selection = 'data/imports/step08e-reference-selection.candidate.json'
$localParams = @('data/imports/step08d', $selection, '--port', '<임시 포트>',
                 '--data-directory', '<임시 pgdata 절대 경로>')
.\.venv\Scripts\python.exe -B -m backend.db.import_reference @localParams
.\.venv\Scripts\python.exe -B -m backend.db.import_reference @localParams --apply --migrate
```

## 공동 Supabase 적용 순서 · 별도 승인 후 사용

1. 팀이 승인한 후보 파일의 SHA-256을 변경 기록에 고정한다. 대상 프로젝트 ref·DB·PUBLIC 기준 revision `0003_production_plan`과 백업 복구 가능 여부를 확인한다. PRJ-001, 기존 단가 및 Agent 업무 행 기준을 별도로 기록한다. 승인된 인증서와 일회성 작업 계정으로 작업한다. 이 계정에는 migration에 필요한 스키마 생성·FK 참조·Alembic 갱신과 출처·참조 테이블 삽입 및 잠금 권한이 필요하다. 삽입 후 대조에는 기존 seed의 `SELECT FOR UPDATE` 권한도 필요하다. 적용 코드는 기존 행에 UPDATE·DELETE를 보내지 않는다.
2. 새 터미널에서 아래 dry-run을 실행한다. 비밀 URI는 프롬프트에 입력한다. 승인된 direct/Session pooler의 프로젝트와 DB가 일치해야 하며 TLS는 `verify-full`이다. 참고 항목 293건과 출처 8건 또는 동일 행 건너뛰기를 확인한다.
3. 승인 확인 문자열로 같은 파일을 적용한다. `--migrate`는 0003에서만 신규 migration을 적용하며 데이터 삽입과 같은 트랜잭션에서 수행한다. 실패하면 신규 스키마와 행이 함께 롤백된다. 적용 후 같은 dry-run에서 추가 0건과 보호 행을 대조한다.
4. Backend 실행용 DB 역할에 `reference_data` 스키마 USAGE와 `reference_data.reference_item` 및 필요한 기존 `public.source` 조회 권한을 부여했는지 검토한다. API 역할에는 이 카탈로그의 쓰기 권한이 필요 없다. Supabase Data API 노출 목록에는 새 스키마를 추가하지 않는다. 이 확인과 팀 승인이 끝나면 Backend 환경에 후보 플래그를 지정해 조회를 검증한다.

```powershell
$selection = 'data/imports/step08e-reference-selection.candidate.json'
$hash = '<팀이 승인 기록에 고정한 선택 파일 SHA-256, 소문자>'
$projectRef = '<승인된 Supabase project ref>'
$ca = '<승인된 PostgreSQL CA 인증서 절대 경로>'
$hostedParams = @('data/imports/step08d', $selection, '--hosted-project-ref', $projectRef,
                  '--database', 'postgres', '--ca-cert', $ca, '--selection-sha256', $hash)
# 읽기 전용 검증
.\.venv\Scripts\python.exe -B -m backend.db.import_reference @hostedParams
# 팀 합의 및 사용자의 별도 적용 승인 후
.\.venv\Scripts\python.exe -B -m backend.db.import_reference @hostedParams --apply --migrate --confirm "APPLY $projectRef $hash"
# 반영 후 대조
.\.venv\Scripts\python.exe -B -m backend.db.import_reference @hostedParams
```

Backend 시작 시 적용할 후보 플래그와 조회 예시는 다음과 같다. 토큰은 기존 Reader 설정을 사용한다.

```powershell
$env:P2_REFERENCE_CATALOG = '1'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

실제 공동 Supabase 접속·마이그레이션·적재 및 새 권한 부여는 이 단계에서 수행하지 않았다.
