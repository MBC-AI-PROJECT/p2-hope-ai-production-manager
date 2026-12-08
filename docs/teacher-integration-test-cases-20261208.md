# P2 통합 검증 테스트케이스 — 2026-12-08

기준 main 405cb80. 아래는 신규 검증 계획이며 개별 실제 실행 결과가 없는 행은 NOT_TESTED. 공식 팩트체크 30종과 별개다. 공동 DB에서는 GET만 수행하며 쓰기·실패·동시성 실험은 독립 PostgreSQL에서 수행한다.

| ID | 환경 | 시험 | 기대 결과 |
| --- | --- | --- | --- |
| T01 | 공동 | p2_backend TLS 로그인 | current_user=session_user=p2_backend |
| T02 | 공동 | Health B41 | 200, target=SUPABASE |
| T03 | 공동 | B03 프로젝트 목록 | 200, 기준 10건 |
| T04 | 공동 | B04 PRJ-001 | 200, ID 일치, 현재 revision 기록 |
| T05 | 공동 | B13 유효 단가 | 200, 기준 20건 |
| T06 | 공동 | B40 Dashboard | 200, project_counts 및 as_of |
| T07 | 공동 | 보호 GET 미인증 | 401 |
| T08 | 공동 | 없는 프로젝트 | 404 |
| T09 | 공동 | limit=0 | 422 |
| T10 | 공동 | crew_role 조회 | 11건 |
| T11 | 공동 | equipment_model 전체 페이지 | 240건, 중복 없음 |
| T12 | 공동 | facility 조회 | 24건 |
| T13 | 공동 | production_type 조회 | 8건 |
| T14 | 공동 | price_observation 조회 | 10건 |
| T15 | 격리 | 최소권한 Backend 정상 업무 흐름 | 정상 견적·상태·로그 기록 |
| T16 | 격리 | Agent 승인 시도 | 거부, 승인 이력 변화 없음 |
| T17 | 격리 | 오래된 revision/hash | 거부, 기존 데이터 유지 |
| T18 | 격리 | 동일 Idempotency-Key 재요청 | 중복 생성 없음 |
| T19 | 격리 | 같은 키 다른 본문 | 충돌 거부 |
| T20 | 격리 | 고객 명시적 동의 없음 | 다음 단계 차단 |
| T21 | 격리 | 선금 미달/잔액 남음 | 제작/종료 차단 |
| T22 | 공동 적용 전 | 역할/ACL 복원·최신 백업 | 복구 재현, 범위 명시 |
| T23 | 공동 적용 후 | Data API 및 DB 접근 제한 | Data API disabled, anon/authenticated 차단 |
| T24 | 공동 적용 후 | Analytics 검수 대기 | 상세 404, 목록 미노출 |
| T25 | 공동 승인 후 | Analytics 정상 조회 | 200, 배치 318/213/91/14, 지표 20/44/38/111 |
| T26 | 공동 적용 후 | Analytics 미인증 | 401 |
| T27 | 공동 적용 후 | Analytics 기존 Reader | 403 |
| T28 | 공동 적용 후 | 없는 Analytics 배치 | 404 |
| T29 | 공동 승인 후 | 동일 패키지 dry-run | 예정 추가 0, 기존 승인 유지 |
| T30 | 통합 | Frontend/Agent 독립 조회 | 실제 Backend 응답과 일치, Mock 구분, 토큰 비노출 |

T01과 T02는 사용자 실행 로그로 확인됨. T03~T14는 p2_backend 직접 SQL 일부와 별개로 새 API 검증 필요. T15~T21은 기존 격리 테스트 증거를 참조하되 최종 최소권한 환경의 실제 결과를 기록한다. T22는 데이터 복원 PASS, ACL 복구 미검증. T23은 Dashboard 화면의 Data API disabled 확인, Analytics ACL 미적용. T24~T30은 원격 미적용 또는 통합 미완료. 모든 실행은 기준 SHA, 환경, 시각, 기대/실제, PASS/FAIL/REVIEW_REQUIRED/NOT_TESTED를 기록한다.
