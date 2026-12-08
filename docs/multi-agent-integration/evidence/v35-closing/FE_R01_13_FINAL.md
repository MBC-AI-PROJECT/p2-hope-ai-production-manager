# V3.6 공식 FE-R01~13 결과 — 2026-12-08

공식 번호/항목 유지. PASS 11 / REVIEW_REQUIRED 2 / FAIL 0 / BLOCKED 0 / NOT_TESTED 0. FE-R04/05의 proxy 격리 시험은 PASS지만 브라우저 오류 표시까지 완료한 것으로 기록하지 않는다. 전체 7-Agent Live E2E는 별도로 REVIEW_REQUIRED.

| ID | 시험 항목 | Expected | Observed | Verdict | Evidence |
|---|---|---|---|---|---|
| FE-R01 | 링크 클릭으로 정상 진입 | 메뉴 링크로 Reader 화면 진입 | V3.5 전용 Chrome Agent Logs → Reader 진입, 올바른 제목 | PASS | browser-observation.json; FINAL_RESULT.md |
| FE-R02 | URL 직접 접속 | 직접 URL에서 Reader 정상 표시 | V3.6 주소 직접 입력 후 Reader Preflight / INTEGRATION DEMO 표시 | PASS | v36-navigation.json |
| FE-R03 | 페이지 새로고침 | 새로고침 후 정상 진입, 합성 결과 없음 | Ctrl+R 후 정상 화면, 승인 미조회/Handoff 미제공 | PASS | v36-navigation.json |
| FE-R04 | 존재하지 않는 프로젝트 | 없는 프로젝트 오류를 성공과 구분 | 실제 proxy+격리 fetch 404 전달 PASS; 브라우저 오류 렌더링 미검증 | REVIEW_REQUIRED | isolated-errors.json |
| FE-R05 | Backend 연결 실패 | 연결 실패를 성공과 구분 | 실제 proxy+격리 fetch throw → 502 unavailable PASS; 브라우저 오류 렌더링 미검증 | REVIEW_REQUIRED | isolated-errors.json |
| FE-R06 | 실제 B20 승인 상태 일치 | 기존 B20 조회와 표시 일치 | B21 GET approved, 문서 draft와 분리 | PASS | browser-observation.json; live-display-readback.json |
| FE-R07 | 문서 Version 및 승인 대상 일치 | version/hash/target/Validation 결합 일치 | Version 1 및 보존 binding 일치, 기존 negative 검사 재사용 | PASS | live-display-readback.json; ../v34-closing/focused-check-results.json |
| FE-R08 | PM 실제 실행 상태 | 실제 응답 범위와 검토 경계 표시 | integration_fixture / fresh GET → local replay / REVIEW_REQUIRED 명시 | PASS | browser-observation.json; live-display-readback.json |
| FE-R09 | Verification 실제 실행 상태 | 현재 응답과 표시 일치, 최신 검증 과장 없음 | PASS 표시; 기존 계획/정책/B18 재사용 한계 표시 | PASS | browser-observation.json; final-captures/03-draft-approved-and-handoff.png |
| FE-R10 | Negotiator 실제 상태 또는 미검증 표시 | 준비 상태를 업무 완료와 구분 | PREPARED_READ_ONLY; 전체7 live 완료 아님 | PASS | browser-observation.json |
| FE-R11 | Finance 실제 상태 또는 미검증 표시 | 후보 상태를 결제 완료와 구분 | CANDIDATE_ONLY; 고객 수락 없음/업무 호출0 | PASS | browser-observation.json |
| FE-R12 | 기존 Frontend 기능 회귀 시험 | 기존 navigation 및 실제/Mock 구분 유지 | 기존 프로젝트·견적·승인·Agent 화면 증거 재사용, 원본6장 hash 보존; 전체 회귀 아님 | PASS | freeze-manifest.json; FINAL_RESULT.md |
| FE-R13 | Frontend Lint 및 Build | lint/build exit0 | V3.6 eslint exit0, 동일 소스 V3.5 tsc+vite build exit0 재사용 | PASS | v36-lint.json; build-result.json |

FE-FIX-01: Header 제목 매핑 반영. FE-FIX-02: 문서 draft / 기존 B20 approved 분리. FE-FIX-03: 동일 run Projection 및 실제 읽기 전용 Handoff 표시 반영. 적용된 6개 파일 이외 제품 소스 추가 변경 없음.

실행 환경: 기존 V0.15 Backend8000, Agent8010, Vite5173. 재현: frontend에서 npm.cmd run lint; 기존 build-result.json과 source hash 대조. 오류 시험: 로컬 artifacts의 isolated-errors.mjs, 실제 Vite middleware에 mock fetch만 사용, network0/write0. 최초 시험 도구 URL 경로 인코딩 오류는 fileURLToPath로 수정 후 2개 assertion PASS. 제품 오류가 아님.
