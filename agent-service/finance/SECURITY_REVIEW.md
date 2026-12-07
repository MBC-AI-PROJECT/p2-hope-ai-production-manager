# Finance 보안·금융 무결성 및 보존 검토

2026-12-07 / 독립 Offline 범위 PASS, 운영 보안 인증 아님.

Runtime Principal과 Mock Adapter는 B04/B24/B27/B31/B32/B21 읽기, B30/B33 Mock Mutation만 허용한다. B18/B19는 후보 Handoff이며 직접 호출하지 않는다. B20/B25/B26/B28/B29/B34, B35~39, 임의 alias/URL은 Default Deny다. FIN-T35/T44/H06/H07/H10의 양쪽 권한 검사가 Dispatch 0을 확인했다.

입력 requested_by나 purpose는 권한을 만들지 않는다. Prompt Injection 텍스트는 업무 데이터로만 남으며 URL/Tool 실행기로 쓰이지 않는다. 실제 HTTP Client, 업무 DB Adapter, LLM SDK 경로가 제품 모듈에 없다. 테스트의 subprocess는 검증된 Python으로 재시작을 재현하며 업무 연결 기능이 아니다. SQLite는 연결 차단 audit 문자열만 존재한다.

금액은 bool·float·문자열·음수·초과 범위를 거부한다. 누락 금액은 0으로 만들지 않는다. 중복 지급·선금·배분의 추가 차감을 차단하고 과거 Invoice와 현재 잔액을 구분한다. 인간 승인과 문서 tuple은 함께 대조하며 구버전 승인 재사용을 차단한다. 상세 추적은 QA_MATRIX와 qa-73.json에 있다.

## 검사 방법과 결과

모든 Finance 텍스트 파일의 UTF-8 해석, Python AST import, private key/token/credential assignment 패턴, 신규 Python/Markdown trailing whitespace를 검사했다. 코드·Schema·합성 Fixture·Reference·문서·실행 원장의 용도도 검토했다. 패턴 일치 0, UTF-8 오류 0, 공백 오류 0이었다. 민감한 값은 보고하지 않았다. 자동 패턴 검사는 미탐 가능성이 있어 완전한 정보 부재를 증명하지 않는다.

공식 Reference는 프로젝트 내부 계약 원문이며 실금융 실행 증거가 아니다. 내부 재현에 필요하지만 외부 공개·재배포 권한은 이 작업에서 확인하지 못했다. 원문 5개는 Git 분류 F로 남겨 사용자 검토를 요구하며 삭제하지 않는다. 합성 고객명·계약·금액은 synthetic.py/공식 EXPECTED에서 유래한다. 담당자 이름과 공식 출처 링크는 사용자가 지정한 문서 메타데이터다.

`evidence/step05/preflight.json`은 환경 파일의 절대 경로가 있어 Commit 제외 E다. 대용량 전체 QA/Demo 원장과 중간 실행도 E로 보존한다. 재현에 필요한 코드/Fixture/Manifest와 최종 compact 요약은 별도로 포함한다. SOURCE_REGISTER의 Workspace 상대 설치 경로는 재현 설명이며 개인 프로필 절대 경로를 제품 코드에 하드코딩하지 않았다. 설치 프로그램·Wheelhouse는 Worktree 밖이며 Commit 대상이 아니다. .venv는 Git ignore 적용, 추적 파일 0이다.

## 보존

STEP05 preflight와 비교해 기존 Agent/Backend 환경 핵심 파일 132/132 Hash 동일, 승인 설계 6/6 동일, Reference 5/5 동일이다. Finance Branch/HEAD 불변, 등록 Worktree는 9개다. 관측 범위는 지정된 환경 핵심 파일이며 모든 환경의 모든 byte를 감사한 것은 아니다. 기존 Worktree 전체 Git Status의 시작 snapshot이 없으므로 전체 전후 Status 동일성은 NOT_TESTED다. 다른 Agent 파일·Python·PATH·패키지를 수정하는 명령은 실행하지 않았다.

실제 업무 API/DB/LLM 호출 0, 테스트 audit 계측 이벤트 0이다. OS 전체 네트워크 격리 또는 다른 프로세스의 네트워크 활동을 검증한 것은 아니다. 실제 운영 TrustAnchor·증거 진위 검증·다중 프로세스 영속 중복 방지는 통합 전 과제다.

근거: [preservation-security.json](evidence/step05/preservation-security.json), [최종 요약](evidence/step05/final-03/summary.json), [Git 준비](GIT_PREPARATION.md). preservation-security.json의 limitations 문자열은 PowerShell pipe 인코딩으로 물음표가 되었으므로 이 문단을 정식 해석으로 사용한다. Hash·건수 등 구조화 값은 정상이며 원래 실행 증거는 덮어쓰지 않았다.
