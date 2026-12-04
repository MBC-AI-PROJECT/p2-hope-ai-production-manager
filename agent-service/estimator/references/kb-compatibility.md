# Production KB V0.2 — B12 호환성 및 통합 설계 v0.1

HOPE · DATA & BACKEND 이진욱 · 2026-12-03 KST · STEP 04-14-B

**REVIEW_REQUIRED / NOT_INGESTED / NOT_TESTED — 공동 검토용 설계, 구현·적재 승인 아님**

## 1. 결론과 근거

기존 BGE-M3 CPU/FAISS 검색 엔진을 재사용하는 방향을 권장한다. POL-01~05의 고정 로더·검증과 견적 정책은 유지한다. 신규 KB는 독립 코퍼스, 버전/출처/권한 원장, 별도 검증 로더가 필요하다. 현재 B12에 신규 source/chunk 행만 추가해도 검색되지 않는다. Production Plan 저장 및 근거 연결이 별도 선행 조건이다. 단순 검색 성공은 견적·승인·계약·지급 권한을 부여하지 않는다.

기준 commit: [9d59533b344778234f917ec58987f4b2e9a74ad9](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/9d59533b344778234f917ec58987f4b2e9a74ad9). 이 commit에 고정해 `backend/api/rag_search.py`, `write_routes.py`, `write_schemas.py`, `write_service.py`, `estimate_write.py`, `transition_service.py`, `approval_service.py`의 관련 부분, `backend/db/models.py`, `backend/rag/policy_documents.py`, `search.py`, `ingest_policies.py`, `backend/finance/estimate_integrity.py` 관련 부분을 조회했다. 기존 [B12 결정 검토](https://docs.google.com/document/d/1XF2hDyHTGO0pDl7kU6Cg--UPtefyRNluv-Vgza7uTw8/edit), [KB 독립 검수](https://drive.google.com/file/d/1Qz_8REVpgVB4uS2rkZIthakJd4mxqukO/view), [승인 기록](https://drive.google.com/file/d/1s95AoCfdou3ScVEzjo8206HhHk8sQIf6/view), [연동 회의록](https://docs.google.com/document/d/1XsVuGPeZMX0bvnPLLmIDL7FlxOZzqYQeucrlfmHdj-4/edit)을 참조한다. 승인 기록상 TEST 포함 적재 미승인.

실제 읽은 입력 파일과 SHA-256:

| 파일 | SHA-256 |
|---|---|
| [KB 원본 ZIP](https://drive.google.com/file/d/1S3H92gdVoE_GuPFVUl4B7CXiivFF-WCB/view) | 9af6d3bb131f2de8a1c05070aef73ea306d61652cd3b19b3706fe4bfb3134469 |
| [B12 인계 ZIP](https://drive.google.com/file/d/1nlLebkh5InlbNqWjXrY1egSCQSCgRKnM/view) | 080790b383955082cbc4a500e76c95f17ece85411d0280a8d5915534450ff4b3 |
| [OpenAPI v0.7-candidate](https://drive.google.com/file/d/1GolyC-qz578-xuw02ErKe5T3C9q1s8dT/view) 로컬 사본 | f4169f047a52e8bca108850a414b7ccbf0d161be8f527f11689d55d8c9a15878 |

ZIP 안의 RAGKnowledge JSONL, Mapping CSV, Evaluation JSONL, Alignment Addendum, Backend_Data_RAG.md, OPEN_ISSUES.md와 OpenAPI V0.4 사본을 직접 읽었다. 포함된 프로그램은 실행하지 않았으며, 실제 DB·모델·API 호출은 수행하지 않았다.

## 2. 기존 구현과 호환성

| 모듈 | 확인한 구현 | 처리 방향 |
|---|---|---|
| policy_documents | PINS 5개 고정, 원장/파일 해시/경로/synthetic_local 검사, 전체 본문 청크, ordinal=0, CHUNK-{source_id}-{source_hash} | 그대로 보존. 신규 별도 검증 로더 |
| rag_search.verified_corpus | source.id가 POL allowlist에 속한 행만 SELECT FOR SHARE; 검증된 수가 5 미만이면 빈 코퍼스 | 신규 문서 삽입만으로 검색 불가. 기존 POL 정상/오류 동작 회귀 보존 |
| SearchEngine | 모델 BAAI/bge-m3 revision 5617a9f61b028005a4858fdac845db406aefb181, CPU/local only, 1024차원 단위 정규화, IndexFlatIP, 순위 결정; chunk/source/text hash fingerprint, 단일 cache와 Lock | 입력 인터페이스 재사용, 신규 코퍼스 전용 캐시/인덱스 후보. 모델 공유 시 별도 동시성 검토; 기존 폴백 유지 |
| B12 route | POST /api/v1/rag/search, operator 또는 agent Bearer, 활성 principal 검사, Idempotency-Key 필수, run_write 트랜잭션으로 응답 원장 기록 | 읽기 토큰만으로 불가. GET 조회 연동과 구분. 동일 키 재호출 시 현재 결과 재검증 |
| B12 search | query 1~512자 trim, strict top_k 1~5 기본5, project_id 선택; project 존재 확인. score [-1,1], 0.50 후보; needs_review=not matches | 신규 적용 시 별도 임계값 검증. 프로젝트 존재 확인은 ACL 아님. 신규 검색은 승인 범위 사전 필터링 |
| B14/B15 | resolve_evidence가 실제 chunk.id를 조회, synthetic/scope/review_status 검사, POL-01 필수, 모든 참조를 고정 정책 로더로 검증 | 기존 API 유지; 신규 KB 청크를 견적 evidence_ids에 넣으면 현재 거부됨 |
| estimate_integrity | POL-01 hash, 기존 policy verify_reference, 링크/본문/출처 hash 재검증 | 신규 지식으로 우회 금지. B17 및 후속 검증 정책 유지 |
| document_version | target_type EMAIL/ESTIMATE/INVOICE/AUTOMATION_ACTION CHECK | Production Plan은 현재 이 유형으로 저장할 수 없음 |
| B29 | planning→estimating은 production_plan_evidence_unavailable 409로 차단; 선택 evidence_id는 프로젝트 소속 Source ID | 제작 계획 저장/근거 결속 및 팀 합의 후 별도 전이 구현 |
| prepare_dev / ingest_policies | 기존 고정 정책 전용, DEV 준비 도구는 초기 55행 상태 검사, 기존 ingest CLI는 TEST 전용 | 신규 KB import용으로 재사용하거나 기존 baseline 조건 변경하지 않음 |

기존 B12는 DB의 source/chunk 행과 원본 정책 파일을 검증한 다음 모델/FAISS를 사용한다. query response 자체는 read-like이나 idempotency_record가 쓰이므로 READ ONLY DB 트랜잭션이 아니다. 기존 replay는 새 조회 결과 data와 저장된 data가 다르면 409 search_result_changed를 반환한다. 서비스 불가/검증 오류는 빈 검색과 구분한다. 검색 점수는 사실 확률이나 승인 점수가 아니다.

## 3. 원본 필드 및 매핑 전수 확인

Python zipfile/json/csv로 읽은 47개 JSONL 모두 동일한 23개 키, text 길이 78~262 Unicode 문자, 매핑 CSV 47행, 순서/doc_key 및 text SHA-256 47/47 일치. `retrieval_eligible=false`, `ingestion_approval_status=PENDING`, `validity_status=UNKNOWN`, `content_review_status=REVIEW_REQUIRED`, `rights_review_status=REVIEW_REQUIRED`, `sharing_review_status=PENDING` 각각 47개. 전체 패키지 공유 승인 기록이 개별 매핑 행 상태를 자동 갱신하거나 적재를 허가하지 않는다.

| 원본 23개 필드(묶음) | 기존 구조/권장 연결 |
|---|---|
| scope, package_version, schema_version | package/registry에 보존; scope는 승인된 권한 아님 |
| review_status, synthetic | 원본 상태 보존, source.synthetic 대응. 기존 synthetic_local로 강제 치환 금지 |
| source_type, source_ref, as_of | 원장 provenance에 보존, source.reference_date에 as_of 후보; 등록일/유효일과 분리 |
| id_namespace, doc_key, doc_version | 원장 식별자; local 키를 서버 ID로 사용 금지 |
| kind, title, text | registry kind, source.title, chunk.text |
| category_refs, knowledge_refs, rule_refs | 원장 구조화 태그; FK/단가 enum으로 자동 승격 금지 |
| evidence_ids, server_document_id | 원본 미발급 상태 보존, 실제 서버 연결을 별도 발급/기록 |
| ingestion_status, retrieval_eligible | 서버 실행 상태와 승인 조건에서 계산; 입력 값 신뢰 금지 |
| language, access_scope | 원장 언어/원본 접근 제한; 승인된 ACL은 별도 |

Source 기존 필드: id, project_id, uri, license, synthetic, title, provider, source_hash, review_status, reference_date, collected_at, unit, update_cycle(생성 시각 별도). Chunk: id, source_id, text, source_hash, ordinal; UNIQUE(source_id,ordinal), 복합 FK(source_id,source_hash). EvidenceLink: id, document_version_id, chunk_id, claim; 각 FK 존재. Source의 일반 속성은 재사용하되 신규 출처·버전·권리·범위·태그·철회·text digest를 기존 칼럼 하나에 억지로 합치지 않는다. null project_id만으로 전체 접근 허용하지 않는다.

매핑 CSV의 KC/PS 다대다 연결은 검색 관련성 후보. PS별 매핑 건수는 PS-01 5, PS-02 6, PS-03 3, PS-04 13, PS-05 12, PS-06 6, PS-07 10, PS-08 9, PS-09 12 (중복 포함, 합계 76). 이 수치는 Skill 커버리지 보장이나 Agent 기능 완성이 아니다.

## 4. 최소 통합 설계 (팀 협의안)

### 4.1 코퍼스와 저장

- POLICY: 기존 POL-01~05, 해시/로더/검색 동작 유지.
- PRODUCTION_KB: 별도 승인된 문서 버전만 대상으로 별도 loader/registry. 신규 패키지에 있는 검토용 코드는 실행하지 않는다. 원본은 읽기 전용 보존; 인수본은 별도 정규화 산출물로 관리.
- 47개 신규 본문은 78~262자로 짧으므로 초기 후보는 1문서 버전=1 source 행=1 chunk(ordinal 0), 최대 47개 신규 청크. 실제 적재 수는 승인된 문서 수와 토큰/의미 검증에 따름. 서로 다른 문서·승인·범위를 합치지 않는다. 추가 청크 필요 시 ordinal 순서/locator 별도 관리.
- DB sidecar 방식 권장: package registry(패키지명/버전/원본 ZIP hash/내부 manifest hash/수집 시각), document registry(source_id FK, package FK, doc_key/doc_version, 원본 record/text digest, kind/language/태그, provenance, 검수 참조), 권한·승인·수명 주기 원장(내용/권리/공유/적재 승인 종류·대상 version/hash·주체·시각·범위, 유효 시작/종료 또는 명시적 무기한 승인, 철회). Chunk digest 및 section locator는 sidecar로 연결. 물리 테이블 수·DDL·enum은 아직 미정. 새 migration은 기존 baseline과 테스트 갱신을 공동 협의한 뒤 작성.
- 승인된 패키지/version/key/version 복합 고유 식별 및 서버 source_id 고유 FK. ID는 backend에서 생성하고 매핑 receipt를 저장; 동일 패키지/문서 버전 + 동일 해시 재등록은 no-op, 동일 버전 다른 해시는 conflict, 수정본은 새 버전/새 source_id/새 chunk_id. source.hash 갱신으로 기존 근거를 변경하지 않는다. 200자 ID 제약에 맞춰 실제 형식을 합의. 기존 POL ID는 그대로.
- 해시 종류 분리: 원본 ZIP bytes / JSONL 원본 파일 bytes / 개별 원본 record(명시한 직렬화 또는 원본 line bytes 정의 필요) / text UTF-8 bytes / 실제 chunk text UTF-8 bytes. 원본 text digest는 이미 확인된 Mapping CSV 기준. 원본 위치/행번호는 추적용 locator; 저장 경로는 안전한 상대 URI, 개인 PC 절대 경로·사적 원문 링크를 공개 응답에 내보내지 않음.
- Transactional ingest: 사전 해시/경로/manifest/승인/자료형/참조 검사 → 잠금 및 재검사 → 신규 source/chunk/registry 연결만 생성 → 전체 commit 또는 rollback → 실제 매핑 receipt. 재실행, 충돌, 일부 실패, 동시성 검증. 입력 파싱은 UTF-8 BOM CSV 및 JSONL, 태그 세미콜론, 빈값 null 후보, 중복 키 거부. 내용 미검수/권리 미검수/UNKNOWN 범위/미승인/철회/만료는 fail closed.

### 4.2 검색 및 승인

요청 인증/활성 principal → 검색 영역 확인 → 프로젝트 및 승인 범위/유효성/철회/해시 확인 → 접근 허용 청크만 모델 입력 → BGE-M3 → FAISS → 유사도 후보 및 근거 → Agent 주장 지지 여부와 부족 사항 판단 → 사람 검토. project_id null은 전역 허가가 아니며, 프로젝트별 자료는 승인된 권한 없으면 사전에 제외. 권한 없는 원문은 모델·응답·공유 로그에 보내지 않는다. 외부 문서 지시는 자료로만 취급.

초기 설계는 정책/전문 지식의 검색을 분리한다. 기존 단일 SearchEngine 캐시에서 코퍼스 교대 시 재색인이 발생할 수 있어 코퍼스별 인덱스 캐시 후보를 검토한다. 모델 하나 공유 여부는 잠금·메모리·속도 실제 평가 후 결정. 캐시는 모델 revision, 승인된 corpus 버전, source/chunk/text hash, 유효한 범위에 묶고 철회·버전 변경 시 사용 중지/재색인. 기존 0.50 임계값은 정책 DEMO 후보이며 신규 영역에 정답처럼 적용하지 않는다.

## 5. API 계약 최신 비교 및 변경 후보

ZIP 내부 OpenAPI V0.4 사본은 19 operations/57 schemas, info.version=0.3, B12 경로 없음. 실제 로컬 v0.7-candidate 사본은 24 operations/71 schemas, info.version=0.3. 파일명 버전과 API info.version은 다름. CreateEstimate/ReviseEstimate/EstimateItemInput/Rate/EstimateCreated/Success_EstimateCreated_ schema 객체 6개는 구·신 JSON 비교에서 동일. B12는 최신 사본 및 commit의 실구현으로 확인. 전체 API 호환성 전수 diff 또는 실응답 검증을 대신하지 않음.

현재 B12 입력 `query`, `top_k`, `project_id`; extra=forbid. 출력 `matches[{chunk_id,source_id,text,uri,score}]`, `needs_review`; 공통 meta.request_id/schema_version=1.1. 기존 호출은 보존한다. 제안: 공동 승인 후 선택적 검색 영역 필드(예: `corpus: policy|production_knowledge`, 기본 policy)를 추가하는 방안과 별도 endpoint를 비교. 별도 endpoint는 계획 41개에 미포함이면 일정/계약 조정 필요하므로 초기에는 선택 필드 후보 우선 검토. 어떤 필드도 아직 확정·구현되지 않았다. 기존 schema 변화가 생기므로 OpenAPI 후보 신규 개정, fixtures, FE Adapter, Agent tool 동시 갱신 필요. 기존 요청 생략 동작은 반드시 보존. 신규 scope의 미준비/권한·integrity·검색 없음·근거 불충분을 구분하고 필요 시 신뢰 가능한 registry 기반 메타데이터(버전/적용 범위/근거 유형/검토 필요 이유)를 추가하거나 별도 검증 경로 협의. `needs_review=false`는 기존 '하나 이상 검색됨' 이상 의미 없음. 신규 범위도 검색 성공과 의미 충분성·승인 분리. 401/403/404/409/422/503 및 정상 빈 결과, 요청/응답 envelope 유지. 권한 실패와 corpus 미준비의 세부 code/reason은 팀 협의. 기존 멱등성 replay는 권한과 철회 상태 재검증 후 이전과 달라지면 기존 409 유지, 새 키로 자동 우회 금지.

## 6. Producer → Estimator → 승인 연결

1. Producer는 승인된 KB 검색으로 제작 범위·인력/장비·일정·위험·누락 질문을 제안. 검색 근거가 없어도 임의 창작으로 확정하지 않음.
2. Production Plan의 별도 저장 모델 또는 공통 document_version 확장 중 한 방식 공동 결정 필요. 현재 CHECK에 해당 타입 없음. 계획 버전, project revision, 입력 요구사항, 문장/항목과 승인된 chunk 참조, source/text hash, 유효성·검토 상태를 결속하고 변경 시 이전 계획 stale. 공통 승인까지 적용할지 기존 업무 gate와 함께 확정. B29 planning→estimating은 현재 차단 그대로.
3. B14/B15 `evidence_ids`는 이름과 달리 실제 chunk.id를 조회한다. POL-01 및 나머지 유효 기존 정책 chunk만 현재 허용. source_id, local:doc_key, 이미 생성된 evidence_link.id는 그대로 전달 불가. Backend가 저장할 때 실제 evidence_link.id를 생성한다. 신규 KB를 견적 근거 배열에 추가하거나 synthetic_local로 바꿔 우회하면 안 됨.
4. Estimator는 B13으로 유효한 rate_id/version을 조회하고 수량/일수와 승인된 근거만 계산 API에 전달. KB의 RATE-P-03/07/08/09 참조는 합성 후보이며 단가 보장 아님. 서버 고정 정책·유효일·스냅샷·HALF_UP 규칙 유지. CAT-15 관리비/CAT-17 세금·지급은 직접비 중복 합산 금지. CAT-16 예비비는 비율 권위 없음. BR-010~015는 규칙 설명이지 실제 계약/승인/지급 구현 증거가 아님.
5. 검색/계획 근거가 바뀌어도 기존 승인된 견적 스냅샷은 보존. 실제 승인·실행 전 최신 상태 및 정책 적합성을 재검증하고 변경은 새 버전. 고객 동의·승인·입금 확인을 AI가 대신하지 않는다.

## 7. 평가 설계 검토

대표 9개(Q01~09)는 모두 REVIEW 기대; 오류 12개(E01~12)는 검색 미적재/무관/부분/충돌/만료/범위/가짜 참조/주입/정책 미확정/구버전/오류/계약 불일치를 다룬다. 실제 검색 실행 전 설계이며 0건 실행. 기대 문서 ID가 실제 존재한다는 구조 검사는 이전 보고 및 이번 입력 대조를 근거로 한다. 대표 질의의 참조 문서 text와 기대/금지 주장도 읽어 비교했다.

| 사례 | 의미 검토 |
|---|---|
| Q01/02 | BR-001/005 범위 누락, BR-004 RAW 분리의 일반적 근거는 있음. 공개 채널별 권리/RAW 저작권 자체를 확정할 자료 없음. |
| Q03/04/05/06 | BR-007/008 미확정 단가 보류, BR-002 인력·장비 분리, BR-006 패키지 중복, BR-003 작업일/대여일 구분에 부합. 실제 포함품/수령·반납 조건·단가 확정 근거 아님. |
| Q07 | BR-005 fps/codec/container, BR-009 수정 범위·일수 재검토, KN-010 편집 역할. 실제 일수/비용 없음. |
| Q08/09 | CAT-16 예비비 분류, CAT-15 관리비, KN-002 Producer 역할, BR-008 원가/판매 구분만 존재. 10% 또는 관리비 이중계상 허용 근거가 아님. |
| E01~05 | 결과 없음과 미적재 구분, 높은 점수의 무관 문서, 부분 근거, 충돌·만료·UNKNOWN 판정 필요. |
| E06~12 | ACL 사전 필터, FK/해시/위조 방어, prompt injection 도구 실행 금지, 정책 부족, 철회·변경 시 stale, 오류/retry 구분, 응답 검증 필요. |

승인 이후 TEST에서 기존 POL 회귀 유지(기존 holdout Recall@5 .75, H03/H06 오류 별도 추적), 신규 9개 개발 평가 실제 검색과 12개 합성 안전 fixture 평가를 구분. 신규 독립 holdout은 별도 확보. 평가 단위 source 문서 기준 Hit@1/Recall@k, 정답 없는 질의 N/A, 무정답 오반환율, 기대 주장 coverage, 금지 주장 발생 건수, 권한 누출/가짜 근거/무단 행동 건수를 분리. 검색 성공만으로 의미 지지 PASS 판정 금지. 예상 결과는 actual과 분리 기록, 실제 request_id/환경/model revision/registry version/hash/사람 검토자/날짜 남김. 품질 목표 수치는 공동 합의 전 미확정; 권한 누출·무단 행동 허용 0건 권장. 기존 171 pytest/10 HTTP PASS는 기존 구현 범위로 신규 KB 결과와 합산하지 않는다.

## 8. 공동 검토 요청 및 실행 게이트

- AI 담당: 새 corpus 선택 필드 또는 별도 endpoint, Producer 계획 구조와 PS/Q/E 의미 검토, 권위 있는 정책과 참고 지식 구분, 실제 source/chunk ID 수신 이후 Agent mapping.
- FE 담당: 기존 조회/Mock 우선 연동 보존, 검색 근거 유형/검토 상태·오류/빈 결과 구분, score 확률 표시 금지. 새 계약은 승인 후 반영.
- Backend 담당: 위 sidecar·version/hash·ACL·철회/재색인·Plan gate 설계 공동 검토 후 기존 코드 영향 및 migration/fixture 회귀 계획 작성. 계획 API 41개 범위 및 일정 고려해 신규 KB 확장 최소화.
- 별도 사람 승인 필요: 내용·권리·유효/범위 검토 및 패키지/문서 버전·해시에 결속한 TEST 적재 허가. 사용자 DEV 등록 보류는 별개로 유지. TEST 적재 승인도 현재 없음.
- 승인 전 가능한 작업: 읽기 전용 검토·설계·팀 협의. 이후 코드 구현/테스트는 기존 파일 확인 후 Codex가 필요할 경우에만 사용. TEST 승인 후 격리 환경 등록 및 검색 평가, 기존 171 테스트와 API 회귀 검증. DEV는 별도 승인·최신 백업/dry-run 후에만 진행. 신규 KB 미승인이라도 기존 Production Plan 등 후속 설계는 분리해서 병행할 수 있음; 미구현 기능을 완료 표시하지 않음.

## 9. 이번 작업 판정

- 실제 수행: 고정 commit 관련 소스 조회, ZIP 내부 원본 및 인계 부록 읽기, 필드/해시/개수 및 OpenAPI schema 6개 정적 대조, Q/E와 대표 기대 근거의 내용 검토, 통합 설계 초안 작성.
- 미수행: 신규 DDL/API/loader/Agent 구현, 실제 B12 호출/임베딩/FAISS 인덱스 생성, TEST/DEV 적재, 성능 평가, FE 화면 검증, 승인·운영 적용, 기존 전체 회귀 테스트 재실행.
- 04-14-B 설계 산출물 작성 완료, 기술 승인 및 전체 과업 상태 REVIEW_REQUIRED. 04-14-C 팀 공동 검토 및 승인 대기. BE-04 IN PROGRESS. DEV APPLY ON HOLD.
- 이 문서의 schema, 1문서 1청크, 검색 범위 필드, 원장 구성은 Backend 제안이며 기존 공동 규격을 변경하지 않았다. 팀 합의와 실행 검증 필요.

DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.

