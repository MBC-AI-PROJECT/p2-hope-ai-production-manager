# Production Plan DB·API 계약 제안서 v0.1
TEAM HOPE | STEP 04-15 | BE-02/03/06/07 | 2026-12-03 | REVIEW_REQUIRED

## 1. 기준과 범위
- MASTER PLAN v0.3 기준 유지, v0.4 공동 검토안 참고. 기존 Backend 9d59533, OpenAPI v0.7-candidate(24 operations/71 schemas), Producer Schema & Mock v0.1, 상태전이 API 설계 v0.3, KB B12 통합설계 v0.1.
- 이번 문서는 공동 검토 제안이며 구현·테스트·승인 기록이 아니다. 기존 B01~B41 번호 유지. 신규 ID는 합의 후 배정한다.
- 첨부 JSON 직접 파싱: Communication의 복사 Schema 24/24 일치. Producer 7개 사례 모두 can_submit_estimate=false; P01 GO도 preview_only이며 비용 매핑, 정책, 근거, 사람 검토 등이 남는다.
- 신규 KB CAT17/KN15/BR15의 TEST/DEV 적재와 기존 DEV 준비는 별도 승인 전 금지. 공식 과제 요구 유지.

## 2. 저장 설계 후보
PostgreSQL JSONB로 복잡한 계획 구조 보존, 관계형 키로 무결성 확보. 기존 공통 문서 유형/승인 enum은 변경하지 않는다. 아래 명칭·필드는 제안이다.

| 테이블 | 주요 필드 및 제약 |
|---|---|
| production_plan | plan_id PK, project_id FK, UNIQUE(project_id) (P0 한 프로젝트 한 논리 계획), created_at |
| production_plan_version | plan_version_id PK, plan_id/project_id 복합 FK, version 양의 정수, UNIQUE(plan_id,version), input_project_revision, requirements_snapshot JSONB, email_snapshot JSONB, producer_result JSONB, result_schema_version, snapshot_id, content_hash SHA256, created_by FK principal, created_at, synthetic=true |
| production_plan_evidence | evidence_link_id PK, plan_version_id/project_id FK, ref_id, claim_path(JSON Pointer), kind(project/email/rag), email_id 또는 chunk_id 또는 project 참조, source_id, source_hash, excerpt, chunk_text_hash; 종류별 CHECK 및 같은 프로젝트 관계 확인; UNIQUE(version,claim_path,ref_id) |
| production_plan_review | review_id PK, plan_version_id/project_id FK, content_hash, selected_option_id, decision(accepted/rejected), reviewed_by FK principal, reviewed_at, reason, review_context JSONB; append-only, 최신 유효 검토만 인정 |
| production_plan_estimate_link | estimate_document_version_id PK/FK, plan_version_id/project_id FK, review_id FK, option_id, plan_hash; 견적 버전과 실제 선택 계획 연결 |

- 단가 참조는 JSONB 안에 rate_id/version/unit/as_of 및 수량·일수, 검증된 서버 스냅샷으로 저장; 실제 모델 PK 및 FK 가능성 구현 전 확인. 관계형 단가 참조 테이블 추가 여부는 공동 검토.
- 모든 식별자 서버 발급, 버전 추가만 허용, 계획 콘텐츠와 근거 스냅샷은 불변. 해시는 기존 canonical JSON 방식을 재사용하되 계획·요구사항·이메일·근거·단가 스냅샷 모두 포함한다. 중복 JSON 키/NaN/잘못된 자료형/크기 제한 검사. 해시의 정규화 상세는 코드 확인 후 고정.
- email revision이 프로젝트 revision에 자동 반영된다고 가정하지 않는다. 이메일 ID/본문 해시 및 전체 조회 범위의 서버 스냅샷을 비교한다. 신규 이메일도 오래된 계획 검토를 무효화한다. 근거/단가가 변경되면 재검증 및 필요시 새 계획 버전·검토.
- 사람 검토는 별도 계획 검토 기록이며 기존 EMAIL/ESTIMATE 승인이나 고객 동의가 아니다. 승인 권한 정책은 human/approver 후보, B29 실행은 기존 human/operator 유지. 권한·동시성은 서버에서 확인.

## 3. API 후보 (경로는 /api/v1 기준, 신규 operationId 미배정)
| Method/path | 요청 | 응답/권한 |
|---|---|---|
| POST /projects/{id}/production-plans | expected_project_revision, expected_plan_version(최초 0), producer_result, source_refs(매핑 객체 목록), source_email_ids, snapshot_id | 201 plan_id, plan_version_id, version, content_hash, validation, blockers; human/operator 또는 agent/agent 서버 Harness |
| GET /projects/{id}/production-plans | cursor?,limit? | 200 버전 목록; 기존 조회 권한 + 프로젝트 범위 |
| GET /production-plans/{id} | id=plan_version_id | 200 본문·근거·검토·현재 유효 여부; 같은 조회 규칙 |
| POST /production-plans/{id}/reviews | expected_project_revision, content_hash, selected_option_id, decision, reason | 201 review_id, reviewed_version, selected_option_id, decision; human/approver만 |

- 저장 API는 최초/새 버전 공통. expected_plan_version 비교 후 동일 plan_id에 새 버전. 오류/검토 필요 결과도 진단용 저장 가능하되 견적 권한 없음; 잘못된 ID/권한/입력은 거절. NO-GO 기록 저장 가능, accepted 검토 불가. 거부 검토는 옵션 nullable 후보.
- producer_result.source_refs는 문자열 참조 ID 배열; 외부 source_refs 매핑 객체는 서버가 입력 스냅샷과 실제 DB에서 재구성/검증한다. AI가 보낸 hash, review_status, GO, can_submit_estimate 등을 신뢰하지 않는다. Producer 모델 자체 쓰기 도구 허용 목록은 변경하지 않으며 Harness/PM 저장 단계가 호출한다.
- 성공 data/meta(schema_version 1.1), 오류 error/request_id. 모든 POST Idempotency-Key 기존 정책 사용. 401/403/404/409/422/500/503 기존 규약, 상세 사유 후보 stale_plan, evidence_invalid, plan_not_reviewed, unresolved_policy. 새로운 오류 enum은 합의 전 확정하지 않는다. 저장/검토 성공 replay는 기존 영수증 반환하되 이후 실행 권한의 증거 아님.
- 기존 DEMO 인증 한계 및 정식 ACL 미완료 유지. 공유 토큰을 브라우저/모델에 전달하지 않는다.

## 4. B29·B14/B15 연결 및 우회 방지
B29 기존 요청에 선택 plan_version_id, plan_review_id 후보 추가. planning→estimating에서만 필수 검증하고, 기존 초기 3개 전이의 요청/응답 유지. evidence_id는 기존 SOURCE ID 의미 유지. 계획의 입력 revision은 B29 직전 revision과 같아야 한다. 전이 후 revision 증가분을 감사 로그/서버 전이 참조에 기록하여 B14가 이전 입력 revision을 단순 비교해 오차를 내지 않도록 한다.

전이 허용 기준: 최신 계획·hash·같은 프로젝트·최신 입력/이메일·실제 근거·유효 단가·선택 옵션·사람 검토·필수 미해결 정보/충돌/위험/비용 정책 해소. 근거가 있다고 사실 또는 가용성이 증명되는 것은 아니므로 사람이 적합성을 검토한다. 계획 검토 시점과 전이 시점의 변경/만료 재확인. 선택 옵션 없는 GO, NO-GO, 가짜 Mock 근거, 만료 단가, 미승인 KB, 미합의 예비비/Producer Fee는 차단. AI의 can_submit_estimate=false를 수정하지 않는다. Backend가 별도의 eligibility/blockers를 계산한다. 예산 적합성은 서버 견적 계산 전 확정할 수 없으므로 견적 작성 가능 여부와 고객 제시 승인 분리; 계산 미실행만으로 계산 단계 진입을 영구 차단하는 순환 조건 금지. 미합의 비용 정책은 별도 합의 필요.

B14/B15: 기존 items/fee_bps/tax_bps/evidence_ids 계약의 POL 검증·가격 계산 유지. production_plan_version_id/review_id/option_id를 명시적으로 추가하는 안과 서버 전이 기록에서 해석하는 안을 비교하되, P0에는 서버 전이 기록으로 해석하는 안 우선(기존 요청 필드 유지). 계산 입력과 선택 옵션의 검증된 단가/수량/일수 매핑을 서버가 비교하고 견적 버전에 연결. B15 수정 시 계획 변경이 필요한 경우 재검토·새 계획/전이 규약 합의 전 차단; 현재 상태에서 임의 복귀 전이 추가 금지. 기존 데이터/fixture 중 계획 없는 estimating은 운영 우회 허용하지 않고 격리 TEST fixture를 명시적으로 갱신하는 후보. 견적 검증·승인·발송 직전에도 연결 무결성/최신성 정책 재검토. 견적 근거 evidence_ids에는 기존 허용 POL chunk만; production_knowledge는 계획 근거에만 보존.

모든 상태 변경은 프로젝트 잠금→revision 검사→계획/검토/근거/단가 재검증→상태/감사/멱등 기록의 단일 트랜잭션. B05 이메일 추가, B07 요구 변경 및 단가/근거 갱신과의 경쟁 방지 잠금 순서를 코드에서 확인해야 한다. 검토 시 계획 hash와 선택 옵션을 함께 고정. 실패 시 부분 반영 없음.

## 5. 테스트 및 구현 인계
- 기존 171 PASS 기준 회귀(실제 PostgreSQL 포함), OpenAPI 기존 계약 구조 diff, 새 API 예상 fixture, migration upgrade/downgrade 격리 검증.
- 저장/조회/버전/검토/전이/견적 연결 정상, 누락/다른 프로젝트/허위 ref/해시 변경/단가 만료/이메일 추가/오래된 revision/중복 키/Agent 사람 검토 시도/정책 미해결/NO-GO/직접 B14 우회/선택 옵션 항목 불일치/동시 저장·검토·전이/rollback.
- 실제 신규 KB 대신 독립 합성 TEST fixture와 기존 POL만 사용. Mock의 존재만으로 실행 허가하지 않는다. 실제 모델+DB+HTTP 연동 별도 NOT_TESTED.
- 예상 변경 범위 models.py, Alembic migration, API schema/service/routes, transition_service.py, estimate_write.py, estimate_integrity 관련 코드, export_contract, tests 및 문서. 정확한 경로와 재사용 구조는 Codex가 로컬에서 확인. 사용자 로컬 환경 Python3.12.10/PostgreSQL, feature/backend-data. fetch/상태 비교 후 작업, 미합의 변경이나 DEV writes/commit/push/merge/deploy 금지.

## 6. 공동 협의 요청 (필수)
1. 별도 계획 버전/근거/사람 검토 구조 및 P0 한 프로젝트 한 계획(A/B는 버전 내부 옵션).
2. Harness/PM 저장 책임, human approver 검토 및 human operator 전이, B29 계획·검토 ID 확장과 B14/B15 연계 방식.
3. 예비비와 Producer Fee: 기존 fee/tax 정책에 임의 합산 금지. P0 별도 항목 보류/명시적 제외 허용 여부 또는 공식 정책 구현을 팀에서 결정. 비용 매핑 및 옵션 변경 시 재검토 절차 확정.
4. B12 corpus 선택 필드에 AI 담당 동의(사용자 전달 메시지); FE 및 최종 공동 합의 필요. 신규 KB TEST/DEV 적재 승인과 별개.

상태: REVIEW_REQUIRED. 실제 소스·DB 변경/실행/팀 승인/공식 Drive 저장 미수행. 기존 저장/검증 문서 및 첨부 JSON 기반 제안이며 현재 로컬 HEAD 재확인 필요. 작성자 검토 후 공동 계약/Decision Log 갱신, 구현 후 실제 테스트 증거와 함께 공식 문서 개정.

