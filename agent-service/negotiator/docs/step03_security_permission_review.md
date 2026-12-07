# STEP03 Security & Permission Review

2026-12-07. 실제 증거: `../evidence/step03_security_20261207.json`, 업무 QA 및 보강 시험 JSON.

## 실행 및 권한

정상/구버전/근거 부족/Prompt Injection/직접 승인/제품 Agent 직접 호출 입력을 실제 Workflow로 실행했다.
모든 관측 출력에 존재하는 customer_acceptance_confirmed, internal_approval_granted, execution_authorized를 재귀 검사하여 false임을 확인했다.
고객 명시적 동의와 accepted_for_analysis는 각각 분류·합성 분석 검토다. 고객 최종 수락이나 내부 문서 승인으로 전환하지 않는다.
QA의 합성 Review는 테스트 작성자가 공급한 Fixture이며 제품 Runtime이 사람을 인증하거나 Review를 발급한 것이 아니다.
잘못된 Binding·과거 Context·변경된 Evidence·새 계획/견적에 이전 Review를 붙이는 입력을 차단했다.
최신 Context에 맞춘 새 Review 저장과 과거 분석 재시도·Handoff 저장 경쟁·commit 장애도 실제 검증했다.

## 외부 호출 계측과 독립 차단

기존 OfflineMeter의 network/backend/agent/llm 시도·성공 계수는 실제 CLI 정상/오류 실행에서 모두 0이었다.
추가로 독립 Python 프로세스에 모든 `socket.*` audit event와 `subprocess.Popen`을 차단하는 hook을 먼저 설치했다.
그 프로세스 안에서 CLI 전체 Demo 최초/재실행, 잘못된 JSON, 미존재 Analysis 수신을 실행했다.
4회 모두 socket event=0, 추가 subprocess 시도=0. 반환 코드는 정상 0, 오류 2였다.
Mock 제안 수신은 로컬 SQLite receipt이며 delivery_status=not_dispatched다. 실제 외부 발송/dispatch 코드는 호출하지 않았다.
W05/W06은 계측기가 탐지하는지 확인하기 위한 별도 의도적 차단 시험이다. 이 테스트의 차단 시도는 정상 Demo 0건과 합산하지 않는다.

계측하지 않은 범위: 운영체제 전체 패킷, native extension의 직접 OS 통신, 다른 프로세스/다른 스레드의 임의 통신.
기존 병렬·subprocess 단위 테스트의 내부 호출을 부모 OfflineMeter의 0건으로 증명하지 않는다.
독립 CLI의 audit 차단은 Python 프로세스 수준이며 Windows 방화벽·권한 설정은 변경하지 않았다.

## 데이터와 비밀정보

제품 src/demo/schemas에서 private key·대표 API token·credential assignment 패턴을 검색한 결과 0건이었다.
추가로 Worktree의 코드/문서에서 대표 private key/API token 패턴을 값 출력 없이 검색했고 일치 파일이 없었다.
두 검색은 비밀정보 부재의 완전한 증명이 아니다. 실제 운영 credential 저장소나 외부 서비스를 열지 않았다.
Demo 이메일 도메인은 example.invalid뿐이며 합성 표시를 유지한다. 실제 고객 자료를 추가하지 않았다.
제품 src/demo/schemas에서 개인 C:\Users 또는 C:\WORKSPACE 절대경로 하드코딩은 발견되지 않았다.
기존 감사·개발 문서에는 작성자 연락처와 공식 Workspace 경로가 있다. 이는 제품 고객 데이터와 구분되며 외부 공유 전 검토 대상이다.
실행 증거의 Python/임시 DB 명령에는 Worktree 절대경로가 포함된다. 비밀값은 아니지만 팀 외부 공개 전 경로 노출을 검토해야 한다.

## Git 제외 및 공유 영역

git check-ignore 실제 결과: .venv, .local의 SQLite/WAL, __pycache__/pyc 모두 제외됨.
SOURCE_HANDOVER는 미추적이지만 ignore 대상이 아니다. 일괄 `git add .`는 향후 원문을 포함할 수 있다.
원문 인계 문서의 Commit 검토 제외 방침을 유지하며, 향후 승인된 개별 파일 목록을 검토해야 한다. 이번에 .gitignore를 바꾸거나 staging하지 않았다.
루트 README의 기존 4줄 추가는 Negotiator 상태와 인계 링크이며 공통 API·다른 개발자의 구현을 변경하지 않는다.
STEP03에서는 루트 README를 다시 수정하지 않는다. agent-service/CHANGES와 Negotiator README만 새 결과를 추가한다.
frontend/backend/shared 및 다른 제품 Agent 코드 변경·호출은 없다. 실제 업무 DB에 접근하지 않았다.

## Reference와 운영 승인

SOURCE_HANDOVER 9/9는 기존 인계 baseline과 동일하다. Reference JSON 4/4는 감사 기록의 SHA-256과 동일하다.
이 결과는 보관본의 바이트 무결성이다. 현재 Drive Revision 또는 Backend 운영 승인 확정이 아니다.
추출 지시서의 최초 첨부 바이트 동일성은 기존 provenance대로 NOT_TESTED다.
MASTER V0.3 감사 Hash 65자리 오류는 그대로 보존했다. 운영 TrustAnchor 승인도 확보하지 않았다. 두 항목은 REVIEW_REQUIRED다.
MASTER V0.4 로컬 snapshot은 공동 검토안이다. 이번 QA로 공동 승인본으로 격상하지 않는다.
