# Production Plan 구현 및 통합 검증 v0.1

TEAM HOPE · 이진욱 · STEP 04-15-D · REVIEW_REQUIRED

## 기준

공식 작업 폴더는 `C:/workspace/p2-hope-ai-production-manager`다. `feature/backend-data`는 작업 시작 시 clean이었다. 최초 fetch가 네트워크 오류로 실패했으나 브랜치 지정 fetch에 성공했고 HEAD, FETCH_HEAD, 로컬 원격 추적 참조가 모두 `9d59533b344778234f917ec58987f4b2e9a74ad9`였다.

공식 DB·API 계약 제안서 v0.1과 로컬 Communication Contract, Handover, Mock, OpenAPI v0.7-candidate를 확인했다. 비교 결과 Communication의 OpenAPI paths 및 schemas가 이전 Backend exporter와 일치했다. Proposal에서 Producer Mock의 동작을 참고했으며 Producer Schema & Mock 원본은 확인하지 못했다. 실제 Producer 출력 매핑 및 상호 운용은 **REVIEW_REQUIRED**다. [공식 계약 제안서](https://docs.google.com/document/d/1PYlPUZp2RNTJxO1LU8qApwqxAUTGdkby/edit)

## PostgreSQL 및 ERD

`0003_production_plan`은 `0002_project_title`에 이어 업무 테이블 다섯 개를 추가한다. DB 명칭은 계획안의 식별자 대신 기존 Core 모델 규약에 따라 각 테이블의 PK를 `id`로 사용했다. 응답에서는 `plan_id`, `plan_version_id`, `review_id`로 노출한다. 시간은 기존 `created_at` TIMESTAMPTZ를 사용한다.

| 테이블 | 관계 및 제약 |
|---|---|
| production_plan | 프로젝트 FK와 UNIQUE로 P0 프로젝트별 논리 계획 한 개 |
| production_plan_version | 계획·프로젝트 복합 FK, 버전 번호 유일, 작성 principal FK, 입력 revision·요구·이메일·Producer 결과·단가 JSONB 및 SHA-256 |
| production_plan_evidence | 버전·프로젝트 복합 FK, 프로젝트/이메일/정책 청크별 CHECK, 이메일·프로젝트 및 source·hash 복합 FK, JSON Pointer와 참조 ID 조합 유일 |
| production_plan_review | 버전·프로젝트·해시 복합 FK, human approver principal, 결정·옵션 CHECK, 버전당 최종 검토 하나 |
| production_plan_estimate_link | 실제 견적 FK, 문서·프로젝트 및 검토·옵션·해시 복합 FK, accepted 결정 고정 |

계획 계열 테이블의 UPDATE·DELETE는 트리거로 차단한다. 검토를 바꾸는 경우 계획 버전을 추가한다. downgrade는 신규 다섯 테이블과 해당 트리거 함수를 제거하므로, 검증에서는 독립 TEST 스키마에서만 수행한다. 기존 DEV 준비 CLI는 이전 revision의 테이블 집합만 다룬다.

## API candidate 계약

모든 endpoint는 `/api/v1` 기준이다. POST는 기존 DEMO 역할 검사, `Idempotency-Key`, 중복 JSON 키 차단, 원자적 감사 및 응답 저장을 재사용한다. GET은 기존 DEMO 읽기 토큰과 합성 프로젝트 범위를 확인한다.

| 경로 | 성공 | 임시 operationId |
|---|---|---|
| POST /projects/{id}/production-plans | 201, 계획 및 버전 영수증 | candidateProductionPlanSave |
| GET /projects/{id}/production-plans | 200, 프로젝트별 버전 페이지 | candidateProductionPlanList |
| GET /production-plans/{id} | 200, 버전별 계획·근거·검토 | candidateProductionPlanDetail |
| POST /production-plans/{id}/reviews | 201, 옵션 및 결정 영수증 | candidateProductionPlanReview |

계획 저장은 operator 또는 agent 서버 단계가 호출한다. 사람 검토는 human/approver가 수행한다. 스냅샷 ID는 요청 상관관계를 위한 식별자다. Backend가 전체 합성 이메일의 식별자와 내용 해시, 선택 이메일, 요구사항, 검증된 단가 및 참조를 계산하고 보존한다. JSON Pointer는 합성 candidate의 옵션 항목을 가리키며 모든 항목에 최소 하나의 근거가 필요하다. 프로젝트와 이메일 근거는 해당 DB 값으로 정규화한 해시를 보존하고, RAG는 기존 정책 파일과 source/chunk 검증을 사용한다. 신규 KB를 로드하지 않는다.

B29의 `planning → estimating` 전이에 `plan_version_id` 및 `plan_review_id`가 필요하다. 기존 `evidence_id`는 SOURCE ID다. 프로젝트, 최신 버전, snapshot, 이전 revision, 결과 및 근거 해시, 비용 정책, 단가, 사람 검토를 재검사한다. 동시에 B05 및 B07이 같은 프로젝트를 변경하면 프로젝트 잠금과 전체 이메일 snapshot 검사가 오래된 검토의 사용을 막는다. 전이의 결과 revision과 계획 바인딩을 같은 트랜잭션의 감사 로그에 기록한다.

B14/B15 요청은 그대로다. 전이 감사 기록의 revision과 계획 검토를 재검사하고 선택 옵션과 견적 입력의 단가 ID·버전·수량·일수의 중복 수를 포함한 집합이 일치해야 저장한다. B15에는 이전 견적의 계획 바인딩도 필요하다. 이미 저장된 계획 기반 견적은 B17·B18~20에서 기존 근거 검증에 계획 링크와 불변 해시 검사를 더한다. 과거 견적 조회는 현재 단가를 사용해 재계산하지 않는다. 이미 존재하는 계획 미연결 견적의 조회 규약은 유지하며 해당 견적의 직접 개정은 차단한다.

주요 오류는 기존 envelope를 사용한다. 오래된 버전·revision은 409 STALE_VERSION, 근거 입력 및 견적 항목 불일치는 422 VALIDATION_FAILED, 계획/검토/무결성 문제는 409 REVIEW_REQUIRED, 역할 불일치는 403 FORBIDDEN이다.

## 재현

공식 PowerShell 경로에서 기존 보안 입력 통합 스크립트를 사용한다. 새 migration과 downgrade 범위는 pytest TEST 격리 스키마로 한정한다.

```powershell
Set-Location 'C:\workspace\p2-hope-ai-production-manager'
.\scripts\verify_rag.ps1 -IncludePostgreSQL
.\.venv\Scripts\python.exe -B -m backend.api.export_contract (Join-Path $env:TEMP 'p2-production-plan-contract')
git diff --check
```

OpenAPI는 v0.8-candidate의 28 operations / 86 schemas다. 이전 24 operation 객체 및 기존 JSON Fixture 6개가 동일하다. 기존 schema는 B29의 `ProjectTransition`만 선택 필드 두 개가 추가됐다. 신규 정상·오류 JSON은 EXPECTED 산출물이다.

## 실제 검증 결과

- **PASS** — Windows PostgreSQL 18.7 별도 임시 클러스터, loopback 임시 포트, 전용 `p2_production_manager_test`에서 전체 테스트 184 PASS / 0 FAIL / 0 SKIP. 기존 suite 171개를 유지했다. Alembic 설정의 기존 deprecation 경고 2건이 있었다.
- **PASS** — Alembic upgrade head 재실행, 신규 테이블 upgrade·downgrade·재적용, 합성 기준 seed 및 기존 DB 제약 회귀. 마이그레이션 적용 대상은 임시 TEST였다.
- **PASS** — Production Plan 저장·조회·버전 경쟁, 해시·스냅샷·근거·권한 차단, 멱등 키 충돌, 트랜잭션 롤백. 실제 loopback HTTP에서 계획 저장 → 사람 역할 검토 → B29 → B14 → B15를 실행했고 두 견적이 1,936,000원이었다.
- **PASS** — 이전 OpenAPI 비교 및 계약 export. **NOT_TESTED** — 기존 서비스 TEST 계정으로의 통합 테스트 및 실제 Producer 모델 실행. 기존 TEST 인증을 사용할 수 없어 임시 TEST 클러스터가 대체했다.

전체 검증 명령은 기존 가상환경에서 `python -B -m pytest -p isolated_plan_pg -p no:cacheprovider -q --tb=short tests`였다. 임시 pytest 플러그인은 TEST DB 주소만 임시 loopback 포트로 변경하고 다른 이름의 DB 연결을 거절했다. RAG 모델 회귀는 오프라인 환경에서 실행했다. 전체 출력은 `C:/Users/EZ/AppData/Local/Temp/p2-plan-test-7fdr31v1/pytest.txt`에 있다.

첫 TEST 실행에서 이메일 스냅샷을 해시할 때 SQLAlchemy 행 키가 str 하위 타입이어서 canonical JSON 검사가 거절했다. 명시적 필드 이름으로 스냅샷을 구성해 해결했다. 기존 만료 단가 회귀는 견적 입력과 동일한 단가의 합성 계획을 검토·전이하도록 보완했다.

## 변경 파일

- 신규 저장·경로: `backend/db/plan_tables.py`, `backend/migrations/versions/0003_production_plan.py`, `backend/api/plan_schemas.py`, `backend/api/plan_service.py`
- 연동: `backend/main.py`, `backend/api/write_routes.py`, `backend/api/write_schemas.py`, `backend/api/transition_service.py`, `backend/api/estimate_write.py`, `backend/api/history_service.py`, `backend/api/document_checks.py`, `backend/api/export_contract.py`, `backend/db/prepare_dev.py`
- 검증: `tests/test_production_plan.py`, `tests/test_be02_postgresql.py`, `tests/test_be03_approval_api.py`, `tests/test_be03_history_api.py`, `tests/test_be03_write_api.py`, `tests/test_be05_estimate_api.py`
- 산출물: 이 기술 문서, `docs/openapi-v0.8-candidate.json`, `docs/production-plan-expected.json`

## 공동 검토

- 실제 Producer 원본의 필드 및 옵션, 근거 ID, NO-GO 입력을 대조해야 한다. 이번 HTTP 테스트는 `p0-synthetic-candidate`만 호출한다.
- P0에서는 `not_required`로 명시되고 사람이 검토한 합성 옵션만 허용한다. 별도 Producer Fee 및 예비비, 실제 비용 정책은 REVIEW_REQUIRED다.
- 버전당 검토 하나, estimating 진입 후 계획 변경 또는 planning 복귀, FE 필드와 operationId 확정은 공동 협의가 필요하다.
- DEV·RESTORE에 연결하거나 migration·데이터 변경을 하지 않았다. 실제 LLM·Production KB·고객 승인 및 공식 Drive 등록은 이번 검증 범위 밖이다.
