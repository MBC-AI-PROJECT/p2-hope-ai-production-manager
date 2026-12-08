# STEP 10-B-5 내부 Analytics 후보

## 배치와 비식별 범위

[STEP 10-A 보고서](https://docs.google.com/document/d/19D4EBzSRqkfjiNvEWuzHk40h17smoHN1/edit) · [공식 재현 ZIP](https://drive.google.com/file/d/1LIhKZwdsCxhSymwbYkstMYVFiIGyF89n/view)

| 항목 | 적재 매니페스트 |
| --- | --- |
| 배치·내부 출처 | STEP10A-20261208-V02 · STEP10A-COHORT-20261208 |
| ZIP SHA-256 | `3860fdacce9e3cb5adda0653839c17fa722786f1dae9715fe0b511e5bf25eaf6` |
| 배치 content_hash | `4acdf03e7ae653873600819be324e622a17282ee16e1263cc49cc0d7cc275d03` |
| 승인 대상 지표 | `budget` 20, `estimate` 44, `invoice` 38, `unclassified` 111 (성공 파일 213개 기준) |
| 허용 입력 | `out/raw_metrics.json`과 대시보드의 `raw_actual_step10a`가 완전히 일치할 때만 사용 |
| 허용 지표 | 전 기간 처리 결과 4개 카운터 및 성공한 고유 파일의 서로 배타적인 문서 유형 집계 4개 |
| 제외 | 기간별·실패 사유별 세분화, 태그 교집합, 개별 모델, 원본 이름, 경로, 수식, 모든 거래 금액 및 비집계 ZIP 멤버 |

`analytics_data.analysis_batch`와 `analysis_metric`만 사용한다. 내부 출처는 불투명한 코호트 키로 연결하고 `public.source`에 등록하지 않는다. 현재 가져오기는 고정 코호트 1건으로 제한한다. 처리 건수 일치, 고유 지표·코호트 키, FK, 작은 셀과 보수(분모−값)를 검사한다. 여러 지표 집단 또는 겹치는 배치를 조합할 수 있도록 확장하려면 별도 공개 검토가 필요하다. 금액 단위와 비용 계산은 현재 허용하지 않는다.

## LOCAL 재현과 연동

공식 ZIP은 Git 외부에 보관한다. 임시 클러스터를 만드는 검증은 다음과 같다.

```powershell
$env:P2_RUN_DB_TESTS='1'
$env:P2_ANALYTICS_TEST_ZIP='<공식 ZIP 절대 경로>'
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_analytics.py
Remove-Item Env:P2_RUN_DB_TESTS, Env:P2_ANALYTICS_TEST_ZIP
$out = Join-Path $env:TEMP 'p2-analytics-openapi'
.\.venv\Scripts\python.exe -B -m backend.api.export_contract $out --reference-catalog --analytics-data
```

준비된 별도 루프백 TEST에서 `0005_analytics`를 적용한 뒤 아래 명령을 사용한다. 재현 테스트가 자동으로 마이그레이션과 임시 DB 정리를 수행한다.

```powershell
$params = @('<공식 ZIP 절대 경로>', '--sha256',
            '3860fdacce9e3cb5adda0653839c17fa722786f1dae9715fe0b511e5bf25eaf6',
            '--port', '<격리 클러스터 비기본 포트>', '--data-directory', '<격리 pgdata 절대 경로>')
.\.venv\Scripts\python.exe -B -m backend.db.import_analytics @params
.\.venv\Scripts\python.exe -B -m backend.db.import_analytics @params --apply --local-reviewed
```

`--local-reviewed`는 격리 API 리허설용이다. 기본 적재는 검수 대기라 API에서 보이지 않는다. 두 상태를 같은 배치로 재적재하면 충돌한다. 기존 행을 변경하지 않기 위해 상태 승격 도구는 포함하지 않았다.

`P2_ANALYTICS_DATA=1`과 고유한 `P2_ANALYTICS_READ_TOKEN`을 Backend 서버에서 설정한다. Frontend는 서버 측 프록시에 Analytics 토큰을 보관하고, Agent는 승인된 서버 어댑터에서만 사용한다. 브라우저 번들에 넣지 않는다. 기존 Reader, 공개 참조, Agent·Operator·Approver 토큰은 Analytics에 권한이 없다.

- `GET /api/v1/analytics/batches` → `data.items` 및 `meta`
- `GET /api/v1/analytics/batches/{id}` → 집계 요약과 `data.metrics`
- 둘 다 `Authorization: Bearer <전용 Analytics 토큰>`. 누락 401, 불일치 403, 조회할 수 없는 배치 404. 오류는 `error/request_id` 형식이다.
- [정상·오류 응답 Fixture](analytics-expected.json)는 합성 예시이며 실제 관측의 실행 증거가 아니다.

JSON Schema는 [v0.16 후보](openapi-v0.16-candidate.json)의 `components.schemas.AnalyticsBatch`, `AnalyticsMetric`, `AnalyticsDetail`을 사용한다. 서버 측 호출은 `GET /api/v1/analytics/batches/STEP10A-20261208-V02`와 `Authorization: Bearer <Analytics 전용 토큰>`을 사용한다.

## 공동 DB 적용 절차 · 사용자 최종 승인 후

1. Supabase Backups/PITR에서 최신 일시와 적용 직전 복구 지점을 기록한다. 별도 격리 DB로 복원하여 0004, 참조 293건, 운영 단가 및 PRJ-001을 확인한다. 사용 중인 공동 DB를 복구 시험 대상으로 삼지 않는다. 최신 복구 증거가 확보되기 전에는 적용하지 않는다.
2. 승인된 유지보수 역할과 CA 인증서로 dry-run을 실행한다. PRJ-001의 존재를 확인하며 특정 revision을 고정하거나 팀원 작업을 잠그지 않는다. 적용 직전 보호 기준과 이후 대조 결과에는 팀원의 정상 업무 변경을 별도로 기록한다.
3. 최종 승인 후에만 같은 명령에 적용 옵션을 붙인다. 0004에서 신규 migration과 삽입은 단일 트랜잭션이다. 실패하면 전체를 롤백한다. 0005에서는 기존 구조와 키를 대조하며 동일 배치는 건너뛴다.
4. 적용 직후 같은 dry-run에서 예정 추가 0건을 확인한다. B03/B04/B13, 참조 데이터, Analytics의 미검수 비노출을 확인한다. 이 작업의 hosted 적용은 항상 `review_required`다. 실제 공개 승인과 상태 변경은 별도 절차이며, 아직 준비되지 않았다. 서버 측 조회 허용 전 백엔드 DB 역할에 analytics 스키마 USAGE 및 SELECT 권한을 검토하고 공개 Data API 노출 목록에서 제외한다.

```powershell
$zip = '<공식 STEP 10-A ZIP 절대 경로>'
$ca = '<승인된 Supabase PostgreSQL CA 절대 경로>'
$hash = '4acdf03e7ae653873600819be324e622a17282ee16e1263cc49cc0d7cc275d03'
$project = 'rpttezfaefshyjqcnnnu'
$hostedParams = @($zip, '--sha256', '3860fdacce9e3cb5adda0653839c17fa722786f1dae9715fe0b511e5bf25eaf6',
                  '--hosted-project-ref', $project, '--ca-cert', $ca, '--batch-hash', $hash)
.\.venv\Scripts\python.exe -B -m backend.db.import_analytics @hostedParams
# 사용자 최종 승인 및 복구 증거 확인 후만 실행
.\.venv\Scripts\python.exe -B -m backend.db.import_analytics @hostedParams --apply --migrate --confirm "APPLY $project STEP10A-20261208-V02 $hash"
.\.venv\Scripts\python.exe -B -m backend.db.import_analytics @hostedParams
```

명령은 비밀 URI를 숨김 입력으로 받는다. 로컬 테스트 플래그는 원격에서 허용되지 않는다.

2026-12-08 읽기 전용 dry-run에서 `0004_reference_items`, 참조 293건, 단가 20건 및 PRJ-001 존재를 확인했다. 예정 지표는 4건이다. 최신 백업·복구 지점과 복원 성공 증거, 원격 0005 상태는 미확인이다. [Supabase 백업 및 복구 안내](https://supabase.com/docs/guides/platform/backups)
