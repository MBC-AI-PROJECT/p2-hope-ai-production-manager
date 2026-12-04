PRODUCER CONTEXT & SCHEMA — B12 원본 계약 검증 V0.3
TEAM HOPE | 06_PRODUCER_AGENT | 2026.12.02 | 김형석 × CT
문서 식별명: P2_AI_Producer_Agent_Context_Schema_김형석_20261202_v0.3
상위 관리: PROJECT 2 BRAINSTORM #02 | AI-02/04/06 | PHASE A / REVIEW_REQUIRED
01. 범위와 변경 기록
기존 Design V0.1, Context & Schema V0.1/V0.2, Schema & Mock V0.1을 보존한다. V0.3은 V0.2의 B12 원본 미확보·비교 미완료 기록을 갱신하는 보완 문서다. PS-01~09, PR-001~009, producer-v0.1, 내부 result_version=0.1, 7개 P00~P06, 공통 FE 계약 V0.2 및 기존 가격 정책 검토 사항은 그대로 유지한다. 새 원본 비교에 필요한 부분만 개정한다. 실제 Agent, Harness, Backend, RAG, FE 구현·실행은 NOT_TESTED. Git/DB/권한 변경 없음. 07/08/10 보류 유지.
Design V0.1: https://docs.google.com/document/d/153Qpcw_WW2RhL1DV5CUmLg9_Jcecisrn81i9b0k_GoE/edit
Context V0.1: https://docs.google.com/document/d/1RVXBt-L9jl0sMC9khRcfUXN0PvMZ2iByp94D8iE0WjU/edit
Context V0.2: https://docs.google.com/document/d/1_4Tvd6a_g4-GTW0dSa0J0rl7zyAaDE0dSeVp-x85QIw/edit
Producer Schema & Mock V0.1: https://drive.google.com/file/d/1E-hDH416yFO4ubDk3z9OJq7jF-VwfsUM/view
02. 실제 확보한 원본과 기준
공식 Handover 폴더에서 다음 파일을 재조회하여 JSON 원본을 읽었다. SHA-256은 이번 읽기 환경의 원본 bytes에 대해 직접 계산한 값이며 Backend 작성자 제공 해시와 별개다. 후보 계약의 공동 승인·실제 배포는 확인하지 않았다.
OpenAPI V0.4 | 126011 bytes | SHA-256 4ef4c5086618a0c2aaf23d4ad10558846c22be6b9d19dadc9d28c2a946dc1755
https://drive.google.com/file/d/1PaG88s1qXeBQZi8lwVKYF7P8Nl4GkEeL/view
OpenAPI V0.5 Candidate | 131962 bytes | SHA-256 f8ef4bbce7b4e687fb78a96bc56fd10f25ddd285d17c817200be02fbc62e443e
https://drive.google.com/file/d/17mNAArIxQEncEMhXDj1AS9Ux_jcqwWnL/view
OpenAPI V0.6 Candidate | 137213 bytes | SHA-256 bbc87f2f2a721cad735793d134978f4d72f943b3f1daa467710d8ba9161c829b
https://drive.google.com/file/d/1A_twjyRrBZZuoY8ZwwojIwDGehNMEZjJ/view
B12 Fixture V0.1 | 2899 bytes | SHA-256 48f115e69ca621949d7ea235b346ddcf1dfae4667edce44ef4e821ada2dfc21c
https://drive.google.com/file/d/1nKekAqN1jBK4KteZpQ1tprbj3e3HYXLF/view
Producer JSON V0.1 | 508561 bytes | SHA-256 a03b7e48fcf87d3eb6fc52c83e9325e6efca10b72239af0b40c7b9304b4c3f04
B12 계약: https://docs.google.com/document/d/1PNox5lx_w9-K4ccRjXG7x2tlSuZET8mtVV5ElaqekxE/edit
인계 가이드: https://docs.google.com/document/d/1ratd7q3oQ1oXPBfHzy027re9ph-gyr-E6S5yRu2DJH0/edit
GitHub 기준 commit: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1c631d07e7e366b68b842042e102747d11318416
GitHub 연결로 고정 commit SHA와 변경 파일 14개를 확인했다. V0.2에서 읽은 rag_search.py, write_routes.py, write_service.py, core.py의 분석을 유지한다. 이번에는 commit 재현·실행을 하지 않았다. 원본 V0.6의 추가 전이 API는 명세상 존재만 확인하고 PM 업무는 시작하지 않는다.
03. OpenAPI 정적 차이 비교
객체 키 순서를 정규화하여 모든 기존 path+method operation 객체, components.schemas 객체 및 securitySchemes를 구조 비교했다. V0.4: 17 paths/19 operations/57 schemas. V0.5: 18/20/61. V0.6: 19/21/62. 세 파일의 info.version은 0.3이고 응답 schema_version은 1.1이다. 파일명 버전과 wire 버전을 구분한다.
V0.4→V0.5: 기존 19 operation 및 57 schema 변경 0, 보안 정의 동일. 신규 POST /api/v1/rag/search(B12), Match, SearchRequest, SearchResponse, Success_SearchResponse_ 4개.
V0.5→V0.6: 기존 20 operation 및 61 schema 변경 0, 보안 정의 동일. 신규 POST /api/v1/projects/{id}/transitions 및 ProjectTransition. B12 operation과 관련 schema 동일. B04/B06/B13 및 기존 Producer에서 복사한 Backend schema 15개는 양 후보와 동일. 이는 문서 구조 호환성이지 서버 배포·실행·ACL 보장이나 공동 채택이 아니다.
04. B12 wire 계약과 Producer 내부 경계
공식 SearchRequest: query 필수, 1~512자/NUL 금지. top_k 선택, 기본 5, 1~5 정수. project_id 선택/nullable, Identifier. 추가 필드 금지. 실제 고정 코드의 trim 및 strict integer 검증은 JSON Schema만으로 완전히 재현되지 않는다. 이번 검사에서 공백만 있는 query와 top_k=2.0이 원본 JSON Schema를 통과했으므로 Adapter/Backend 런타임 검증 필요. boolean 및 숫자 문자열은 정수로 강제 변환하지 않는다.
SearchEvidenceArgs는 query/top_k 두 필드를 모델에게 노출한다. Producer B12CandidateRequest는 Harness가 검증한 non-null project_id와 명시 top_k를 요구하는 의도적 좁은 내부 계약이다. 공식 Fixture의 project_id=null은 wire 계약상 정상이나 Producer 내부 요청으로는 불합격. 합성 PRJ-001을 주입한 예시 두 건은 내부 형식 검사 통과. 이는 권한 인증 성공이 아니다. 향후 공식 wire schema를 원형 재사용하고 내부 입력·scope gate를 분리하되 V0.1 JSON은 보존한다.
공식 B12 security=DemoWriteToken, 필수 Idempotency-Key(1~128, 영숫자 시작, 이후 영숫자/._:-). Agent 또는 operator DEMO bearer를 서버에 보관하고 Producer에는 exact method/path B12만 허용. GET 전용 토큰 사용 금지. model/FE에 토큰·키 노출 금지. 검증된 project_id 주입은 실제 ACL을 대체하지 않는다.
응답: data.matches[].source_id/chunk_id/text/uri/score, data.needs_review, meta.request_id/schema_version=1.1. score -1~1 유사도. needs_review=false는 충분성/승인 아님. V0.2 sidecar 설계 그대로 유지. 공식 Match/Success는 Producer 내부의 nonempty ID·텍스트, max 5, 필수 meta.schema_version, additionalProperties=false 등보다 느슨하다. 이러한 내부 조건은 별도 검토 gate이지 wire contract 자체가 아니다. 아직 Provider schema 변환 및 Adapter 구현은 하지 않았다.
05. 오류 처리 보완 — V0.2 대비 변경
중요 정정: B12 계약 요약/가이드에 열거된 401/403/404/409/422/503 외에 V0.5 및 V0.6 OpenAPI B12 operation은 500 Internal Server Error도 Failure schema로 명시한다. 따라서 V0.2의 500을 요약에 없는 방어 사례로 둔 기록은 원본 명세 확인으로 갱신한다. 500은 공식 명세상 오류이나 제공 Fixture에는 500 예시가 없고 실제 응답 코드/재시도 재현도 미실행. 일반화 오류 envelope로 수신하고 fail closed, 자동 재시도 정책은 05 공동 검토. 429/timeout은 여전히 별도 방어 시나리오.
401/403/404/409/422는 무조건 반복하지 않음. 409 IDEMPOTENCY_CONFLICT와 REVIEW_REQUIRED/search_result_changed 구분. Fixture의 409는 REVIEW_REQUIRED 예시 하나이며 다른 409 및 detail은 원본 코드 기반 검증 계획에 남긴다. 503은 모델·무결성·DB 실패 가능, 원인 모르면 중단. 동일 논리 호출 재시도는 같은 정규화 본문/키 유지. 새로운 질의에는 새 논리 호출, 409 자동 우회 금지. B12 멱등 원장 기록 때문에 완전한 DB read-only라고 하지 않는다.
06. 이번에 수행한 정적 검증
Python jsonschema Draft202012Validator + FormatChecker로 파일 원본을 읽어 실행했다. 실제 HTTP, 모델, DB, 제품 Gate는 실행하지 않았다.
(1) Backend Fixture relevant/no_match의 요청 및 성공 응답: V0.5 4/4, V0.6 4/4 PASS. project_id=null과 req_example은 EXPECTED 예시이며 실제 조회 증거 아님.
(2) 오류 fixture 401/403/404/409/422/503: V0.5 6/6, V0.6 6/6 Failure schema PASS. HTTP status와 오류 원인 재현은 NOT_TESTED. 500 fixture 없음.
(3) Producer V0.1 원본의 B12CandidateRequest: 공식 요청 2개는 의도대로 거부, PRJ-001 주입한 형식 2/2 PASS. 두 공식 성공 응답은 내부 B12CandidateSuccess 2/2 PASS.
(4) Producer 원본 7개 Input/Output 형식 14/14 PASS. 그중 존재하는 5개 RAG 응답은 V0.5 Success_SearchResponse_ 형식 5/5 PASS. 모든 7개 사례의 verdict는 NOT_TESTED로 유지. 실제 근거·권한·출력 품질을 보장하지 않는다. 원본 15개 복사 schema 양 후보와 일치.
(5) JSON Schema 한계 확인: trim 전 공백 query 및 정수-valued float 2.0의 schema acceptance 확인. 이는 Backend strict runtime의 통과를 의미하지 않는다. 추가 런타임 Gate 필요.
기존 V0.1 정적 14개 변형의 결과는 이전 기록으로 보존하며 이번에 전부 재실행했다고 주장하지 않는다. Backend 103 PASS/0 FAIL/0 SKIP는 1c631d0 인계 보고, 실제 BGE-M3 CPU 검색과 FakeModel HTTP/DB 각각 검증. 실제 모델+DB+HTTP 및 Producer+Harness 결합 NOT_TESTED. 21개 operation은 V0.6 원본 개수이지 최신 서버 실행 결과가 아니다.
07. Knowledge Base 및 검증 계획 유지
13 B12 Alignment 부록: https://docs.google.com/document/d/1vJvlkXg3vi63p9Bk-dG1RmRX1KW-i30Y0Vxc3BQG8ZY/edit
현재 POL-01~05 코퍼스와 13의 47개 local KB 레코드(17 CAT/15 KN/15 BR), PRJ-001 기업 홍보영상 Mock, 공연 RAW Golden fixture를 구분한다. KB는 REVIEW_REQUIRED/NOT_INGESTED/NOT_TESTED. POL-01 예시의 1000bps 수수료·세금은 합성 계산 정책이지 Producer 예비비/별도 fee의 승인값 아님. 실제 고객 자료 및 기밀 미사용. 기존 POL 및 가격 정책 불변.
기존 AE08/09/10a/10b/14b와 B12-V01~V14는 유지. V09에는 trim/strict integer와 header 검증의 schema/runtime 분리를 명시. V10에는 원본 500 오류 수신 및 중단 조건, V11에는 wire와 내부 엄격 gate 구분을 추가. Fixture의 409/503 외의 상세 오류는 별도 검증. 추가 500 fixture는 Backend에 요청하고 임의로 원본 파일을 편집하지 않는다. 실제 테스트 verdict NOT_TESTED.
08. Phase B 활성화 조건과 미완료 사항
원본 V0.5와 B12 Fixture 확보·정적 비교는 완료. V0.6의 B12 호환성도 정적 확인. 공동 계약 채택, 05 실제 Harness/Context Builder/Registry 확인, 권한/ACL, 13 승인된 corpus 및 source/chunk mapping, 실제 Adapter/LLM/B12/DB/FE 결합 검증, 원장 정책은 남았다.
기존 Producer JSON Mock은 아직 V0.1이며 실제 wire schema 복사·sidecar 구현은 후속 05 구조 확인 후 버전 관리. 이번에는 재작성하지 않고 차이를 문서화한다. V0.3은 기술 문서 버전이며 API/schema version 변경이나 Backend 팀 승인 아님. 기존 Contingency, Producer Fee, fee_bps 중복, Option A/B 저장 공동 검토 유지. 제품 코드·Git·DB·공유 권한 변경 없음. 07/08/10 보류. 공식 문서 저장과 재조회는 별도 확인. 시각적 페이지 배치는 미검사.
09. BRAINSTORM 전달용 보고
06 Producer B12 변경은 기존 Context & Schema V0.2에 반영되어 있었으며 이번 신규 V0.3은 Handover에서 확보한 V0.5 Candidate, B12 Fixture 및 후속 V0.6 Candidate 원본의 정적 검증을 보완합니다. 기존 19→20→21 operations와 57→61→62 schemas, 기존 operation/schema 및 security 불변을 확인했습니다. B12는 V0.5→V0.6 변경 없음. 기존 Producer Backend 복사 schema 15개 일치, 공식 B12 정상·빈 요청/응답 각 버전 4/4, 오류 6/6, Producer Input/Output 14/14, Mock RAG 응답 5/5 정적 PASS.
원본 B12 500 응답 등재 및 공식 wire와 내부 non-null project_id·명시 top_k의 차이, JSON Schema와 strict runtime 차이를 기록했습니다. 기존 V0.1/V0.2 및 Mock 보존, 103 PASS는 Backend 보고, 실제 Producer 통합 NOT_TESTED. 05 실제 Harness, ACL, 13 승인 지식 적재, 계약 공동 채택이 남아 있습니다. 07/08/10 및 코드·Git·DB 변경 없이 설계만 보완했습니다.
DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.
ONE TEAM. ONE MASTER PLAN.
