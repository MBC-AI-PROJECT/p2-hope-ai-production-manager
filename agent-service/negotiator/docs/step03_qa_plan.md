# STEP03 최종 QA 실행 계획

2026-12-07. 목적은 신규 기능이 아닌 기존 계약의 실제 검증이다.

1. Git/원문9/Reference4/기존 파일과 증거/전용 환경을 새 baseline에 기록한다.
2. 기존 235건 및 별도 Discovery216, pip check를 신규 evidence로 재실행한다.
3. V0.2의 NEG-T01~T42 기대 결과를 한국어로 대조하고 새 합성 DB에서 업무별 입력·예상·관측·Review/Handoff·오류·계측을 기록한다.
4. CLI Guide 명령으로 독립 프로세스의 신규 Journal에서 Scenario A~H 최초·재시도·조회/Trace를 실행하고 시간을 측정한다.
5. 권한/외부 호출/민감정보/Git 제외/공통 README 범위를 검토한다.
6. 결함은 원래 기대값으로 재현한다. 정책 변경 없는 구현 오류만 최소 수정하고 관련 전체 회귀를 재실행한다.
7. QA·보안·재현·성능·Known Issues·개발일지·README/CHANGES를 로컬 문서화하고 중단한다.

판정은 PASS/FAIL/REVIEW_REQUIRED/NOT_TESTED를 구분한다. 42 업무 QA와 회귀의 중복 실행 수는 합산하지 않는다.
운영 TrustAnchor, MASTER V0.3 감사 Hash, MASTER V0.4 공동 승인, 팀원 재현을 이번 로컬 실행으로 확정하지 않는다.
Git 조작·추가 설치·외부 제품 호출·신규 기능·원문/과거 증거 덮어쓰기를 하지 않는다.
