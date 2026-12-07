# Journal Schema 및 Migration — STEP02-C.1

2026-12-07. SQL 내부 확장 v1. 기존 V0.2 JSON Schema와 Backend API는 변경하지 않았다.
구현 원문은 src/negotiator/review_journal.py의 REVIEW_DDL과 생성자 migration이다.

| 신규 테이블 | 주요 제약 및 목적 |
|---|---|
| review_migrations | version=1, 확장 적용 표시 |
| review_analysis | analysis_id PK/FK, 전체 Binding 및 hash, captured_at/as_of/revision, metadata_hash |
| review_analysis_order | 증가 sequence, analysis_id UNIQUE/FK. 모든 writer의 저장 순서 |
| review_current | project_id PK, analysis_id FK, valid 0/1. 현재 projection 포인터 |
| review_records | sequence PK, review_id/version UNIQUE, 분석 metadata FK, payload/receipt/hash |
| review_idempotency | project_id/key PK, review_id/version 복합 FK, record_hash |

분석/Review/Review key/저장 순서 기록은 UPDATE·DELETE trigger로 보호한다.
기존 PK/UNIQUE 대상의 INSERT OR REPLACE도 BEFORE INSERT trigger로 차단한다.
analyses AFTER INSERT trigger는 새 저장 순서를 같은 transaction에 append한다.
기존 runs/events/event_aliases/analyses/idempotency/handoffs/attempts 정의와 값은 migration에서 수정하지 않는다.

## 적용 순서와 호환성

1. 기존 Journal 생성자가 기존 DDL을 확인한다.
2. BEGIN IMMEDIATE 후 신규 테이블 생성.
3. 기존 분석을 rowid 순으로 저장 순서 표에 최초 등록한다. 이미 등록된 분석은 제외한다.
4. INSERT 관찰 및 append-only trigger 생성, migration version 기록.
5. commit. 오류면 확장 DDL과 초기 자료를 rollback한다.

기존 분석에는 검증 Binding/현재성 metadata를 추측해서 채우지 않는다. legacy DB에서
get_analysis 및 분석 duplicate는 계속 가능하지만 current_state는 REVIEW_REQUIRED다.
과거 DB만으로 최신성·원래 Context를 입증할 수 없으므로 자동 Review 허용을 하지 않는다.
운영 migration 복구/최신성 재등록 정책은 후속 사용자·CT 검토 대상이다.

## 실제 테스트와 복구 범위

R18: 기존 DDL로 DB 생성 → 기존 Journal 데이터 저장 → 모든 기존 테이블 row snapshot 비교 →
ReviewJournal migration 및 반복 적용 → 데이터 동일·foreign_key_check 빈 결과·원본 조회 동일 확인.
S09: migration_before_commit 오류 주입 → 확장 테이블/trigger 미잔존 → 재시도 성공.
S07/S22: UPDATE/DELETE 및 REPLACE 차단.
S16: migration 이전 writer와 동일한 기존 테이블 INSERT만 수행 → current 조회 및 stale Review 차단.
이는 임시 합성 SQLite의 migration 검증이다. 사용자의 실제 운영 DB migration은 수행하지 않았다.
되돌리기용 DROP TABLE 또는 데이터 삭제 스크립트는 제공하지 않는다.
