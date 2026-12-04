# DAY 03 개발일지 — Communication TEST Backend 후속본

2026-12-03 · 김형석 · AI-03 / AI-06

목적: 기존 AgentService/Harness 실행 경로의 격리 TEST 쓰기 정책과 실제 Backend 검증 준비.
사용자 DAY03 명세를 기준으로 Backend6e2a092 worktree와 별도 가상환경을 준비하고 기존9d59533 작업을 보존했다.
기본 쓰기 차단은 유지하고 로컬 호스트 정책을 Adapter/Service에 함께 주입하도록 구현했다.
HTTP 쓰기 시도·성공·미확인과 Mock 쓰기를 diagnostics에서 구분했다.
기존 checkpoint·source evidence·unknown null 보존·STALE_VERSION 중단·WORKFLOW_REVIEW_REQUIRED 경계를 재사용했다.

문제와 해결: 초기 Python 오류는 설치 부재가 아니라 샌드박스 접근 제한이었다. 권한 있는 실행으로 확인 후 재설치하지 않았다.
PostgreSQL18 initdb는 필수 postgres.bki 부재로 실패했다. 완전한17.11 설치에서 독립 임시 클러스터 검증이 통과했다.
Google Drive fetch/get_document는 Unknown tool 오류이며 공식 저장은 미완료다.

실제 결과: Backend 준비5 PASS, 직접HTTP1 PASS. Agent 중간224 PASS, 후속230 PASS. 최신 최종 회귀는 연동보고서에 연결한다.
사용자 TEST public DB의 Agent 경유 실행은 로컬 비공개 입력 대기이며 NOT_TESTED다.
실제 유료 모델0회, 기존DB 변경0회. 자동 테스트의 독립 임시 TEST 클러스터 내 변경은 별도로 존재했다.
임시 서버는 공식 fixture의 finally에서 종료되었다. 실제 계약·승인·발송·commit/push/merge/PR은 수행하지 않았다.

AI 제안: 검증된 로컬 호스트 정책과 기존 checkpoint 재사용, 공식 테스트 fixture의 외부 wrapper 사용.
사람 결정: 사용자 명세의 TEST 범위만 승인됨. 새 fixture 변경·전체 intake 종료·팀 승인으로 확대 해석하지 않았다.
사용 모델: 코딩 보조 모델의 정확한 내부 버전은 기록 가능한 근거가 없어 명시하지 않음. 애플리케이션 검증은 Fake 모델이며 유료 LLM 호출 없음.

공식 Google Drive 업로드 대상은 [목록](evidence/real-test-backend-session-20261203/drive-upload-manifest.json)을 따른다.

### Windows 실행 전 시간대 오류 복구

- TEST 실행기가 DB 비밀번호 입력 전에 서울 시간대 정보를 찾지 못하고 종료됐다. Agent 가상환경에서 같은 오류를 재현했다.
- Agent의 Windows 의존성으로 tzdata 2026.6을 설치하고 requirements.txt와 requirements-lock.txt에 기록했다. 서울 시간(UTC+09:00)과 실행 기록용 시각 생성, pip check를 확인했다.
- 이번 확인 범위는 실행 준비 단계다. Agent를 거친 실제 TEST DB 쓰기 결과는 별도 실행 기록에서 확인한다.

### 로컬 TEST 토큰 입력 개선

- 18:37 KST 실행 기록에서 TEST DB `0003_production_plan` 준비를 확인했다. 공식 서버 런처의 토큰 검사 단계에서 종료돼 해당 실행의 B07/B08/B09는 미검증이다.
- 로컬 실행기에 `--generate-test-tokens` 옵션을 추가했다. DB 비밀번호는 한 번 직접 입력한다. 실행기가 두 임시 토큰을 만들고 자식 프로세스 표준 입력으로 공식 TEST 런처에 공급한 뒤 Agent 요청에서도 같은 값을 사용한다. `backend-validation/Start-CommunicationTest.ps1`은 이 모드를 실행한다.
- 합성 비밀값과 임시 서버 대역으로 공식 런처의 입력 전달을 점검했다. PowerShell 7에서 정상 전달과 짧은 토큰·중복 토큰 거부를 확인했다. 실제 사용자 DB의 쓰기·재조회는 새 실행 기록으로 판정한다.

### Windows TEST 서버 확인

- 18:46 KST 실행 증거 `evidence/real-test-backend-20261203T184608466907/report.json`에서 건강 상태 200과 초기 서버 식별 오류 `TestBackendPolicyError`를 확인했다. 터미널에서 PRJ-001 조회 200을 확인했다. 실행 ID 생성과 업무 데이터 쓰기 전에 중단됐다. 이 보고서에는 하위 실패 조건이 기록되지 않았다.
- 이 PC의 Backend 가상환경 Python으로 같은 인자를 실행해 리스너 역할의 자식 실행 파일이 기본 Python이며 그 직접 부모가 해당 가상환경 실행 파일인 구조를 재현했다. 두 실행 파일과 양쪽 명령 인자를 확인하도록 로컬 검증기를 수정했다. 공식 런처 계보·루프백·PostgreSQL 연결·TEST DB·Agent 권한 검사는 그대로 수행한다. 프로세스 정보는 UTF-8로 전달하고 점검 단계를 기록한다.
- 정상 경로와 잘못된 부모·실행 파일·추가 옵션·포트를 단위 테스트로 확인했다. Windows 실제 프로세스 검증은 서버 대역으로 실행했으며 로컬 TEST DB 쓰기 결과는 다음 실행 증거로 확인한다.
